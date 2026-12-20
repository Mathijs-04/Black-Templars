"""Brushwork: an anisotropy-free Kuwahara filter. Each pixel takes the mean of the calmest of eight wedges around it, which
turns render noise and CG smoothness into small flat strokes with hard edges. All light layers share one choice of strokes
(made on their sum), so they still add up."""
import numpy as np
from scipy import ndimage as ndi


def kernels(r, n=8):
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32); a = np.arctan2(y, x); d = np.hypot(x, y); out = []
    for i in range(n):
        c = i * 2 * np.pi / n; da = np.abs((a - c + np.pi) % (2 * np.pi) - np.pi); k = np.exp(-(da / (np.pi / n * 1.05)) ** 4) * (d <= r + .3) * np.exp(-(d / r) ** 2 * .8); k[r, r] = 1; out.append(k / k.sum())
    return out


def weights(guide, r, sharp=7.0):
    g = np.log1p(guide * 24); ws = []
    for k in kernels(r): m = ndi.convolve(g, k, mode='nearest'); v = np.maximum(ndi.convolve(g * g, k, mode='nearest') - m * m, 0); ws.append(1 / (1e-4 + v) ** (sharp / 4))
    ws = np.stack(ws); return ws / ws.sum(0)


def paint(img, ws, r, amount=1.0):
    out = np.zeros_like(img)
    for c in range(img.shape[2]): out[..., c] = sum(w * ndi.convolve(img[..., c], k, mode='nearest') for w, k in zip(ws, kernels(r)))
    return img + (out - img) * amount


def crisp(img, s=1.4, amt=.55):
    """Local contrast, as if the edges were picked out with a fine brush."""
    l = img.mean(2); b = ndi.gaussian_filter(l, s); f = np.clip(1 + amt * (l - b) / (b + .02), .45, 1.9); return img * f[..., None]
