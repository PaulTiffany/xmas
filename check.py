"""Decode both files, inspect the print at word centres, and compare audio with take B."""

import hashlib
import json
import math
import subprocess
from pathlib import Path

import av
import numpy as np
from scipy.signal import correlate

from build import MAIN, SMALL, SPOTS, sheet
from sound import FRAMES, MP3, TMP, pcm, storage, verify


def compare_audio(master, file):
    x = pcm(file)
    assert abs(len(x) - len(master)) <= 1024
    checks = []
    for pos in [1, 9.2, 25.26, 53.33, 81.55, 98.8, 116, 147.64, 174.62, 209.41, 216.03, 221.65]:
        start = round(pos * 48000)
        sample = master[start : start + 72000].mean(axis=1)
        area = x[start - 12000 : start + 84000].mean(axis=1)
        cross = correlate(area, sample, mode="valid", method="fft")
        idx = int(cross.argmax())
        coef = np.corrcoef(sample, area[idx : idx + 72000])[0, 1]
        checks.append([pos, idx - 12000, round(float(coef), 6)])
    assert all(abs(lag) < 480 and coef > 0.96 for _, lag, coef in checks), checks
    peak_dbfs = 20 * math.log10(float(abs(x).max()))
    clips = int(np.count_nonzero(abs(x) >= 1))
    assert clips == 0, (peak_dbfs, clips)
    return dict(
        decoded_samples_per_channel=len(x),
        peak_dbfs=round(peak_dbfs, 3),
        clipped_samples=clips,
        sync_seconds_lag_samples_correlation=checks,
    )


def expect():
    from press import score

    typed, cues, _, _ = score()
    tests = {}
    for q in cues:
        words = q["words"]
        widths = [typed[w["text"]][0] for w in words]
        extra = 1.36 if "separator" in q else 0
        length = sum(widths) + 0.63 * (len(words) - 1) + extra
        h = min(53 if q["text"] == "Five golden rings!" else 42, 967 / length)
        x = (1280 - length * h) / 2
        for word, ww in zip(words, widths):
            a, b = word["start"], word["end"]
            frame = round((a + b) * 15)
            assert frame not in tests and q["show"] <= frame / 30 < q["hide"]
            assert x - 10 >= 118 and x + ww * h + 10 <= 1162
            assert h > 25
            tests[frame] = (x, x + ww * h, h, word["text"])
            x += ww * h + 0.63 * h
            if extra and word is words[0]:
                x += extra * h
    assert len(tests) == 366
    return tests


def audit_video(file, primary):
    meta = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", file]
        )
    )
    v, a = meta["streams"]
    assert v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p" and v["r_frame_rate"] == "30/1"
    assert a["codec_name"] == "aac" and a["channels"] == 2 and int(a["sample_rate"]) == 48000
    assert (v["width"], v["height"]) == ((1920, 1080) if primary else (1280, 720))
    assert all(abs(float(s["duration"]) - 224) < 0.001 and float(s["start_time"]) == 0 for s in (v, a))
    data = Path(file).read_bytes()
    assert 0 < data.find(b"moov") < data.find(b"mdat")
    result = dict(
        bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        faststart=True,
        video={
            k: v[k]
            for k in [
                "width",
                "height",
                "codec_name",
                "pix_fmt",
                "r_frame_rate",
                "duration",
                "start_time",
            ]
        },
        audio={k: a[k] for k in ["codec_name", "channels", "sample_rate", "duration", "start_time"]},
    )
    print(file, result, flush=True)
    tests = expect()
    probes = {round(sec * 30): sec for sec in SPOTS}
    samples = {}
    review = {}
    luma = []
    weak = []
    reds = []
    with av.open(file) as src:
        src.streams.video[0].thread_type = "AUTO"
        for n, frame in enumerate(src.decode(video=0)):
            if frame.pts * frame.time_base * 30 != n or frame.is_corrupt:
                raise ValueError((n, frame.pts))
            w, h = frame.width, frame.height
            y = frame.planes[0]
            grid = np.ndarray((h, y.line_size), np.uint8, buffer=y)[:h:12, :w:12]
            luma.append((float(grid.mean()), float(grid.std())))
            if n in tests or (primary and (n in probes or n % 30 == 15)):
                # Use actual output pixels, not compositor state, for the red key.
                im = frame.reformat(width=640, height=360, format="bgr24").to_ndarray()
                if n in tests:
                    x0, x1, hh, word = tests[n]
                    crop = im[
                        round((625 - hh * 0.74) / 2) : round((625 + hh * 0.93) / 2),
                        round((x0 - 7) / 2) : round((x1 + 7) / 2),
                    ]
                    frac = float(
                        np.mean((crop[:, :, 2] > 100) & (crop[:, :, 1] < 100) & (crop[:, :, 0] < 110))
                    )
                    reds.append(frac)
                    if frac < 0.23:
                        weak.append((n, word, round(frac, 4)))
                if primary and n in probes:
                    samples[probes[n]] = im
                if primary and n % 30 == 15:
                    review[n / 30] = im
    assert len(luma) == FRAMES
    means, sd = np.array(luma).T
    assert means.min() > 25 and means.max() < 224 and sd.min() > 12
    result.update(
        frames=len(luma),
        minimum_luma_sd=round(float(sd.min()), 2),
        luma_mean_range=[round(float(fn(means)), 2) for fn in [min, max]],
        highlight_checks=len(reds),
        minimum_red_fraction=round(min(reds), 3),
        weak_highlights=weak,
    )
    if primary:
        sheet(TMP / "scan", sorted(review), review.__getitem__, 320, 5, 7)
        sheet(TMP / "final", SPOTS, samples.__getitem__, 640, 2, 4)
        Path("review").mkdir(exist_ok=True)
        sheet(
            "review/frames",
            [4, 17.9, 46, 87, 96, 103, 109, 141, 151, 155, 180, 201, 206, 217, 219, 223.9],
            samples.__getitem__,
            480,
            2,
            4,
        )
    print(file, "done", len(reds), "highlights, weak", weak, "min SD", sd.min(), flush=True)
    assert not weak
    return result


def timed_text():
    from align import stamp
    from sound import load

    subs = Path("Omega-Christmas.srt").read_text(encoding="utf8").strip().split("\n\n")
    sung = []
    last = ""
    for index, sub in enumerate(subs, 1):
        number, times, line = sub.splitlines()
        start, end = times.split(" --> ")
        assert int(number) == index and last <= start < end <= stamp(224)
        last = end
        if not line.startswith("["):
            sung.append((start, end, line))
    assert sung == [
        (stamp(c["show"]), stamp(c["hide"]), c["text"]) for c in load("timing/cues.json")["cues"]
    ]
    print(len(sung), "sung captions and", len(subs) - len(sung), "instrumental cues")


def audio_digest(file):
    return (
        subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", file, "-map", "0:a", "-c", "copy", "-f", "hash", "-"],
            text=True,
        )
        .strip()
        .split("=")[1]
    )


def audit():
    storage("Decode and sync QA", 200_000_000)
    verify()
    timed_text()
    master = pcm(MP3)
    report = {}
    for name in (MAIN, SMALL):
        row = audit_video(name, name == MAIN)
        row["audio"].update(compare_audio(master, name))
        row["audio"]["aac_sha256"] = audio_digest(name)
        print(row["audio"], flush=True)
        report[name] = row
    assert report[MAIN]["audio"]["aac_sha256"] == report[SMALL]["audio"]["aac_sha256"]
    Path("review/measurements.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    files = [MAIN, SMALL, "Omega-Christmas.srt", "Omega-Christmas.jpg"]
    Path("SHA256SUMS.txt").write_text(
        "".join(f"{hashlib.sha256(Path(f).read_bytes()).hexdigest()}  {f}\n" for f in files),
        encoding="utf8",
        newline="\n",
    )
    storage("QA complete")


if __name__ == "__main__":
    audit()
