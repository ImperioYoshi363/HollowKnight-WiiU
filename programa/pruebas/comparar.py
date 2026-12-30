"""Compara dos juegos ya empaquetados (carpetas con datos.idx y dNNN.pak): que archivos faltan, sobran o cambian.  comparar.py <viejo> <nuevo> [cuantos distintos listar]"""
import sys, struct, hashlib, collections, os
def abre(d):
    b = open(f'{d}/datos.idx', 'rb').read(); m, n, t = struct.unpack_from('>4sII', b); assert m == b'HKP1'; nom = b[12 + 16 * n:]; r = {}
    for i in range(n): a, k, p, z = struct.unpack_from('>4I', b, 12 + 16 * i); r[nom[a:nom.index(b'\0', a)].decode()] = (k, p, z)
    return r
def huellas(d, L):
    r = {}; q = collections.defaultdict(list); [q[v[0]].append((v[1], v[2], f)) for f, v in L.items()]
    for k in sorted(q):
        with open(f'{d}/d{k:03d}.pak', 'rb') as h:
            for p, z, f in sorted(q[k]): h.seek(p); r[f] = hashlib.blake2b(h.read(z), digest_size=16).digest()
    return r
if __name__ == '__main__':
    A, B = sys.argv[1:3]; a, b = abre(A), abre(B); print(len(a), 'y', len(b), 'archivos;', sum(v[2] for v in a.values()) // 10**6, 'y', sum(v[2] for v in b.values()) // 10**6, 'MB')
    print('FALTAN', len(a.keys() - b.keys()), sorted(a.keys() - b.keys())[:20]); print('SOBRAN', len(b.keys() - a.keys()), sorted(b.keys() - a.keys())[:20]); x, y = huellas(A, a), huellas(B, b); t = collections.defaultdict(lambda: [0, 0, 0, []])
    for f in sorted(a.keys() & b.keys()):
        c = t[(f.split('/')[0], ('_' + f.split('_')[-1]) if f.startswith('rooms/') and f.endswith('.spr') else os.path.splitext(f)[1])]; c[0] += x[f] == y[f]
        if x[f] != y[f]: c[1] += 1; c[2] += a[f][2] != b[f][2]; c[3].append((abs(a[f][2] - b[f][2]) / max(1, a[f][2]), f, a[f][2], b[f][2]))
    for k, c in sorted(t.items()): print(f'{k[0] + " " + k[1]:28} iguales {c[0]:5}  distintos {c[1]:5}  (de otro tamano {c[2]})', *[f'{f} {p}->{q}' for _, f, p, q in sorted(c[3], reverse=True)[:int(sys.argv[3]) if len(sys.argv) > 3 else 3]], sep='\n      ' if c[3] else '')
