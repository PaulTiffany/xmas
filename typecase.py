"""Shape the sung words with Manim once, preserve counters and baseline in Cairo."""

import json

from sound import TMP, load, storage


def cast():
    import numpy as np
    from manim import BOLD, Text

    storage("Manim type", 80_000_000)
    words = sorted({w["text"] for c in load("timing/cues.json")["cues"] for w in c["words"]})
    glyphs = {}
    for word in words:
        m = Text("H " + word + " H", font="Rubik", weight=BOLD, font_size=60, disable_ligatures=True)
        assert len(m) == len(word) + 4, word
        height = m[0].height
        paths = [g.points[:, :2].copy().reshape(-1, 4, 2) for g in m[2:-2]]
        curves = np.concatenate(paths)
        left = curves[:, :, 0].min()
        width = (curves[:, :, 0].max() - left) / height
        curves = (curves - [left, m[0].get_center()[1]]) / [height, -height]
        glyphs[word] = [round(float(width), 5), curves.reshape(-1, 8).round(5).tolist()]
    (TMP / "type.json").write_text(json.dumps(glyphs, separators=(",", ":")), encoding="utf8")
    print(len(words), "engraved words")


if __name__ == "__main__":
    cast()
