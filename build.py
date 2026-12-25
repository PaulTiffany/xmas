"""Run from repository root, with the selected take supplied separately."""

import argparse
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor

from sound import FPS, FRAMES, MP3, TMP, analyse, storage, verify

MAIN = "Omega-Christmas-1080p.mp4"
SMALL = "Omega-Christmas-720p.mp4"
SPOTS = [
    0.7,
    4,
    11,
    15.9,
    17.9,
    23,
    27,
    31,
    35,
    39,
    42,
    44,
    46,
    49,
    50,
    53,
    54.44,
    58,
    60,
    64.9,
    68,
    73,
    79,
    84,
    87,
    92,
    96,
    99.6,
    103,
    106,
    109,
    114,
    117,
    122,
    124,
    125.6,
    128,
    131.5,
    135,
    137.5,
    141,
    145,
    148,
    151,
    155,
    160,
    165,
    169,
    172,
    175,
    178.75,
    180,
    185,
    190,
    194,
    197,
    201,
    203.3,
    206,
    210,
    214,
    217,
    219,
    223.9,
]


def sheet(prefix, spots=SPOTS, decoder=None, w=480, columns=3, rows=4):
    import cv2
    import numpy as np

    import press

    data = []
    for i, sec in enumerate(spots):
        frame = press.film(round(sec * 30), 1280) if decoder is None else decoder(sec)
        im = cv2.resize(frame[:, :, :3], (w, w * 9 // 16), interpolation=cv2.INTER_AREA)
        cv2.putText(im, str(sec), (3, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.49, (15, 15, 15), 3, cv2.LINE_AA)
        cv2.putText(
            im, str(sec), (3, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.49, (255, 255, 255), 1, cv2.LINE_AA
        )
        data.append(im)
        if len(data) == rows * columns or i == len(spots) - 1:
            while len(data) % columns:
                data.append(data[-1] * 0)
            grid = np.vstack([np.hstack(data[j : j + columns]) for j in range(0, len(data), columns)])
            assert cv2.imwrite(
                f"{prefix}-{i // (rows * columns)}.jpg", grid, [cv2.IMWRITE_JPEG_QUALITY, 93]
            )
            data = []


def chunk(job):
    import av

    import press

    a, b, width, file, preview = job
    with av.open(str(file), "w") as out:
        stream = out.add_stream("libx264", rate=FPS)
        stream.width = width
        stream.height = width * 9 // 16
        stream.pix_fmt = "yuv420p" if preview else "yuv444p"
        stream.options = {
            "crf": "17" if preview else "14",
            "preset": "veryfast",
            "threads": "3",
            "g": "90",
        }
        for n in range(a, b):
            # Let final foil and snow settle on the chord's decay.
            im = press.film(min(n, 6670), width)
            f = av.VideoFrame.from_ndarray(im, format="bgra")
            f.pts = n - a
            for p in stream.encode(f):
                out.mux(p)
        for p in stream.encode():
            out.mux(p)
    return str(file), file.stat().st_size


def run(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *args], check=True)


def proof():
    storage("Short proof", 200_000_000)
    f = TMP / "silent.mp4"
    chunk((4200, 4680, 1280, f, True))
    run(
        "-i",
        f,
        "-ss",
        "140",
        "-i",
        MP3,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-t",
        "16",
        "-map_metadata",
        "-1",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        TMP / "proof.mp4",
    )
    run(
        "-i",
        TMP / "proof.mp4",
        "-vf",
        "scale=640:360",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-c:a",
        "copy",
        TMP / "phone.mp4",
    )
    sheet(TMP / "art")
    storage("Proofs ready")


def render():
    storage("Full render", 5_000_000_000)
    jobs = [
        (a, min(a + 300, FRAMES), 1920, TMP / f"plate-{a:04}.mp4", False) for a in range(0, FRAMES, 300)
    ]
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        for f, size in pool.map(chunk, jobs):
            print(f, size, round(time.perf_counter() - start, 2), "s", flush=True)
            storage("Rendered " + f, 1_000_000_000)
    (TMP / "order.txt").write_text("".join(f"file '{j[3].name}'\n" for j in jobs), encoding="utf8")


def compressor():
    # Prefer the local laptop's hardware encoder when the driver accepts it.
    nvenc = [
        "-c:v",
        "h264_nvenc",
        "-preset",
        "p7",
        "-rc",
        "vbr",
        "-multipass",
        "fullres",
        "-spatial_aq",
        "1",
        "-aq-strength",
        "8",
        "-rc-lookahead",
        "32",
    ]
    trial = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=1280x720:d=0.2",
            *nvenc,
            "-f",
            "null",
            "-",
        ],
        stderr=subprocess.PIPE,
    )
    if trial.returncode:
        return ["-c:v", "libx264", "-preset", "medium", "-threads", "10"]
    return nvenc


def encode():
    storage("Delivery encode", 450_000_000)

    # Windows PyAV converts the plates to full-resolution chroma using the
    # default BT.601 coefficients. Convert explicitly to HD colour for delivery.
    encoder = compressor()
    print("H.264 encoder", encoder[1], flush=True)
    run(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        TMP / "order.txt",
        "-i",
        MP3,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-vf",
        "scale=in_color_matrix=bt601:out_color_matrix=bt709:flags=lanczos,format=yuv420p,setsar=1",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        *encoder,
        "-b:v",
        "2710k",
        "-maxrate",
        "4400k",
        "-bufsize",
        "7600k",
        "-profile:v",
        "high",
        "-g",
        "90",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=Five Golden Rings (Omega Christmas)",
        MAIN,
    )
    storage("1080p ready")
    run(
        "-i",
        MAIN,
        "-vf",
        "scale=1280:720:flags=lanczos",
        *encoder,
        "-b:v",
        "1210k",
        "-maxrate",
        "2200k",
        "-bufsize",
        "3700k",
        "-g",
        "90",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        SMALL,
    )
    storage("720p ready")
    run("-ss", "4.0", "-i", MAIN, "-frames:v", "1", "-q:v", "2", "Omega-Christmas.jpg")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["prep", "art", "proof", "render", "encode", "qa", "all"])
    action = cli.parse_args().action
    verify()
    if action in ["prep", "all"]:
        from align import align
        from typecase import cast

        analyse()
        align()
        cast()
    if action == "art":
        sheet(TMP / "art")
    if action in ["proof", "all"]:
        proof()
    if action in ["render", "all"]:
        render()
    if action in ["encode", "all"]:
        encode()
    if action in ["qa", "all"]:
        from check import audit

        audit()
