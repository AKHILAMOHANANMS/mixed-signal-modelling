#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <random>
#include <stdexcept>

// Software configuration, not a physical ASIC register map.
// The future SystemC-AMS wrapper should configure and call this model.
struct AdcConfig {
    int resolution_bits = 10;
    double sampling_frequency_hz = 1e9;
    double full_scale_peak_to_peak_volts = 1.0;
    double input_amplitude_dbfs = -1.0;
    double clock_jitter_rms_ps = 0.0;
    double thermal_noise_rms_uv = 0.0;
    double normalized_cubic_coefficient = 0.0;
    int sample_count = 65536;
    int signal_fft_bin = 6553;
    unsigned random_seed = 42;

    void validate() const {
        if (resolution_bits < 2 || resolution_bits > 16)
            throw std::invalid_argument("ADC resolution must be 2–16 bits.");
        if (sampling_frequency_hz <= 0 || full_scale_peak_to_peak_volts <= 0)
            throw std::invalid_argument("Sampling rate and full scale must be positive.");
        if (clock_jitter_rms_ps < 0 || thermal_noise_rms_uv < 0)
            throw std::invalid_argument("RMS noise and jitter cannot be negative.");
        if (sample_count < 8 || signal_fft_bin <= 0 || signal_fft_bin >= sample_count / 2)
            throw std::invalid_argument("Select a positive FFT bin below Nyquist.");
    }
};

class AdcModel {
public:
    explicit AdcModel(const AdcConfig& config) : config_(config) {
        config_.validate();
    }

    int levels() const {
        return 1 << config_.resolution_bits;
    }

    double full_scale_peak_volts() const {
        return config_.full_scale_peak_to_peak_volts / 2.0;
    }

    double lsb_volts() const {
        return config_.full_scale_peak_to_peak_volts / levels();
    }

    double input_frequency_hz() const {
        // An integer number of sine cycles in the record gives coherent sampling.
        return config_.sampling_frequency_hz * config_.signal_fft_bin / config_.sample_count;
    }

    double input_peak_volts() const {
        return full_scale_peak_volts() * std::pow(10.0, config_.input_amplitude_dbfs / 20.0);
    }

    double apply_cubic_nonlinearity(double voltage) const {
        // Normalize to full-scale peak so the coefficient is dimensionless.
        const double normalized_voltage = voltage / full_scale_peak_volts();
        return voltage + full_scale_peak_volts() * config_.normalized_cubic_coefficient
            * normalized_voltage * normalized_voltage * normalized_voltage;
    }

    int quantize(double voltage) const {
        // Mid-rise uniform quantizer: code k spans one LSB, centered at k+0.5.
        // Saturate rather than wrap when the input exceeds the reference range.
        const double ideal_code = std::floor((voltage + full_scale_peak_volts()) / lsb_volts());
        if (ideal_code <= 0.0) return 0;
        if (ideal_code >= levels() - 1) return levels() - 1;
        return static_cast<int>(ideal_code);
    }

    double reconstruct(int code) const {
        if (code < 0 || code >= levels())
            throw std::out_of_range("ADC code is outside the configured range.");
        return (code + 0.5) * lsb_volts() - full_scale_peak_volts();
    }

    double sample_voltage(int sample_index, double jitter_standard_normal,
                          double thermal_standard_normal) const {
        const double pi = std::acos(-1.0);
        const double sample_time_seconds =
            sample_index / config_.sampling_frequency_hz
            + jitter_standard_normal * config_.clock_jitter_rms_ps * 1e-12;

        double voltage = input_peak_volts()
            * std::sin(2.0 * pi * input_frequency_hz() * sample_time_seconds);
        voltage = apply_cubic_nonlinearity(voltage);
        voltage += thermal_standard_normal * config_.thermal_noise_rms_uv * 1e-6;
        return voltage;
    }

private:
    AdcConfig config_;
};
