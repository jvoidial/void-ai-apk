"""Ground-truth checks for the atomic, nuclear and geomagnetic arithmetic.

Each assertion compares a computed value with a published one. The tolerances
are wide enough for the semi-empirical mass formula and tight enough that a
wrong constant would fail.
"""

import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import geomagnetic, markov, nuclear  # noqa: E402


class HydrogenTests(unittest.TestCase):
    def test_levels_match_bohr(self):
        self.assertAlmostEqual(nuclear.hydrogen_level(1)["energy_ev"], -13.6057, places=3)
        self.assertAlmostEqual(nuclear.hydrogen_level(2)["energy_ev"], -3.4014, places=3)
        self.assertAlmostEqual(nuclear.hydrogen_level(3)["energy_ev"], -1.5117, places=3)

    def test_lyman_alpha_wavelength(self):
        self.assertAlmostEqual(
            nuclear.rydberg_wavelength(1, 2)["wavelength_nm"], 121.567, delta=0.05)

    def test_balmer_alpha_is_vacuum_not_air(self):
        vacuum = nuclear.rydberg_wavelength(2, 3)["wavelength_nm"]
        self.assertAlmostEqual(vacuum, 656.47, delta=0.1)
        self.assertGreater(vacuum, 656.28)

    def test_series_limits(self):
        rows = {row["series"]: row for row in nuclear.hydrogen_series()["series"]}
        self.assertAlmostEqual(rows["Lyman"]["limit_nm"], 91.18, delta=0.1)
        self.assertAlmostEqual(rows["Balmer"]["limit_nm"], 364.71, delta=0.2)

    def test_he_plus_scales_with_z_squared(self):
        self.assertAlmostEqual(nuclear.hydrogenic_ion(2, 1)["energy_ev"], -54.4228, places=3)

    def test_bad_level_rejected(self):
        with self.assertRaises(ValueError):
            nuclear.hydrogen_level(0)
        with self.assertRaises(ValueError):
            nuclear.rydberg_wavelength(3, 2)


class NuclearTests(unittest.TestCase):
    def test_dt_fusion_q_value(self):
        self.assertAlmostEqual(nuclear.fusion_dt()["q_mev"], 17.59, delta=0.05)

    def test_dd_fusion_q_value(self):
        self.assertAlmostEqual(nuclear.fusion_dd()["q_mev"], 3.27, delta=0.05)

    def test_u235_fission_q_value(self):
        self.assertAlmostEqual(nuclear.fission_u235()["q_mev"], 173.3, delta=3.0)

    def test_binding_per_nucleon_near_iron(self):
        self.assertAlmostEqual(
            nuclear.binding_energy(26, 56)["per_nucleon_mev"], 8.85, delta=0.1)
        self.assertAlmostEqual(
            nuclear.binding_energy(92, 238)["per_nucleon_mev"], 7.63, delta=0.1)

    def test_binding_curve_peaks_in_the_iron_region(self):
        peak = nuclear.binding_curve()["peak"]
        self.assertGreaterEqual(peak["a"], 50)
        self.assertLessEqual(peak["a"], 90)
        self.assertGreater(peak["per_nucleon_mev"], 8.5)

    def test_coulomb_barrier_is_sub_mev_for_dt(self):
        barrier = nuclear.coulomb_barrier(1, 1)["barrier_mev"]
        self.assertGreater(barrier, 0.2)
        self.assertLess(barrier, 0.4)

    def test_decay_after_one_half_life(self):
        result = nuclear.decay(1000.0, 5730.0, 5730.0)
        self.assertAlmostEqual(result["remaining"], 500.0, delta=1e-6)
        self.assertAlmostEqual(result["fraction"], 0.5, delta=1e-12)

    def test_decay_rejects_negative_time(self):
        with self.assertRaises(ValueError):
            nuclear.decay(1.0, 1.0, -1.0)

    def test_unknown_nuclide_rejected(self):
        with self.assertRaises(ValueError):
            nuclear.mass_defect(["Unobtainium-1"], ["n"])


class EnergyStateTests(unittest.TestCase):
    def test_boltzmann_populations_normalize(self):
        result = nuclear.energy_states([0.0, 1.0, 2.0], 3000.0)
        self.assertAlmostEqual(sum(result["populations"]), 1.0, places=12)
        self.assertGreater(result["populations"][0], result["populations"][1])
        self.assertGreater(result["populations"][1], result["populations"][2])

    def test_hotter_temperature_flattens_the_distribution(self):
        cold = nuclear.energy_states([0.0, 1.0], 300.0)["populations"]
        hot = nuclear.energy_states([0.0, 1.0], 30000.0)["populations"]
        self.assertLess(cold[1], hot[1])

    def test_wien_peak_of_the_sun(self):
        self.assertAlmostEqual(nuclear.planck_peak(5778.0)["peak_nm"], 501.5, delta=1.0)

    def test_stefan_boltzmann_scaling(self):
        first = nuclear.planck_peak(1000.0)["radiance_w_m2"]
        second = nuclear.planck_peak(2000.0)["radiance_w_m2"]
        self.assertAlmostEqual(second / first, 16.0, places=6)


class GeomagneticTests(unittest.TestCase):
    def test_surface_field_strength(self):
        self.assertAlmostEqual(geomagnetic.dipole_field(0.0)["field_ut"], 30.7, delta=0.5)
        self.assertAlmostEqual(geomagnetic.dipole_field(90.0)["field_ut"], 61.4, delta=1.0)

    def test_dip_angle_at_45_degrees(self):
        self.assertAlmostEqual(geomagnetic.dip_angle(45.0)["dip_deg"], 63.43, delta=0.1)

    def test_l_shell_at_60_degrees(self):
        self.assertAlmostEqual(geomagnetic.l_shell(60.0)["l_shell"], 4.0, delta=0.01)

    def test_proton_and_electron_gyrofrequency(self):
        self.assertAlmostEqual(
            geomagnetic.gyrofrequency(50e-6, "proton")["frequency_hz"], 2128.9, delta=2.0)
        self.assertAlmostEqual(
            geomagnetic.gyrofrequency(50e-6, "electron")["frequency_hz"], 1.4012e6, delta=100.0)

    def test_cutoff_rigidity_at_the_equator(self):
        self.assertAlmostEqual(geomagnetic.cutoff_rigidity(0.0)["rigidity_gv"], 14.9, delta=0.1)

    def test_schumann_model_overestimates_the_measured_value(self):
        first = geomagnetic.schumann(1)
        self.assertAlmostEqual(first["model_hz"], 10.59, delta=0.05)
        self.assertEqual(first["measured_hz"], 7.83)
        self.assertGreater(first["deviation_percent"], 30.0)

    def test_schumann_harmonics_rise_monotonically(self):
        rows = geomagnetic.schumann_table()["rows"]
        for left, right in zip(rows, rows[1:]):
            self.assertLess(left["measured_hz"], right["measured_hz"])
            self.assertLess(left["model_hz"], right["model_hz"])

    def test_bad_inputs_rejected(self):
        with self.assertRaises(ValueError):
            geomagnetic.dipole_field(91.0)
        with self.assertRaises(ValueError):
            geomagnetic.gyrofrequency(1e-5, "muon")
        with self.assertRaises(ValueError):
            geomagnetic.l_shell(90.0)


class BeyondFirstOrderTests(unittest.TestCase):
    def test_second_order_resolves_what_first_order_cannot(self):
        ladder = markov.memory_ladder("aabbaabb" * 8)
        rows = {row["order"]: row["entropy_bits"] for row in ladder["rows"]}
        self.assertGreater(rows[1], 0.9)
        self.assertAlmostEqual(rows[2], 0.0, places=12)
        self.assertEqual(ladder["order_that_determines_the_next_symbol"], 2)

    def test_a_simple_cycle_is_already_determined_at_order_one(self):
        rows = {row["order"]: row["entropy_bits"]
                for row in markov.memory_ladder("abc" * 12)["rows"]}
        self.assertAlmostEqual(rows[1], 0.0, places=12)

    def test_fit_normalizes_rows(self):
        model = markov.fit("aabab", 1)
        for row in model["probabilities"].values():
            self.assertAlmostEqual(sum(row.values()), 1.0, places=12)

    def test_empty_sequence_rejected(self):
        with self.assertRaises(markov.MarkovError):
            markov.fit("", 1)


class DeterminismTests(unittest.TestCase):
    def test_repeat_calls_are_identical(self):
        self.assertEqual(json.dumps(nuclear.scan(), sort_keys=True),
                         json.dumps(nuclear.scan(), sort_keys=True))
        self.assertEqual(json.dumps(geomagnetic.scan(), sort_keys=True),
                         json.dumps(geomagnetic.scan(), sort_keys=True))
        self.assertEqual(json.dumps(markov.memory_ladder("aabbaabb"), sort_keys=True),
                         json.dumps(markov.memory_ladder("aabbaabb"), sort_keys=True))


class CommandTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "voidai"] + list(args),
            cwd=str(ROOT), capture_output=True, text=True, timeout=120,
            env={"PYTHONPATH": str(ROOT / "python-src"), "PATH": "/usr/local/bin:/usr/bin:/bin",
                 "HOME": str(ROOT)},
        )

    def test_nuclear_scan(self):
        result = self.run_cli("nuclear", "scan", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data["ok"])
        self.assertAlmostEqual(data["fusion_dt_mev"], 17.59, delta=0.05)

    def test_geomagnetic_show(self):
        result = self.run_cli("geomagnetic")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Schumann", result.stdout)
        self.assertIn("30.7 uT", result.stdout)

    def test_markov_ladder(self):
        result = self.run_cli("markov", "ladder", "aabbaabb" * 4)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("order 2: 0.0000 bits", result.stdout)


if __name__ == "__main__":
    unittest.main()


class StackAuditTests(unittest.TestCase):
    """The published-stack audit, driven by a fake transport."""

    def load_checks(self):
        from voidai import commands
        return commands._stack_checks

    def fake(self, responses):
        def fetch(url, timeout=8):
            for fragment, payload in responses.items():
                if fragment in url:
                    return 200, payload
            raise OSError("no route for %s" % url)
        return fetch

    def test_matching_stack_is_ok(self):
        from voidai import __version__
        checks = self.load_checks()
        worker = json.dumps({"status": "ok", "version": "3.8.49"})
        data = checks(self.fake({
            "voidai-gpt": json.dumps({"status": "ok", "version": "1.2.1", "model": "voidai-gpt"}),
            "void-ai-proxy": worker,
            "spaces/VOIDASI": "<html>ok</html>",
            "api/datasets": json.dumps([{"path": "voidai-%s-py3-none-any.whl" % __version__}]),
        }))
        self.assertTrue(all(item["ok"] for item in data.values()), data)
        self.assertTrue(data["proxy_worker"]["matches_tree"])
        self.assertEqual(data["hf_package_wheel"]["latest_wheel_version"], __version__)

    def test_deployed_worker_behind_the_tree_fails(self):
        checks = self.load_checks()
        data = checks(self.fake({
            "voidai-gpt": json.dumps({"status": "ok", "version": "1.2.1"}),
            "void-ai-proxy": json.dumps({"status": "ok", "version": "0.0.1"}),
            "spaces/VOIDASI": "<html>ok</html>",
            "api/datasets": json.dumps([{"path": "voidai-9.9.9-py3-none-any.whl"}]),
        }))
        self.assertFalse(data["proxy_worker"]["ok"])
        self.assertFalse(data["proxy_worker"]["matches_tree"])
        self.assertFalse(data["hf_package_wheel"]["ok"])

    def test_unreachable_surface_is_reported_not_raised(self):
        checks = self.load_checks()
        data = checks(self.fake({}))
        self.assertFalse(any(item["ok"] for item in data.values()))
        self.assertTrue(all("error" in item for item in data.values()))
