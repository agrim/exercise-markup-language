"""Serve generated, public Pages files on loopback, including sandboxed frames."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path


def serve(directory, port):
    # Only the static build outputs need to be readable by an opaque iframe origin.
    public = set()
    for name in ("exercise-markup-language", "3d-human-exercise-model"):
        folder = directory / name
        manifest = folder / "sha256.json"
        if not manifest.is_file():
            continue
        for key in [*json.loads(manifest.read_text(encoding="utf-8")), "sha256.json"]:
            path = folder / key
            if not path.resolve().is_relative_to(folder.resolve()) or not path.is_file():
                raise ValueError(f"Unexpected build file {path}")
            public.add(path.resolve())
    if not public:
        raise SystemExit("Build at least one Pages site first.")

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args):
            super().__init__(*args, directory=str(directory))

        def send_head(self):
            path = Path(self.translate_path(self.path))
            if path.is_dir():
                path = path / "index.html"
            if path.resolve() not in public:
                self.send_error(404)
                return None
            return super().send_head()

        def end_headers(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            super().end_headers()

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Serving generated sites at http://127.0.0.1:{port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("out/pages"))
    parser.add_argument("--port", type=int, default=8943)
    args = parser.parse_args()
    serve(args.directory, args.port)
