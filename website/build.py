"""Build static Pages sites with self-contained EML and V3 resources."""
import argparse
from concurrent.futures import ProcessPoolExecutor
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


def compile_motion(pair):
    path, out = pair
    doc = load(path)
    if doc["id"] != path.stem:
        raise ValueError(f"Unexpected recipe identity {path}")
    try:
        clip = Program(doc).compile(16, strict=True)
    except Exception as error:
        raise ValueError(f"{path.name}: {error}") from error
    if doc["repeat"]["mode"] != "hold" and all(
            f["rotations"] == clip["frames"][0]["rotations"] and
            f["positions"] == clip["frames"][0]["positions"] for f in clip["frames"]):
        raise ValueError(f"No motion in {path}")
    emit(out / "clips" / path.name, clip)
    shutil.copyfile(path, out / "recipes" / path.name)
    return doc


def build(out, db, model):
    rows, matches = join(db)
    recipes = sorted((ROOT / "exercises").glob("*.json")) + sorted(
        (ROOT / "integrations/movekit/recipes").glob("*.json"))
    recipes += sorted((ROOT / "integrations/studio/recipes").glob("*.json"))
    if set(matches) != set(rows) or len(set(matches.values())) != len(matches):
        raise ValueError("Every source ID needs an independent EML recipe")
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
    if model and (model / "website/embed.html").is_file():
        for name in ("embed.html", "embed.js", "embed.css"):
            shutil.copyfile(model / "website" / name, out / name)
    shutil.copyfile(ROOT / "integrations/movekit/crosswalk.json", out / "crosswalk.json")
    if len({p.stem for p in recipes}) != len(recipes):
        raise ValueError("Duplicate recipe ID")
    catalog = []
    with ProcessPoolExecutor(max_workers=4) as workers:
        docs = list(workers.map(compile_motion, ((path, out) for path in recipes)))
    for path, doc in zip(recipes, docs, strict=True):
        key = doc["id"]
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
