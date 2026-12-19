"""Standard-library unittest tests; run from the repository root."""
import unittest
import numpy as np

from adc_verification import AdcCase, alias_bin, fft_metrics, theoretical_snr
from pll_model import PllConfig, crossover_and_margin, settling_time, transfer_functions
from nrz_link import causal_tap_matrix, count_bit_errors, run_experiment


class TestAdcVerification(unittest.TestCase):
    def test_ideal_snr_minus_one_dbfs(self):
        self.assertAlmostEqual(theoretical_snr(AdcCase(10, 0, 0)), 60.967, places=2)

    def test_aliased_harmonic(self):
        self.assertEqual(alias_bin(510, 1024), 510)
        self.assertEqual(alias_bin(520, 1024), 504)

    def test_known_tone_and_harmonic(self):
        n = np.arange(4096)
        x = (np.sin(2 * np.pi * 65 * n / len(n)) +
             0.01 * np.sin(2 * np.pi * 3 * 65 * n / len(n)) +
             0.001 * np.sin(2 * np.pi * 99 * n / len(n)))
        snr, sinad, _ = fft_metrics(x, 65)
        self.assertAlmostEqual(snr, 60.0, places=7)
        self.assertAlmostEqual(sinad, 10 * np.log10(1 / (0.01**2 + 0.001**2)), places=7)


class TestPll(unittest.TestCase):
    def test_unity_reference_dc_gain(self):
        reference, _ = transfer_functions(PllConfig(0.2e6))
        self.assertAlmostEqual(reference.num[-1] / reference.den[-1], 1.0)

    def test_margin(self):
        _, margin = crossover_and_margin(PllConfig(1e6))
        self.assertAlmostEqual(margin, 65.5302, places=3)

    def test_settling_last_excursion(self):
        self.assertEqual(settling_time(np.arange(5), np.array([0, 1, 1.1, 1.01, 1])), 3.0)


class TestNrz(unittest.TestCase):
    def test_causal_order(self):
        np.testing.assert_array_equal(causal_tap_matrix(np.arange(5), 3),
                                      [[2, 1, 0], [3, 2, 1], [4, 3, 2]])

    def test_hard_decisions(self):
        self.assertEqual(count_bit_errors(np.array([-1., 0.1, 0.1]), np.array([-1., 1., -1.])), 1)

    def test_separate_test_equalizer(self):
        metrics = run_experiment()
        self.assertEqual(metrics["test_bits"], 200_000)
        self.assertLess(metrics["equalized_errors"], metrics["raw_errors"])


if __name__ == "__main__":
    unittest.main()
