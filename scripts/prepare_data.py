from __future__ import annotations

import argparse
import zipfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract the FEMTO-ST dataset zip into data/raw.")
    parser.add_argument(
        "--zip",
        default=str(PROJECT_ROOT.parent / "phm-ieee-2012-data-challenge-dataset-master.zip"),
        help="Path to phm-ieee-2012-data-challenge-dataset-master.zip",
    )
    parser.add_argument("--dest", default=str(PROJECT_ROOT / "data" / "raw"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    zip_path = Path(args.zip)
    dest = Path(args.dest)
    target = dest / "phm-ieee-2012-data-challenge-dataset-master"
    if target.exists():
        print(f"Dataset already exists: {target}")
        return
    if not zip_path.exists():
        raise FileNotFoundError(f"Dataset zip not found: {zip_path}")
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(dest)
    print(f"Dataset extracted to: {target}")


if __name__ == "__main__":
    main()

