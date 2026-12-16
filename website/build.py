"""Build static Pages sites with self-contained EML and V3 resources."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eml import Program, load
from integrations.movekit.bridge import join


def emit(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                    encoding="utf-8")


def build(out, db, model):
    rows, matches = join(db)
    recipes = sorted((ROOT / "exercises").glob("*.json")) + sorted(
        (ROOT / "integrations/movekit/recipes").glob("*.json"))
    if model:
        runtime = model / "Revision/Sources/ExerciseDummy/Resources"
        for name in ("vertices.bin", "indices.bin", "model.json", "ATTRIBUTION.md"):
            if (runtime / name).read_bytes() != (ROOT / "anatomy" / name).read_bytes():
                raise ValueError(f"V3 and EML disagree on {name}")
        recipes.append(model / "V3/Examples/squat-and-curl.json")
    out.mkdir(parents=True, exist_ok=False)
    (out / "clips").mkdir()
    (out / "recipes").mkdir()
    (out / ".nojekyll").touch()
    for name in ("vertices.bin", "indices.bin", "model.json", "ATTRIBUTION.md"):
        shutil.copyfile(ROOT / "anatomy" / name, out / name)
    for name in ("viewer/mesh.js", "viewer/camera-controls.js", "library/equipment.json",
                 "website/site.js", "website/base.css", "LICENSE"):
        shutil.copyfile(ROOT / name, out / Path(name).name)
    for name in ("index.html", "project.css", "project.js"):
        shutil.copyfile((model or ROOT) / "website" / name, out / name)
    shutil.copyfile(ROOT / "integrations/movekit/crosswalk.json", out / "crosswalk.json")
    catalog = []
    for path in recipes:
        doc = load(path)
        key = doc["id"]
        if key != path.stem or (out / "clips" / path.name).exists():
            raise ValueError(f"Unexpected recipe identity {key}")
        clip = Program(doc).compile(16, strict=True)
        emit(out / "clips" / path.name, clip)
        shutil.copyfile(path, out / "recipes" / path.name)
        linked = [{"id": k, "slug": rows[k]["slug"], "name": rows[k]["name"],
                   "aliases": rows[k]["aliases"]} for k, v in matches.items() if ROOT / v == path]
        catalog.append(dict(id=key, title=doc["title"], instructions=doc["instructions"],
                            muscles=doc["muscles"], equipment=list(dict.fromkeys(
                                item["kind"] for item in doc.get("equipment", []))), movekit=linked))
    emit(out / "catalog.json", sorted(catalog, key=lambda r: r["title"].casefold()))
    emit(out / "sha256.json", {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in sorted(out.rglob("*")) if p.is_file()})
    print(f"Built {len(catalog)} recipes and {len(matches)} MoveKit links in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--movekit", type=Path, required=True)
    parser.add_argument("--model", type=Path, help="Build the model site using this V3 checkout")
    args = parser.parse_args()
    build(args.out, args.movekit, args.model)
