"""Optional body presentation must never affect portable exercise semantics."""
from copy import deepcopy
import json
from pathlib import Path
from unittest import TestCase

from eml import Program, load
from eml.surface import surface_key

ROOT = Path(__file__).resolve().parents[1]


class SurfaceTests(TestCase):
    def test_only_payload_change_is_a_reproducible_lookup_key(self):
        doc = load(ROOT / "exercises/overhead-press.json")
        program = Program(doc)
        reference = program.compile(12)
        ordinary = program.demonstration(12)
        enhanced = program.demonstration(12, surface=True)
        key = enhanced.pop("surfaceKey")
        self.assertRegex(key, r"^[0-9a-f]{64}$")
        self.assertEqual(enhanced, ordinary)
        self.assertEqual(program.compile(12), reference)
        self.assertNotIn("surfaceKey", doc)
        reordered = Program(json.loads(json.dumps(doc, sort_keys=True)))
        self.assertEqual(key, reordered.demonstration(12, surface=True)["surfaceKey"])
        self.assertNotEqual(key, program.demonstration(16, surface=True)["surfaceKey"])
        # A solver or an apparatus update can invalidate the same authored ID.
        changed = deepcopy(ordinary)
        changed["frames"][1]["root"][0] += .001
        self.assertNotEqual(surface_key(program, changed), key)
        kind = program.equipment[0]["kind"]
        program.kit = {**program.kit, kind: deepcopy(program.kit[kind])}
        program.kit[kind]["visual"][0]["dimensions"][0] += .001
        self.assertNotEqual(surface_key(program, ordinary), key)

    def test_parameter_and_recipe_edits_cannot_borrow_a_catalog_mask(self):
        doc = load(ROOT / "exercises/goblet-squat.json")
        defaults = Program(doc)
        key = defaults.demonstration(12, surface=True)["surfaceKey"]
        self.assertEqual(Program(doc, defaults.values).demonstration(12, surface=True)["surfaceKey"], key)
        self.assertNotEqual(Program(doc, {"depth": .65}).demonstration(12, surface=True)["surfaceKey"], key)
        self.assertNotEqual(Program({**doc, "title": "Local copy"}).demonstration(
            12, surface=True)["surfaceKey"], key)

    def test_unverified_motion_uses_the_original_surface(self):
        program = Program(load(ROOT / "exercises/plank.json"))
        clip = program.demonstration(12)
        self.assertIsNone(surface_key(program, program.compile(12)))
        clip["frames"][0]["diagnostics"].append({"reason": "incompatible-contact"})
        self.assertIsNone(surface_key(program, clip))
        clip["frames"][0]["diagnostics"].clear()
        program.repeat = {**program.repeat, "travel": [.1, 0, 0]}
        self.assertIsNone(surface_key(program, clip))
        old = load(ROOT / "examples/diagonal-reach.json")
        old["eml"] = "1.0"
        self.assertNotIn("surfaceKey", Program(old).demonstration(12, surface=True))
