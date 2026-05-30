import os
from typing import Any, Dict

from gdelt_api import doc_query, save_json, GdeltApiError


OUT_DIR = os.path.join(os.getcwd(), "data", "api")


def run_examples() -> None:
    examples: Dict[str, Dict[str, Any]] = {
        "islamic_state_timeline": dict(
            query='"islamic state"', mode="timelinevolinfo", timespan="3m"
        ),
        "trump_tone_chart": dict(
            query='"donald trump"', mode="tonechart", timespan="3m"
        ),
        "protest_images_info": dict(
            query='imagetag:"protest"',
            mode="imagecollageinfo",
            timespan="1week",
            maxrecords=100,
        ),
        # broader image search variant
        "disaster_images_articles": dict(
            query='(imagetag:"flood" OR imagetag:"earthquake" OR imagetag:"fire" OR imagetopic:"disaster")',
            mode="artlist",
            timespan="1week",
            maxrecords=50,
            sort="datedesc",
        ),
        "climate_artlist_recent": dict(
            query='("climate change" OR "global warming")',
            mode="artlist",
            timespan="1d",
            maxrecords=50,
            sort="datedesc",
        ),
    }

    os.makedirs(OUT_DIR, exist_ok=True)

    report_lines = []
    for name, params in examples.items():
        try:
            data = doc_query(**params)
            out_path = os.path.join(OUT_DIR, f"{name}.json")
            save_json(data, out_path)
            size = len(str(data))
            report_lines.append(f"OK {name}: ~{size} chars -> {out_path}")
        except GdeltApiError as e:
            report_lines.append(f"ERR {name}: {e}")

    print("\n".join(report_lines))


if __name__ == "__main__":
    run_examples()


