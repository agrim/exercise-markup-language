# Additional Studio exercises

[Catalog](catalog.json) · [Recipes](recipes/) · [Explore the 3D model](https://agrim.github.io/3d-human-exercise-model/?id=studio-lever-hip-flexion)

This set adds eight independently authored EML movements to the 108 core and 600 MoveKit-specific recipes. It includes two reverse wrist curls, two neck movements, lever hip flexion and three shrug variants. A historical [ExGenCE exercise index](https://github.com/sentient06/ExGenCE) helped identify names to investigate. The movement data, demonstrations and instructions were authored here. No third-party training media or text accompanies these recipes.

The identifiers start with `studio-`. Use the `?id=` query parameter on either project site. The [MoveKit crosswalk](../movekit/) intentionally has no entry for these IDs. The builder discovers the JSON documents in this directory and the catalog records the equipment for offline importers.

[Single-arm cable shrug](https://agrim.github.io/3d-human-exercise-model/?id=studio-cable-isolateral-shrug), [seated lever shrug](https://agrim.github.io/3d-human-exercise-model/?id=studio-lever-seated-shrug) and [suspension shrug](https://agrim.github.io/3d-human-exercise-model/?id=studio-suspended-inverted-shrug) show how changing the support changes the load path. Both reverse wrist curls use a seat and a palms-down grip.

The two neck recipes leave the muscle overlay empty because the rig does not isolate the deep cervical muscles. Use the web player to inspect these recipes. The legacy EXM1 packer requires a primary muscle group and cannot export them.

Run the contact and movement checks from the repository root with `python3 -m unittest integrations.studio.test_supports integrations.studio.test_wrist_curls integrations.studio.test_shrugs integrations.movekit.test_variants`.
