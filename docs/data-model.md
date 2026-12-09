# Data model

## Baseline

Common Phase-1 model, generator `src/data_generator/baseline/generate.py`, config `configs/data/baseline.yaml`.

Received baseband vector at sample n (M antennas):

```text
x(n) = a(theta_s) s(n) + sum_k a(theta_k) j_k(n) + v(n)
a(theta) = [1, e^{-j2pi d sin(theta)/lambda}, ..., e^{-j2pi (M-1) d sin(theta)/lambda}]^T
```

| Component | Model | Parameters (baseline) |
|---|---|---|
| Array | uniform linear array, element 0 = phase reference | M = 4, d = lambda/2 = 9.51 cm at L1 |
| Satellite `s(n)` | GPS L1 C/A Gold code (IS-GPS-200 G1/G2 registers), +-1, 2 samples/chip, random carrier phase | PRN 1, theta_s = +20 deg, C/N0 = 45 dB-Hz -> SNR = 45 - 10log10(fs) = -18.1 dB per element, code delay 300 chips, Doppler 0 |
| Jammers `j_k(n)` | wideband complex Gaussian noise, one realisation per jammer reaching all elements through a(theta_k) | 2 jammers at -40 and +55 deg, JNR = 50 dB each (J/S = 68 dB) |
| Thermal noise `v(n)` | complex Gaussian, independent between elements | power 1 per element (normalisation) |
| Sampling | fs = 2.046 MHz, duration 10 ms (N = 20460) | |

Assumptions: narrowband array model (signal bandwidth 2 MHz << carrier 1575 MHz), far field (plane waves), ideal identical RF chains, static geometry, perfect ADC. Seeds are fixed in the config (`seed`), so `python -m src.data_generator.baseline.generate` always produces the same file.

## Advanced model

Generator `src/data_generator/advanced/generate.py`, configs `configs/data/advanced/*.yaml`. Each case switches on one realistic effect so its impact can be measured on its own.

| Dataset | Added phenomenon | Justification | Parameter range |
|---|---|---|---|
| A1_moving_jammer | jammer directions change during the record (platform rotation) | a drone or vehicle turns; the jammer direction seen by the array changes continuously, so weights computed once go stale | yaw rate 0 to 360 deg/s, used 180 deg/s over 50 ms (9 deg sweep) |
| A2_channel_mismatch | gain and phase errors between the 4 RF chains | real LNAs, cables and filters are never identical; uncalibrated arrays have about 0.5 to 2 dB and 5 to 20 deg errors | gain std 0 to 2 dB, phase std 0 to 20 deg; used 1 dB / 10 deg |
| A3_doppler_cw | satellite Doppler + continuous-wave (single tone) jammer | satellite motion gives up to +-5 kHz Doppler at L1; cheap jammers and leaking oscillators are often narrowband tones | Doppler +-5 kHz (used +2750 Hz, PRN 7 at -15 deg), CW at +300 kHz, JNR 60 dB, plus a 45 dB wideband jammer |
| A4_four_jammers | more jammers than the array can null (K = 4 > M-1 = 3) | several jammers in a conflict zone or at an event; tests the theoretical limit | 4 jammers, 50 dB |
| A5_adc_8bit_strong | finite ADC resolution with AGC, JNR 70 dB | AGC scales to the jammer, so quantisation noise (about 6 dB/bit) can exceed the thermal noise and cannot be nulled | 8 bit, RMS = 1/4 full scale |
| A6_adc_14bit_strong | same as A5 with 14 bits | comparison case: enough dynamic range restores nulling; explains why CRPA front-ends use 12 to 14-bit ADCs | 14 bit |

Test datasets (`configs/data/tests`, `data/tests`): T1 no jammer, T2 one jammer (40 dB), T3 three jammers (= M-1), 4 ms each, used by `src/evaluator/run_tests.py`.

## Real-world justification

- GPS L1 C/A signal structure, carrier 154 x 10.23 MHz, chip rate 1.023 MHz, Gold code generation: IS-GPS-200N (2022). The generator reproduces the first 10 chips listed in the standard for PRN 1-4 (checked by `run_tests`).
- Minimum received power about -128.5 dBm, below the thermal noise of about -111 dBm in 2 MHz; typical C/N0 35 to 50 dB-Hz.
- Power-inversion adaptive arrays: R. T. Compton, IEEE Trans. AES-15(6), 1979. LMS arrays: Widrow et al., Proc. IEEE 55(12), 1967. MVDR: Capon, Proc. IEEE 57(8), 1969.
- Effect of adaptive processing on GPS correlation, need for space-time processing against wideband jammers: Fante, Fitzgibbons, McDonald (MITRE).
- Field tests of CRPA receivers under jamming and spoofing: Electronics 15(12) 2544, 2026; real-time SDR CRPA: Sensors 12, 2012.
- M-1 null limit: degrees of freedom of an M-element array with one constraint.

## Model limitations

- 1-D linear array: only one angle (azimuth in the array plane); real CRPAs are planar (2x2 or 7 elements) and resolve azimuth and elevation.
- No mutual coupling, no element pattern, no multipath, no polarisation effects.
- Narrowband model: the array response does not change across the 2 MHz band (no dispersion that would require STAP).
- One satellite only; no navigation data bits (records of 10 ms are shorter than a 20 ms data bit; the 50 ms record A1 may contain bit flips in reality, ignored here).
- Doppler is constant over the record; no code Doppler.
- Jammer motion is a linear angle sweep; no near-field or amplitude change.
- No spoofing signals.
