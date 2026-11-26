"""Focused engineering regressions. Run in the independent M2 Python environment."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from .m2.config import parse
from .m2.mesh import read_mesh
from .m2.solver import convergence, planar_flow

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "m2"


class QualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nominal = RESULTS / "nominal"
        cls.case = parse((cls.nominal / "input.json").read_bytes())

    def test_invalid_gap_rejected_at_parse(self):
        invalid = ROOT / "simulation" / "m2" / "configs" / "invalid_gap_v1.json"
        with self.assertRaisesRegex(ValueError, "finite and positive"):
            parse(invalid.read_bytes())

    def test_wrong_boundary_name_and_geometry_refused(self):
        original = self.nominal / "mesh_1.msh"
        scratch = ROOT / ".m2-work"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            path = Path(directory) / "swapped.msh"
            path.write_text(original.read_text().replace('"inlet"', '"tmp"')
                            .replace('"outlet"', '"inlet"').replace('"tmp"', '"outlet"'))
            with self.assertRaisesRegex(ValueError, "label and owner mismatch"):
                read_mesh(self.case, path, 1)
        variant = parse((RESULTS / "variant" / "input.json").read_bytes())
        # Use the same scheduled counts to test geometric correspondence independently.
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError, "axes differ"):
            read_mesh(replace(variant, coarse=self.case.coarse), original, 1)

    def test_discrete_momentum_reference(self):
        grid, _ = read_mesh(self.case, self.nominal / "mesh_2.msh", 2)
        velocity, _, flow = planar_flow(self.case, grid)
        count = len(velocity)
        height = (np.arange(count) + .5) / count
        error_factor = 1 + 2 / count**2
        exact = self.case.boundary.bulk_velocity * (6 * height * (1 - height) + 1.5 / count**2)
        np.testing.assert_allclose(velocity, exact / error_factor, rtol=1e-12)
        self.assertAlmostEqual(flow["pressure_drop_pa"], flow["analytical_pressure_drop_pa"] / error_factor, 14)

    def test_nonmonotonic_convergence_is_flagged(self):
        evaluation = convergence([1.01, 1.00, 1.001], .03)
        self.assertFalse(evaluation["pass"])
        self.assertIsNone(evaluation["gci_fine"])

    def test_checked_in_benchmark_manifests(self):
        from .m2.common import digest
        for name in ("nominal", "variant"):
            directory = RESULTS / name
            manifest = json.loads((directory / "manifest.json").read_bytes())
            self.assertEqual(manifest["status"], "passed")
            self.assertEqual(digest(directory / "input.json"), manifest["configuration_sha256"])
            for stage_hashes in manifest["stages"].values():
                for filename, expected in stage_hashes.items():
                    self.assertEqual(digest(directory / filename), expected)


if __name__ == "__main__":
    unittest.main()
