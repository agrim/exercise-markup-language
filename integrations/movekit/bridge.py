"""Validate a local MoveKit checkout and create an EML web export map."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def join(checkout):
    db = read(checkout / "data/exercises.json")
    rows = {x["id"]: x for x in db["exercises"]}
    if len(rows) != len(db["exercises"]) or len(rows) != db["count"]:
        raise ValueError("Duplicate IDs or inaccurate MoveKit count")
    if db["license"]["name"] != "CC BY 4.0":
        raise ValueError("Review upstream licensing before updating")
    matched = {}
    for item in read(HERE / "crosswalk.json")["entries"]:
        key = item["id"]
        if key in matched or key not in rows or rows[key]["slug"] != item["slug"]:
            raise ValueError(f"Duplicate, missing or reassigned MoveKit ID {key}")
        path = (ROOT / item["recipe"]).resolve()
        if path.parent not in (ROOT / "exercises", HERE / "recipes") or path.suffix != ".json":
            raise ValueError(f"Unrecognized recipe path for {key}")
        doc = read(path)
        if doc["id"] != path.stem or doc["eml"] != "1.1":
            raise ValueError(f"Recipe mismatch for {key}")
        weights = [e["kind"] for e in doc["equipment"] if e["kind"] in ("dumbbell", "kettlebell")]
        if len(weights) != (rows[key]["implementsNeeded"] or 0) or any(
            w.title() not in rows[key]["equipment"] for w in weights
        ):
            raise ValueError(f"Check implement type and count for {key}")
        matched[key] = item["recipe"]
    return rows, matched


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    records, matches = join(args.checkout)
    entries = [{"exercise_id": k, "recipe": v} for k, v in matches.items()]
    with args.output.open("x", encoding="utf-8") as output:
        json.dump({"format": "eml-web-map-v1", "entries": entries}, output, indent=2)
    print(f"{len(entries)} of {len(records)} IDs linked to {len(set(matches.values()))} recipes")
