#include "../src/adc_model.hpp"

#include <cassert>
#include <cmath>
#include <iostream>

int main() {
    AdcConfig config;
    const AdcModel adc(config);

    assert(adc.levels() == 1024);
    assert(std::abs(adc.lsb_volts() - 1.0 / 1024.0) < 1e-15);
    assert(adc.quantize(-0.5) == 0);
    assert(adc.quantize(0.5) == 1023);
    assert(adc.quantize(-100.0) == 0);
    assert(adc.quantize(100.0) == 1023);
    assert(adc.quantize(0.0) == 512);
    assert(std::abs(adc.reconstruct(512) - 0.5 * adc.lsb_volts()) < 1e-15);

    // Every code midpoint maps back to that code.
    for (int code = 0; code < adc.levels(); ++code) {
        assert(adc.quantize(adc.reconstruct(code)) == code);
    }

    // With the default zero noise and zero cubic term, the first sample is zero.
    assert(adc.sample_voltage(0, 10.0, 10.0) == 0.0);
    assert(adc.apply_cubic_nonlinearity(0.12) == 0.12);

    bool rejected = false;
    try {
        AdcConfig bad_config;
        bad_config.resolution_bits = 0;
        const AdcModel invalid_adc(bad_config);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    assert(rejected);
    std::cout << "PASS: ADC configuration, clipping, code centers and ideal sample tests.\n";
}
