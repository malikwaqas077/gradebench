"""Patch-level whitening model. The only task is dark-border scuff detection."""

import cv2, numpy as np


def features(patch):
    hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
    v = hsv[:, :, 2]
    pale = ((hsv[:, :, 1] < 55) & (v > 160)).astype("uint8")
    return [
        float(pale.mean()),
        float(v.std() / 255),
        float(np.median(v) / 255),
        float(cv2.Laplacian(v, cv2.CV_32F).std() / 255),
        float(np.mean(v > 225)),
    ]


def probability(feats, params):
    z = (
        np.dot((np.array(feats) - params["mean"]) / params["scale"], params["w"])
        + params["b"]
    )
    return round(float(1 / (1 + np.exp(-np.clip(z, -30, 30)))), 3)
