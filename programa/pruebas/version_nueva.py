"""Un juego hecho con una version anterior, puesto al dia con el motor de verdad, sin convertir.
version_nueva.py <motor> <carpeta de un juego terminado con otra version (no se toca)> <carpeta temporal nueva> <juego> [.wuhb con el que comparar]
No borra nada: todo lo escribe en la carpeta temporal, que no debe existir."""
import sys, os, json, shutil, subprocess, hashlib, time
M, V, T, J = [os.path.abspath(x) for x in sys.argv[1:5]]; G = 'wiiu/apps/HollowKnight'; PC = f'Hollow Knight Wii U/{G}'; mal = 0
if os.path.exists(T): sys.exit(f'{T} ya existe')
sys.path.insert(0, M); import constructor as C
def ve(ok, q):
    global mal
    mal += not ok; print('bien' if ok else 'MAL ', q, flush=True)
def motor(*a):
    t = time.time(); r = subprocess.run([f'{M}/python/python.exe', '-s', f'{M}/constructor.py', *a], capture_output=True, encoding='utf-8'); L = [json.loads(l) for l in r.stdout.splitlines()]
    print(f'     {a[0]}: {time.time() - t:.1f} s', [x for x in L if x['ev'] not in ('copia', 'total', 'avance', 'paso')], r.stderr[-300:]); return r.returncode, L
def suma(p): return hashlib.sha1(open(p, 'rb').read()).hexdigest()
def foto(d): return {os.path.relpath(os.path.join(x, f), d): (os.stat(os.path.join(x, f)).st_size, os.stat(os.path.join(x, f)).st_mtime_ns, os.stat(os.path.join(x, f)).st_ino) for x, _, fs in os.walk(d) for f in fs}
def juego(d):             # los paquetes, enlazados (mismo disco): ocupan una sola vez
    os.makedirs(f'{d}/datos'); [os.link(f'{V}/{PC}/datos/{f}', f'{d}/datos/{f}') for f in os.listdir(f'{V}/{PC}/datos')]; shutil.copyfile(f'{V}/{PC}/hollowknight.wuhb', f'{d}/hollowknight.wuhb')
rpx = open(f'{M}/consola/hollowknight.rpx', 'rb').read(); viejo = C.dentro_wuhb(f'{V}/{PC}/hollowknight.wuhb'); ve(viejo['root.rpx'] != rpx, 'el de partida es de otra version')
def al_dia(w): n = C.dentro_wuhb(w); return n['root.rpx'] == rpx and {k: v for k, v in n.items() if k != 'root.rpx'} == {k: v for k, v in viejo.items() if k != 'root.rpx'}
P = f'{T}/ya limpio ñ'; S = f'{T}/tarjeta'; juego(f'{P}/{PC}'); juego(f'{S}/{G}'); shutil.copyfile(f'{V}/terminado.json', f'{P}/terminado.json')
for f in ('save1.dat', 'settings.txt', 'log.txt'): open(f'{S}/{G}/{f}', 'w').write('mio ' + f)
orig = suma(f'{V}/{PC}/hollowknight.wuhb'); a, b = foto(f'{P}/{PC}/datos'), foto(f'{S}/{G}'); b.pop('hollowknight.wuhb')
def volver_atras(*d): [shutil.copyfile(f'{V}/{PC}/hollowknight.wuhb', f'{x}/hollowknight.wuhb') for x in d]

c, L = motor('actualizar', '--trabajo', P, '--unidad', S); ve(c == 0 and L[-1]['cambio'] == ['pc', 'sd'], 'actualiza el PC y la tarjeta, sin el juego')
ve(al_dia(f'{P}/{PC}/hollowknight.wuhb') and al_dia(f'{S}/{G}/hollowknight.wuhb'), 'programa nuevo; nombre, icono y pantallas, los de antes')
d = foto(f'{S}/{G}'); d.pop('hollowknight.wuhb'); ve(foto(f'{P}/{PC}/datos') == a and d == b, 'paquetes, partidas y ajustes sin tocar')
if len(sys.argv) > 5: ve(C.dentro_wuhb(sys.argv[5]) == C.dentro_wuhb(f'{S}/{G}/hollowknight.wuhb'), 'igual que el que se puso en la SD para la consola')
c, L = motor('actualizar', '--trabajo', P, '--unidad', S); ve(c == 0 and L[-1]['cambio'] == [], 'otra vez: no hace nada')
volver_atras(f'{S}/{G}'); c, L = motor('actualizar', '--unidad', S); ve(c == 0 and L[-1]['cambio'] == ['sd'] and al_dia(f'{S}/{G}/hollowknight.wuhb'), 'solo la tarjeta')
volver_atras(f'{P}/{PC}'); c, L = motor('crear', '--juego', J, '--trabajo', P)
ve(c == 0 and L[-1]['ev'] == 'terminado' and al_dia(f'{P}/{PC}/hollowknight.wuhb') and os.path.isfile(f'{P}/terminado.json') and not os.path.isdir(f'{P}/programa') and foto(f'{P}/{PC}/datos') == a, 'crear, con el juego ya terminado: no convierte ni borra')
volver_atras(f'{P}/{PC}', f'{S}/{G}'); c, L = motor('sd', '--trabajo', P, '--unidad', S)
ve(c == 0 and al_dia(f'{S}/{G}/hollowknight.wuhb') and L[-1]['mb'] < 10 and L[-1]['sin_tocar'] == 3, 'copiar a la SD sin haber actualizado: lleva el nuevo, y nada mas')
open(f'{S}/{G}/hollowknight.wuhb', 'wb').write(b'roto'); c, L = motor('actualizar', '--unidad', S)
ve(c == 1 and L[-1]['codigo'] == 'final' and open(f'{S}/{G}/hollowknight.wuhb', 'rb').read() == b'roto', 'sin imagenes ni juego: lo dice y no lo toca')
c, L = motor('actualizar', '--unidad', S, '--juego', J); ve(c == 0 and al_dia(f'{S}/{G}/hollowknight.wuhb'), '  con el juego, las hace otra vez')
os.rename(f'{S}/{G}/datos/datos.idx', f'{S}/{G}/datos/apartado.idx'); c, L = motor('actualizar', '--unidad', S); ve(c == 1 and L[-1]['codigo'] == 'sin_sd', 'tarjeta a medias: no')
C.TR = P.replace('\\', '/'); ve(C.terminado() is not None, 'los paquetes cuadran con su indice')
os.rename(f'{P}/{PC}/datos/d000.pak', f'{P}/{PC}/datos/apartado.pak'); ve(C.terminado() is None, 'si falta un paquete, no cuenta como terminado')
ve(suma(f'{V}/{PC}/hollowknight.wuhb') == orig and len(os.listdir(f'{V}/{PC}/datos')) == len(a), 'el de partida sigue igual')
ve(not [f for x in (P, S) for _, _, fs in os.walk(x) for f in fs if f.endswith('.nuevo')], 'no deja restos')
print('FALLOS', mal)
