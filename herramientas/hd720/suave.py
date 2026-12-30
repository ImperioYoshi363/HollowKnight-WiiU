"""Ampliar dibujos muy pequenos (nieblas, resplandores: 128 x 41 estirados 11 veces) sin que se noten sus pixeles:
un desenfoque de menos de un pixel del original y despues interpolacion cubica, en coma flotante. Lo demas, como siempre."""
import numpy as np
from PIL import Image

def hacer(normal, desde=3.0):
    def redimensionar(im, w, h):
        w, h = max(1, w), max(1, h); k = min(w / im.width, h / im.height)
        if k < desde or min(im.size) < 6: return normal(im, w, h)
        a = np.asarray(im.convert('RGBA')).astype(np.float32) / 255; p = np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)
        sg = min(0.9, 0.3 * (k - desde) + 0.45); r = 3; g = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sg * sg)); g /= g.sum()
        for eje in (0, 1):
            q = np.pad(p, [(r, r) if e == eje else (0, 0) for e in range(3)], 'edge')
            p = sum(g[i] * (q[i:i + p.shape[0]] if eje == 0 else q[:, i:i + p.shape[1]]) for i in range(2 * r + 1)).astype(np.float32)
        c = [np.asarray(Image.fromarray(p[..., i]).resize((w, h), Image.BICUBIC)) for i in range(4)]
        out = np.empty((h, w, 4), np.uint8); al = np.clip(c[3], 0, 1)
        for i in range(3): out[..., i] = np.clip(np.where(al > 5e-4, c[i] / np.maximum(al, 5e-4), 0), 0, 1) * 255 + .5
        out[..., 3] = al * 255 + .5
        return Image.fromarray(out, 'RGBA')
    return redimensionar
