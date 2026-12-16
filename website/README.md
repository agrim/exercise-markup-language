# Static exercise explorer

[Open the EML explorer](https://agrim.github.io/exercise-markup-language/) · [Open the V3 studio](https://agrim.github.io/3d-human-exercise-model/)

The browser plays one authored cycle. Select a phase to see its endpoint, drag the model or use camera buttons to inspect the pose. Deep links use `?id=goblet-squat` or `?movekit=298`. Unrecognized IDs never display an unrelated animation. WebGL 2 is needed for the animated figure. Recipes and instructions remain available without it.

From the EML root, install the Python requirements and check out the [pinned MoveKit snapshot](../integrations/movekit/README.md). Build into fresh directories. The second build uses the [model repository](https://github.com/agrim/3d-human-exercise-model) as a sibling and verifies its exported V3 geometry and credits against EML. The model site includes its own fluent example.

```sh
python website/build.py --movekit ../exercise-database --out out/pages/exercise-markup-language
python website/build.py --movekit ../exercise-database --model ../3d-human-exercise-model --out out/pages/3d-human-exercise-model
python -m http.server 8943 --bind 127.0.0.1 --directory out/pages
```

For browser checks, install the [web integration test dependencies](../integrations/web/README.md#reproduce-verification) and run `node website/check.mjs` in a second terminal. The optional argument specifies the parent URL of both sites.

For a complete render smoke test, run `node website/render-check.mjs http://127.0.0.1:8943/exercise-markup-language/`. This draws three samples for each of the 716 recipes in Chromium and checks for WebGL errors. The model site shares these clips and adds one chaining example.

Publish only the contents of each generated directory to the corresponding repository's gh-pages branch. Use root branch publishing and keep .nojekyll, LICENSE, ATTRIBUTION.md and crosswalk.json in the output. The static build strictly compiles all recipes and includes a SHA-256 file inventory. No runtime API or build workflow is required.
