"""Comprehensive live probe of the GDELT DOC/GEO/TV APIs.

Run:  python tests/probe_doc_api.py

This hits the live GDELT endpoints to (a) validate which query operators and
output modes actually work and (b) capture the JSON structure of each mode so we
can build accurate, well-typed MCP tools. It is intentionally a probe/diagnostic
rather than a unit test: it prints a structured report and never fails the build.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gdelt_api  # noqa: E402
from gdelt_api import doc_query, geo_query, tv_query, GdeltApiError  # noqa: E402

# Keep the probe snappy: shorter timeout so a stalled endpoint surfaces quickly.
gdelt_api.DEFAULT_TIMEOUT_SEC = 25

PASS = "PASS"
FAIL = "FAIL"


def _shape(obj: Any, depth: int = 0) -> str:
    if isinstance(obj, dict):
        keys = list(obj.keys())
        return "{" + ", ".join(keys[:8]) + ("..." if len(keys) > 8 else "") + "}"
    if isinstance(obj, list):
        inner = _shape(obj[0], depth + 1) if obj else "<empty>"
        return f"[{len(obj)} x {inner}]"
    return type(obj).__name__


_RESULTS: list[dict[str, Any]] = []


def probe(label: str, fn, *, expect_key: str | None = None) -> dict[str, Any]:
    t0 = time.time()
    try:
        data = fn()
        ms = int((time.time() - t0) * 1000)
        ok = True
        note = _shape(data)
        if expect_key is not None:
            ok = isinstance(data, dict) and bool(data.get(expect_key))
            note = f"{expect_key}={_shape(data.get(expect_key)) if isinstance(data, dict) else 'n/a'} | top={note}"
        rec = {"label": label, "status": PASS if ok else FAIL, "ms": ms, "note": note}
    except GdeltApiError as e:
        rec = {"label": label, "status": FAIL, "ms": int((time.time() - t0) * 1000), "error": str(e)[:160]}
    except Exception as e:  # noqa: BLE001
        rec = {"label": label, "status": FAIL, "ms": int((time.time() - t0) * 1000), "error": f"{type(e).__name__}: {e}"[:160]}
    # Stream immediately so a slow/hanging call doesn't hide earlier results.
    print(f"[{rec['status']}] {rec['label']}  {rec['ms']}ms  {rec.get('note') or rec.get('error','')}", flush=True)
    _RESULTS.append(rec)
    return rec


def main() -> None:
    results: list[dict[str, Any]] = []

    # --- Filter operator validation (the important correctness checks) ---
    # Hypothesis: `language:` is INVALID and silently breaks; `sourcelang:` is correct.
    results.append(probe("filter language: (suspected invalid)",
                         lambda: doc_query('climate language:english', mode="artlist", timespan="1d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter sourcelang: (expected valid)",
                         lambda: doc_query('climate sourcelang:spanish', mode="artlist", timespan="1d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter site: (suspected invalid)",
                         lambda: doc_query('climate site:cnn.com', mode="artlist", timespan="3d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter domain:",
                         lambda: doc_query('climate domain:cnn.com', mode="artlist", timespan="7d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter domainis:",
                         lambda: doc_query('climate domainis:bbc.co.uk', mode="artlist", timespan="7d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter theme:TERROR",
                         lambda: doc_query('theme:TERROR', mode="artlist", timespan="1d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter tone<-5",
                         lambda: doc_query('climate tone<-5', mode="artlist", timespan="2d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter toneabs>10",
                         lambda: doc_query('climate toneabs>10', mode="artlist", timespan="2d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter repeat3:",
                         lambda: doc_query('repeat3:"climate"', mode="artlist", timespan="2d", maxrecords=5),
                         expect_key="articles"))
    results.append(probe("filter exclusion -sourcelang:spanish",
                         lambda: doc_query('climate -sourcelang:spanish', mode="artlist", timespan="1d", maxrecords=5),
                         expect_key="articles"))

    # --- DOC output modes ---
    results.append(probe("mode artlist", lambda: doc_query('"climate change"', mode="artlist", timespan="1d", maxrecords=5), expect_key="articles"))
    results.append(probe("mode timelinevol", lambda: doc_query('"climate change"', mode="timelinevol", timespan="3d"), expect_key="timeline"))
    results.append(probe("mode timelinevolraw", lambda: doc_query('"climate change"', mode="timelinevolraw", timespan="3d"), expect_key="timeline"))
    results.append(probe("mode timelinetone", lambda: doc_query('"climate change"', mode="timelinetone", timespan="3d"), expect_key="timeline"))
    results.append(probe("mode timelinelang", lambda: doc_query('"climate change"', mode="timelinelang", timespan="1w"), expect_key="timeline"))
    results.append(probe("mode timelinesourcecountry", lambda: doc_query('"climate change"', mode="timelinesourcecountry", timespan="1w"), expect_key="timeline"))
    results.append(probe("mode timelinevolinfo", lambda: doc_query('"climate change"', mode="timelinevolinfo", timespan="3d"), expect_key="timeline"))
    results.append(probe("mode tonechart", lambda: doc_query('"climate change"', mode="tonechart", timespan="3d"), expect_key="tonechart"))
    results.append(probe("mode wordcloud (HTML-only, expected FAIL)", lambda: doc_query('"climate change"', mode="wordcloud", timespan="3d")))
    results.append(probe("mode wordcloudimagetags (JSON)", lambda: doc_query('flood', mode="wordcloudimagetags", timespan="3d")))
    results.append(probe("mode imagecollageinfo", lambda: doc_query('flood', mode="imagecollageinfo", timespan="2d")))

    # --- GEO modes (correct GEO tokens; GEO endpoint can be intermittently down) ---
    results.append(probe("geo pointdata", lambda: geo_query('volcano eruption', mode="pointdata"), expect_key="features"))
    results.append(probe("geo country", lambda: geo_query('volcano eruption', mode="country"), expect_key="features"))
    results.append(probe("geo adm1", lambda: geo_query('volcano eruption', mode="adm1"), expect_key="features"))

    # --- TV modes ---
    results.append(probe("tv timelinevol", lambda: tv_query('climate', mode="timelinevol", timespan="7d")))
    results.append(probe("tv stationchart", lambda: tv_query('climate', mode="stationchart", timespan="7d")))

    # --- Summary (individual lines already streamed above) ---
    n_pass = sum(1 for r in results if r["status"] == PASS)
    print(f"\n=== GDELT live probe complete: {n_pass}/{len(results)} PASS ===", flush=True)
    fails = [r["label"] for r in results if r["status"] == FAIL]
    if fails:
        print("FAILED: " + "; ".join(fails), flush=True)


if __name__ == "__main__":
    main()
