import os
from gdelt_api import geo_query, tv_query, save_json, GdeltApiError


OUT_DIR = os.path.join(os.getcwd(), "data", "api")


def run_geo_tv() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    reports = []
    # GEO: country-level mentions of "climate change"
    try:
        geo = geo_query(query='"climate change"', mode="country", format="geojson")
        out = os.path.join(OUT_DIR, "geo_climate_country.geojson")
        save_json(geo, out)
        reports.append(f"OK GEO country: {out}")
    except GdeltApiError as e:
        reports.append(f"ERR GEO country: {e}")

    # GEO: point-level for domain-specific (bbc.com)
    try:
        geo2 = geo_query(query='domain:bbc.com', mode="point", format="geojson")
        out2 = os.path.join(OUT_DIR, "geo_bbc_point.geojson")
        save_json(geo2, out2)
        reports.append(f"OK GEO point: {out2}")
    except GdeltApiError as e:
        reports.append(f"ERR GEO point: {e}")

    # TV: timeline volume for "climate change" last 3 months
    try:
        tv = tv_query(query='"climate change"', mode="timelinevol", timespan="3m", format="json")
        out3 = os.path.join(OUT_DIR, "tv_climate_timeline.json")
        save_json(tv, out3)
        reports.append(f"OK TV timeline: {out3}")
    except Exception as e:
        reports.append(f"ERR TV timeline: {e}")

    print("\n".join(reports))


if __name__ == "__main__":
    run_geo_tv()


