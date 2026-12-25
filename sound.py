"""Take B only. Measure the soundtrack at the film's actual presentation times."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

MP3 = Path("Five Golden Rings (Omega Christmas).mp3")
SHA = "3f7b757c08e08f241bdc34714bf0a91a8ac58db234918a2b0332ff602d9c5b26"
TAKE = "9f78420c-487e-4625-b54e-9ead2b873415"
TMP = Path("scratch")
TMP.mkdir(exist_ok=True)
FPS, FRAMES = 30, 6720


def storage(label, reserve=0):
    size = sum(f.stat().st_size for f in Path(".").rglob("*") if f.is_file())
    free = shutil.disk_usage(".").free
    if size >= 14 * 10**9 or size + reserve >= 12 * 10**9 or free < reserve:
        raise RuntimeError(f"Stop for storage: {size} bytes used, {free} free")
    line = f"{label} | {size:,} | {free:,}"
    print(line, flush=True)
    with open(TMP / "storage.log", "a") as fp:
        print(line, file=fp)


def load(name):
    return json.loads(Path(name).read_text(encoding="utf8"))


def verify():
    assert hashlib.sha256(MP3.read_bytes()).hexdigest() == SHA
    assert load("SUNO.json")["selected"] == TAKE
    for name in ("beat", "word"):
        assert load(f"timing/{name}-map.json")["audio_id"] == TAKE


def pcm(file, rate=48000, ch=2):
    import numpy as np

    return np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                file,
                "-map",
                "0:a:0",
                "-ar",
                str(rate),
                "-ac",
                str(ch),
                "-f",
                "f32le",
                "-",
            ]
        ),
        "<f4",
    ).reshape(-1, ch)


def analyse():
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks

    storage("Analysis", 30_000_000)
    verify()
    x = pcm(MP3)
    print(
        "seconds",
        len(x) / 48000,
        "peak dB",
        20 * np.log10(abs(x).max()),
        "full scale samples",
        (abs(x) >= 1).sum(),
    )
    y = pcm(MP3, 12000, 1).ravel()
    # 100 Hz clock. Window centered on sample, no decoder delay retained.
    spec = np.lib.stride_tricks.sliding_window_view(np.pad(y, (600, 600)), 1200)[::120]
    f = np.fft.rfftfreq(1200, 1 / 12000)
    mag = np.vstack(
        [np.abs(np.fft.rfft(s * np.hanning(1200))) for s in np.array_split(spec, 60)]
    ).astype("f")

    def band(a, b):
        return np.linalg.norm(mag[:, (a <= f) & (f < b)], axis=1)

    bass, mid, top = band(35, 141), band(180, 1500), band(3500, 5900)
    flux = np.maximum(0, np.diff(np.sqrt(mag), axis=0, prepend=0)).sum(axis=1)

    def norm(a):
        return np.clip(gaussian_filter1d(a, 2) / np.percentile(a, 98), 0, 1)

    env = np.stack([norm(a) for a in [bass, mid, top, flux]], axis=1)
    np.save(TMP / "motion.npy", env)
    beats = load("timing/beat-map.json")["beats"]
    for a, b in [
        (0, 9),
        (9, 17),
        (17, 25),
        (25, 41),
        (41, 50),
        (50, 66),
        (66, 81),
        (81, 99),
        (99, 107),
        (107, 115),
        (115, 132),
        (132, 139),
        (139, 158),
        (158, 166),
        (166, 175),
        (175, 192),
        (192, 209),
        (209, 218),
        (218, 224),
    ]:
        sl = slice(a * 100, b * 100)
        rms = 20 * np.log10(np.mean(y[a * 12000 : b * 12000] ** 2) ** 0.5)
        print(
            "%3d-%3d   %5.1f dBFS   %s   bass maxima Hz"
            % (a, b, rms, np.round(env[sl].mean(axis=0), 2)),
            (np.bincount(mag[sl, 4:15].argmax(1)).argsort()[::-1][:3] + 4) * 10,
        )
    for a, b in [
        (16, 20),
        (25, 28),
        (53, 60),
        (65, 69),
        (98, 103),
        (130, 134),
        (147, 152),
        (155, 160),
        (190, 193),
        (209, 214),
        (216, 224),
    ]:
        print(
            a,
            "strong attacks",
            (
                a
                + find_peaks(
                    flux[a * 100 : b * 100], distance=14, prominence=np.percentile(flux, 70) * 0.45
                )[0]
                / 100
            ).tolist(),
        )
    p = find_peaks(bass, distance=12, prominence=np.percentile(bass, 90) * 0.27)[0]
    down = np.array([k["time_s"] for k in beats if k["bar_position"] == 1 and 24 < k["time_s"] < 208])
    d = np.array([min(abs(i - p / 100)) for i in down])
    print("Downbeat nearest bass peak median", round(float(np.median(d)), 3), "s")
    print("Offbeat bass peaks 132-139", p[(p > 13200) & (p < 13900)] / 100)
    for a, b in [
        (16, 19),
        (33, 36),
        (56, 58),
        (130, 134),
        (155, 159),
        (190, 193),
        (210, 214),
        (216, 219),
        (222, 224),
    ]:
        print(
            a,
            "mid energy in tenths",
            "".join(str(min(9, int(i * 10))) for i in env[100 * a : 100 * b : 10, 1]),
        )


if __name__ == "__main__":
    analyse()
