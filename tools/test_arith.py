"""Tests for arith.py against the worked examples in the book: python3 -m unittest discover -s tools"""

import contextlib
import io
import unittest

import arith


class ArithTest(unittest.TestCase):
    def test_power_chain_and_availability(self):
        self.assertAlmostEqual(arith.module_load_limit(4, 1), 0.8)
        self.assertAlmostEqual(arith.module_load_limit(1, 1), 0.5)
        self.assertAlmostEqual(arith.load_after_loss(0.45, 2), 0.9)
        with self.assertRaises(ValueError):
            arith.load_after_loss(0.5, 1)
        self.assertAlmostEqual(
            arith.product([0.9999, 0.9995, 0.9999]), 0.99930, places=5
        )
        self.assertAlmostEqual(arith.parallel([0.99, 0.99]), 0.9999)
        hours, minutes = arith.downtime(0.99982)
        self.assertAlmostEqual(hours, 1.5768, places=4)
        self.assertAlmostEqual(minutes, 94.608, places=3)
        # beta = 0 for 1-of-2 is plain q^2
        self.assertAlmostEqual(arith.beta_koon(0.001, 0.0, 1, 2), 1e-6)
        self.assertAlmostEqual(arith.beta_koon(0.001, 0.05, 1, 2), 5.09e-5, places=7)

    def test_ups_and_generators(self):
        self.assertEqual(arith.relay_budget(3, 10, 5, 4, 5), 38)
        self.assertEqual(arith.gensets(10000, 1600, 0.7), (9, 10))
        self.assertAlmostEqual(arith.battery_life(12, 10, 10), 6.0)
        self.assertAlmostEqual(arith.battery_life(12, 10, 8), 5.045, places=3)
        kva, cont = arith.three_phase(415, 32)
        self.assertAlmostEqual(kva, 23.0, places=1)
        self.assertAlmostEqual(cont, 18.4, places=1)
        self.assertAlmostEqual(arith.neutral_current(20, 20, 20), 0.0, places=9)
        self.assertAlmostEqual(arith.neutral_current(30, 20, 10), 17.32, places=2)
        mean, rms, mult = arith.cyclic_rms(144, 48, 0.5)
        self.assertAlmostEqual(mean, 96.0)
        self.assertAlmostEqual(rms, 107.33, places=2)
        self.assertAlmostEqual(mult, 1.25, places=4)

    def test_cooling(self):
        m3h, _ = arith.airflow(10, 12)
        self.assertAlmostEqual(m3h, 2487.6, places=1)
        self.assertGreater(arith.airflow(10, 12, 1800)[0], m3h)
        q, _, fan = arith.bypass(2488, 0.25)
        self.assertAlmostEqual(q, 3317.3, places=1)
        self.assertAlmostEqual(fan, 2.370, places=3)
        self.assertEqual(arith.fan_affinity(0.5), (0.5, 0.25, 0.125))
        self.assertAlmostEqual(arith.liquid_flow(80, 10), 115.8, places=1)
        self.assertAlmostEqual(arith.liquid_flow(80, 10, "pg25"), 120.4, places=1)
        self.assertAlmostEqual(arith.joukowsky(1000, 1200, 2), 24.0)
        self.assertAlmostEqual(arith.tes_volume(1000, 15, 6, 0.85), 42.2, places=1)
        self.assertAlmostEqual(arith.rise_rate(1000, 27430), 2.187, places=3)

    def test_hazards_and_fault_domains(self):
        self.assertAlmostEqual(arith.exceedance(100, 30), 0.260, places=3)
        self.assertAlmostEqual(arith.exceedance(500, 20, 10), 0.330, places=3)
        self.assertAlmostEqual(arith.rtt_ms(100, 1.5), 1.669, places=3)
        self.assertAlmostEqual(arith.max_distance(arith.rtt_ms(80, 2.0), 2.0), 80)
        self.assertAlmostEqual(arith.joint_two(1e-3, 0.0), 1e-6)

    def test_hardware_fleet(self):
        rate, lo, hi = arith.afr(3, 10920)
        self.assertAlmostEqual(rate, 0.1003, places=4)
        self.assertAlmostEqual(lo, 0.0207, places=4)
        self.assertAlmostEqual(hi, 0.2930, places=4)
        self.assertAlmostEqual(arith.afr_from_mtbf(1_000_000)[0], 0.00876)
        self.assertAlmostEqual(arith.arrhenius(25, 25, 0.7), 1.0)
        self.assertEqual(arith.sample_for(0.01), 299)
        lam, s = arith.spares(100_000, 0.015, 14)
        self.assertAlmostEqual(lam, 57.53, places=2)
        self.assertEqual(s, 76)

    def test_gpu_fleet_and_racks(self):
        mtbf_h, surv = arith.job_mtbf(2048, 2.34, 24)
        self.assertAlmostEqual(mtbf_h, 5.008, places=3)
        self.assertAlmostEqual(surv, 0.00829, places=5)
        lam_s, s, tot, ratio = arith.segmented_spares(128, 16, 2.34, 7)
        self.assertAlmostEqual(lam_s, 2.0966, places=4)
        self.assertEqual((s, tot), (8, 128))
        self.assertAlmostEqual(ratio, 0.0625)

    def test_capacity_and_efficiency(self):
        self.assertAlmostEqual(arith.trigger(0.3, 3), 1 / 1.3**3)
        self.assertAlmostEqual(arith.wue_source(0.5, 1.3, 1.8), 2.84)

    def test_cli(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(arith.main(["liquid", "80", "10", "pg25"]), 0)
        self.assertIn("120.4 L/min (pg25)", out.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(arith.main(["nosuch", "1"]), 2)
            self.assertEqual(arith.main(["bypass", "100", "1.0"]), 2)

    def test_run_chapter_calc(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(arith.main(["run", "23"]), 0)
        self.assertIn("1 chapter calc script", out.getvalue())


if __name__ == "__main__":
    unittest.main()
