"""La copia a la SD y la limpieza de constructor.py, con un juego de mentira de 60 MB y una carpeta que hace de tarjeta.  python sd.py <motor> <carpeta de trabajo>"""
import sys, os, json, subprocess, shutil, random, struct
M, T = map(os.path.abspath, sys.argv[1:3]); mal = 0; U = f'{T}/tarjeta'; C = f'{T}/w/Hollow Knight Wii U/wiiu/apps/HollowKnight'; A = f'{U}/wiiu/apps/HollowKnight'
shutil.rmtree(T, ignore_errors=True); [os.makedirs(x) for x in (f'{C}/datos', f'{T}/w/work', f'{T}/w/hkdata/ex', f'{A}/datos', f'{U}/wiiu/apps/Otra')]
def di(q, ok): global mal; mal += not ok; print('BIEN ' if ok else 'MAL  ', q)
def corre(*a):
    r = subprocess.run([f'{M}/python/python.exe', '-s', f'{M}/constructor.py', *a], capture_output=True, text=True, encoding='utf-8'); return r.returncode, [json.loads(l) for l in r.stdout.splitlines()], r.stderr
def lee(p): return open(p, 'rb').read()
def pon(p, b): open(p, 'wb').write(b)
def wuhb(relleno):          # con el programa de la consola de este motor: no hay nada que actualizar
    x = lee(f'{M}/consola/hollowknight.rpx'); e = struct.pack('>IIQQII', 0, 0, 0, len(x), 0, 8) + b'root.rpx'; return b'WUHB' + bytes(52) + struct.pack('>3Q', 80, len(e), 80 + len(e)) + e + x + relleno
def juego(s, n):
    r = random.Random(s); [os.remove(f'{C}/datos/{f}') for f in os.listdir(f'{C}/datos')]
    for i in range(n): pon(f'{C}/datos/d{i:03d}.pak', r.randbytes(9_000_001 + i * 777))
    pon(f'{C}/datos/datos.idx', r.randbytes(5000)); pon(f'{C}/hollowknight.wuhb', wuhb(r.randbytes(2_000_000)))
def igual(): return sorted(os.listdir(f'{A}/datos')) == sorted(os.listdir(f'{C}/datos')) and all(lee(f'{A}/datos/{f}') == lee(f'{C}/datos/{f}') for f in os.listdir(f'{C}/datos')) and lee(f'{A}/hollowknight.wuhb') == lee(f'{C}/hollowknight.wuhb')
S = ['sd', '--trabajo', f'{T}/w', '--unidad', U]
juego(1, 6); c, L, e = corre(*S); di('sin terminar: no copia', c == 1 and L[-1].get('codigo') == 'sin_terminar')
json.dump({}, open(f'{T}/w/terminado.json', 'w')); pon(f'{A}/partida1.dat', b'mia'); pon(f'{A}/ajustes.cfg', b'mios'); pon(f'{A}/datos/nota.txt', b'del usuario'); pon(f'{U}/wiiu/apps/Otra/x', b'x')
c, L, e = corre(*S); os.remove(f'{A}/datos/nota.txt') if os.path.isfile(f'{A}/datos/nota.txt') else di('un archivo ajeno en datos se respeta', False); di('primera copia', c == 0 and L[-1]['ev'] == 'copiado' and igual()); di('  va avisando', any(x['ev'] == 'copia' and x['p'] > .5 for x in L)); print('  ', L[-1], e[-300:])
c, L, e = corre(*S); di('otra vez: no copia nada', c == 0 and L[-1]['mb'] == 0 and igual() and any(x.get('que') == 'comparar' for x in L))
b = bytearray(lee(f'{A}/datos/d002.pak')); b[4_000_000] ^= 1; pon(f'{A}/datos/d002.pak', bytes(b)); c, L, e = corre(*S); di('un byte cambiado en la tarjeta: lo arregla', c == 0 and 8 < L[-1]['mb'] < 11 and igual())
os.remove(f'{A}/datos/datos.idx'); os.remove(f'{A}/datos/d004.pak'); pon(f'{A}/datos/d005.pak.nuevo', b'a medias'); c, L, e = corre(*S); di('copia cortada: solo lo que falta', c == 0 and 8 < L[-1]['mb'] < 11 and igual())
juego(2, 4); c, L, e = corre(*S); di('version nueva con menos paquetes', c == 0 and igual() and L[-1]['mb'] > 35)
di('partidas, ajustes y otras apps intactas', lee(f'{A}/partida1.dat') == b'mia' and lee(f'{A}/ajustes.cfg') == b'mios' and lee(f'{U}/wiiu/apps/Otra/x') == b'x')
c, L, e = corre('sd', '--trabajo', f'{T}/w', '--unidad', f'{T}/no esta'); di('sin tarjeta', c == 1 and L[-1]['codigo'] == 'sin_sd' and not os.path.exists(f'{T}/no esta'))
os.chmod(f'{T}/w/hkdata', 0o444); pon(f'{T}/w/hkdata/ex/a.txt', b'a'); os.chmod(f'{T}/w/hkdata/ex/a.txt', 0o444)
c, L, e = corre('limpiar', '--trabajo', f'{T}/w'); di('limpiar deja solo el juego', c == 0 and sorted(os.listdir(f'{T}/w')) == ['Hollow Knight Wii U', 'registro.txt', 'terminado.json']); print('  ', L, e[-300:])
c, L, e = corre(*S); di('y se puede copiar despues', c == 0 and igual())
print('FALLOS:', mal)
