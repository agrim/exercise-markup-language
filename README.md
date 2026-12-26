# Exercise Markup Language · v1.1

**[Explore the recipes in 3D](https://agrim.github.io/exercise-markup-language/)** · [MoveKit ID bridge](integrations/movekit/README.md) · [Build the site](website/README.md)

The [interactive library](https://agrim.github.io/exercise-markup-language/) covers **716 exercises**. All 697 MoveKit IDs have a dedicated recipe. The other 19 include 11 original movements and [eight additional exercises](integrations/studio/). Try the [dumbbell goblet squat](https://agrim.github.io/exercise-markup-language/?movekit=106) and compare its grip with the [kettlebell version](https://agrim.github.io/exercise-markup-language/?movekit=298).

EML describes how to demonstrate an exercise on an articulated anatomy model. An author supplies the starting pose, equipment, motions, contacts, phase timing, repetition policy and muscle roles. Built-in and user-defined exercises use the same document format and solver. Version 1.1 measures wrist, elbow and knee motion, ground clearance and intersections between free weights and the body. An author can require a specific direction, grip clearance or contact with a finite support surface. [Posture rules and examples](docs/posture.md)

**[Specification](docs/specification.md)** · **[Authoring guide](docs/authoring.md)** · **[Python API](docs/python-api.md)** · **[Machine-readable interface](interface.json)** · **[Exercise catalog](exercises/)**

![One goblet squat recipe at two different depths](viewer/review/parameter-edit.jpg)

The reference implementation includes the [anatomy dummy](anatomy/README.md), a local interactive [viewer](viewer/), the JSON Schema, reusable posture and motion definitions, and a gym equipment registry. Equipment instances have named, adjustable sockets for grips, supports and machine attachments.

## Try it

Use Python 3.11 or later from the repository root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m eml validate exercises/goblet-squat.json
python -m eml validate examples/paused-goblet-look-left.json --set depth=0.65 --set stance-width=0.42
python -m eml compile examples/diagonal-reach.json --fps 18 -o out/reach.json
python -m viewer
```

For an installable CLI and library, run `python -m pip install .` from the checkout. The resulting `eml` command includes the registries, 108 recipes and portable anatomy buffers. The source checkout includes the interactive viewer. The editable V3 Blender master lives in the [model repository](https://github.com/agrim/3d-human-exercise-model/tree/main/V3).

### V5 body shapes

The detailed [3D Human Exercise Model](https://github.com/agrim/3d-human-exercise-model) and Simple Trainer support **Narrow**, **Standard** and **Broad**. Choose **Body shape** in a detailed viewer. Standard uses the original V4 mesh. The alternatives use a component of [Google GNM Body](https://github.com/google/GNM/blob/main/gnm/shape/README_BODY.md) projected onto the same surface and constrained near the floor and equipment. Shape selection is local to the player.

Use `Program(recipe).demonstration(16, strict=True, surface=True)` for a V5 player. The optional `surfaceKey` identifies the resolved motion, the rig and the equipment for a precomputed contact mask. The detailed player requires a matching key in its own archive. Edited recipes, movement findings, legacy documents, travel and unknown sampling grids retain Standard when there is no verified mask. Restoring the verified recipe restores the selected shape. [The browser build and checks](website/README.md) cover both geometry profiles.

The V5 shape data and its notices live in the model repository. EML 1.1 documents, the compact reference mesh, the CLI compiler and sensor profiles remain independent of this feature. The body shapes are illustrative. They do not measure the user or infer a pose from a camera.

### V4 demonstration playback

Use `Program(recipe).demonstration(16, strict=True)` for display. The viewer, website and web exporter use this path for both JSON and fluent recipes. `Program.compile`, `sample` and the CLI compiler keep the authored reference motion for measurement and editing.

Simple Trainer retains 727 exercises. Of those, 684 match the Studio muscle profiles and 42 have [separate MyoSim profiles](eml/trainer_profiles.py) for their exact documents. The figure-four dumbbell hip thrust uses general V4 dynamics because its pose fit exceeded the offline acceptance limit. All 727 have verified V5 shape masks. The extra controls add no entries to the 716-exercise Studio catalog.

For EML 1.1 demonstrations, [whole-body coordination](eml/flow.py) follows the solved arm and leg paths. The spine turns with reach, the shoulder girdle shares elevation with the arm and the neck counters trunk motion. Free forearms can follow the upper arms with a short delay. A pad limits trunk movement. Standing balance estimates pressure shifts using segment masses, implements and acceleration. The estimated load is a visual default because EML has no measured load.

Playback solves contacts again and checks pose and speed limits. It scales back secondary motion across the full clip or keeps the reference path if needed. Travelling repetitions, invalid previews and static holds keep their reference joint tracks. In the sampling grid, an authored phase endpoint wins over a coincident grid point within floating-point roundoff.

[Contact schedules](eml/ground.py) cover 27 stride and jump recipes and seven cycling recipes with fixed handlebars. They coordinate toe roll, flight, landing surfaces or the crank path with the torso. Two standing bar presses also guide the elbows through the face pass. These paths apply only when the resolved recipe matches its recorded fingerprint. An edited recipe retains the general coordination pass. The viewer, model website and mobile bridge use at least 30 samples per second for the 34 contact schedules. Explicit calls to `demonstration(fps)` and the web exporter keep their requested rate.

The detailed V4 renderer uses optional `dynamics` samples from [the simulator](eml/dynamics.py). Each row contains normalized rib and abdominal expansion, followed by elbow, knee, shoulder and hip shape weights for the left side and then the right. Rows are evenly spaced from the initial pose through the end of one repetition. Spring dynamics follow movement, torso compression and external moments. The renderer redirects breathing at chest supports. Older clips and compact geometry retain their original surface controls. Muscle highlighting still comes from authored roles.

[Offline muscle profiles](eml/physiology.py) modulate bracing, joint contours and movement under load for all 716 catalog recipe fingerprints. [Display setup](eml/alignment.py) adjusts grip, stance or joint targets for 30 of these recipes before solving contacts. The original authoring path remains available through `Program.compile`. The model repository derives the profiles from prescribed movement with [MyoSim](https://github.com/MyoHub/myo_sim) and assumed equipment loads. Five recipes also receive upper-body corrections from averaged [optical motion capture](https://doi.org/10.5281/zenodo.18399031) by Capital University of Physical Education and Sports, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Editing the resolved recipe disables these profiles. The Python runtime and renderer need no MuJoCo installation.

[32 recipes](eml/video_timing.py) use phase timing derived from joint angles in [wger videos](https://wger.de/api/v2/video/) by Goulart. Those derived timing data are under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Video IDs link the coefficients to [source URLs and measurements](https://github.com/agrim/3d-human-exercise-model/blob/v4/V4/video_comparison.json). An additional [46 timing fits](eml/reference_timing.py) and 11 range adjustments use [DVIDS](https://www.dvidshub.net/) public-domain demonstrations and wger recordings by Goulart. Eight exercises use both new timing and range adjustments. The original and new wger measurements are adapted by estimating joint angles and aligning repetitions under CC BY-SA 4.0. The model checkout lists credits and sources in `V4/references.json` and `V4/video_comparison.json`. Use of DoD visual information does not imply endorsement. See the matching model checkout’s `V4/SIMULATION.md` for comparisons, assumptions and coverage. No videos ship with the compiler.

[60 more recipes](eml/loop_timing.py) use bounded phase timing fitted to filmed repetitions from the [StrengthLog exercise directory](https://www.strengthlog.com/exercise-directory/). The matching model checkout records sources, measurements and exclusions in `V4/loops.json` and `V4/loop_scores.json`. These fits check alternate frames of the same recording. They preserve authored phase endpoints, the bar path and planted contacts. The 626 YouTube links in the model's review index are for visual comparison only. No compiler code loads them.

[Six additional catalog movements](eml/retime.py) have corrections to the timing within each phase. They preserve phase boundaries, total time, grips and supports. Editing the resolved recipe disables the fitted timing. The reference is Apple Vision tracking of [MM-Fit RGB](https://doi.org/10.5281/zenodo.7672767) by David Strömbäck, Sangxia Huang and Valentin Radu ([paper](https://doi.org/10.1145/3432701), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The derived coefficients describe normalized wrist or hip trajectories. Breathing and forces are estimates. See the model checkout's `V4/COMPARISON.md` for the split and scope.

The viewer displays the bundled mesh and serves assets locally. Choose a catalog exercise or open your own JSON file. A structurally valid raw file can be previewed with per-frame findings. The CLI rejects a failed posture check when compiling. To check every catalog entry and see diagnostics in machine-readable form, run `python -m eml catalog -o out/report.json`.

## Author at different levels

Write a JSON recipe directly or chain movement calls in Python. Both forms use the same `Program` to resolve poses, actions and contacts. Export a Python-authored recipe as JSON to open it in the viewer or share it with another EML consumer. [Python quickstart and API reference](docs/python-api.md)

One action can coordinate the hips, knees, ankles and trunk. A recipe can combine that action with another, override just one joint axis, or supply an independent hand target while requiring both feet to stay planted. In [the parameterized goblet squat](examples/paused-goblet-look-left.json), a single depth parameter changes the squat, a timed phase holds its bottom position, and a partial head override turns the dummy to the left. The hands continue to grip the same kettlebell. [Diagonal reach](examples/diagonal-reach.json) adds a movement with a new ID and its own local definitions.

Applications and authoring tools can obtain the 1.1 interface with `python -m eml interface`. It includes the schema, rig names, muscles, pose and motion definitions, equipment socket coordinates and default posture profile. Its tested setup map pairs starting poses with compatible motions. Ground entries also include complete portable contact templates for a planted press, quadruped reach or bear step. [Compatible setups and support templates](docs/upper-motion-setups.json)

The required `eml` field selects the schema, pose and motion definitions, equipment geometry, and contact solver behavior. Published 1.0 documents still resolve against their original vocabulary. Use `python -m eml interface --version 1.0` to inspect their definitions. To upgrade a document, set its version to 1.1, validate at each authored parameter range, and review the solved movement. [Version and migration rules](docs/specification.md#versions-and-migration)

## Renderers and collaboration

The [Metal preview adapter](docs/native.md) produces animation tracks and a review workspace for the existing iOS wrapper. The [optional browser preview](integrations/web/README.md) packages static clips and an accessible, disposable renderer for existing exercise libraries, including a small [OpenGym contribution example](integrations/web/OPENGYM.md). The language and its anatomy profile can be used independently of the wrapper or Simple Trainer. [Contribution guide](CONTRIBUTING.md) · [Conformance and evidence](docs/conformance.md) · [Anatomy licenses](anatomy/ATTRIBUTION.md)
