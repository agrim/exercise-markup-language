# MoveKit ID bridge

[Try MoveKit exercise 326 in EML](https://agrim.github.io/exercise-markup-language/?movekit=326) · [Inspect the V3 model](https://agrim.github.io/3d-human-exercise-model/?movekit=326)

[The crosswalk](crosswalk.json) pairs 107 of 697 string IDs with 103 EML 1.1 recipes. It includes 97 existing recipes plus six independent variations under [recipes](recipes/). These are demonstrations of the named exercises with the indicated equipment. Their timing, stance, muscle roles, camera and cues come from EML. No MoveKit animation, poster or paid instruction was used. The models have independent provenance.

Prefer exact IDs and check the slug as a guard against reassignment. Some broad and specific names use the same demonstration. Examples include pull-ups and wide-grip pull-ups, and two names for box step-ups. Leave unlisted exercises unmapped. The kettlebell goblet squat (298) does not cover the dumbbell version (106). The two-dumbbell single-leg hinge (357) has a separate recipe from the unloaded hinge (199) and EML’s original one-dumbbell exercise.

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

Exercise data by [MoveKit](https://movekit.com), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). IDs and slugs from the [pinned snapshot](https://github.com/movekit-dev/exercise-database/tree/b660cc8b417aad4c6406befc321575ca680223e6) were selected and linked to EML. Preserve credit and indicate changes when redistributing. See [MoveKit’s notice](https://github.com/movekit-dev/exercise-database/blob/main/NOTICE), the [EML license](../../LICENSE) and [V3 credits](../../anatomy/ATTRIBUTION.md).
