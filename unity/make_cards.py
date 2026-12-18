"""Makes the two printed cards the Vuforia scene tracks (unity/README.md).

Vuforia finds a card by its corners, so each card is a dense, high-contrast, non-repeating
pattern of random shapes with its name across the middle. The two cards use different
shapes and colours so they are never mistaken for each other.

    python unity/make_cards.py     ->  unity/MaestroAR/Assets/StreamingAssets/Cards/*.png

Print them 12 cm wide (the width MaestroAR.cs assumes), on matte paper.
"""
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent / "MaestroAR" / "Assets" / "StreamingAssets" / "Cards"
INK = (20, 20, 24)
# BGR. Record card: purples (the Maestro gesture colour); speaker card: oranges and teals.
CARDS = [
    ("card-record.png", "MAESTRO RECORD", 1, [(255, 92, 124), (200, 40, 160), (120, 30, 90)]),
    ("card-speaker.png", "MAESTRO SPEAKER", 2, [(40, 140, 255), (160, 150, 0), (30, 60, 200)]),
]


def make_card(title, seed, colours, size=1200):
    rng = np.random.default_rng(seed)
    img = np.full((size, size, 3), 255, np.uint8)
    margin = size // 30
    for _ in range(420):
        colour = INK if rng.random() < 0.55 else colours[rng.integers(len(colours))]
        cx, cy = rng.integers(margin, size - margin, 2)
        r = int(rng.integers(size // 60, size // 11))
        if rng.random() < 0.5:                     # a rotated rectangle
            box = cv2.boxPoints(((float(cx), float(cy)), (r * 2.0, r * float(rng.uniform(0.4, 1.6))),
                                 float(rng.uniform(0, 180))))
            pts = box.astype(np.int32)
        else:                                      # an irregular polygon, 3 to 6 corners
            n = int(rng.integers(3, 7))
            angles = np.sort(rng.uniform(0, 2 * np.pi, n))
            radii = rng.uniform(0.5, 1.0, n) * r
            pts = np.stack([cx + radii * np.cos(angles), cy + radii * np.sin(angles)], axis=1).astype(np.int32)
        cv2.fillPoly(img, [pts], colour)
        if rng.random() < 0.3:                     # a white outline adds corners inside dark areas
            cv2.polylines(img, [pts], True, (255, 255, 255), 3)
    # the name, in a band across the middle
    band = size // 9
    cv2.rectangle(img, (0, size // 2 - band // 2), (size, size // 2 + band // 2), (255, 255, 255), -1)
    scale = 1.0
    while cv2.getTextSize(title, cv2.FONT_HERSHEY_DUPLEX, scale + 0.1, 6)[0][0] < size - 6 * margin:
        scale += 0.1
    (tw, th), _ = cv2.getTextSize(title, cv2.FONT_HERSHEY_DUPLEX, scale, 6)
    cv2.putText(img, title, ((size - tw) // 2, size // 2 + th // 2), cv2.FONT_HERSHEY_DUPLEX, scale, INK, 6, cv2.LINE_AA)
    # a white margin, so the card can be cut out and the pattern does not touch the edge
    cv2.rectangle(img, (0, 0), (size - 1, size - 1), (255, 255, 255), margin)
    return img


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, title, seed, colours in CARDS:
        cv2.imwrite(str(OUT / name), make_card(title, seed, colours))
        print(f"wrote {OUT / name}")
