#!/usr/bin/env python3
"""Recolour the Test Skin template pictures of every screen except the main screen into the Jukebox look
(cream panels, chrome + neon frame, dark plate for the active tab). Layout/icons are kept pixel for pixel.

Usage: make_jukebox_screens.py <test_skin_template dir> <jukebox dir>   (each containing hd/ and sd/)
"""
import sys, os, glob
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

BG = (9, 5, 3)
CREAM = (236, 197, 142)      # same as the main screen panels
TAB = (214, 166, 104)
PLATE = (28, 15, 8)
ICON_DARK = (50, 26, 10)
ICON_LIGHT = (255, 232, 180)
YELLOW = (230, 190, 20)

# source blue-channel levels -> new colours (piecewise linear, keeps the anti-aliased edges)
LUT_SCREEN = ([10, 43, 63, 128], [BG, CREAM, TAB, PLATE], [7, 28, 37, 51])
LUT_LYRICS = ([10, 16, 128], [BG, CREAM, PLATE], [7, 28, 51])


def lut(values, xs, cols):
    cols = np.array(cols, float)
    return np.stack([np.interp(values, xs, cols[:, c]) for c in range(3)], -1)


def smooth(x):
    return np.clip(x, 0, 1)


def convert(src, dst):
    im = np.array(Image.open(src).convert("RGB")).astype(float)
    h, w, _ = im.shape
    s = w / 1672.0
    name = os.path.basename(src)
    xs, cols, rlev = LUT_LYRICS if name.startswith("lyrics") else LUT_SCREEN
    R, G, B = im[..., 0], im[..., 1], im[..., 2]
    # icon pixels: neutral/bright or warm coloured
    ratio = R / np.maximum(B, 1)
    warm = (G - B) > 30
    I = ((ratio > 0.75) | warm) & (R > 60)
    I = ndi.binary_dilation(I, iterations=1)
    idx = ndi.distance_transform_edt(I, return_distances=False, return_indices=True)
    base = im[idx[0], idx[1]]
    baseB, baseR = base[..., 2], np.interp(base[..., 2], xs, rlev)
    a = np.where(I, np.clip((R - baseR) / (240.0 - baseR), 0, 1), 0)
    a[a < 0.08] = 0
    flat = lut(np.where(I, baseB, B), xs, cols)
    # panel mask (everything that is not the outer background), icons replaced by their base
    Bc = np.where(I, baseB, B)
    cov = np.clip((Bc - xs[0]) / (xs[1] - xs[0] + 0.0), 0, 1)
    mask = cov > 0.5
    out = flat.copy()
    # frame outside the panels: dark line, chrome, orange neon tube + glow
    d = ndi.distance_transform_edt(~mask)
    e = ndi.distance_transform_edt(mask)
    outside = ~mask
    t = d / s
    o = out
    col = np.array(BG, float)[None, None, :] * np.ones((h, w, 1))
    glow = np.clip(np.exp(-np.maximum(t - 6.5, 0) / 2.2), 0, 1) * (t > 1.5) * 0.55
    col = col * (1 - glow[..., None]) + np.array([255, 120, 20.0]) * glow[..., None]
    neon = smooth(1 - np.abs(t - 5.5) / 1.3)          # 4.2 .. 6.8
    core = smooth(1 - np.abs(t - 5.5) / 0.6)
    neon_c = np.array([255, 150, 30.0]) * (1 - core[..., None]) + np.array([255, 235, 160.0]) * core[..., None]
    col = col * (1 - neon[..., None]) + neon_c * neon[..., None]
    prof = np.clip((t - 1.2) / 2.6, 0, 1)             # chrome 1.2 .. 3.8
    chrome_v = 70 + 175 * np.sin(np.pi * prof) ** 0.8
    chrome = np.stack([chrome_v, chrome_v, chrome_v * 1.04], -1)
    cm = smooth(1 - np.abs(t - 2.5) / 1.5)
    col = col * (1 - cm[..., None]) + chrome * cm[..., None]
    dk = smooth(1.4 - t) * 1.0                          # dark line right at the panel edge
    col = col * (1 - dk[..., None]) + np.array([36, 18, 6.0]) * dk[..., None]
    o = np.where(outside[..., None], col, o)
    # thin dark-brown inner line along the panel edges, like the main screen
    ie = smooth(1.6 - e / s) * mask * 0.55
    o = o * (1 - ie[..., None]) + np.array([120, 70, 30.0]) * ie[..., None]
    # icons / coloured keys on top
    ic = np.empty_like(o)
    active = baseB > 100
    neutral = np.where(active[..., None], np.array(ICON_LIGHT, float), np.array(ICON_DARK, float))
    ic[:] = neutral
    wm = warm & (a > 0.3)
    wm = ndi.binary_dilation(ndi.binary_opening(wm, iterations=1), iterations=2) & I
    ic[wm] = YELLOW
    o = o * (1 - a[..., None]) + ic * a[..., None]
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    Image.fromarray(np.clip(o + 0.5, 0, 255).astype(np.uint8)).save(dst)


if __name__ == "__main__":
    tpl, out = sys.argv[1:3]
    for tier in ("hd", "sd"):
        for f in sorted(glob.glob(os.path.join(tpl, tier, "*.png"))):
            if os.path.basename(f).startswith("mainscreen"):
                continue
            convert(f, os.path.join(out, tier, os.path.basename(f)))
            print(tier, os.path.basename(f))
