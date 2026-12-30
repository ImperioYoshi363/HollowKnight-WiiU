"""Compara dos carpetas de datos sin empaquetar: que falta, sobra o cambia, por tipo.  carpetas.py <vieja> <nueva> [subcarpeta]"""
import sys, os, hashlib, collections
from concurrent.futures import ThreadPoolExecutor
A, B = sys.argv[1:3]; sub = sys.argv[3] if len(sys.argv) > 3 else ''
def lista(r): return {os.path.relpath(os.path.join(d, f), r).replace('\\', '/'): os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(os.path.join(r, sub)) for f in fs}
def h(p):
    x = hashlib.blake2b(digest_size=16)
    with open(p, 'rb') as f:
        while b := f.read(1 << 20): x.update(b)
    return x.digest()
a, b = lista(A), lista(B); print(len(a), 'y', len(b), 'archivos'); print('FALTAN', len(a.keys() - b.keys()), sorted(a.keys() - b.keys())[:12]); print('SOBRAN', len(b.keys() - a.keys()), sorted(b.keys() - a.keys())[:12])
def uno(f): return f, a[f] == b[f] and h(f'{A}/{f}') == h(f'{B}/{f}')
t = collections.defaultdict(lambda: [0, 0, 0, []])
with ThreadPoolExecutor(3) as ex:
    for f, ok in ex.map(uno, sorted(a.keys() & b.keys())):
        c = t[(f.split('/')[0], '_objs.spr' if f.endswith('_objs.spr') else os.path.splitext(f)[1])]; c[0] += ok; c[1] += not ok; c[2] += a[f] != b[f]
        if not ok: c[3].append(f'{f} {a[f]}->{b[f]}')
for k, c in sorted(t.items()): print(f'{k[0]} {k[1]}: iguales {c[0]}, distintos {c[1]} (de otro tamano {c[2]})', c[3][:6] or '')
