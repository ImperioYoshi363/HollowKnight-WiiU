#!/usr/bin/env python3
"""Decorados de una sala a 720p (48 px por unidad, el triple que en la 3DS), a partir de bake_scene.py de HK3DS (MIT).
Cada capa se compone por franjas de azulejos, para que las salas enormes quepan en memoria.
Uso: python hornear.py <carpeta con las .room> <salida> Sala [Sala ...]        entorno: HKDATA, HK_S (48), HK_MEM (MB de sprites guardados)
Formato HKL3: como HKL2, con azulejos de 256 por filas: 0 = RGBA8, 5 = BC3, cada uno con sus mapas de bloques (u64 hay, u64 opaco)."""
import sys, os, struct, zlib, math, collections, time, ctypes
AQUI = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(AQUI, '..', '..', 'hk3ds', 'tools')
sys.path.insert(0, TOOLS)
import numpy as np
from PIL import Image
import bake_scene as B, build_room as BR, masks as MK, grade as GR
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, AQUI); import suave
if os.environ.get('HK_SUAVE', '1') == '1': B.premul_resize = suave.hacer(B.premul_resize)
S = int(os.environ.get('HK_S', '48')); T = 256; MEM = int(os.environ.get('HK_MEM', '900')) << 20
FRENTE = float(os.environ.get('HK_FRENTE', '0.5'))          # las siluetas cercanas a la camara (F >= 1.5) ya vienen borrosas
D = ctypes.CDLL(os.path.join(AQUI, 'bc3.dll')); P = ctypes.c_void_p; I = ctypes.c_int
D.bc3_tile.argtypes = [P, I, I, I, P]; D.sangrar.argtypes = [P, I, I, I]; D.bloques.argtypes = [P, I, I, P, P]
F_ = ctypes.c_float; D.componer.argtypes = [P, I, I, P, I, I, I, I, I, P, I]; D.acabar.argtypes = [P, I, I, I, I, I, P, F_, P, P]; D.desenfocar.argtypes = [P, P, I, I, F_]
RGBA8, BC3 = 0, 5


def reduccion(it, Ss):
    """cuantas veces mas chico dibujar un sprite enorme (render_item descarta los de mas de 6000 x 6000): se amplia al componer"""
    if it.get('grid') is not None: return 1
    q = B.sprite_image(it['sprite'])
    if q is None: return 1
    (w, h), ppu, f = q[0].size, q[7], B.CAM_D / max(1.0, B.CAM_D + it['W']['z'])
    a = w * h * (Ss * f / ppu) ** 2 * abs(it['W']['sx'] * it['W']['sy']) * (2 if abs(it['W']['a']) > 1e-3 else 1)
    return max(1, math.ceil(math.sqrt(a / 16e6)))


def tapon(it):
    """un dibujo opaco gigante que el convertidor normal descarta (mas de 6000 x 6000 a 16 px): los destellos y fundidos
    que tapan toda la pantalla (white_solid en GG_Land_of_Storms), invisibles en el juego salvo un instante"""
    if it.get('grid') is not None or it['add']: return False
    q = B.sprite_image(it['sprite'])
    if q is None: return False
    f = B.CAM_D / max(1.0, B.CAM_D + it['W']['z']); res = 1.0 if abs(it['W']['z']) < 0.6 or 0.9744 <= f < 1.04 else next((r for lo, hi, r in B.GROUPS if lo <= f < hi), 1.0)
    if f < B.FAR_F or B.is_soft(it): res = min(res, B.SOFT_RES)
    k = 16 * res * f / q[7]; return round(q[0].size[0] * k * abs(it['W']['sx'])) * round(q[0].size[1] * k * abs(it['W']['sy'])) > 6000 * 6000


class Sprites:
    """las imagenes ya escaladas de una capa: se guardan hasta MEM bytes y las que no caben se vuelven a dibujar"""
    def __init__(self): self.c = collections.OrderedDict(); self.n = 0
    def dar(self, k, f):
        if k in self.c: self.c.move_to_end(k); return self.c[k]
        r = f()
        if r is not None: r = (np.ascontiguousarray(np.asarray(r[0].convert('RGBA'))), int(round(r[1])), int(round(r[2])), r[3])
        self.c[k] = r; self.n += r[0].nbytes if r else 0
        while self.n > MEM and len(self.c) > 1:
            _, v = self.c.popitem(last=False); self.n -= v[0].nbytes if v else 0
        return r


def hornear(sala, dentro, fuera):
    raw = open(os.path.join(dentro, sala + '.room'), 'rb').read()
    if raw[:4] == b'HKZ1': raw = zlib.decompress(raw[8:])
    _, bw, bh = struct.unpack_from('<HHH', raw, 4)
    esc = BR.scene_path(sala)
    ur = os.path.join(TOOLS, 'data', 'uoroots', f'{sala}.txt')
    B.LIVE_ROOTS = []; B.SKIP_PATHS = [p for g, p, _ in MK.mask_roots(esc)] + ([l.strip() for l in open(ur) if l.strip()] if os.path.exists(ur) else []); B.MASKS_AT_RUNTIME = True
    sc, items = B.collect(esc, ()); tm = B.tilemap_item(sc) if B.BAKE_TILEMAP else None
    if tm is not None: items.append(tm)
    gr = GR.scene_grade(esc); gr = None if GR.identity(gr) else gr
    amb = B.scene_ambient(esc)
    if amb:
        for it in items:
            if it.get('lit'): it['rgba'] = tuple(it['rgba'][k] * amb[k] for k in range(3)) + (it['rgba'][3],)
    bz = B.blur_plane_z(esc); items.sort(key=lambda it: (it['layer'], it['order'], -it['W']['z']))
    fpar = lambda z: B.CAM_D / max(1.0, B.CAM_D + z)
    capas = collections.OrderedDict()
    for it in items:                                           # el mismo reparto por profundidad que bake()
        if it['ent'] or tapon(it): continue
        z = it['W']['z']; fp = fpar(z)
        if abs(z) < 0.6: k = 1.0 if z >= 0 else 1.0001
        elif B.PLANE_BACK[0] <= fp < B.PLANE_BACK[1]: k = 1.0
        elif B.PLANE_FRONT[0] <= fp < B.PLANE_FRONT[1]: k = 1.0001
        else:
            k = next(((gi, res) for gi, (lo, hi, res) in enumerate(B.GROUPS) if lo <= fp < hi), None)
            if k is None: continue
        if it['layer'] >= B.OVER_SORTING_LAYER: k = ('o', k)
        capas.setdefault(k, []).append(it)
    dentro_de = lambda k: k[1] if isinstance(k, tuple) and k[0] == 'o' else k
    def orden(k):
        if dentro_de(k) is not k: return 100 + orden(dentro_de(k))
        if k == 1.0: return 1.0
        if k == 1.0001: return 1.00005
        lo, hi, _ = B.GROUPS[k[0]]; return (lo + hi) / 2 + (0.0001 if lo >= 1.0 else 0)
    lut = np.concatenate([GR.eval_curve(c, np.linspace(0, 1, 256)) for c in gr[1]]).astype(np.float32) if gr is not None else None
    plut, sat = (lut.ctypes.data, gr[0]) if gr is not None else (None, 1.0); info = (I * 7)(); t0 = np.empty((T, T, 4), np.uint8); p = t0.ctypes.data
    sal, cuenta = [], collections.Counter()
    for key in sorted(capas, key=orden):
        ik = dentro_de(key); plano = ik in (1.0, 1.0001); grupo = capas[key]
        F = 1.0 if plano else float(np.median([fpar(it['W']['z']) for it in grupo]))
        res = 1.0 if plano else B.GROUPS[ik[0]][2] * (FRENTE if B.GROUPS[ik[0]][0] >= 1.5 else 1)
        lejos = not plano and B.GROUPS[ik[0]][0] < B.FAR_F
        if lejos: res = min(res, B.SOFT_RES)
        blando = min(res, B.SOFT_RES); frente = ik == 1.0001 or (ik != 1.0 and B.GROUPS[ik[0]][0] >= 1.0)
        nitidos = [it for it in grupo if not (B.SPLIT_ADDITIVE and it['add']) and not B.is_soft(it) and it.get('grid') is None]
        zmed = float(np.median([it['W']['z'] for it in nitidos])) if nitidos else 0.0
        tipos = collections.OrderedDict((k, []) for k in ('tiles', 'back', 'sharp', 'front', 'addx', 'add'))
        for it in grupo:
            if it.get('grid') is not None: t = 'tiles'
            elif B.SPLIT_ADDITIVE and it['add']: t = 'add' if B.is_soft(it) else 'addx'
            elif lejos: t = 'sharp'
            elif B.is_soft(it): t = 'back' if it['W']['z'] > zmed else 'front'
            else: t = 'sharp'
            tipos[t].append(it)
        for t, lista in tipos.items():
            if not lista: continue
            rs = res if t in ('sharp', 'addx', 'tiles') else blando; Ss = S * rs; m = 14
            lx0, ly0 = (0 * F - m) * Ss, -(bh * F + m) * Ss
            tx, ty = math.ceil((bw * F + 2 * m) * Ss / T), math.ceil((bh * F + 2 * m) * Ss / T); W = tx * T
            suma = t in ('add', 'addx'); fmt = BC3 if t in ('tiles', 'sharp') and not lejos else RGBA8
            cache, cajas = Sprites(), []
            def dibuja(it):
                k = reduccion(it, Ss); r = B.render_item(it, Ss / k, F)
                if r is None: cuenta['sin dibujar'] += 1; return None
                if k > 1: cuenta['gigantes'] += 1
                im = B.occlude(it, r[0], r[1], r[2], Ss / k, tm) if ik == 1.0 and B.OCCLUDE else r[0]
                return im, r[1] * k, r[2] * k, k
            for i, it in enumerate(lista):
                r = cache.dar(i, lambda: dibuja(it)); cajas.append((r[2] - ly0, r[2] - ly0 + r[0].shape[0] * r[3]) if r else None)
            sg = B.FAR_BLUR * rs * S / 16 if t == 'sharp' and lejos and bz is not None and zmed > bz else 0
            rad = math.ceil(sg * 3) + 1 if sg > 0.05 else 0
            azul = []
            for j in range(ty):
                y0 = j * T - rad; alto = T + 2 * rad; dentro_ = [i for i, c in enumerate(cajas) if c and c[1] > y0 and c[0] < y0 + alto]
                if not dentro_: continue
                cv = np.zeros((alto, W, 4), np.float32); tocado = np.zeros(tx + 2, np.uint8); pc = cv.ctypes.data
                for i in dentro_:
                    a, l, tp, k = cache.dar(i, lambda: dibuja(lista[i])); px, py = int(round(l - lx0)), int(round(tp - ly0)) - y0
                    if k > 1:                      # solo el trozo que cae en esta franja, ampliado
                        qx0, qx1, qy0, qy1 = max(0, px), min(W, px + a.shape[1] * k), max(0, py), min(alto, py + a.shape[0] * k)
                        if qx1 <= qx0 or qy1 <= qy0: continue
                        a = np.ascontiguousarray(np.asarray(Image.fromarray(a, 'RGBA').resize((qx1 - qx0, qy1 - qy0), Image.BILINEAR, box=((qx0 - px) / k, (qy0 - py) / k, (qx1 - px) / k, (qy1 - py) / k)))); px, py = qx0, qy0
                    D.componer(pc, W, alto, a.ctypes.data, a.shape[1], a.shape[0], px, py, suma, tocado.ctypes.data, T)
                if rad:
                    tmp = np.empty_like(cv); D.desenfocar(pc, tmp.ctypes.data, W, alto, sg); tocado[1:-1] = tocado[1:-1] | tocado[:-2] | tocado[2:]
                for i in range(tx):
                    if not tocado[i]: continue
                    D.acabar(pc, W, i * T, rad, T, suma, plut, sat, p, info)
                    if info[0] < 3: continue
                    if info[2] <= 6 and info[1] >= 250:
                        azul.append((i, j, bytes(info[3:6]) + b'\xff', 0, 0)); cuenta['lisos'] += 1; continue
                    hay, opa = ctypes.c_uint64(), ctypes.c_uint64(); D.bloques(p, T * 4, T, ctypes.byref(hay), ctypes.byref(opa))
                    if not suma: D.sangrar(p, T * 4, T, T)
                    if fmt == BC3: o = np.empty(T * T, np.uint8); D.bc3_tile(p, T * 4, T, T, o.ctypes.data); d = o.tobytes()
                    else: d = t0.tobytes()
                    z = zlib.compress(d, 6); azul.append((i, j, z, hay.value, opa.value)); cuenta[f'fmt{fmt}'] += 1; cuenta[f'bytes{fmt}'] += len(z)
            sal.append((F, lx0, ly0, rs, tx, ty, fmt, (1 if frente else 0) | (2 if suma else 0) | (4 if ik is not key else 0), azul))
    os.makedirs(fuera, exist_ok=True); f = os.path.join(fuera, sala + '.lyr')
    with open(f + '.parcial', 'wb') as fp:
        fp.write(b'HKL3' + struct.pack('<HHH', len(sal), T, S))
        for F, x0, y0, rs, tx, ty, fmt, ban, az in sal:
            fp.write(struct.pack('<ffffHHHBB', F, x0, y0, rs, tx, ty, len(az), fmt, ban))
            for i, j, d, hay, opa in az:
                if hay == 0 and len(d) == 4: fp.write(struct.pack('<HHI', i, j, 0) + d)
                else: fp.write(struct.pack('<HHIQQ', i, j, len(d), hay, opa) + d)
    os.replace(f + '.parcial', f)
    return len(sal), os.path.getsize(f), dict(cuenta)


if __name__ == '__main__':
    for s in sys.argv[3:]:
        t = time.time(); n, b, c = hornear(s, sys.argv[1], sys.argv[2])
        print(f'{s}: {n} capas, {b / 2**20:.1f} MB, {time.time() - t:.0f} s, {c}', flush=True)
