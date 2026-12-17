# MoveKit ID bridge

[Try MoveKit exercise 326 in EML](https://agrim.github.io/exercise-markup-language/?movekit=326) · [Inspect the V3 model](https://agrim.github.io/3d-human-exercise-model/?movekit=326)

[The crosswalk](crosswalk.json) pairs **697 MoveKit IDs with 697 different EML 1.1 documents**. It links 97 core exercises and 600 [additional recipes](recipes/). The remaining 11 core exercises and [eight Studio additions](../studio/) stay outside the crosswalk. Their IDs are local to EML.

All demonstrations are independent interpretations. The models have independent provenance. The V4 review compared eight watermarked MoveKit previews for cadence and variant differences. No MoveKit media is distributed or used to fit motion. Source metadata identifies the exercise and equipment. EML defines the pose, apparatus, phase timing, muscle roles and cues.

For example, compare [dumbbell](https://agrim.github.io/exercise-markup-language/?movekit=106) and [kettlebell](https://agrim.github.io/exercise-markup-language/?movekit=298) goblet squats. The two-dumbbell single-leg hinge (357), unloaded hinge (199) and original one-dumbbell EML exercise use separate recipes. Use exact string IDs and verify slugs. The browser accepts an optional slug guard, such as `?movekit=106&slug=dumbbell-goblet-squat`. Unrecognized pairs leave the player disabled.

## Review scope

The library grew in batches covering lower-body lifts, upper-body free weights, bars, cables and bands, straps, machines, floor work, mobility, conditioning and multi-stage lifts. The final pass separated four formerly shared links for grip, cable and step-up variants. Each file is editable without a generation script.

The site build checks identity, strictly compiles every source and rejects motionless dynamic clips. Regression tests exercise support contacts, bar paths and hold timing. The browser smoke test draws three samples per clip. Visual review covered 716 exercises in 18 batches, comparing the initial pose with the frame of greatest total squared joint displacement, or a side view for still holds. This sample can miss issues between frames. A successful compile cannot establish coaching accuracy. Some exercises share joint paths while changing grip, equipment or loading. Machines use schematic geometry, unilateral examples may demonstrate one side, and cyclic activities illustrate one cycle. Check these details and the indicated equipment before prescribing or publishing a movement.

## Build an offline preview

Run from the EML checkout with its Python requirements installed. Use new output paths.

```sh
git clone https://github.com/movekit-dev/exercise-database.git ../exercise-database
git -C ../exercise-database checkout b660cc8b417aad4c6406befc321575ca680223e6
mkdir -p out
python integrations/movekit/bridge.py ../exercise-database out/movekit.json
python integrations/web/export_bundle.py --mapping out/movekit.json --out out/movekit-clips --fps 16
python -m unittest integrations.movekit.test_variants
```

Use the [browser adapter](../web/README.md) with the original MoveKit string ID. The bridge checks uniqueness, identity, the metadata license, recipe paths, versions, handheld weight kind and count. Validate the movement and support surfaces before extending the list. Review the translated names separately if you use them. The catalog snapshot can change independently.

Exercise data by [MoveKit](https://movekit.com), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Names, IDs and slugs from the [pinned snapshot](https://github.com/movekit-dev/exercise-database/tree/b660cc8b417aad4c6406befc321575ca680223e6) were selected and linked to EML. Preserve credit and indicate changes when redistributing. See [MoveKit’s notice](https://github.com/movekit-dev/exercise-database/blob/main/NOTICE), the [EML license](../../LICENSE) and [V3 credits](../../anatomy/ATTRIBUTION.md).
