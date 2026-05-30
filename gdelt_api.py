from __future__ import annotations

import json
import os
import threading
import time
from typing import Any, Dict, Optional

import requests
from requests.adapters import HTTPAdapter

try:
    from urllib3.util.retry import Retry
except Exception:  # pragma: no cover - very old urllib3
    Retry = None  # type: ignore


DOC_ENDPOINT = "https://api.gdeltproject.org/api/v2/doc/doc"
GEO_ENDPOINT = "https://api.gdeltproject.org/api/v2/geo/geo"
TV_ENDPOINT = "https://api.gdeltproject.org/api/v2/tv/tv"

DEFAULT_TIMEOUT_SEC = 45
USER_AGENT = "gdelt-mcp-client/2.0 (+https://www.gdeltproject.org/)"

# GDELT enforces a hard limit of one request per 5 seconds per client and returns
# HTTP 429 otherwise. We serialize requests and space them out client-side so the
# tools "just work" under bursty agent usage instead of failing with 429.
MIN_REQUEST_INTERVAL_SEC = float(os.environ.get("GDELT_MIN_REQUEST_INTERVAL", "6.0"))
_rate_lock = threading.Lock()
_last_request_ts = 0.0


def _respect_rate_limit() -> None:
    global _last_request_ts
    with _rate_lock:
        now = time.monotonic()
        wait = MIN_REQUEST_INTERVAL_SEC - (now - _last_request_ts)
        if wait > 0:
            time.sleep(wait)
        _last_request_ts = time.monotonic()

# JSON-only DOC modes need a fallback when JSON is requested for an HTML-only mode.
_HTML_ONLY_DOC_MODES = {
    "artgallery": "artlist",
    "imagegallery": "imagecollageinfo",
    "imagecollage": "imagecollageinfo",
}


class GdeltApiError(Exception):
    """Raised when a GDELT API request fails or returns unparseable data."""


_session_lock = threading.Lock()
_session: Optional[requests.Session] = None


def _get_session() -> requests.Session:
    """Return a process-wide pooled session with sane retry behaviour.

    GDELT occasionally returns transient 429/5xx responses; retrying with
    backoff makes the tools far more reliable for agent use.
    """
    global _session
    if _session is not None:
        return _session
    with _session_lock:
        if _session is not None:
            return _session
        sess = requests.Session()
        sess.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/html;q=0.7",
            }
        )
        if Retry is not None:
            # backoff sequence ~5s, 7.5s, 11s keeps us above GDELT's 1-req/5s window
            # even if our client-side spacing is bypassed (e.g. multiple processes).
            retry = Retry(
                total=4,
                connect=4,
                read=4,
                backoff_factor=2.5,
                status_forcelist=(429, 500, 502, 503, 504),
                allowed_methods=frozenset(["GET"]),
                raise_on_status=False,
                respect_retry_after_header=True,
            )
            adapter = HTTPAdapter(max_retries=retry, pool_connections=10, pool_maxsize=10)
            sess.mount("https://", adapter)
            sess.mount("http://", adapter)
        _session = sess
        return _session


def _http_get(url: str, params: Dict[str, Any], timeout_sec: Optional[int] = None) -> requests.Response:
    if timeout_sec is None:
        timeout_sec = DEFAULT_TIMEOUT_SEC
    _respect_rate_limit()
    try:
        resp = _get_session().get(url, params=params, timeout=timeout_sec)
    except requests.RequestException as exc:
        raise GdeltApiError(f"Network error contacting GDELT: {exc}") from exc
    if resp.status_code >= 400:
        # GDELT often returns useful plain-text error bodies (e.g. bad query syntax).
        body = (resp.text or "").strip()
        raise GdeltApiError(f"HTTP {resp.status_code} from GDELT: {body[:500]}")
    return resp


def _coerce_json(resp: requests.Response, context: str) -> Dict[str, Any]:
    text = resp.text or ""
    stripped = text.lstrip()
    # GDELT sometimes returns an HTML error page with a 200 status.
    if stripped[:1] in "<" or "text/html" in resp.headers.get("Content-Type", ""):
        raise GdeltApiError(
            f"{context}: expected JSON but received HTML/non-JSON. "
            f"This usually means an invalid query or an HTML-only mode. Body: {stripped[:300]}"
        )
    try:
        return resp.json()
    except Exception as exc:
        raise GdeltApiError(f"{context}: failed to parse JSON: {stripped[:300]}") from exc


def doc_query(
    query: str,
    mode: str = "artlist",
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    maxrecords: Optional[int] = None,
    sort: Optional[str] = None,
    format: str = "json",
    resolution: Optional[str] = None,
    timezoom: Optional[str] = None,
) -> Dict[str, Any]:
    """Query the GDELT DOC 2.0 API.

    Common modes: artlist, imagecollageinfo, timelinevol, timelinevolinfo,
    timelinetone, timelinelang, timelinesourcecountry, tonechart, wordcloud.

    Time can be set via ``timespan`` (e.g. "1d", "3w", "1m") or by
    ``startdatetime``/``enddatetime`` in YYYYMMDDHHMMSS form.
    ``resolution`` controls timeline granularity (e.g. "day", "hour", "month").
    """
    original_mode = mode
    if format == "json":
        fallback = _HTML_ONLY_DOC_MODES.get(mode.lower())
        if fallback:
            mode = fallback

    params: Dict[str, Any] = {"query": query, "mode": mode, "format": format}
    if timespan:
        params["timespan"] = timespan
    if resolution:
        params["timelinesmooth"] = 0
        params["resolution"] = resolution
    if timezoom:
        params["timezoom"] = timezoom
    if startdatetime:
        params["startdatetime"] = startdatetime
    if enddatetime:
        params["enddatetime"] = enddatetime
    if maxrecords:
        params["maxrecords"] = max(1, min(int(maxrecords), 250))
    if sort:
        params["sort"] = sort

    resp = _http_get(DOC_ENDPOINT, params)
    if format != "json":
        return {"url": resp.url, "content": resp.text}

    data = _coerce_json(resp, context=f"DOC mode '{mode}'")
    if original_mode != mode and isinstance(data, dict):
        data.setdefault(
            "_note", f"mode '{original_mode}' is HTML-only; auto-switched to '{mode}' for JSON"
        )
    return data


def save_json(data: Dict[str, Any], out_path: str) -> None:
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# GEO 2.0 uses different mode tokens than DOC. Map friendly aliases to the
# real GEO tokens (validated against the official GEO 2.0 spec). Note GEO has
# NO adm2 level: its finest aggregation is ADM1.
_GEO_MODE_ALIASES = {
    "point": "pointdata",
    "points": "pointdata",
    "pointdata": "pointdata",
    "heatmap": "pointheatmap",
    "pointheatmap": "pointheatmap",
    "country": "country",
    "adm1": "adm1",
    "sourcecountry": "sourcecountry",
    "imagepoint": "imagepointdata",
    "imagepointdata": "imagepointdata",
    "imagecountry": "imagecountry",
    "imagesourcecountry": "imagesourcecountry",
    "imageadm1": "imageadm1",
}


def geo_query(
    query: str,
    mode: str = "pointdata",
    format: str = "geojson",
    extra_params: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Query the GDELT GEO 2.0 API. Defaults to GeoJSON output.

    Valid modes (GEO uses different tokens than DOC): pointdata (default; alias
    "point"), pointheatmap, country, adm1, sourcecountry, imagepointdata,
    imagecountry, imagesourcecountry, imageadm1. GEO has NO adm2 level.
    """
    real_mode = _GEO_MODE_ALIASES.get(mode.lower().strip(), mode)
    params: Dict[str, Any] = {"query": query, "mode": real_mode, "format": format}
    if extra_params:
        params.update({k: v for k, v in extra_params.items() if v is not None})
    try:
        resp = _http_get(GEO_ENDPOINT, params)
    except GdeltApiError as exc:
        if "HTTP 404" in str(exc):
            raise GdeltApiError(
                f"GEO endpoint returned 404 for mode '{real_mode}'. Either the mode is invalid "
                "(GEO modes differ from DOC: use pointdata/country/adm1/sourcecountry, no adm2) "
                "or GDELT's GEO API is temporarily unavailable. The DOC API is unaffected."
            ) from exc
        raise
    return _coerce_json(resp, context=f"GEO mode '{real_mode}'")


def tv_query(
    query: str,
    mode: str = "timelinevol",
    timespan: Optional[str] = None,
    startdatetime: Optional[str] = None,
    enddatetime: Optional[str] = None,
    station: Optional[str] = None,
    format: str = "json",
    last24: Optional[bool] = None,
    datanorm: Optional[str] = None,
) -> Dict[str, Any]:
    """Query the GDELT TV 2.0 API (Internet Archive Television News).

    Common modes: timelinevol, timelinevolnorm, clipgallery, stationchart,
    wordcloud. ``station`` filters to a network (e.g. CNN, FOXNEWS, MSNBC).
    """
    params: Dict[str, Any] = {"query": query, "mode": mode, "format": format}
    if timespan:
        params["timespan"] = timespan
    if startdatetime:
        params["startdatetime"] = startdatetime
    if enddatetime:
        params["enddatetime"] = enddatetime
    if station:
        params["station"] = station
    if last24:
        params["last24"] = "yes"
    if datanorm:
        params["datanorm"] = datanorm
    resp = _http_get(TV_ENDPOINT, params)
    if format != "json":
        return {"url": resp.url, "content": resp.text}
    try:
        return _coerce_json(resp, context=f"TV mode '{mode}'")
    except GdeltApiError:
        # TV API has some modes that only emit HTML; surface raw content rather than failing.
        return {"url": resp.url, "content": resp.text}
