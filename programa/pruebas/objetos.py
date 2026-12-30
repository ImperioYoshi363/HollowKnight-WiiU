"""Compara los <Sala>.obj de dos conversiones sin contar los identificadores que AssetRipper inventa en cada extraccion: los cambia
por el nombre de su archivo.  objetos.py <hkdata viejo> <rooms viejo> <hkdata nuevo> <rooms nuevo> [cada cuantas salas]"""
import sys, os, re, json, zlib, glob, collections, pickle
from concurrent.futures import ProcessPoolExecutor
HEX = re.compile(r'^[0-9a-f]{32}$'); CORTO = re.compile(r'^((?:tk|sp):)?([0-9a-f]{12}|[0-9a-f]{8})(?=:|$)')
def mapa(hk):
    m = {}
    for p in glob.glob(f'{hk}/meta_*.pkl'):
        for g, f in pickle.load(open(p, 'rb')).items():
            m[g] = re.sub(r'.*?/ex/', '', f.replace('\\', '/'))
    for g in list(m): m[g[:8]] = m[g[:12]] = m[g]
    return m
def canon(x, m):
    if isinstance(x, str):
        if HEX.match(x): return m.get(x, 'guid?')           # guid? = de un tipo que los conversores no usan (vibracion...)
        return CORTO.sub(lambda q: (q.group(1) or '') + m.get(q.group(2), q.group(2)), x)
    if isinstance(x, list): return [canon(v, m) for v in x]
    if isinstance(x, dict): return {canon(k, m): canon(v, m) for k, v in x.items()}
    return x
def lee(p, m):
    b = open(p, 'rb').read(); t = canon(json.loads(zlib.decompress(b[8:]) if b[:4] == b'HKZ1' else b), m)
    if isinstance(t.get('sprites'), list): t['sprites'] = sorted(map(str, t['sprites']))
    return t
def dif(x, y, p, out):
    if type(x) != type(y): out.append((p, str(x)[:90], str(y)[:90]))
    elif isinstance(x, dict):
        for k in x.keys() | y.keys():
            if k in x and k in y: dif(x[k], y[k], f'{p}.{k}', out)
            else: out.append((f'{p}.{k}', 'solo ' + ('viejo' if k in x else 'nuevo'), ''))
    elif isinstance(x, list):
        if len(x) != len(y): out.append((p, f'{len(x)} elementos', f'{len(y)}'))
        for i, (a, b) in enumerate(zip(x, y)): dif(a, b, f'{p}[{i}]', out)
    elif x != y: out.append((p, str(x)[:90], str(y)[:90]))
def ini(a, b): global MA, MB; MA, MB = mapa(a), mapa(b)
def uno(q):
    f, A, B = q; out = []; dif(lee(f'{A}/{f}', MA), lee(f'{B}/{f}', MB), '', out); return f, out
if __name__ == '__main__':
    ha, A, hb, B = sys.argv[1:5]; F = sorted(f for f in os.listdir(A) if f.endswith('.obj') and os.path.isfile(f'{B}/{f}'))[::int(sys.argv[5]) if len(sys.argv) > 5 else 1]
    n = collections.Counter(); ej = []; bien = 0
    with ProcessPoolExecutor(3, initializer=ini, initargs=(ha, hb)) as ex:
        for f, o in ex.map(uno, [(f, A, B) for f in F], chunksize=8):
            bien += not o
            for e in o: n[re.sub(r'\[\d+\]', '[]', e[0])[-60:]] += 1
            if o and len(ej) < 12: ej.append((f, len(o), o[:4]))
    print(bien, 'de', len(F), 'iguales'); print(n.most_common(10)); [print(' ', e) for e in ej]
