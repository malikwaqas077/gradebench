"""Train a small, transparent logistic model without touching the tray images."""

from pathlib import Path
import json, sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import cv2, numpy as np
from gradebench.wear import features, probability


def dataset(seed, count, blur):
    rng = np.random.default_rng(seed)
    x = []
    y = []
    for i in range(count):
        patch = np.full((40, 40, 3), int(rng.integers(9, 75)), dtype=np.uint8)
        if i % 5 == 0:
            cv2.line(patch, (0, 0), (39, 39), (178, 182, 185), int(rng.integers(1, 4)))
        if i % 2:
            m = rng.random((40, 40)) < rng.uniform(0.025, 0.28)
            patch[m] = rng.integers(185, 255, size=(m.sum(), 1))
        if i % 3 == 0:
            patch = cv2.GaussianBlur(patch, (3, 3), blur)
        patch = np.clip(
            patch.astype(float) + rng.normal(0, 7, patch.shape), 0, 255
        ).astype("uint8")
        x.append(features(patch))
        y.append(i % 2)
    return np.array(x), np.array(y)


if __name__ == "__main__":
    x, y = dataset(312, 800, 0.5)
    mean = x.mean(0)
    scale = x.std(0) + 1e-6
    x = (x - mean) / scale
    w = np.zeros(x.shape[1])
    b = 0.0
    for _ in range(500):
        err = 1 / (1 + np.exp(-(x @ w + b))) - y
        w -= 0.15 * (x.T @ err / len(y) + 0.005 * w)
        b -= 0.15 * err.mean()
    params = dict(
        version="border-lr-1",
        mean=mean.tolist(),
        scale=scale.tolist(),
        w=w.tolist(),
        b=b,
        training=len(y),
    )
    x, y = dataset(996, 200, 0.95)
    pred = np.array([probability(row, params) for row in x]) >= 0.5
    params.update(
        test=len(y),
        tp=int(sum(pred & (y == 1))),
        tn=int(sum(~pred & (y == 0))),
        fp=int(sum(pred & (y == 0))),
        fn=int(sum(~pred & (y == 1))),
    )
    (root / "results" / "border.json").write_text(json.dumps(params, indent=2))
    print(params)
