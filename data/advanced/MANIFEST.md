# Data manifest (auto-generated)

| File | Truth file | Config | Seed | Description |
|---|---|---|---|---|
| `A1_moving_jammer.npz` | `A1_moving_jammer_truth.npz` | `configs/data/advanced/A1_moving_jammer.yaml` | 101 | Platform yawing at 180 deg/s for 50 ms: jammer 1 sweeps -40 -> -31 deg, jammer 2 sweeps 55 -> 64 deg. Tests tracking (block PI vs sliding PI / LMS). |
| `A2_channel_mismatch.npz` | `A2_channel_mismatch_truth.npz` | `configs/data/advanced/A2_channel_mismatch.yaml` | 102 | Uncalibrated RF chains: gain std 1 dB, phase std 10 deg per element. The fixed DAS beam points the wrong way; PI does not use the steering vector at all. |
| `A3_doppler_cw.npz` | `A3_doppler_cw_truth.npz` | `configs/data/advanced/A3_doppler_cw.yaml` | 103 | Satellite Doppler +2750 Hz (receiver must search Doppler) and a strong CW (single-tone) jammer at +300 kHz offset plus one wideband jammer. |
| `A4_four_jammers.npz` | `A4_four_jammers_truth.npz` | `configs/data/advanced/A4_four_jammers.yaml` | 104 | Four jammers against a 4-element array (more than M-1 = 3): stress case where any 4-element beamformer must fail. |
| `A5_adc_8bit_strong.npz` | `A5_adc_8bit_strong_truth.npz` | `configs/data/advanced/A5_adc_8bit_strong.yaml` | 105 | Very strong jammer (JNR 70 dB) with an 8-bit ADC and AGC: quantisation noise caused by the jammer raises the floor that the beamformer cannot remove. |
| `A6_adc_14bit_strong.npz` | `A6_adc_14bit_strong_truth.npz` | `configs/data/advanced/A6_adc_14bit_strong.yaml` | 105 | Same as A5 (JNR 70 dB) but with a 14-bit ADC: enough dynamic range, so adaptive nulling works again. Pair A5/A6 shows why CRPA front-ends need many ADC bits. |
