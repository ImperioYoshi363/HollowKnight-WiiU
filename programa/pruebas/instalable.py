"""El instalable (WUP) del motor de verdad, con un juego de mentira de 40 MB y una carpeta que hace de tarjeta.
instalable.py <motor> <carpeta temporal nueva> <juego> <otp.bin de una Wii U> <carpeta con ffmpeg.exe y ffprobe.exe> [preparar: solo el juego de mentira, para ventana_formato.ps1]
No borra nada fuera de la carpeta temporal, que no debe existir."""
import sys, os, json, shutil, subprocess, hashlib, time, struct, random
M, T, J, O, F = [os.path.abspath(x) for x in sys.argv[1:6]]; mal = 0; G = 'Hollow Knight Wii U/wiiu/apps/HollowKnight'; I = 'Hollow Knight Wii U (WUP)/install/HollowKnightWiiU'
if os.path.exists(T): sys.exit(f'{T} ya existe')
W = f'{T}/trabajo ñ'; U = f'{T}/tarjeta'; PY = [f'{M}/python/python.exe', '-s']; clave = open(O, 'rb').read()[0xE0:0xF0]
def ve(ok, q):
    global mal
    mal += not ok; print('bien' if ok else 'MAL ', q, flush=True)
def motor(*a, hasta=None):
    t = time.time(); p = subprocess.Popen([*PY, f'{M}/constructor.py', *a], stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8'); L = []
    for l in p.stdout:
        L.append(json.loads(l))
        if hasta and hasta(L[-1]): p.kill()
    e = p.stderr.read(); c = p.wait(); print(f'     {a[0]}: {time.time() - t:.1f} s', [x for x in L if x['ev'] in ('error', 'terminado', 'copiado', 'pasos')], e[-300:]); return c, L
def lee(p): return open(p, 'rb').read()
def pon(p, b): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b)
def foto(d): return {os.path.relpath(os.path.join(x, f), d).replace('\\', '/'): hashlib.sha1(lee(os.path.join(x, f))).hexdigest() for x, _, fs in os.walk(d) for f in fs}
def revisa(d, titulo=True): r = subprocess.run([*PY, f'{M}/herramientas/wup/wup_ver.py', d, O], capture_output=True, encoding='utf-8'); return r.returncode == 0 and 'TODO BIEN' in r.stdout
# un juego ya terminado: tres paquetes que cuadran con su indice, y un .wuhb de verdad hecho con este programa
sys.path.insert(0, M); import constructor as C; sys.path.insert(0, f'{M}/hk3ds/tools')
r = random.Random(5); tam = [15_000_000, 64, 25_000_001]; [pon(f'{W}/{G}/datos/d{k:03d}.pak', r.randbytes(n)) for k, n in enumerate(tam)]; nom = b'a\0b\0c\0'
pon(f'{W}/{G}/datos/datos.idx', struct.pack('>4sII', b'HKP1', 3, len(nom)) + b''.join(struct.pack('>4I', 2 * k, k, 0, n) for k, n in enumerate(tam)) + nom)
C.TR = W.replace('\\', '/'); os.makedirs(f'{W}/work/p'); C.portada(J, f'{W}/work/p'); C.montar_wuhb(f'{W}/work/p', f'{W}/{G}/hollowknight.wuhb'); ya = {'conversor': C.CONVERSOR, 'archivos': 6001, 'bytes': 1}; json.dump(ya, open(f'{W}/terminado.json', 'w'))
for f in ('ffmpeg.exe', 'ffprobe.exe'): os.makedirs(f'{W}/herramientas/ffmpeg/bin', exist_ok=True); shutil.copyfile(f'{F}/{f}', f'{W}/herramientas/ffmpeg/bin/{f}')
if 'preparar' in sys.argv: sys.exit()
antes = foto(f'{W}/{G}'); A = ['crear', '--juego', J, '--trabajo', W]; AW = [*A, '--formato', 'wup', '--otp']

c, L = motor(*AW, f'{T}/no esta.bin'); ve(c == 1 and L[-1]['codigo'] == 'otp_falta', 'sin otp.bin: lo dice')
pon(f'{T}/otro.bin', r.randbytes(1024)); c, L = motor(*AW, f'{T}/otro.bin'); ve(c == 1 and L[-1]['codigo'] == 'otp_mal' and not os.path.exists(f'{W}/{I}'), 'otro archivo de 1024 bytes: lo dice y no hace nada')
c, L = motor(*A); ve(c == 0 and L[-1]['ev'] == 'terminado' and not os.path.exists(f'{W}/{I}'), 'con .wuhb: como siempre')
c, L = motor(*AW, O); p = [x['p'] for x in L if x['ev'] == 'total']; ve(c == 0 and L[-1]['carpeta'].endswith('HollowKnightWiiU') and p == sorted(p) and p[-1] == 1 and [x for x in L if x['ev'] == 'pasos'][0]['pasos'] == ['instalable'], 'hace el instalable, y solo eso')
ve(revisa(f'{W}/{I}') and foto(f'{W}/{G}') == antes, '  esta bien, y el .wuhb y los paquetes siguen igual'); uno = foto(f'{W}/{I}'); print('     ', len(uno), 'archivos')
ve(not [x for x, _, fs in os.walk(W) for f in fs if not f.endswith('.exe') and clave in lee(os.path.join(x, f))] and clave.hex() not in open(f'{W}/registro.txt', encoding='utf-8').read().lower(), '  la clave de la consola no queda en ningun archivo')
ve(not os.path.exists(f'{W}/work/instalable'), '  no deja restos')
t = os.stat(f'{W}/{I}/title.tmd').st_mtime_ns; c, L = motor(*AW, O); ve(c == 0 and os.stat(f'{W}/{I}/title.tmd').st_mtime_ns == t, 'otra vez: no lo repite')

S = ['sd', '--trabajo', W, '--unidad', U]; SW = [*S, '--formato', 'wup']; pon(f'{U}/wiiu/apps/HollowKnight/save1.dat', b'mia'); pon(f'{U}/install/Otro/title.tmd', b'otro'); pon(f'{U}/install/HollowKnightWiiU/0000000f.app', b'de una version con mas'); pon(f'{U}/install/HollowKnightWiiU/nota.txt', b'mia')
D = f'{U}/install/HollowKnightWiiU'; igual = lambda: {k: v for k, v in foto(D).items() if k != 'nota.txt'} == uno
c, L = motor(*SW); ve(c == 0 and igual() and revisa(D), 'copia a install, comprobado'); ve(lee(f'{U}/wiiu/apps/HollowKnight/save1.dat') == b'mia' and lee(f'{U}/install/Otro/title.tmd') == b'otro' and lee(f'{D}/nota.txt') == b'mia', '  partidas y otros instalables, sin tocar')
c, L = motor(*SW); ve(c == 0 and L[-1]['mb'] == 0, 'otra vez: nada que copiar')
b = bytearray(lee(f'{D}/00000008.app')); b[3_000_000] ^= 1; pon(f'{D}/00000008.app', bytes(b)); c, L = motor(*SW); ve(c == 0 and igual() and L[-1]['mb'] < 45, 'un byte cambiado en la tarjeta: lo arregla')
c, L = motor(*SW[:-2]); ve(c == 0 and lee(f'{U}/wiiu/apps/HollowKnight/save1.dat') == b'mia' and {k: v for k, v in foto(f'{U}/wiiu/apps/HollowKnight').items() if k != 'save1.dat'} == antes, 'la copia normal sigue igual')
for f in ('title.tmd', 'title.tik'): os.remove(f'{D}/{f}')
pon(f'{D}/title.tik.nuevo', b'a medias'); c, L = motor(*SW); ve(c == 0 and igual(), 'copia cortada: la completa')

j = json.load(open(f'{W}/instalable.json')); j['rpx'] = '0' * 40; json.dump(j, open(f'{W}/instalable.json', 'w')); c, L = motor(*AW, O, hasta=lambda x: x['ev'] == 'avance' and x['p'] > .3); ve(not os.path.exists(f'{W}/{I}/title.tmd'), 'de otra version, y cortado a medias: no queda uno que parezca entero')
c, L = motor('limpiar', '--trabajo', W); ve(c == 0 and sorted(os.listdir(W)) == sorted(['Hollow Knight Wii U', 'Hollow Knight Wii U (WUP)', 'portada', 'registro.txt', 'terminado.json']), 'limpiar deja lo terminado')
c, L = motor('crear', '--juego', '', '--trabajo', W, '--formato', 'wup', '--otp', O); ve(c == 0 and foto(f'{W}/{I}') == uno, 'despues de limpiar, sin el juego ni descargas: sale identico')
C.libre = lambda p: 1e6
try: C.hacer_instalable(clave); ve(False, 'sin espacio')
except C.Fallo as e: ve(e.codigo == 'disco', 'sin espacio: lo dice')
print('FALLOS', mal)
