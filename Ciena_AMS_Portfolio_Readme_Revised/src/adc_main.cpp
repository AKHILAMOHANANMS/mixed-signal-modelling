#include "adc_model.hpp"

#include <iomanip>
#include <iostream>
#include <random>
#include <string>

int main(int argc, char* argv[]) {
    if (argc != 5) {
        std::cerr << "Usage: adc_model bits jitter_ps thermal_noise_uv cubic_coefficient\n";
        return 1;
    }

    try {
        AdcConfig config;
        config.resolution_bits = std::stoi(argv[1]);
        config.clock_jitter_rms_ps = std::stod(argv[2]);
        config.thermal_noise_rms_uv = std::stod(argv[3]);
        config.normalized_cubic_coefficient = std::stod(argv[4]);

        const AdcModel adc(config);
        std::mt19937 generator(config.random_seed);
        std::normal_distribution<double> standard_normal(0.0, 1.0);
        std::cout << std::setprecision(17);

        for (int index = 0; index < config.sample_count; ++index) {
            // Draw in this explicit order for reproducible noise and jitter records.
            const double jitter_sample = standard_normal(generator);
            const double thermal_sample = standard_normal(generator);
            const double input_voltage = adc.sample_voltage(index, jitter_sample, thermal_sample);
            const int digital_code = adc.quantize(input_voltage);
            // Write reconstructed samples so Python can perform the FFT directly.
            std::cout << adc.reconstruct(digital_code) << '\n';
        }
    } catch (const std::exception& error) {
        std::cerr << "ADC error: " << error.what() << '\n';
        return 2;
    }
}
