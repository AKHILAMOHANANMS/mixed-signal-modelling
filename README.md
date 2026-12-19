# Mixed-Signal Modelling and Simulation

This is a learning project focused on analog and mixed-signal systems used in high-speed communications. My research background is in electrical machine modelling, signal analysis and simulation, so I wanted to work on a few examples outside that area and get more comfortable with C++ and mixed-signal behavioural modelling.

The three examples cover an ADC, a PLL and a simple NRZ communication link. I used AI assistance for the initial models. The results below are the reference simulations. I'm working towards reproducing them independently and checking the calculations by hand.

## What I added

I'm keeping the starter models as a reference so that I can compare the results before and after my own changes. I'll record each completed addition here, together with its test results or commit.

Independent contributions have not yet been recorded.

## ADC model (C++ and Python)

The ADC model is the main focus of the project. C++ handles sampling and quantization, while Python runs the model and calculates SNR, SINAD and ENOB using FFT analysis.

The model uses a 1 GS/s sampling rate and a 1 V peak-to-peak full-scale range. Resolution is configurable (8, 10 or 12 bits). A coherent input tone near 100 MHz is used so that spectral leakage does not dominate the FFT.

Clock jitter, thermal noise and a simplified cubic nonlinearity can be enabled to see how they affect the converter's performance.

Here are a few results from the 10-bit case:

| RMS clock jitter | Simulated SNR | Calculated SNR |
|---:|---:|---:|
| 0 ps | 60.96 dB | 60.97 dB |
| 1 ps | 58.88 dB | 58.87 dB |
| 5 ps | 49.71 dB | 49.68 dB |
| 10 ps | 43.98 dB | 43.94 dB |

The zero-jitter case also has no thermal noise. The remaining cases use 100 µV RMS thermal noise, with a −1 dBFS input throughout. Across the 18 cases without cubic distortion, the largest difference between the simulated and theoretical SNR is about 0.18 dB.

![ADC SNR at different jitter levels](Ciena_AMS_Portfolio_Readme_Revised/results/adc_snr.png)

An important point here is that improving the ADC resolution does not necessarily improve the effective resolution when sampling-clock jitter is the dominant impairment.

## PLL model (Python)

This example is a linearized second-order type-II PLL model. It looks at the effect of natural frequency on the phase-step response and the way reference and VCO phase disturbances pass through the loop.

| Natural frequency | 2% phase-step settling time | Calculated phase margin |
|---:|---:|---:|
| 0.2 MHz | 3.895 µs | 65.53° |
| 1 MHz | 0.779 µs | 65.53° |

![PLL phase-step response](Ciena_AMS_Portfolio_Readme_Revised/results/pll_step.png)

The faster response illustrates one benefit of changing the loop dynamics. It is a linear phase-domain model, not a full nonlinear charge-pump PLL or a measurement of hardware lock time. I plan to reproduce it in Simulink next.

## NRZ link and equalization (Python)

The third example uses a simple symbol-spaced NRZ channel with inter-symbol interference and additive white Gaussian noise. A five-tap feed-forward equalizer is fitted using a training sequence and evaluated using a separate test sequence.

For the 200,000-symbol test:

| Case | Bit errors | Observed BER |
|---|---:|---:|
| Before equalization | 1,123 | 5.615 × 10⁻³ |
| After equalization | 12 | 6 × 10⁻⁵ |

![Bit errors before and after equalization](Ciena_AMS_Portfolio_Readme_Revised/results/nrz_ber.png)

This is a basic communication-link simulation rather than a complete SerDes or coherent optical modem.

## Running the examples

The examples require Python 3, NumPy, SciPy, Matplotlib and a C++17 compiler (g++). From the repository directory on Linux:

~~~bash
cd Ciena_AMS_Portfolio_Readme_Revised
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

python -m unittest discover -s tests -v
python adc_verification.py
python pll_model.py
python nrz_link.py
~~~

The ADC script also compiles and runs its C++ unit tests. The Python test suite has nine tests. Results and plots are saved in the results/ directory.

## Repository layout

All project files are in the `Ciena_AMS_Portfolio_Readme_Revised/` folder.

- **src/** — C++ ADC model and command-line program
- **tests/** — C++ and Python tests
- **adc_verification.py** — FFT analysis and comparison with theory
- **pll_model.py** — phase-domain PLL model
- **nrz_link.py** — NRZ channel and equalizer
- **results/** — reference simulation data and plots
- **LEARNING_GUIDE.md** — notes, derivations and exercises

## Progress checklist

- [ ] Rerun the ADC example independently and compare the results with the reference CSV.
- [ ] Calculate quantization- and jitter-limited SNR by hand and compare it with the FFT results.
- [ ] Add and run additional quantizer unit tests.
- [ ] Implement DNL and INL characterization and save the plots.
- [ ] Wrap the ADC in SystemC-AMS, compile it and verify its output against the C++ model.
- [ ] Implement the PLL in Simulink and compare the phase-step response with Python.
- [ ] Extend the NRZ experiments with a different channel or equalizer and record the BER.

Each box will be checked only after the corresponding work has been completed and verified. I'll add a short note to **What I added** when I commit each extension.

SystemC-AMS, DNL/INL characterization and Simulink implementation are not completed in this version. All numerical results are behavioural simulation results, not measured device or silicon performance.
