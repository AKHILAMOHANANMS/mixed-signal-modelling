"""Compile and exercise the C++ ADC, then verify FFT results against noise theory."""
from dataclasses import dataclass, asdict
from pathlib import Path
import csv
import io
import subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
BUILD = ROOT / "build"
SAMPLE_COUNT = 65_536
SIGNAL_BIN = 6_553
SAMPLING_RATE_HZ = 1e9
INPUT_FREQUENCY_HZ = SAMPLING_RATE_HZ * SIGNAL_BIN / SAMPLE_COUNT
INPUT_PEAK_VOLTS = 0.5 * 10 ** (-1 / 20)


@dataclass(frozen=True)
class AdcCase:
    bits: int
    jitter_ps: float
    thermal_noise_uv: float
    cubic_coefficient: float = 0.0


def compile_adc():
    """Compile the model and independent C++ unit test."""
    BUILD.mkdir(exist_ok=True)
    compiler_flags = ["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-pedantic"]
    model = BUILD / "adc_model"
    tests = BUILD / "test_adc"
    subprocess.run(compiler_flags + [str(ROOT / "src/adc_main.cpp"), "-o", str(model)], check=True)
    subprocess.run(compiler_flags + [str(ROOT / "tests/test_adc.cpp"), "-o", str(tests)], check=True)
    subprocess.run([str(tests)], check=True)
    return model


def run_adc(model, case):
    """Execute the compiled C++ model and read its reconstructed sample record."""
    arguments = [str(case.bits), str(case.jitter_ps), str(case.thermal_noise_uv), str(case.cubic_coefficient)]
    samples = np.loadtxt(io.StringIO(subprocess.check_output([str(model), *arguments], text=True)))
    if samples.size != SAMPLE_COUNT:
        raise ValueError("Unexpected record length")
    return samples


def alias_bin(bin_index, sample_count):
    """Fold a harmonic of the coherent input into the positive-frequency FFT."""
    bin_index %= sample_count
    return min(bin_index, sample_count - bin_index)


def fft_metrics(samples, tone_bin, harmonic_orders=range(2, 6)):
    """Use one-sided FFT bin power. Exclude DC and group harmonics separately."""
    sample_count = len(samples)
    power = np.abs(np.fft.rfft(samples)) ** 2
    # Each non-edge positive-frequency bin represents a +/- frequency pair.
    if sample_count % 2 == 0:
        power[1:-1] *= 2
    else:
        power[1:] *= 2

    signal_power = power[tone_bin]
    harmonics = {alias_bin(tone_bin * order, sample_count) for order in harmonic_orders}
    harmonics -= {0, tone_bin}

    # Sum disjoint sets rather than subtract nearly equal floating-point powers.
    residual_mask = np.ones(len(power), dtype=bool)
    residual_mask[[0, tone_bin]] = False
    noise_mask = residual_mask.copy()
    noise_mask[list(harmonics)] = False
    noise_power = power[noise_mask].sum()
    noise_and_distortion_power = power[residual_mask].sum()
    if signal_power <= 0 or noise_power <= 0:
        raise ValueError("Test record has no tone or resolvable noise.")

    snr_db = 10 * np.log10(signal_power / noise_power)
    sinad_db = 10 * np.log10(signal_power / noise_and_distortion_power)
    apparent_enob = (sinad_db - 1.76) / 6.02
    return float(snr_db), float(sinad_db), float(apparent_enob)


def theoretical_snr(case):
    """Small-jitter independent-noise approximation; excludes nonlinear distortion."""
    signal_rms = INPUT_PEAK_VOLTS / np.sqrt(2)
    quantization_noise_rms = (1.0 / 2 ** case.bits) / np.sqrt(12)
    jitter_noise_rms = 2 * np.pi * INPUT_FREQUENCY_HZ * signal_rms * case.jitter_ps * 1e-12
    thermal_noise_rms = case.thermal_noise_uv * 1e-6
    total_noise_rms = np.sqrt(
        quantization_noise_rms**2 + jitter_noise_rms**2 + thermal_noise_rms**2
    )
    return float(20 * np.log10(signal_rms / total_noise_rms))


def evaluate_case(model, case):
    samples = run_adc(model, case)
    snr, sinad, enob = fft_metrics(samples, SIGNAL_BIN)
    predicted_snr = theoretical_snr(case)
    return {
        **asdict(case),
        "fft_snr_db": snr,
        "fft_sinad_db": sinad,
        "apparent_enob_bits": enob,
        "theoretical_snr_db": predicted_snr,
        "snr_error_db": snr - predicted_snr,
    }


def plot_results(rows):
    figure, axis = plt.subplots(figsize=(8, 4.5))
    for bits in (8, 10, 12):
        subset = [row for row in rows if row["bits"] == bits and row["cubic_coefficient"] == 0]
        jitter = [row["jitter_ps"] for row in subset]
        axis.plot(jitter, [row["fft_snr_db"] for row in subset], "o-", label=f"{bits}-bit FFT")
        axis.plot(jitter, [row["theoretical_snr_db"] for row in subset], "--", label=f"{bits}-bit theory")
    axis.set(xlabel="RMS clock jitter (ps)", ylabel="SNR (dB)",
             title="ADC SNR vs. clock jitter — 1 GS/s, 99.991 MHz tone")
    axis.grid(alpha=0.3)
    axis.legend(ncol=2)
    figure.tight_layout()
    figure.savefig(RESULTS / "adc_snr.png", dpi=160)
    plt.close(figure)


def main():
    RESULTS.mkdir(exist_ok=True)
    model = compile_adc()
    cases = [
        AdcCase(bits, jitter, 0 if jitter == 0 else 100)
        for bits in (8, 10, 12)
        for jitter in (0, 0.5, 1, 2, 5, 10)
    ]
    # One cubic distortion case illustrates why SINAD differs from SNR.
    cases.append(AdcCase(10, 1, 100, 0.003))
    rows = [evaluate_case(model, case) for case in cases]

    with (RESULTS / "adc_metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    plot_results(rows)

    max_error = max(abs(row["snr_error_db"]) for row in rows if row["cubic_coefficient"] == 0)
    assert max_error < 1.0, f"Unexpected theory mismatch: {max_error:.3f} dB"
    print(f"PASS: {len(rows)-1} noise-only cases agree within {max_error:.4f} dB.")


if __name__ == "__main__":
    main()
