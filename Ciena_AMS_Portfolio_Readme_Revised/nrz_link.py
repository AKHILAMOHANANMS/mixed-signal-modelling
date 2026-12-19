"""Simplified symbol-spaced NRZ channel and causal feed-forward equalization."""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS = Path(__file__).resolve().parent / "results"


def generate_symbols_and_channel(random_generator, count, impulse_response=(1.0, 0.5), noise_rms=0.22):
    """Transmit bipolar NRZ symbols through one postcursor ISI tap and AWGN."""
    transmitted = random_generator.choice([-1.0, 1.0], count)
    channel_output = np.convolve(transmitted, impulse_response)[:count]
    received = channel_output + random_generator.normal(0.0, noise_rms, count)
    return transmitted, received


def causal_tap_matrix(samples, number_of_taps):
    """Row k contains current and earlier samples, in causal FIR tap order."""
    if number_of_taps < 1 or number_of_taps > len(samples):
        raise ValueError("Invalid equalizer length")
    return np.lib.stride_tricks.sliding_window_view(samples, number_of_taps)[:, ::-1]


def train_equalizer(received, transmitted, number_of_taps=5):
    """Least-squares fit using known symbols in a separate training record."""
    features = causal_tap_matrix(received, number_of_taps)
    target = transmitted[number_of_taps - 1:]
    coefficients, *_ = np.linalg.lstsq(features, target, rcond=None)
    return coefficients


def count_bit_errors(received, transmitted):
    """Hard binary decision at zero amplitude."""
    if len(received) != len(transmitted):
        raise ValueError("Records must have equal length.")
    return int(np.count_nonzero((received >= 0) != (transmitted >= 0)))


def run_experiment():
    random_generator = np.random.default_rng(373)
    training_symbols, training_received = generate_symbols_and_channel(random_generator, 50_000)
    coefficients = train_equalizer(training_received, training_symbols)

    # The test sequence is separate from the training sequence.
    test_symbols, test_received = generate_symbols_and_channel(random_generator, 200_004)
    startup = len(coefficients) - 1
    target = test_symbols[startup:]
    equalized = causal_tap_matrix(test_received, len(coefficients)) @ coefficients
    errors_before = count_bit_errors(test_received[startup:], target)
    errors_after = count_bit_errors(equalized, target)
    metrics = {
        "test_bits": len(target),
        "raw_errors": errors_before,
        "equalized_errors": errors_after,
        "raw_ber": errors_before / len(target),
        "equalized_ber": errors_after / len(target),
        "equalizer_taps": ";".join(map(str, coefficients)),
    }
    return metrics


def main():
    RESULTS.mkdir(exist_ok=True)
    metrics = run_experiment()
    with (RESULTS / "nrz_link_metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=metrics.keys())
        writer.writeheader()
        writer.writerow(metrics)
    figure, axis = plt.subplots(figsize=(6, 4))
    axis.bar(["Unequalized", "5-tap FFE"], [metrics["raw_ber"], metrics["equalized_ber"]])
    axis.set_yscale("log")
    axis.set_ylabel("Observed BER")
    axis.set_title("Simplified NRZ link: one postcursor + AWGN")
    axis.grid(axis="y", alpha=0.3)
    figure.tight_layout()
    figure.savefig(RESULTS / "nrz_ber.png", dpi=160)
    plt.close(figure)
    assert metrics["equalized_errors"] < metrics["raw_errors"]
    print("PASS: separate training/test link experiment; ", metrics)


if __name__ == "__main__":
    main()
