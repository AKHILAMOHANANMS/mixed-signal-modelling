# Learning and interview preparation

## Stage A — Ideal ADC (one study session)

1. Read AdcConfig. Write down the units of each field. Why use Vpp and not RMS as the reference? Derive 1 LSB.
2. In AdcModel::quantize, compute three values by hand: −0.5 V, 0 V, and 0.5 V for 10 bits. Explain why the largest code is 1023, not 1024.
3. In reconstruct, explain the +0.5 LSB and why quantized output levels are centered in the intervals.
4. Run the C++ test using python adc_verification.py; review the C++ assertions. Extend the tests with a 4-bit converter (16 levels) and boundary voltages just below/above a code transition.
5. Explain why clipping should saturate instead of wrap.

## Stage B — Sampled signals and FFT

1. Explain coherent sampling: input frequency = sampling rate × bin / record length. Use the current 65,536-sample record and calculate ~99.991 MHz.
2. Read fft_metrics. Draw DC, the positive fundamental, harmonics and residual noise. Explain the one-sided spectrum factor of two and why DC/Nyquist are not doubled.
3. Run the Python tests. The known-tone test has a 1% harmonic and 0.1% spur; calculate SNR and SINAD yourself. Is a deterministic spur the same as random noise? No: this test exercises the numerical bin classification convention.
4. Modify the input bin in both C++ and Python to another coherent bin. Re-run and compare results. A mismatch in FFT bin or sampling frequency invalidates theory comparisons.

## Stage C — Analog impairments and DNL/INL (your extension)

1. Derive voltage error = dv/dt × timing error. Compare a 1 ps clock error at 100 MHz and 200 MHz. Confirm how SNR changes when jitter dominates.
2. Sweep thermal noise in the case list, vary the cubic coefficient without clipping, compare SNR (harmonics excluded) versus SINAD (harmonics included).
3. Add code transition thresholds. For a uniform ideal ADC, transitions k occur at −Vpp/2 + k×LSB, k=1...2^N−1.
4. For a defined nonideal threshold array, measure width between adjacent internal transitions; calculate DNL = width/ideal_LSB − 1. Compute INL relative to a stated reference line (e.g. endpoint fit); document your chosen convention and exclude undefined saturated edge widths.
5. Unit tests: ideal thresholds yield nearly zero DNL/INL; displacing an interior threshold creates an adjacent positive/negative DNL pair; unordered thresholds should be rejected. Save a DNL/INL plot and your own test results. This extension is not yet included.

## Stage D — SystemC-AMS (your extension)

1. Install SystemC and SystemC-AMS through your available university or supported development environment. Check that a minimal TDF example compiles and runs.
2. Separate the analog voltage source from the quantizer. Reuse AdcModel::quantize/reconstruct as the tested core.
3. Use a timed dataflow module and a time step of 1/fs. The wrapper should receive a sampled voltage and output the quantized code or reconstructed level. Clearly define how clock jitter is represented: sample at the perturbed time in the source, or use a first-order timing-error approximation; do not silently apply it twice.
4. Define configuration boundaries (e.g., resolution, input range, enable). A software settings struct is not a real firmware register-map interface. Add read/write APIs and tests before describing a register interface.
5. Compare the ideal SystemC-AMS wrapper output against the C++ core for identical input voltages. Then compare FFT metrics with known jitter/noise settings. Save your build command and exact simulation log. Only claim SystemC-AMS when the extension compiles and matches the reference.

## Stage E — PLL and Simulink (your extension)

1. Derive the closed-loop reference transfer H(s)=L/(1+L), VCO disturbance sensitivity S(s)=1/(1+L).
2. Explain natural frequency versus loop crossover. Use crossover_and_margin and check the phase margin calculation.
3. Recreate H(s) in Simulink with a Transfer Fcn block, Step block and Scope/To Workspace logging. Use consistent radians, seconds and Hz; set stop time at least 25 µs and sufficiently small time step.
4. Compare 2% phase-step settling times against Python, using the final-in-band definition, not the first time crossing the tolerance.
5. The current model has no charge-pump saturation, cycle slips, PFD dead zone, divider quantization or true oscillator PSD. List and implement additional effects before claiming nonlinear lock acquisition or actual integrated jitter.

## Stage F — Communication link

1. Draw the channel impulse response [1,0.5]. Explain postcursor ISI on alternating +1/−1 symbols and why the same threshold may err when noise is present.
2. In causal_tap_matrix, explain why each row must contain current and older samples, not future samples.
3. In train_equalizer, inspect the least-squares objective. Change one tap vs 3 and 5 taps; compare the separate test BER. Do not train on the test data.
4. Sweep noise RMS and ISI coefficient, report errors and test count with BER. With zero observed errors, report zero observed out of N, not a proven true BER of zero.

## Interview checklist

Explain (out loud, without reading the code):
- What an ADC models; why quantization error scales with resolution.
- Why SNR and SINAD are not interchangeable.
- Why jitter is more harmful at higher input frequency.
- What the C++ configuration does, and what is needed for a firmware register interface.
- Why C++/SystemC may be appropriate for hardware behavioural modelling, and why Python is useful for verification.
- What a PLL's phase margin means and why it is unrelated to the missing 45 nm op-amp phase margin measurement.
- The distinction between linear phase-step settling and hardware lock time.
- Why a higher-bandwidth PLL can transmit more reference noise while suppressing some VCO phase disturbances.
- Why equalization reduces ISI and may amplify some noise.
- The source of every number, model limitations and which parts were AI-assisted versus independently extended.

## Personal completion log (fill in yourself)

Create a short log after each study session:
- Date and goal
- Functions I can explain
- Code I changed and why
- Tests I added
- Reproduced versus new numerical results
- Remaining limitations

Before putting the portfolio on a resume, run the tests, commit your own changes and be ready to demonstrate the project from a fresh checkout.
