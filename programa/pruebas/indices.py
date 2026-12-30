"""El paso de los indices en paralelo (constructor.indices) contra los que hizo build.step_index en una extraccion ya convertida.  indices.py <motor> <trabajo ya hecho> <carpeta nueva>"""
import sys, os, pickle, time, _winapi
M, V, T = [os.path.abspath(x).replace('\\', '/') for x in sys.argv[1:4]]; assert not os.path.exists(T); os.makedirs(T + '/hkdata'); [os.makedirs(f'{T}/work/{x}') for x in ('logs', 'done')]
[_winapi.CreateJunction(f'{V}/hkdata/{x}'.replace('/', '\\'), f'{T}/hkdata/{x}'.replace('/', '\\')) for x in ('ex', 'hs')]; sys.argv = ['x']; sys.path.insert(0, M); sys.path.insert(0, M + '/hk3ds/tools')
import constructor as K
K.TR = T; K.N = 3; K.M = K.Marcha(); K.suave(); K.preparar_build(None); t = time.time(); ok = K.indices(open(T + '/work/logs/index.log', 'w')); K.B.close_workers(); print('salio', ok, f'{time.time() - t:.0f} s'); mal = 0
def igual(a, b):
    if isinstance(a, dict): return list(a) == list(b) and all(igual(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)): return len(a) == len(b) and all(map(igual, a, b))
    if isinstance(a, str): return a.replace('\\', '/').replace(V, T) == b.replace('\\', '/')
    return bool((a == b).all()) if hasattr(a, 'shape') else a == b
nor = lambda x: {k.replace('\\', '/').replace(V, T): v for k, v in x.items()} if isinstance(x, dict) else x
for f in sorted(os.listdir(V + '/hkdata')):
    if f.endswith('.pkl'):
        r = os.path.isfile(f'{T}/hkdata/{f}') and igual(nor(pickle.load(open(f'{V}/hkdata/{f}', 'rb'))), nor(pickle.load(open(f'{T}/hkdata/{f}', 'rb')))); mal += not r; print('BIEN ' if r else 'MAL  ', f)
[os.rmdir(f'{T}/hkdata/{x}') for x in ('ex', 'hs')]; print('FALLOS:', mal)          # los enlaces, no lo que hay detras
