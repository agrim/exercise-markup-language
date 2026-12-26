"""Identity of a V5 display surface. No shape, mesh or device data lives in a recipe."""

from array import array
import hashlib
import json
import sys


def surface_key(program, clip):
    """Bind a contact mask to the resolved inputs and the actual demonstration.

    A changed parameter, implement or animation must not silently reuse an old
    mask. The digest is a lookup key, never a filename or a user preference.
    The first generation covers one solved cycle with no travel. Unknown keys
    use the renderer's unmodified surface.
    """
    if (program.doc["eml"] != "1.1" or any(program.repeat.get("travel", []))
            or "dynamics" not in clip or any(f["diagnostics"] for f in clip["frames"])):
        return None
    rig = {k: program.model[k] for k in ("joints", "landmarks", "handBindings", "wristPivots")}
    equipment = {item["kind"]: program.kit[item["kind"]] for item in program.equipment}
    digest = hashlib.sha256(b"3D-HEM/surface/1\0")
    digest.update(json.dumps([program.doc, rig, equipment], sort_keys=True,
                             allow_nan=False, separators=(",", ":")).encode())

    # Keep the recipe and registry exact. Quantize only the solved floats so
    # the last bits of libm on the host and the phone do not change the key.
    values = array("q", [len(clip["frames"]), len(clip["dynamics"])])
    def append(sequence):
        values.extend(round(v * 10_000) for v in sequence)

    for frame in clip["frames"]:
        append([frame["time"], *frame["root"]])
        for joint in clip["joints"]:
            append(frame["rotations"][joint])
        for name in sorted(frame["equipment"]):
            item = frame["equipment"][name]
            append(item["position"])
            append(item["rotation"])
            for socket in sorted(item["sockets"]):
                append(item["sockets"][socket])
        values.append(int(any(s["body"] == "chest" for s in frame["supports"])))
    for row in clip["dynamics"]:
        append(row)
    if sys.byteorder == "big":
        values.byteswap()
    digest.update(values.tobytes())
    return digest.hexdigest()


def surface_resources(anatomy, folder):
    """Verify the optional V5 files before staging a detailed web or native player."""
    files = {name: folder / name for name in (
        "surface.json", "surface.bin", "GNM-LICENSE.txt", "ATTRIBUTION.md")}
    info = json.loads(files["surface.json"].read_text(encoding="utf-8"))
    if info["format"] != 1 or not info["keys"] or not info["ranges"]:
        raise ValueError("Unsupported body surface index")
    for name, path in files.items():
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing V5 asset {name}")
    for item, path in (("vertexSHA256", anatomy / "vertices.bin"),
                       ("indexSHA256", anatomy / "indices.bin"),
                       ("dataSHA256", files["surface.bin"])):
        if hashlib.sha256(path.read_bytes()).hexdigest() != info[item]:
            raise ValueError(f"Surface hash mismatch at {path}. Check Git LFS.")
    return files
