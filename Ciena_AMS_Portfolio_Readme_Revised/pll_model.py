"""A continuous-time, linearized phase-domain type-II PLL example."""
from dataclasses import dataclass, asdict
from pathlib import Path
import csv
import numpy as np
from scipy import signal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS = Path(__file__).resolve().parent / "results"


@dataclass(frozen=True)
class PllConfig:
    natural_frequency_hz: float
    damping_ratio: float = 1 / np.sqrt(2)
    output_frequency_hz: float = 10e9


def transfer_functions(config):
    """Reference phase transfer H(s) and VCO disturbance sensitivity S(s)."""
    omega_n = 2 * np.pi * config.natural_frequency_hz
    damping_term = 2 * config.damping_ratio * omega_n
    denominator = [1, damping_term, omega_n**2]
    reference = signal.TransferFunction([damping_term, omega_n**2], denominator)
    vco = signal.TransferFunction([1, 0, 0], denominator)
    return reference, vco


def crossover_and_margin(config):
    """Solve |L(jω)|=1 for L(s)=(2ζω_n s+ω_n²)/s²."""
    omega_n = 2 * np.pi * config.natural_frequency_hz
    zeta = config.damping_ratio
    crossover = omega_n * np.sqrt(2 * zeta**2 + np.sqrt(4 * zeta**4 + 1))
    margin = np.degrees(np.arctan(2 * zeta * crossover / omega_n))
    return crossover / (2 * np.pi), float(margin)


def settling_time(time_seconds, response, final_value=1.0, tolerance=0.02):
    """First sample after the last excursion outside the specified final-value band."""
    outside_band = np.flatnonzero(np.abs(response - final_value) > abs(final_value) * tolerance)
    if not len(outside_band):
        return float(time_seconds[0])
    next_index = outside_band[-1] + 1
    if next_index >= len(time_seconds):
        return float("nan")  # observation window was too short
    return float(time_seconds[next_index])


def synthetic_tone_jitter(config, reference, vco):
    """Example with two distinct 0.01-rad RMS phase-modulation tones.

    Not a broadband oscillator PSD integral or hardware jitter measurement.
    Reference offset = 1 MHz; VCO disturbance offset = 1.5 MHz.
    """
    _, ref_response = signal.freqresp(reference, [2 * np.pi * 1e6])
    _, vco_response = signal.freqresp(vco, [2 * np.pi * 1.5e6])
    ref_rms = 0.01 * abs(ref_response[0])
    vco_rms = 0.01 * abs(vco_response[0])
    phase_rms = np.hypot(ref_rms, vco_rms)
    return float(phase_rms / (2 * np.pi * config.output_frequency_hz) * 1e12)


def simulate(config, time_seconds):
    reference, vco = transfer_functions(config)
    time, response = signal.step(reference, T=time_seconds)
    crossover, phase_margin = crossover_and_margin(config)
    metrics = {
        "natural_frequency_mhz": config.natural_frequency_hz / 1e6,
        "open_loop_crossover_mhz": crossover / 1e6,
        "phase_margin_deg": phase_margin,
        "phase_step_2pct_settling_us": settling_time(time, response) * 1e6,
        "overshoot_pct": float((response.max() - 1.0) * 100),
        "synthetic_two_tone_rms_jitter_ps": synthetic_tone_jitter(config, reference, vco),
    }
    return time, response, metrics


def main():
    RESULTS.mkdir(exist_ok=True)
    time = np.linspace(0, 25e-6, 25_001)
    figure, axis = plt.subplots(figsize=(7, 4))
    rows = []
    for frequency in (0.2e6, 1e6):
        t, response, metrics = simulate(PllConfig(frequency), time)
        rows.append(metrics)
        axis.plot(t * 1e6, response, label=f"Natural frequency = {frequency / 1e6:g} MHz")
    axis.axhspan(0.98, 1.02, alpha=0.15)
    axis.set(xlabel="Time (µs)", ylabel="Normalized phase response",
             title="Linearized type-II PLL: unit phase step")
    axis.legend()
    axis.grid(alpha=0.3)
    figure.tight_layout()
    figure.savefig(RESULTS / "pll_step.png", dpi=160)
    plt.close(figure)
    with (RESULTS / "pll_metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    assert rows[1]["phase_step_2pct_settling_us"] < rows[0]["phase_step_2pct_settling_us"]
    print("PASS: PLL phase-step simulation; ", rows)


if __name__ == "__main__":
    main()
