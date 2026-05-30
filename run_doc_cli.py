import argparse
import os
from gdelt_api import doc_query, save_json, GdeltApiError


def main():
    p = argparse.ArgumentParser(description="Run a DOC 2.0 API query and save JSON output")
    p.add_argument("query", help="Search query (use quotes for phrases)")
    p.add_argument("--mode", default="artlist")
    p.add_argument("--timespan", default=None)
    p.add_argument("--startdatetime", default=None)
    p.add_argument("--enddatetime", default=None)
    p.add_argument("--maxrecords", type=int, default=None)
    p.add_argument("--sort", default=None)
    p.add_argument("--out", default=None, help="Output path (defaults to data/api/doc_cli.json)")
    args = p.parse_args()

    out_path = args.out or os.path.join(os.getcwd(), "data", "api", "doc_cli.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    try:
        data = doc_query(
            query=args.query,
            mode=args.mode,
            timespan=args.timespan,
            startdatetime=args.startdatetime,
            enddatetime=args.enddatetime,
            maxrecords=args.maxrecords,
            sort=args.sort,
            format="json",
        )
    except GdeltApiError as e:
        raise SystemExit(f"API error: {e}")

    save_json(data, out_path)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()


