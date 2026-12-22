# MoveKit ID bridge

[Try MoveKit exercise 326 in EML](https://agrim.github.io/exercise-markup-language/?movekit=326) · [Interactive 3D Human Exercise Model](https://agrim.github.io/3d-human-exercise-model/?movekit=326) · [Visual review of IDs 698–708](review/)

[The crosswalk](crosswalk.json) pairs **708 MoveKit IDs with 708 different EML 1.1 documents**. It links 97 core exercises and 611 [additional recipes](recipes/). The remaining 11 core exercises and [eight Studio additions](../studio/) stay outside the crosswalk. Their IDs are local to EML.

All demonstrations are independent interpretations. The models have independent provenance. No MoveKit animation, poster, or commercial instruction was used. Source metadata identifies the exercise and equipment. EML defines the pose, apparatus, phase timing, muscle roles and cues.

For example, compare [dumbbell](https://agrim.github.io/exercise-markup-language/?movekit=106) and [kettlebell](https://agrim.github.io/exercise-markup-language/?movekit=298) goblet squats. The two-dumbbell single-leg hinge (357), unloaded hinge (199) and original one-dumbbell EML exercise use separate recipes. Use exact string IDs and verify slugs. The browser accepts an optional slug guard, such as `?movekit=106&slug=dumbbell-goblet-squat`. Unrecognized pairs leave the player disabled.

## Review scope

The library grew in batches covering lower-body lifts, upper-body free weights, bars, cables and bands, straps, machines, floor work, mobility, conditioning and multi-stage lifts. The final pass separated four formerly shared links for grip, cable and step-up variants. Each file is editable without a generation script.

The site build checks identity, strictly compiles every source and rejects motionless dynamic clips. The browser smoke test draws three samples per clip. The first 18 review batches covered 716 exercises, comparing the initial pose with the frame of greatest total squared joint displacement, or a side view for still holds. The [next 11 exercises](review/) were reviewed at multiple phases from two angles. Their tests check band tension, bar paths, machine contact points, the medicine ball release and pickup, balance and floor support.

Sampling can miss issues between frames. A successful compile cannot establish coaching accuracy. Some exercises share joint paths while changing grip, equipment or loading. Machines use schematic geometry, unilateral examples may demonstrate one side, and cyclic activities illustrate one cycle. Check these details and the indicated equipment before prescribing or publishing a movement.

## Equipment compatibility

The [EML 1.1 registry](../../library/equipment.json) adds separate moving parts for the horizontal calf press, two lateral raise machines and the reverse fly, plus a seated high pulley and a parallel handle. Changing the sockets on a fixed station alone would leave its pads and handles behind. Update the equipment registry alongside these recipes. The schema, rig, renderer and previous equipment names are unchanged.

For example, [704](recipes/mk-seated-machine-lateral-raise-elbow-pads.json) connects each hand to the corresponding elbow lever's `handle`. Substituting [702](recipes/mk-machine-seated-lateral-raise.json)'s `upper-arm-roller` without changing the grip produces `unknown-socket`. That roller supports the upper arm and has no handle.

## Build an offline preview

Run from the EML checkout with its Python requirements installed. Use new output paths.

```sh
git clone https://github.com/movekit-dev/exercise-database.git ../exercise-database
git -C ../exercise-database checkout cbc2d87cd509eee820e0ea661379e3e7842cec09
mkdir -p out
python integrations/movekit/bridge.py ../exercise-database out/movekit.json
python integrations/web/export_bundle.py --mapping out/movekit.json --out out/movekit-clips --fps 16
python -m unittest integrations.movekit.test_variants
```

Use the [browser adapter](../web/README.md) with the original MoveKit string ID. The bridge checks uniqueness, identity, the metadata license, recipe paths, versions, handheld weight kind and count. Validate the movement and support surfaces before extending the list. Review the translated names separately if you use them. The catalog snapshot can change independently.

Exercise data by [MoveKit](https://movekit.com), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Names, IDs and slugs from the [pinned snapshot](https://github.com/movekit-dev/exercise-database/tree/cbc2d87cd509eee820e0ea661379e3e7842cec09) were selected and linked to EML. Preserve credit and indicate changes when redistributing. See [MoveKit’s notice](https://github.com/movekit-dev/exercise-database/blob/main/NOTICE), the [EML license](../../LICENSE) and [V3 credits](../../anatomy/ATTRIBUTION.md).
