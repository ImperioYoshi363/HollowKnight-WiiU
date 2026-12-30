#!/usr/bin/env python3
"""Las salas (colisiones, salidas, enemigos, imagenes de los objetos) como hk3ds/tools/build_room.py, pero sin dibujar los
decorados al tamano de la 3DS: los de la Wii U los hace herramientas/hd720/hornear.py a 720p, y aquellos se tiraban.
De ese dibujo solo hacian falta los anclajes (<Sala>.anc: a que capa va pegado cada objeto vivo), que se buscan igual que en
bake_scene.bake pero mirando nada mas los dibujos que pueden servir de ancla.
Uso: python sala.py <carpeta de hk3ds/tools> <salida> Sala [Sala ...]"""
import sys, collections, math
T = sys.argv[1]; sys.path.insert(0, T)
import numpy as np
import bake_scene as B, build_room as BR


def capas(scene_path, out_dir, room, S=16, bounds=None, exclude=(), fmt=B.FMT_RGBA4, preview=True):
    sc, items = B.collect(scene_path, exclude)
    tm = B.tilemap_item(sc) if B.BAKE_TILEMAP else None
    if tm is not None: items.append(tm)
    amb = B.scene_ambient(scene_path)
    if amb:
        for it in items:
            if it.get('lit'): it['rgba'] = tuple(it['rgba'][k] * amb[k] for k in range(3)) + (it['rgba'][3],)
    items.sort(key=lambda it: (it['layer'], it['order'], -it['W']['z']))
    bx0, by0, bx1, by1 = bounds
    fpar = lambda z: B.CAM_D / max(1.0, B.CAM_D + z)
    grupos, ents = collections.OrderedDict(), collections.defaultdict(list)
    for it in items:                                       # el mismo reparto por profundidad que bake()
        if it['ent']: ents[it['ent']].append(it); continue
        z = it['W']['z']; fp = fpar(z)
        if abs(z) < 0.6: k = 1.0 if z >= 0 else 1.0001
        elif B.PLANE_BACK[0] <= fp < B.PLANE_BACK[1]: k = 1.0
        elif B.PLANE_FRONT[0] <= fp < B.PLANE_FRONT[1]: k = 1.0001
        else:
            k = next(((gi, res) for gi, (lo, hi, res) in enumerate(B.GROUPS) if lo <= fp < hi), None)
            if k is None: continue
        if it['layer'] >= B.OVER_SORTING_LAYER: k = ('o', k)
        grupos.setdefault(k, []).append(it)
    vivos = B.live_roots(sc) if B.LIVE_ROOTS else []; mejor = {}
    dentro = lambda k: k[1] if isinstance(k, tuple) and k[0] == 'o' else k
    def orden(k):
        if dentro(k) is not k: return 100 + orden(dentro(k))
        if k == 1.0: return 1.0
        if k == 1.0001: return 1.00005
        lo, hi, _ = B.GROUPS[k[0]]; return (lo + hi) / 2 + (0.0001 if lo >= 1.0 else 0)
    for key in sorted(grupos, key=orden) if vivos else ():
        ik = dentro(key)
        if ik in (1.0, 1.0001): continue                   # en el plano del juego no se ancla nada
        F = float(np.median([fpar(it['W']['z']) for it in grupos[key]])); res = B.GROUPS[ik[0]][2]; lejos = B.GROUPS[ik[0]][0] < B.FAR_F
        if lejos: res = min(res, B.SOFT_RES)
        Sr = S * res; m = 14
        W = math.ceil(((bx1 * F + m) - (bx0 * F - m)) * Sr * B.XD / B.TILE) * B.TILE; H = math.ceil(((by1 * F + m) - (by0 * F - m)) * Sr / B.TILE) * B.TILE
        if W * H > 40_000_000 * B.XD: continue             # bake() se salta estas capas
        for it in grupos[key]:
            z = it['W']['z']
            if it['add'] or not any(abs(z - v[3]) <= v[4] for v in vivos): continue
            Sx = Sr if it.get('grid') is not None or lejos or not B.is_soft(it) else S * min(res, B.SOFT_RES)
            r = B.render_item(it, Sx, F)
            if r is not None: B.anchor_test(vivos, mejor, F, z, r[0], r[1], r[2], Sx)
    if B.LIVE_ROOTS: B.write_anchors(out_dir, room, {i: round(F, 5) for i, (dz, F) in mejor.items()})
    return [], ents, sc


if __name__ == '__main__':
    B.bake = capas; out = sys.argv[2]
    for r in sys.argv[3:]: BR.build(r, out, wanted={r})     # sin tapar los errores: el que llama lo repite o se detiene
