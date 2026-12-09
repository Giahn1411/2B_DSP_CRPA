"""
CRPA - Mo phong anten mang chong nhieu GPS (Controlled Reception Pattern Antenna)
==============================================================================
Giai doan 1 - MO HINH:
    - Mang ULA M phan tu, khoang cach d = lambda/2 tai GPS L1 = 1575.42 MHz
    - Tin hieu GPS L1 C/A (PRN 1) rat yeu, den tu huong theta_sat
    - K jammer bang rong (nhieu Gauss phuc) rat manh, den tu huong theta_jam
    - Nhieu nhiet doc lap tai moi phan tu
Giai doan 2 - THUAT TOAN:
    - Power Inversion (PI)   : w = R^-1 e1 / (e1^H R^-1 e1)   (khong can biet huong ve tinh)
    - LMS (dang Power Inversion thich nghi tung mau, chuan hoa NLMS)
    - MVDR (Capon)           : w = R^-1 a_s / (a_s^H R^-1 a_s) (can biet huong ve tinh)
    Danh gia: beam pattern, SINR truoc/sau, hoi tu LMS, SINR theo so jammer,
              dinh tuong quan ma C/A truoc/sau (bat tin hieu - acquisition).

Chay:  python3 crpa_sim.py      -> sinh hinh trong thu muc fig/ va in ket qua ra man hinh
Thu vien: numpy, matplotlib
"""
# -*- coding: utf-8 -*-
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rng = np.random.default_rng(2026)
os.makedirs("fig", exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3})

# --------------------------------------------------------------------------
# 0. THAM SO HE THONG
# --------------------------------------------------------------------------
C = 299_792_458.0          # toc do anh sang (m/s)
F_L1 = 1575.42e6           # tan so song mang GPS L1 (Hz)
LAM = C / F_L1             # buoc song ~ 0.1903 m
D = LAM / 2                # khoang cach phan tu ~ 9.5 cm
M = 4                      # so phan tu anten

F_CHIP = 1.023e6           # toc do chip ma C/A
FS = 2 * F_CHIP            # tan so lay mau baseband: 2 mau / chip
N_MS = 2046                # so mau trong 1 ms (1 chu ky ma C/A)
T_MS = 10                  # do dai du lieu: 10 ms
N = N_MS * T_MS

CN0_dBHz = 45.0            # C/N0 dien hinh cua ve tinh GPS (dB-Hz)
SNR_dB = CN0_dBHz - 10 * np.log10(FS)   # SNR tren bang thong FS: ~ -18 dB

THETA_SAT = 20.0           # huong ve tinh (do, so voi phap tuyen mang)
THETA_JAM = [-40.0, 55.0]  # huong cac jammer (do)
JNR_dB = 50.0              # cong suat jammer so voi nhieu nhiet (dB)


def steering(theta_deg, m=M, d=D):
    """Vector lai (steering vector): do lech pha tai tung phan tu voi song den tu goc theta."""
    k = np.arange(m)
    return np.exp(-1j * 2 * np.pi * d / LAM * k * np.sin(np.deg2rad(theta_deg)))


def ca_code(prn=1):
    """Sinh ma Gold C/A 1023 chip (gia tri +-1) theo IS-GPS-200."""
    taps = {1: (2, 6), 2: (3, 7), 3: (4, 8), 4: (5, 9), 5: (1, 9)}
    s1, s2 = taps[prn]
    g1 = np.ones(10, int)
    g2 = np.ones(10, int)
    code = np.zeros(1023, int)
    for i in range(1023):
        code[i] = (g1[9] + g2[s1 - 1] + g2[s2 - 1]) % 2
        f1 = (g1[2] + g1[9]) % 2
        f2 = (g2[1] + g2[2] + g2[5] + g2[7] + g2[8] + g2[9]) % 2
        g1 = np.roll(g1, 1); g1[0] = f1
        g2 = np.roll(g2, 1); g2[0] = f2
    return 1 - 2 * code  # 0 -> +1, 1 -> -1


# --------------------------------------------------------------------------
# 1. GIAI DOAN 1 - TAO TIN HIEU THU TAI MANG ANTEN
# --------------------------------------------------------------------------
def cgauss(shape, power=1.0):
    return np.sqrt(power / 2) * (rng.standard_normal(shape) + 1j * rng.standard_normal(shape))


def make_scene(theta_sat=THETA_SAT, theta_jam=THETA_JAM, jnr_db=JNR_dB,
               snr_db=SNR_dB, code_delay=600, m=M, n=N):
    """Tra ve dict gom cac thanh phan tin hieu rieng re (de tinh SINR chinh xac)."""
    code = ca_code(1)
    chips = np.repeat(code, 2)                    # 2 mau / chip -> 2046 mau
    s = np.tile(np.roll(chips, code_delay), n // N_MS).astype(complex)
    s *= np.sqrt(10 ** (snr_db / 10))             # cong suat tin hieu so voi nhieu = 1
    a_s = steering(theta_sat, m)
    X_s = np.outer(a_s, s)                        # thanh phan GPS

    X_j = np.zeros((m, n), complex)               # thanh phan jammer
    for th in theta_jam:
        X_j += np.outer(steering(th, m), cgauss(n, 10 ** (jnr_db / 10)))

    X_n = cgauss((m, n), 1.0)                     # nhieu nhiet, cong suat 1 / phan tu
    return dict(X=X_s + X_j + X_n, Xs=X_s, Xj=X_j, Xn=X_n, s=s, a_s=a_s,
                code=code, delay=code_delay, snr_db=snr_db)


# --------------------------------------------------------------------------
# 2. GIAI DOAN 2 - THUAT TOAN TAO BUP SONG (BEAMFORMING)
#    Quy uoc dau ra: y(n) = w^H x(n)
# --------------------------------------------------------------------------
def cov(X):
    return X @ X.conj().T / X.shape[1]


def w_power_inversion(R):
    e1 = np.zeros(R.shape[0]); e1[0] = 1
    Ri = np.linalg.solve(R, e1)
    return Ri / (e1 @ Ri)


def w_delay_and_sum(a_s):
    """BASELINE: delay-and-sum (beamformer co dinh) - xoay pha cho 4 anten cung huong ve tinh roi cong.
    Khong thich nghi, khong dao 'ho' ve jammer."""
    return a_s / len(a_s)


def w_mvdr(R, a_s):
    Ri = np.linalg.solve(R, a_s)
    return Ri / (a_s.conj() @ Ri)


def lms_power_inversion(X, mu=0.05):
    """LMS chuan hoa (NLMS): giu w1 = 1, cap nhat cac trong so phu de cuc tieu |y|^2.
    y = x1 + w_a^H x_a ;  w_a <- w_a - mu * x_a * conj(y) / ||x_a||^2"""
    m, n = X.shape
    wa = np.zeros(m - 1, complex)
    y = np.zeros(n, complex)
    W = np.zeros((m, n), complex)
    for k in range(n):
        xa = X[1:, k]
        y[k] = X[0, k] + wa.conj() @ xa
        wa -= mu * xa * np.conj(y[k]) / (np.real(xa.conj() @ xa) + 1e-12)
        W[:, k] = np.r_[1, wa]
    return W, y


def sinr_db(w, scene):
    """SINR dau ra = cong suat GPS / (cong suat jammer + nhieu) sau beamforming."""
    Ps = abs(w.conj() @ scene["a_s"]) ** 2 * 10 ** (scene["snr_db"] / 10)
    R_in = cov(scene["Xj"] + scene["Xn"])
    Pin = np.real(w.conj() @ R_in @ w)
    return 10 * np.log10(Ps / Pin)


def beam_pattern(w, angles):
    A = np.array([steering(t, len(w)) for t in angles]).T
    g = np.abs(w.conj() @ A) ** 2
    return 10 * np.log10(g / g.max() + 1e-15)


def acquisition(y, code, n_ms=T_MS):
    """Tuong quan ma C/A (Doppler gia su da biet = 0), coherent 1 ms, cong khong coherent n_ms.
    Tra ve ham tuong quan theo do tre ma va ti so dinh / trung binh (dB)."""
    chips = np.repeat(code, 2).astype(float)
    Cf = np.conj(np.fft.fft(chips))
    acc = np.zeros(N_MS)
    for i in range(n_ms):
        seg = y[i * N_MS:(i + 1) * N_MS]
        acc += np.abs(np.fft.ifft(np.fft.fft(seg) * Cf)) ** 2
    peak = acc.argmax()
    mask = np.ones(N_MS, bool); mask[max(0, peak - 3):peak + 4] = False
    return acc, peak, 10 * np.log10(acc[peak] / acc[mask].mean())


# --------------------------------------------------------------------------
# 3. CHAY THI NGHIEM
# --------------------------------------------------------------------------
if __name__ == "__main__":
    print(f"lambda = {LAM*100:.2f} cm, d = {D*100:.2f} cm, M = {M}")
    print(f"SNR dau vao moi phan tu = {SNR_dB:.1f} dB (C/N0 = {CN0_dBHz} dB-Hz)")
    print(f"JNR moi jammer = {JNR_dB} dB -> J/S = {JNR_dB - SNR_dB:.1f} dB")

    sc = make_scene()
    R = cov(sc["X"])
    w_ref = np.r_[1, np.zeros(M - 1)]            # BASELINE 1: chi dung 1 anten (khong xu ly)
    w_das = w_delay_and_sum(sc["a_s"])           # BASELINE 2: delay-and-sum huong ve ve tinh
    w_pi = w_power_inversion(R)
    w_mv = w_mvdr(R, sc["a_s"])
    W_lms, y_lms = lms_power_inversion(sc["X"], mu=0.02)
    w_lms = W_lms[:, -1]

    res = {"1 anten (khong xu ly)": w_ref, "Delay-and-sum": w_das, "Power Inversion": w_pi,
           "LMS (cuoi)": w_lms, "MVDR": w_mv}
    print("\n--- SINR dau ra ---")
    for k, w in res.items():
        print(f"{k:24s}: {sinr_db(w, sc):7.2f} dB")
    print(f"Gioi han ly thuyet (SNR + 10log10 M): {SNR_dB + 10*np.log10(M):7.2f} dB")

    # ---- Hinh 1: beam pattern ----
    ang = np.linspace(-90, 90, 1801)
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    ax.plot(ang, beam_pattern(w_das, ang), ":", color="gray", lw=1.8, label="Delay-and-sum (baseline)")
    for (k, w), st in zip([("Power Inversion", w_pi), ("LMS", w_lms), ("MVDR", w_mv)],
                          ["-", "--", "-."]):
        ax.plot(ang, beam_pattern(w, ang), st, lw=1.5, label=k)
    for t in THETA_JAM:
        ax.axvline(t, color="r", lw=1, alpha=.6)
    ax.axvline(THETA_SAT, color="g", lw=1, alpha=.8)
    ax.text(THETA_SAT + 1, -5, "vệ tinh", color="g")
    for t in THETA_JAM:
        ax.text(t + 1, -75, "jammer", color="r")
    ax.set(xlabel="Góc tới θ (độ)", ylabel="Độ lợi chuẩn hoá (dB)", ylim=(-80, 3),
           title="Giản đồ búp sóng sau thích nghi (M = 4, 2 jammer)")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8.5)
    fig.tight_layout(); fig.savefig("fig/1_beam_pattern.png", dpi=180); plt.close(fig)

    # null depth tai huong jammer
    for k, w in [("DAS", w_das), ("PI", w_pi), ("LMS", w_lms), ("MVDR", w_mv)]:
        full = beam_pattern(w, np.r_[ang, THETA_JAM, THETA_SAT])  # chuan hoa theo dinh tren ca dai goc
        g = full[-3:]
        print(f"{k}: do loi tai jammer = {g[0]:.1f}, {g[1]:.1f} dB ; tai ve tinh = {g[2]:.1f} dB")

    # ---- Hinh 2: hoi tu LMS ----
    p_out = np.abs(y_lms) ** 2
    win = 200
    p_s = np.convolve(p_out, np.ones(win) / win, "valid")
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.semilogy(np.arange(len(p_s)) / FS * 1e3, p_s, lw=1)
    ax.axhline(np.real(w_pi.conj() @ R @ w_pi), color="k", ls="--", label="mức tối ưu (PI)")
    ax.set(xlabel="Thời gian (ms)", ylabel="Công suất đầu ra",
           title="Quá trình hội tụ của LMS (công suất đầu ra giảm dần)")
    ax.legend()
    fig.tight_layout(); fig.savefig("fig/2_lms_convergence.png", dpi=180); plt.close(fig)
    n90 = np.argmax(p_s < 2 * np.real(w_pi.conj() @ R @ w_pi))
    print(f"LMS dat muc < 2x toi uu sau ~ {n90/FS*1e3:.2f} ms ({n90} mau)")

    # ---- Hinh 3: SINR theo JNR ----
    jnrs = np.arange(0, 71, 10)
    out = {"1 anten (không xử lý)": [], "Delay-and-sum": [], "Power Inversion": [], "MVDR": []}
    for j in jnrs:
        s2 = make_scene(jnr_db=j, n=N_MS * 4)
        R2 = cov(s2["X"])
        out["1 anten (không xử lý)"].append(sinr_db(w_ref, s2))
        out["Delay-and-sum"].append(sinr_db(w_delay_and_sum(s2["a_s"]), s2))
        out["Power Inversion"].append(sinr_db(w_power_inversion(R2), s2))
        out["MVDR"].append(sinr_db(w_mvdr(R2, s2["a_s"]), s2))
    fig, ax = plt.subplots(figsize=(7, 3.4))
    for (k, v), mk in zip(out.items(), ["o", "d", "s", "^"]):
        ax.plot(jnrs, v, marker=mk, label=k)
    ax.set(xlabel="JNR mỗi jammer (dB)", ylabel="SINR đầu ra (dB)",
           title="SINR đầu ra khi jammer mạnh dần")
    ax.legend()
    fig.tight_layout(); fig.savefig("fig/3_sinr_vs_jnr.png", dpi=180); plt.close(fig)
    print("\n--- SINR theo JNR ---")
    for i, j in enumerate(jnrs):
        print(f"JNR={j:3d}: " + "  ".join(f"{k}={v[i]:7.2f}" for k, v in out.items()))

    # ---- Hinh 4: SINR theo so jammer (gioi han M-1) ----
    all_j = [-40, 55, -10, 75, -65]
    nj = range(0, 6)
    pi_v, mv_v = [], []
    for K in nj:
        s3 = make_scene(theta_jam=all_j[:K], n=N_MS * 4)
        R3 = cov(s3["X"])
        pi_v.append(sinr_db(w_power_inversion(R3), s3))
        mv_v.append(sinr_db(w_mvdr(R3, s3["a_s"]), s3))
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(list(nj), pi_v, "s-", label="Power Inversion")
    ax.plot(list(nj), mv_v, "^-", label="MVDR")
    ax.axvline(M - 1, color="r", ls=":", label=f"M-1 = {M-1}")
    ax.set(xlabel="Số jammer", ylabel="SINR đầu ra (dB)",
           title="Mảng 4 phần tử chỉ chặn được tối đa 3 jammer")
    ax.legend()
    fig.tight_layout(); fig.savefig("fig/4_sinr_vs_num_jammers.png", dpi=180); plt.close(fig)
    print("\n--- SINR theo so jammer ---")
    for K in nj:
        print(f"K={K}: PI={pi_v[K]:7.2f}  MVDR={mv_v[K]:7.2f}")

    # ---- Hinh 5: bat tin hieu C/A truoc / sau ----
    y0 = w_ref.conj() @ sc["X"]
    y1 = w_pi.conj() @ sc["X"]
    yd = w_das.conj() @ sc["X"]
    a0, p0, r0 = acquisition(y0, sc["code"])
    a1, p1, r1 = acquisition(y1, sc["code"])
    ad, pd, rd = acquisition(yd, sc["code"])
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.2))
    chip_axis = np.arange(N_MS) / 2
    axs[0].plot(chip_axis, a0 / a0.mean(), lw=.8)
    axs[0].set(title=f"1 anten: đỉnh ở {p0/2:.0f} chip ({r0:.1f} dB)", xlabel="Độ trễ mã (chip)",
               ylabel="Tương quan (chuẩn hoá)")
    axs[1].plot(chip_axis, ad / ad.mean(), lw=.8, color="gray")
    axs[1].set(title=f"Delay-and-sum: đỉnh ở {pd/2:.0f} chip ({rd:.1f} dB)", xlabel="Độ trễ mã (chip)")
    axs[2].plot(chip_axis, a1 / a1.mean(), lw=.8, color="C2")
    axs[2].set(title=f"Power Inversion: đỉnh ở {p1/2:.0f} chip ({r1:.1f} dB)", xlabel="Độ trễ mã (chip)")
    print(f"Acquisition DAS: dinh tai {pd/2:.1f} chip, ti so {rd:.1f} dB")
    fig.suptitle("Tương quan mã C/A PRN 1 (đáp án đúng = 300 chip): chỉ thuật toán thích nghi tìm ra")
    fig.tight_layout(); fig.savefig("fig/5_acquisition.png", dpi=180); plt.close(fig)
    print(f"\nAcquisition: truoc -> dinh tai {p0/2:.1f} chip, ti so {r0:.1f} dB ; "
          f"sau -> dinh tai {p1/2:.1f} chip, ti so {r1:.1f} dB ; that = {sc['delay']/2:.1f} chip")

    # ---- Hinh 6: mo hinh hinh hoc + pha tai tung phan tu ----
    fig, ax = plt.subplots(figsize=(7, 2.8))
    for th, c, lb in [(THETA_SAT, "g", "vệ tinh"), (THETA_JAM[0], "r", "jammer 1"),
                      (THETA_JAM[1], "m", "jammer 2")]:
        ph = np.rad2deg(np.angle(steering(th)))
        ax.plot(range(M), np.unwrap(np.deg2rad(ph)) * 180 / np.pi, "o-", color=c,
                label=f"{lb} ({th:+.0f}°)")
    ax.set(xlabel="Chỉ số phần tử anten", ylabel="Pha (độ)", xticks=range(M),
           title="Dấu vân tay pha của mỗi hướng trên mảng 4 phần tử")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig("fig/6_steering_phase.png", dpi=180); plt.close(fig)
    print("\nXong. Hinh luu trong fig/")
