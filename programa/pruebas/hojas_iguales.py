"""Compara hojas de dibujos (.spr de 720p) de dos conversiones cuadro a cuadro, sin contar el orden ni los identificadores de AssetRipper.
hojas_iguales.py <hkdata viejo> <carpeta vieja> <hkdata nuevo> <carpeta nueva> [cada cuantas]"""
import sys, os, struct, zlib, ctypes, collections, numpy as np
from concurrent.futures import ProcessPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A); import objetos
def lee(p, m):
    d = open(p, 'rb').read(); d = zlib.decompress(d[8:]) if d[:4] == b'HKZ1' else d; assert d[:4] == b'HKSP', p
    npg, nf, na, nn = struct.unpack_from('<4H', d, 4); o = 12; P = []; F = []; N = {}
    dll = ctypes.CDLL(os.path.join(A, '..', '..', 'herramientas', 'hd720', 'bc3.dll')); dll.bc3_abrir.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    for _ in range(npg):
        w, h, fmt, dx, dy, z = struct.unpack_from('<HHBBHI', d, o); o += 12; assert fmt == 5, (p, fmt); a = np.empty((h, w, 4), np.uint8); dll.bc3_abrir(d[o:o + z], w, h, a.ctypes.data); P.append(a); o += z
    for _ in range(nf): F.append(struct.unpack_from('<5H2hH', d, o)); o += 16
    an = [struct.unpack_from('<32sfBBHHH', d, o + 44 * i) for i in range(na)]; o += 44 * na; tot = sum(x[5] for x in an); L = [struct.unpack_from('<HH', d, o + 4 * i) for i in range(tot)]; o += 4 * tot
    nom = lambda b: str(objetos.canon(b.split(b'\0')[0].decode('utf-8', 'replace'), m))
    for n, fps, wr, ls, s, c, _ in an: N['A ' + nom(n)] = ((round(fps, 3), wr, ls, c, tuple(t for _, t in L[s:s + c])), [f for f, _ in L[s:s + c]])
    for i in range(nn): n, f, _ = struct.unpack_from('<32sHH', d, o + 36 * i); N['N ' + nom(n)] = ((), [f])
    return P, F, N
def ini(a, b): global MA, MB; MA, MB = objetos.mapa(a), objetos.mapa(b)
def uno(q):
    f, C, D = q; P, F, N = lee(f'{C}/{f}', MA); Q, G, M = lee(f'{D}/{f}', MB); mal = []; vistos = {}; peor = 0
    if N.keys() != M.keys(): mal.append(('nombres', sorted(N.keys() ^ M.keys())[:4]))
    if len(F) != len(G): mal.append(('cuadros', len(F), len(G)))
    pares = [(i, i) for i in range(min(len(F), len(G)))] if not N else []
    for n in N.keys() & M.keys():
        if N[n][0] != M[n][0]: mal.append((n, N[n][0], M[n][0])); continue
        pares += zip(N[n][1], M[n][1])
    for i, j in set(pares):
        a, b = F[i], G[j]
        if a[3:] != b[3:]: mal.append((i, j, a[3:], b[3:])); continue
        x = P[a[0]][a[2]:a[2] + a[4], a[1]:a[1] + a[3]].astype(np.int32); y = Q[b[0]][b[2]:b[2] + b[4], b[1]:b[1] + b[3]].astype(np.int32)
        if not x.size: continue
        e = float(np.abs(x[..., :3] * x[..., 3:] - y[..., :3] * y[..., 3:]).mean() / 255 + np.abs(x[..., 3] - y[..., 3]).mean())   # la compresion cambia un poco segun donde cae el cuadro
        peor = max(peor, e)
        if e > 6: mal.append(('dibujo', i, j, round(e, 1), a[3:5]))
    return f, len(set(pares)), peor, mal
if __name__ == '__main__':
    ha, C, hb, D = sys.argv[1:5]; F = sorted(f for f in os.listdir(C) if f.endswith('.spr') and os.path.isfile(f'{D}/{f}'))[int(sys.argv[6]) if len(sys.argv) > 6 else 0::int(sys.argv[5]) if len(sys.argv) > 5 else 1]
    c = bien = 0; peores = []
    with ProcessPoolExecutor(3, initializer=ini, initargs=(ha, hb)) as ex:
        for f, n, p, mal in ex.map(uno, [(f, C, D) for f in F]):
            c += n; bien += not mal; peores.append((round(p, 2), f))
            if mal: print('CAMBIA', f, len(mal), mal[:3])
    print(bien, 'de', len(F), 'hojas iguales;', c, 'cuadros; mayor diferencia media', sorted(peores)[-3:])
