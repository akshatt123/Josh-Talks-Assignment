import argparse
import json

from spell_pipeline.pipeline import build_parser, run_pipeline


def main() -> None:
    parser = build_parser(argparse.ArgumentParser)
    args = parser.parse_args()
    result = run_pipeline(args)
    print(json.dumps({"report": result["report"], "metrics": result["metrics"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
