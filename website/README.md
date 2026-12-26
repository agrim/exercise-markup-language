# Static exercise explorer

[Open the EML explorer](https://agrim.github.io/exercise-markup-language/) · [Open the model studio](https://agrim.github.io/3d-human-exercise-model/)

The browser plays one authored cycle. Select a phase to see its endpoint, drag the model or use camera buttons to inspect the pose. Deep links use `?id=goblet-squat` or `?movekit=298`. Unrecognized IDs never display an unrelated animation. WebGL 2 is needed for the animated figure. Recipes and instructions remain available without it.

From the EML root, install the Python requirements and check out the [pinned MoveKit snapshot](../integrations/movekit/README.md). Build into fresh directories. For the detailed build, use the matching V5 [model repository](https://github.com/agrim/3d-human-exercise-model) with its Git LFS buffers present. The builder checks the compact reference, detailed rig, V5 hashes and the mask for each demonstration. The model site includes the fluent squat-and-curl example.

```sh
python website/build.py --movekit ../exercise-database --out out/pages/exercise-markup-language
python website/build.py --movekit ../exercise-database --model ../3d-human-exercise-model --out out/pages/3d-human-exercise-model
python -m http.server 8943 --bind 127.0.0.1 --directory out/pages
```

For browser checks, install the [web integration test dependencies](../integrations/web/README.md#reproduce-verification) and run `node website/check.mjs` in a second terminal. The optional argument specifies the parent URL of both sites.

Run the two complete WebGL checks separately. Chromium renders three samples per clip and reads back the pixels. The compact site has 716 exercises. The detailed site has 717 entries and compares all three body shapes at each sample.

```sh
node website/render-check.mjs http://127.0.0.1:8943/exercise-markup-language/
node website/render-check.mjs http://127.0.0.1:8943/3d-human-exercise-model/
```

The detailed site reads the index over HTTPS or loopback and loads `surface.bin` on the first alternate selection. Web Crypto checks the archive and the V4 buffers. Browsers without Web Crypto or deflate support retain Standard. Keep `surface.json`, `surface.bin`, `ATTRIBUTION.md` and `GNM-LICENSE.txt` together.

To check the local authoring viewer, run `python3 V3/preview.py` in the V5 model checkout and `node viewer/check-shapes.mjs` in EML. The test changes squat depth, checks the fallback and restored preference, and exercises a failed download followed by a retry in Chromium and WebKit.

Publish only the contents of each generated directory to the corresponding repository's gh-pages branch. Use root branch publishing and keep .nojekyll, LICENSE, ATTRIBUTION.md and crosswalk.json in the output. The static build strictly compiles all recipes and includes a SHA-256 file inventory. No runtime API or build workflow is required.
