#!/usr/bin/env python3
"""Hace Hollow Knight para Wii U con la copia del juego de quien lo usa. La ventana (ventana/App.cs) lo maneja y lee sus avisos.

  constructor.py buscar                                     donde esta el juego, donde trabajar y cuantas salas a la vez
  constructor.py crear --juego DIR --trabajo DIR [--formato wup --otp otp.bin] [--a-la-vez N] [--salas LISTA]
                                                            con --formato wup hace ademas el instalable; si el juego ya esta hecho, solo eso
  constructor.py actualizar [--trabajo DIR] [--unidad I:\\] [--juego DIR]     pone el programa de la consola de esta version en un juego ya
                                                            hecho, en el PC y en la SD, sin convertir nada (las partidas no se tocan)
  constructor.py sd --trabajo DIR --unidad I:\\ [--formato wup]     lo copia a la SD (partidas y ajustes no se tocan) y lo relee
  constructor.py limpiar --trabajo DIR                      borra lo intermedio y deja el juego terminado

Cada aviso es una linea JSON en la salida. Todo lo que hace queda en <trabajo>/registro.txt. Si se corta (o se cierra la
ventana), otra vez el mismo comando sigue donde iba: cada paso y cada sala terminados dejan su marca en <trabajo>/work/done.
La conversion es la de HK3DS (hk3ds/tools, MIT); lo de 720p, los videos y los paquetes estan en herramientas/."""
import sys, os
for v in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP'): os.environ.pop(v, None)
os.environ['PYTHONNOUSERSITE'] = '1'; os.environ['PYTHONUTF8'] = '1'
import site
sys.path[:] = [p for p in sys.path if p != site.getusersitepackages()]      # nada de lo que haya instalado en Windows
import json, time, shutil, struct, gzip, io, threading, subprocess, hashlib, zipfile, zlib, re, ctypes, traceback, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = False
AQUI = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/')
CONVERSOR = 1                # sube cuando cambia lo que sale de la conversion: lo hecho con otra se rehace (la extraccion no)
AR_VERSION = '2.0.0'
AR_URL = f'https://github.com/AssetRipper/AssetRipper/releases/download/{AR_VERSION}/AssetRipper_win_x64.zip'
AR_SHA = '58bb4c6a78507d77ea115db236ae7286b097979fba7f77aa247c16a471499fff'       # de AssetRipper.GUI.Free.exe
FF_URLS = ('https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip',
           'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip')
HACEN_FALTA_GB, INSTALABLE_GB = 25, 6       # lo segundo, ademas, si se hace el instalable
# lo que pesa cada paso en el total: segundos en el PC donde se hizo (Ryzen 5 5600X, 7 a la vez); juego y videos van a la vez que decorados
PASOS = [('herramientas', 60), ('extraer', 560), ('indices', 380), ('objetos', 900), ('salas', 400), ('empacar', 700),
         ('juego', 300), ('decorados', 1560), ('dibujos', 240), ('videos', 100), ('final', 30)]       # y ('instalable', 60), si se pide
k32 = ctypes.windll.kernel32


# ---------------------------------------------------------------- avisos y registro
class Fallo(Exception):
    def __init__(self, codigo, detalle='', **mas): super().__init__(codigo); self.codigo, self.detalle, self.mas = codigo, detalle, mas


_cer = threading.RLock(); REG = None
def avisar(**k):
    with _cer: sys.stdout.write(json.dumps(k, ensure_ascii=False) + '\n'); sys.stdout.flush()
def anotar(*a):
    s = ' '.join(str(x) for x in a).rstrip()
    if REG and s:
        with _cer: REG.write(time.strftime('%H:%M:%S ') + s + '\n'); REG.flush()


class Marcha:
    """cuanto va de todo y cuanto falta: cada paso cuenta segun lo que tardo en el PC de pruebas, y el ritmo sale de lo ya hecho"""
    def __init__(self): self.f = {p: 0.0 for p, _ in PASOS}; self.antes = {p: 0.0 for p, _ in PASOS}; self.t0 = time.time(); self.ult = 0; self.vivos = {}; avisar(ev='pasos', pasos=[p for p, _ in PASOS])
    def ya(self, p): self.f[p] = self.antes[p] = 1.0; avisar(ev='paso', paso=p, estado='listo', antes=True); self.total(True)
    def empieza(self, p, desde=0.0):
        self.antes[p] = self.f[p] = desde; self.vivos[p] = time.time(); anotar(f'== {p}'); avisar(ev='paso', paso=p, estado='empieza')
    def listo(self, p):
        self.f[p] = 1.0; s = time.time() - self.vivos.pop(p, time.time()); anotar(f'== {p}: listo en {s:.0f} s'); avisar(ev='paso', paso=p, estado='listo', seg=round(s)); self.total(True)
    def va(self, p, fr, **k):
        self.f[p] = max(self.f[p], min(1.0, fr)); avisar(ev='avance', paso=p, p=round(self.f[p], 4), **k); self.total()
    def total(self, ya=False):
        t = time.time()
        if not ya and t - self.ult < 1: return
        self.ult = t; T = sum(w for _, w in PASOS); h = sum(w * self.f[p] for p, w in PASOS); n = sum(w * (self.f[p] - self.antes[p]) for p, w in PASOS)
        falta = None
        if n > min(90, .1 * T): falta = round((T - h) * (t - self.t0) / n)
        avisar(ev='total', p=round(h / T, 4), falta=falta)
M = None


# ---------------------------------------------------------------- el PC
def gb(n): return n / 1e9
def libre(p):
    p = os.path.abspath(p)
    while not os.path.exists(p):
        q = os.path.dirname(p)
        if q == p: return 0
        p = q
    try: return shutil.disk_usage(p).free
    except OSError: return 0


def memoria():
    class MS(ctypes.Structure):
        _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('total', 'avail', 'a', 'b', 'c', 'd', 'e')]
    m = MS(); m.len = ctypes.sizeof(MS); k32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.total, min(m.avail, m.b)       # la que hay, y la que se puede pedir ahora


class Turno:
    """no empieza otra sala si al PC le queda poca memoria (cada una pide 1 o 2 GB en sus primeros segundos): espera a que termine alguna"""
    _c = threading.Lock(); van = 0; ult = 0.0; espera = 0.0
    def __enter__(self):
        t0 = time.time()
        while True:
            with Turno._c:
                m = gb(memoria()[1]); t = time.time()
                if not Turno.van or m > 6 or (m > 2.5 and t - Turno.ult > 4): Turno.van += 1; Turno.ult = t; Turno.espera += t - t0; return
            time.sleep(1)
    def __exit__(self, *a):
        with Turno._c: Turno.van -= 1


def cuantas():
    """salas a la vez: unos 2 GB cada una, y algo libre para Windows"""
    n = os.cpu_count() or 2; r = int((gb(memoria()[0]) - 3) // 2); return max(1, min(n - 1, r, 8))


def suave():
    """sin estorbar a lo demas del PC y sin que se suspenda mientras trabaja"""
    k32.GetCurrentProcess.restype = ctypes.c_void_p; k32.SetPriorityClass(ctypes.c_void_p(k32.GetCurrentProcess()), 0x4000)
    k32.SetThreadExecutionState(0x80000001); k32.SetErrorMode(0x8001)


def borrar(p):
    def mal(fn, q, e):
        try: os.chmod(q, 0o666); fn(q)
        except OSError: raise Fallo('no_borra', str(q))
    if os.path.isdir(p): shutil.rmtree(p, onexc=mal)
    elif os.path.lexists(p): os.remove(p)


def suma(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- herramientas que se bajan de sus paginas
def bajar(urls, dest, que, desde, hasta):
    err = ''
    for url in urls:
        for intento in range(3):
            if intento: time.sleep(4 * intento)
            try:
                anotar('bajando', url)
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'HollowKnight-WiiU-Setup'}), timeout=60) as r, open(dest + '.part', 'wb') as f:
                    tot = int(r.headers.get('Content-Length') or 0); n = 0; u = 0
                    while b := r.read(1 << 18):
                        f.write(b); n += len(b)
                        if time.time() - u > .4: u = time.time(); M.va('herramientas', desde + (hasta - desde) * (n / tot if tot else .5), que=que, mb=round(n / 1e6), de=round(tot / 1e6))
                if tot and n != tot: raise OSError(f'llegaron {n} de {tot} bytes')
                with zipfile.ZipFile(dest + '.part') as z:
                    if z.testzip(): raise OSError('el archivo llego danado')
                os.replace(dest + '.part', dest); return
            except Exception as e:
                err = f'{url}: {e}'; anotar('  no se pudo:', err)
                if getattr(e, 'code', 0) in (403, 404): break
    raise Fallo('descarga', err, que=que)


def asset_ripper():
    d = f'{TR}/herramientas/AssetRipper'; exe = f'{d}/AssetRipper.GUI.Free.exe'
    if not os.path.isfile(exe):
        borrar(d); os.makedirs(d); z = f'{TR}/herramientas/AssetRipper.zip'; bajar([AR_URL], z, 'AssetRipper', 0, .5)
        with zipfile.ZipFile(z) as f: f.extractall(d)
        os.remove(z)
        if not os.path.isfile(exe): raise Fallo('descarga', 'el paquete no trae AssetRipper.GUI.Free.exe', que='AssetRipper')
    if suma(exe) != AR_SHA:
        borrar(d); raise Fallo('descarga', 'AssetRipper.GUI.Free.exe no es el que se espera', que='AssetRipper')
    return exe


def sirve_ffmpeg(d):
    try: s = subprocess.run([f'{d}/ffmpeg.exe', '-hide_banner', '-encoders'], capture_output=True, text=True, timeout=60, creationflags=0x08000000).stdout
    except (OSError, subprocess.TimeoutExpired): return False
    return 'libvorbis' in s and 'libx264' in s and os.path.isfile(f'{d}/ffprobe.exe')


def ffmpeg():
    d = f'{TR}/herramientas/ffmpeg/bin'
    if sirve_ffmpeg(d): return d
    borrar(d); os.makedirs(d); z = f'{TR}/herramientas/ffmpeg.zip'; bajar(FF_URLS, z, 'ffmpeg', .5, 1)
    with zipfile.ZipFile(z) as f:
        for n in f.namelist():
            b = n.rsplit('/', 1)[-1].lower()
            if b in ('ffmpeg.exe', 'ffprobe.exe'):
                with f.open(n) as s, open(f'{d}/{b}', 'wb') as t: shutil.copyfileobj(s, t)
    os.remove(z)
    if not sirve_ffmpeg(d): raise Fallo('descarga', 'este ffmpeg no trae libvorbis y libx264', que='ffmpeg')
    return d


# ---------------------------------------------------------------- extraer el juego (AssetRipper, con hk3ds_setup.export_game)
PARTES = ('ex/Scenes', 'ex/GameObject', 'ex/MonoBehaviour', 'ex/Texture2D', 'ex/Sprite', 'ex/AudioClip', 'ex/Font', 'ex/Resources/languages', 'ex/VideoClip', 'hs/Texture2D', 'Assembly-CSharp')
def firma(juego):
    import hk3ds_setup as S
    d = S.data_folder(juego); return suma(f'{d}/globalgamemanagers')[:16] if d and os.path.isfile(f'{d}/globalgamemanagers') else ''


def extraido(juego):
    p = f'{TR}/hkdata/hk3ds_export.json'
    if not os.path.isfile(p) or [x for x in PARTES if not os.path.isdir(f'{TR}/hkdata/{x}')]: return False
    try: return json.load(open(p, encoding='utf-8')).get('firma') == firma(juego)
    except (OSError, ValueError): return False


def extraer(juego, exe):
    import hk3ds_setup as S
    trozos = [('leer', 0, .08, 35), ('proyecto', .08, .55, 270), ('texturas', .55, .97, 260)]; cual = iter(trozos)
    def reloj(que, fn):
        n, a, b, T = next(cual); t0 = time.time(); fin = threading.Event(); mal = []
        def f():
            try: fn()
            except BaseException as e: mal.append(e)
            fin.set()
        h = threading.Thread(target=f, daemon=True); h.start()
        while not fin.wait(1): x = (time.time() - t0) / T; M.va('extraer', a + (b - a) * (1 - 2.718 ** (-1.6 * x)), que=n)      # AssetRipper no dice cuanto lleva
        anotar(f'  {n}: {time.time() - t0:.0f} s')
        if mal: raise mal[0]
    def muere(m): raise Fallo('extraer', m)
    S.out = lambda *a, **k: anotar(*a); S.die = muere; S.assetripper = lambda: exe; S.ticking = reloj
    borrar(f'{TR}/hkdata'); S.export_game(juego, TR)
    p = f'{TR}/hkdata/hk3ds_export.json'; j = json.load(open(p, encoding='utf-8')); j['firma'] = firma(juego)
    v = f'{TR}/hkdata/Assembly-CSharp/Constants.cs'
    if os.path.isfile(v):
        m = re.search(r'GAME_VERSION\s*=\s*"([^"]+)"', open(v, encoding='utf-8', errors='replace').read()); j['version'] = m.group(1) if m else ''
    json.dump(j, open(p, 'w', encoding='utf-8')); anotar('  version del juego:', j.get('version'))


# ---------------------------------------------------------------- la conversion (hk3ds/tools/build.py, paso a paso)
B = None; N = 1
def preparar_build(salas):
    global B
    import build
    B = build; B.OPT.update(jobs=N, hkdata=f'{TR}/hkdata', out=TR, compile=False, rooms=salas or f'{B.T}/data/all_rooms.txt')
    B.setup_paths(); os.environ['HK_CACHE'] = f'{TR}/work/yaml'; B.ENV = B.child_env()
    B.say = lambda *a, end='\n': anotar(*[str(x).strip('\r') for x in a]); B.run_rooms = por_salas; B.TERM = open(os.devnull, 'w')
    py = B.py
    def con_lo_mio(log, script, *args, env=None):
        if script == 'build_room.py': script, args = f'{AQUI}/sala.py', (B.T, *args)                 # sin los decorados de la 3DS
        elif script == 'build_video.py': script, args = f'{AQUI}/sonido_videos.py', (B.T, *args)     # los videos van a 720p
        return py(log, script, *args, env=env)
    B.py = con_lo_mio


def peso_salas():
    """el tamano de la escena de cada sala: da una idea de cuanto tarda"""
    if not hasattr(peso_salas, 'p'):
        t = {}
        for d, _, fs in os.walk(f'{TR}/hkdata/ex/Scenes'):
            for f in fs:
                if f.endswith('.unity'): t[f[:-6].lower()] = os.path.getsize(f'{d}/{f}')
        peso_salas.p = t
    return peso_salas.p


PARTE = {}           # paso de build.py -> (paso de la ventana, desde, hasta)
def por_salas(step, log, fn, salas=None, n=None):
    """como build.run_rooms: una marca por sala hecha, tres intentos; las mas pesadas primero, para no acabar esperando a una"""
    salas = salas if salas is not None else B.rooms_list(); W = B.W; dd, ld = f'{W}/done/{step}.rooms', f'{W}/logs/{step}'; os.makedirs(dd, exist_ok=True); os.makedirs(ld, exist_ok=True)
    pz = peso_salas(); peso = {r: 200_000 + pz.get(r.lower(), 0) for r in salas}; T = sum(peso.values()) or 1
    todo = sorted((r for r in salas if not os.path.exists(f'{dd}/{r}')), key=lambda r: -peso[r]); hecho = [T - sum(peso[r] for r in todo), len(salas) - len(todo)]
    p, a, b = PARTE.get(step, (None, 0, 0)); malas = []; c = threading.Lock()
    def cuenta(r):
        if p: M.va(p, a + (b - a) * hecho[0] / T, n=hecho[1], de=len(salas), sala=r)
    def una(r):
        if malas: return
        lp = f'{ld}/{r}.log'; open(lp, 'w').close()
        with open(lp, 'a', encoding='utf-8', newline='\n') as l:
            for i in range(3):
                with Turno(): bien = fn(r, l)
                if bien: break
                l.write(f'{r} fallo (intento {i + 1} de 3)\n'); l.flush()
                if i < 2: time.sleep(4 * (i + 1))
            else: malas.append(r); return
        with c: open(f'{dd}/{r}', 'w').close(); hecho[0] += peso[r]; hecho[1] += 1; cuenta(r)
    cuenta('')
    with ThreadPoolExecutor(n or B.OPT['jobs']) as ex: list(ex.map(una, todo))
    if Turno.espera > 60: anotar(f'  poca memoria: {Turno.espera:.0f} s esperando turno'); Turno.espera = 0.0
    if malas:
        t = open(f'{ld}/{malas[0]}.log', encoding='utf-8', errors='replace').read(); log.write(f'== {malas[0]}\n{t}\n'); log.flush(); anotar('  fallo la sala', *malas)
        return False
    return True


def hacer(nombre, fn, n=None):
    """un paso con su registro y su marca; si falla, una vez mas de una en una (menos memoria)"""
    if B.is_done(nombre): return
    lp = f'{B.W}/logs/{nombre}.log'; t = time.time(); antes = B.OPT['jobs']
    for i in range(2):
        open(lp, 'w').close()
        with open(lp, 'a', encoding='utf-8', newline='\n') as log:
            try: ok = fn(log)
            except Fallo: raise
            except Exception: traceback.print_exc(file=log); ok = False
        if ok or i: break
        anotar(f'  {nombre} fallo: otra vez, de una en una'); shutil.copyfile(lp, f'{B.W}/logs/{nombre}.fallo.log'); B.OPT['jobs'] = 1
    B.OPT['jobs'] = antes
    if not ok:
        ult = open(lp, encoding='utf-8', errors='replace').read().strip().splitlines()[-12:]; anotar(*['\n    ' + x for x in ult]); raise Fallo('paso', '\n'.join(ult), log=lp)
    B.done_mark(nombre); anotar(f'  {nombre}: {time.time() - t:.0f} s')


def indices(log):
    """build.step_index, con lo que no depende de lo demas a la vez: casi todo es abrir miles de archivos pequenos"""
    c = [['index_export.py'], ['alpha_cache.py'], ['-c', "import hkcommon as H\nfor f in ('AudioClip', 'GameObject', 'Material', 'MonoBehaviour', 'Texture2D', 'AnimationClip', 'AnimatorController', 'AudioMixer', 'AudioMixerController', 'Shader', 'VideoClip'): print(f, len(H.metamap(f)))"],
         ['-c', "import hkcommon as H, uanim\nprint('Sprite', len(H.metamap('Sprite')))\nuanim.index()"]]; bien = [0]
    def uno(k):
        with open(f'{B.W}/logs/index_{k}.log', 'w', encoding='utf-8') as l: ok = B.run(l, [sys.executable, *([f'{B.T}/{c[k][0]}'] if len(c[k]) == 1 else c[k])], env=B.child_env())
        with _cer: log.write(open(f'{B.W}/logs/index_{k}.log', encoding='utf-8', errors='replace').read()); bien[0] += ok
        M.va('indices', .15 * bien[0]); return ok
    with ThreadPoolExecutor(4) as ex: r = list(ex.map(uno, range(4)))
    return all(r) and B.py(log, 'match_textures.py', '--all')


HD = f'{AQUI}/herramientas/hd720'
def hornear(r, log):
    return B.run(log, [sys.executable, f'{HD}/hornear.py', f'{B.W}/rooms', f'{TR}/capas720', r], env=B.child_env(HK_MEM='500'))


def con_avance(log, cmd, linea):
    """un programa que escribe una linea por cosa terminada"""
    p = subprocess.Popen(cmd, env=B.ENV, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', creationflags=0x08000000)
    for l in p.stdout: log.write(l); log.flush(); linea(l.rstrip())
    return p.wait() == 0


def dibujos_salas(log):
    q = [f for f in os.listdir(f'{B.R}/rooms') if f.endswith('_objs.spr')]; n = [0]
    def l(s):
        m = re.match(r'(\w+): [\d.]+ MB, \d+ s$', s)
        if m: n[0] += 1; M.va('dibujos', .3 + .7 * n[0] / max(1, len(q)), n=n[0], de=len(q), sala=m.group(1))
    n[0] = len([f for f in os.listdir(f'{TR}/hojas720/rooms') if f.endswith('_objs.spr')]) if os.path.isdir(f'{TR}/hojas720/rooms') else 0
    return con_avance(log, [sys.executable, f'{HD}/hojas.py', B.R, f'{TR}/hojas720', 'salas', str(B.OPT['jobs'])], l)


def dibujos_gfx(log):
    n = [0]
    def l(s):
        if s.startswith('== '): n[0] += 1; M.va('dibujos', .3 * n[0] / 17, n=None)
    return con_avance(log, [sys.executable, f'{HD}/hojas.py', B.R, f'{TR}/hojas720', 'gfx'], l)


def videos(log):
    n = [0]
    def l(s):
        if ' cuadros ' in s: n[0] += 1; M.va('videos', n[0] / 16, n=n[0], de=16)
    return con_avance(log, [sys.executable, f'{HD}/videos.py', TR], l)


# ---------------------------------------------------------------- icono, pantallas de carga y .wuhb: con el arte de la copia de quien lo usa
def icono_de(exe, sal):
    """el icono mas grande de un .exe, a .png"""
    from PIL import Image
    import io
    d = open(exe, 'rb').read(); pe = struct.unpack_from('<I', d, 60)[0]; ns, os_ = struct.unpack_from('<H', d, pe + 6)[0], struct.unpack_from('<H', d, pe + 20)[0]
    dd = pe + 24 + (112 if struct.unpack_from('<H', d, pe + 24)[0] == 0x20b else 96); rv = struct.unpack_from('<I', d, dd + 16)[0]
    sec = [struct.unpack_from('<IIII', d, pe + 24 + os_ + 40 * i + 8) for i in range(ns)]
    def a(r): return next(r - v + p for s, v, z, p in sec if v <= r < v + max(s, z))
    raiz = a(rv)
    def hijos(o): n = sum(struct.unpack_from('<HH', d, raiz + o + 12)); return {i: x for i, x in (struct.unpack_from('<II', d, raiz + o + 16 + 8 * j) for j in range(n))}
    def dato(o):
        while o & 0x80000000: o = next(iter(hijos(o & 0x7fffffff).values()))
        r, n = struct.unpack_from('<II', d, raiz + o); return d[a(r):a(r) + n]
    tipos = hijos(0); g = dato(tipos[14]); n = struct.unpack_from('<H', g, 4)[0]; ic = hijos(tipos[3] & 0x7fffffff); mejor = None
    for i in range(n):
        w, h, c, _, pl, bp, tam, idn = struct.unpack_from('<BBBBHHIH', g, 6 + 14 * i); w = w or 256
        if mejor is None or (w, bp) > mejor[0]: mejor = ((w, bp), struct.pack('<BBBBHHII', w & 255, (h or 256) & 255, c, 0, pl, bp, tam, 22), idn)
    im = Image.open(io.BytesIO(struct.pack('<HHH', 0, 1, 1) + mejor[1] + dato(ic[mejor[2]]))).convert('RGBA'); im.save(sal); return im.size


def de_steam(nombre):
    """una imagen de la biblioteca de Steam, si esta"""
    import hk3ds_setup as S
    for r in S.steam_libraries():
        for d, _, fs in os.walk(f'{r}/appcache/librarycache/{S.STEAM_APP}'):
            if nombre in fs: return f'{d}/{nombre}'.replace('\\', '/')
        q = f'{r}/appcache/librarycache/{S.STEAM_APP}_{nombre}'
        if os.path.isfile(q): return q


def portada(juego, t):
    """icon.png, splash_tv.png y splash_drc.png con el arte de la copia de quien lo usa"""
    import hk3ds_setup as S
    exe = f'{os.path.dirname(S.data_folder(juego))}/hollow_knight.exe'; m = f'{t}/mascara.png'
    anotar('  icono:', icono_de(exe, m)); hero, logo = de_steam('library_hero.jpg'), de_steam('logo.png'); propio = f'{TR}/hkdata/hs/Texture2D/vheart_title.png'
    anotar('  portada:', hero, logo or propio)
    subprocess.run([sys.executable, f'{AQUI}/herramientas/hd720/portada.py', m, hero or '-', logo or propio, t], check=True, capture_output=True, creationflags=0x08000000)


def dentro_wuhb(p):
    """los archivos de un .wuhb (un romfs con otra firma; los numeros, al reves que en el PC)"""
    b = open(p, 'rb').read()
    if b[:4] != b'WUHB': raise ValueError('no es un .wuhb')
    o, n, datos = struct.unpack_from('>3Q', b, 56); q = o; F = {}
    while q < o + n:
        _, _, a, z, _, l = struct.unpack_from('>IIQQII', b, q); f = b[q + 32:q + 32 + l].decode(); d = b[datos + a:datos + a + z]; q += 32 + (l + 3 & ~3)
        if len(d) != z: raise ValueError('.wuhb cortado')
        F[f] = d
    return F


def portada_de(F, t):
    """las mismas tres imagenes, de un .wuhb que ya las tiene: no hace falta ni el juego"""
    from PIL import Image
    for f, s, tam in (('iconTex', 'icon', (128, 128)), ('bootTvTex', 'splash_tv', (1280, 720)), ('bootDrcTex', 'splash_drc', (854, 480))):
        d = F.get(f'{f}.tga.gz'); d = gzip.decompress(d) if d is not None else F.get(f'{f}.tga')
        if d is None: raise ValueError(f'falta {f}')
        im = Image.open(io.BytesIO(d), formats=['TGA']); im.load()
        if im.size != tam: raise ValueError(f'{f}: {im.size}')
        im.save(f'{t}/{s}.png')


def montar_wuhb(t, sal):
    shutil.copyfile(f'{AQUI}/consola/hollowknight.rpx', f'{t}/j.rpx')          # wuhbtool solo entiende rutas sin acentos: trabaja en su carpeta
    r = subprocess.run([f'{AQUI}/consola/wuhbtool.exe', 'j.rpx', 'j.wuhb', '--name=Hollow Knight', '--short-name=Hollow Knight', '--author=HK3DS', '--icon=icon.png', '--tv-image=splash_tv.png', '--drc-image=splash_drc.png'], cwd=t, capture_output=True, text=True, creationflags=0x08000000)
    if r.returncode or not os.path.isfile(f'{t}/j.wuhb'): raise Fallo('final', 'wuhbtool: ' + r.stdout[-300:] + r.stderr[-300:])
    if dentro_wuhb(f'{t}/j.wuhb').get('root.rpx') != open(f'{t}/j.rpx', 'rb').read(): raise Fallo('final', 'el .wuhb no quedo bien')
    os.replace(f'{t}/j.wuhb', sal)


def hacer_wuhb(juego, sal):
    t = f'{TR}/work/portada'; borrar(t); os.makedirs(t); portada(juego, t); montar_wuhb(t, sal)
    try: pelicula(f'{t}/mascara.png')              # solo la usa el instalable: guardada, se puede hacer despues de borrar lo temporal
    except (OSError, subprocess.SubprocessError) as e: anotar('  sin la pelicula de arranque:', e)


def poner_al_dia(C, juego=None, sd=False):
    """Cambia solo el programa de la consola de un juego ya hecho (en el PC o en la SD), aunque se haya borrado lo demas. Las imagenes del menu
    se sacan del .wuhb que ya tiene; si no se puede, se hacen otra vez con el juego. True si hizo falta.
    Si algun dia sube CONVERSOR, esto no basta: habra que mirar tambien con cual se hicieron los datos."""
    w = f'{C}/hollowknight.wuhb'; roto = (OSError, ValueError, EOFError, zlib.error, struct.error); F = {}
    try: F = dentro_wuhb(w)
    except roto as e: anotar('  no se pudo leer', w, e)
    if F.get('root.rpx') == open(f'{AQUI}/consola/hollowknight.rpx', 'rb').read(): return False
    with tempfile.TemporaryDirectory(dir=f'{TR}/work' if TR else None, ignore_cleanup_errors=True) as t:
        try: portada_de(F, t)
        except roto as e:
            anotar('  sin las imagenes de antes:', e)
            if not juego: raise Fallo('final', f'no se pudieron leer las imagenes de {w}')
            if f'{AQUI}/hk3ds/tools' not in sys.path: sys.path.insert(0, f'{AQUI}/hk3ds/tools')
            import hk3ds_setup as S
            if not S.data_folder(juego): raise Fallo('juego', juego)
            portada(juego, t)
        montar_wuhb(t, f'{t}/n.wuhb'); b = open(f'{t}/n.wuhb', 'rb').read()
    with open(w + '.nuevo', 'wb', buffering=0) as y: y.write(b); os.fsync(y.fileno())
    f = Directo((w + '.nuevo').replace('/', '\\')) if sd else open(w + '.nuevo', 'rb')       # de la tarjeta, no de la memoria de Windows
    try:
        v = b''
        while x := (f.leer() if sd else f.read()): v += x
    finally: f.cerrar() if sd else f.close()
    if v != b: os.remove(w + '.nuevo'); raise Fallo('sd_mala' if sd else 'final', w)
    os.replace(w + '.nuevo', w); anotar('  programa de la consola actualizado:', w); return True


def mascaras(log):
    """masks.py mira en <Sala>.obj que mascaras secretas se destapan al romper una pared, y al instalar las salas ese archivo aun
    no existe: se repite, ya empacados los objetos, en las salas que tienen alguna de esas (lineas E)"""
    RR = f'{B.R}/rooms'; L = [r for r in B.rooms_list() if os.path.isfile(f'{RR}/{r}.msk') and '\nE ' in open(f'{RR}/{r}.msk', encoding='utf-8').read()]
    return all(B.py(log, 'masks.py', RR, r) and (not os.path.isfile(f'{RR}/{r}_msk.spr') or B.py(log, 'zwrap.py', f'{RR}/{r}_msk.spr')) for r in L)


# ---------------------------------------------------------------- el instalable (WUP): el mismo juego, como un titulo que se instala en la consola
def con_wup():
    p = f'{AQUI}/herramientas/wup'
    if p not in sys.path: sys.path.insert(0, p)
    import wup, wup_titulo, wup_ver; return wup, wup_titulo, wup_ver


def llave(otp):
    """la clave comun, del otp.bin de la consola de quien lo usa. Se queda en memoria: ni se apunta, ni se copia, ni sale del PC"""
    W = con_wup()[0]
    try: return W.llave(otp or '')
    except OSError as e: raise Fallo('otp_falta', str(e))
    except W.Error as e: raise Fallo('otp_mal', str(e))


def carpeta_wup(): return f'{TR}/Hollow Knight Wii U (WUP)/install/HollowKnightWiiU'
def sha1(p): return hashlib.sha1(open(p, 'rb').read()).hexdigest()


def pelicula(mascara):
    """bootMovie.h264, con la mascara del juego"""
    from PIL import Image
    p = f'{TR}/portada/bootMovie.h264'; os.makedirs(f'{TR}/portada', exist_ok=True); con_wup()[1].pelicula(Image.open(mascara), p + '.tmp', f'{ffmpeg()}/ffmpeg.exe'); os.replace(p + '.tmp', p)


def wup_al_dia():
    """si el instalable que hay lleva este programa y estos datos, y esta entero"""
    try:
        j = json.load(open(f'{TR}/instalable.json')); C = carpeta_wup(); F = j['archivos']
        return 'title.tmd' in F and j['rpx'] == sha1(f'{AQUI}/consola/hollowknight.rpx') and j['datos'] == sha1(f'{carpeta_juego()}/datos/datos.idx') and all(os.path.getsize(f'{C}/{f}') == z for f, z in F.items())
    except (OSError, ValueError, KeyError, TypeError, AttributeError): return False


def sin_instalable(): borrar(f'{TR}/instalable.json'); borrar(carpeta_wup())


def hacer_instalable(comun):
    """del juego ya terminado: el titulo (programa, imagenes y paquetes), cifrado, y otra vez leido y comparado con lo que se metio"""
    W, T, V = con_wup(); C = carpeta_juego(); D = f'{C}/datos'; t = f'{TR}/work/instalable'; rpx = f'{AQUI}/consola/hollowknight.rpx'; sin_instalable(); borrar(t); os.makedirs(f'{t}/imagenes')
    hace = sum(os.path.getsize(f'{D}/{f}') for f in os.listdir(D)) * 1.02 + 50e6
    if libre(TR) < hace: raise Fallo('disco', f'hacen falta {gb(hace):.1f} GB y hay {gb(libre(TR)):.1f}')
    portada_de(dentro_wuhb(f'{C}/hollowknight.wuhb'), f'{t}/imagenes'); shutil.copyfile(f'{TR}/portada/bootMovie.h264', f'{t}/imagenes/bootMovie.h264'); T.armar(rpx, f'{t}/imagenes', f'{t}/titulo')
    try: W.empaquetar(f'{t}/titulo', f'{t}/paquete', comun, D, lambda x: M.va('instalable', .02 + .66 * x), lambda s: anotar('  ' + s)); mal = V.revisar(f'{t}/paquete', comun, f'{t}/titulo', D, lambda x: M.va('instalable', .68 + .32 * x), lambda s: anotar('  ' + s))
    except W.Error as e: mal = [str(e)]
    if mal: raise Fallo('paso', '\n'.join(mal[:12]), paso='instalable')
    os.makedirs(os.path.dirname(carpeta_wup()), exist_ok=True); os.replace(f'{t}/paquete', carpeta_wup()); F = {f: os.path.getsize(f'{carpeta_wup()}/{f}') for f in os.listdir(carpeta_wup())}
    with open(f'{TR}/instalable.json', 'w') as f: json.dump({'rpx': sha1(rpx), 'datos': sha1(f'{D}/datos.idx'), 'archivos': F}, f)
    borrar(t)


def solo_instalable(juego, comun):
    """el juego ya esta hecho: un minuto"""
    global M
    if wup_al_dia(): return
    import hk3ds_setup as S
    falta = not os.path.isfile(f'{TR}/portada/bootMovie.h264'); baja = falta and not sirve_ffmpeg(f'{TR}/herramientas/ffmpeg/bin')
    if falta and not S.data_folder(juego): raise Fallo('juego', juego)
    PASOS[:] = [('herramientas', 60)] * baja + [('instalable', 60)]; M = Marcha()
    if baja: M.empieza('herramientas'); ffmpeg(); M.listo('herramientas')
    M.empieza('instalable')
    if falta: m = f'{TR}/work/mascara.png'; icono_de(f'{os.path.dirname(S.data_folder(juego))}/hollow_knight.exe', m); pelicula(m); os.remove(m)
    hacer_instalable(comun); M.listo('instalable')


# ---------------------------------------------------------------- juntarlo todo
def archivos(r):
    """los de una carpeta, sin lo que dejo a medio escribir algo que se corto"""
    return {os.path.relpath(os.path.join(d, f), r).replace('\\', '/'): os.path.join(d, f) for d, _, fs in os.walk(r) for f in fs if not f.endswith(('.tmp', '.parcial'))}


def fuentes(completo):
    """lo normal, con los decorados, los dibujos y los videos de 720p puestos encima; que no falte ninguno"""
    F = archivos(B.R); F = {k: v for k, v in F.items() if not (k.startswith('video/') and k.endswith('.hkv'))}; normales = set(F); hd = set()
    for f, p in archivos(f'{TR}/capas720').items():
        if f.endswith('.lyr'): F[f'rooms/{f}'] = p; hd.add(f'rooms/{f}')
    for f, p in archivos(f'{TR}/hojas720').items():
        if f.endswith('.spr'): F[f] = p; hd.add(f)
    for f, p in archivos(f'{TR}/videos720').items():
        if f.endswith('.hkv'): F[f'video/{f}'] = p; hd.add(f'video/{f}')
    falta = [f for f in normales if f not in hd and (f.endswith('_objs.spr') or (f.startswith('gfx/') and f.endswith('.spr')))]
    for f in os.listdir(f'{B.W}/rooms'):
        if f.endswith('.room') and f'rooms/{f[:-5]}.lyr' not in hd: falta.append(f[:-5] + '.lyr')
    for r in B.rooms_list():
        if not os.path.isfile(f'{B.R}/rooms/{r}.obj'): falta.append(r + '.obj')
    if completo:
        for f in ('text/version.txt', 'text/es/MainMenu.txt', 'gfx/knight.spr', 'gfx/map.spr', 'video/Prologue.hkv', 'video/Intro.hkv', 'music/video_Intro.ogg', 'video/videos.txt', 'rooms/Tutorial_01.lyr', 'rooms/Town.obj'):
            if f not in F: falta.append(f)
        if len(F) < 6000: falta.append(f'solo hay {len(F)} archivos')
    if falta: raise Fallo('incompleto', f'{len(falta)}: ' + ', '.join(sorted(falta)[:12]))
    return F, len(hd)


def empaquetar(F, S, avance, tope=128 << 20):
    """el formato que lee wiiu/source/paquete.c: datos.idx y d000.pak, d001.pak..."""
    borrar(S); os.makedirs(S); tot = sum(os.path.getsize(p) for p in F.values()); k, out, pos, ent, nom, van = -1, None, 0, [], bytearray(), 0
    for f in sorted(F, key=lambda s: s.encode()):
        d = open(F[f], 'rb').read(); n = len(d); hueco = -pos % 64
        if out is None or pos + hueco + n > tope:
            if out: out.close()
            k += 1; out = open(f'{S}/d{k:03d}.pak', 'wb', buffering=1 << 20); pos = hueco = 0
        out.write(bytes(hueco)); pos += hueco; out.write(d); ent.append((len(nom), k, pos, n)); nom += f.encode() + b'\0'; pos += n; van += n
        if len(ent) % 40 == 0: avance(van / max(1, tot))
    out.close()
    with open(f'{S}/datos.idx', 'wb') as x:
        x.write(struct.pack('>4sII', b'HKP1', len(ent), len(nom))); [x.write(struct.pack('>4I', *e)) for e in ent]; x.write(nom)
    return len(ent), tot, k + 1


def carpeta_juego(): return f'{TR}/Hollow Knight Wii U/wiiu/apps/HollowKnight'


def terminar(juego, completo):
    with open(f'{B.R}/text/version.txt', 'w', encoding='utf-8', newline='\n') as f: f.write(B.version() + '\n')
    F, hd = fuentes(completo); C = carpeta_juego(); nuevo = f'{TR}/work/paquetes'
    n, tot, k = empaquetar(F, nuevo, lambda x: M.va('final', .9 * x)); anotar(f'  {n} archivos ({hd} a 720p), {tot / 1e6:.0f} MB en {k} paquetes')
    os.makedirs(C, exist_ok=True); hacer_wuhb(juego, f'{TR}/work/hollowknight.wuhb'); borrar(f'{C}/datos'); os.replace(nuevo, f'{C}/datos'); os.replace(f'{TR}/work/hollowknight.wuhb', f'{C}/hollowknight.wuhb')
    sin_instalable(); json.dump({'conversor': CONVERSOR, 'archivos': n, 'bytes': tot, 'fecha': time.strftime('%Y-%m-%d %H:%M'), 'juego': firma(juego)}, open(f'{TR}/terminado.json', 'w'))


def terminado():
    """lo que dice terminado.json, si es el juego completo, los paquetes estan enteros y la conversion de esta version daria lo mismo"""
    d = f'{carpeta_juego()}/datos'
    try:
        j = json.load(open(f'{TR}/terminado.json')); b = open(f'{d}/datos.idx', 'rb').read(); g, n, _ = struct.unpack_from('>4sII', b); fin = {}
        for k in range(n): _, q, a, z = struct.unpack_from('>4I', b, 12 + 16 * k); fin[q] = max(fin.get(q, 0), a + z)
        return j if g == b'HKP1' and j.get('conversor') == CONVERSOR and j.get('archivos', 0) >= 6000 and all(os.path.getsize(f'{d}/d{q:03d}.pak') == z for q, z in fin.items()) else None
    except (OSError, ValueError, AttributeError, struct.error): return None


# ---------------------------------------------------------------- crear
TR = None
def abrir(trabajo, borrado=True):
    global TR, REG
    TR = os.path.abspath(trabajo).replace('\\', '/').rstrip('/')
    try: os.makedirs(f'{TR}/work', exist_ok=True); REG = open(f'{TR}/registro.txt', 'a', encoding='utf-8')
    except OSError as e: raise Fallo('carpeta', str(e))
    # uno a la vez en la misma carpeta
    import msvcrt
    abrir.llave = open(f'{TR}/work/en_uso', 'w')
    try: msvcrt.locking(abrir.llave.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError: raise Fallo('en_uso')


def marca_programa():
    h = hashlib.sha1()
    for f, p in sorted(archivos(AQUI).items()):
        if not f.startswith('python/') and '__pycache__' not in f: h.update(f.encode()); h.update(open(p, 'rb').read())
    return h.hexdigest()


def cambiar_programa(e, mia, ec):
    """pone en la carpeta de trabajo los programas de esta version. Lo que build_objs.py apunto en los de antes (uoroots: que
    objetos de cada sala se mueven) lo usan los pasos siguientes: si la conversion sigue, pasa a los nuevos. Se puede cortar en cualquier momento."""
    P = f'{TR}/programa'; G = f'{TR}/work/uoroots'; de = lambda x: f'{x}/hk3ds/tools/data/uoroots'; sigue = e.get('conversor') == CONVERSOR and (os.path.isdir(de(P)) or os.path.isdir(G) or not os.path.isdir(f'{TR}/work/done/objects.rooms'))
    if not sigue:
        borrar(f'{TR}/work/done'); [borrar(f'{TR}/{x}') for x in ('romfs', 'capas720', 'hojas720', 'videos720', 'terminado.json', 'work/uoroots')]
    elif e.get('marca') and os.path.isdir(de(P)):           # sin marca, un cambio anterior se corto: vale lo que ya se guardo
        borrar(G + '.t'); shutil.copytree(de(P), G + '.t'); borrar(G); os.replace(G + '.t', G)
    def apuntar(x):
        with open(ec + '.t', 'w') as f: json.dump(x, f)
        os.replace(ec + '.t', ec)
    apuntar({'conversor': CONVERSOR}); borrar(P); shutil.copytree(AQUI, P, ignore=lambda d, fs: [f for f in fs if f in ('python', '__pycache__')])
    if os.path.isdir(G): shutil.copytree(G, de(P), dirs_exist_ok=True)
    apuntar({'marca': mia, 'conversor': CONVERSOR}); borrar(G)


def crear(juego, trabajo, n, salas, formato=None, otp=None):
    """con copia propia de los programas en la carpeta de trabajo: build_objs.py escribe en la suya (tools/data/uoroots)"""
    global M, N, AQUI, HD
    wup = formato == 'wup'; abrir(trabajo); suave(); anotar(f'\n==== {time.strftime("%Y-%m-%d %H:%M")}  conversor {CONVERSOR}, juego {juego}, Windows {sys.getwindowsversion()[:3]}, {os.cpu_count()} hilos, {gb(memoria()[0]):.0f} GB de memoria, {gb(libre(TR)):.0f} GB libres' + ', instalable' * wup); comun = llave(otp) if wup else None      # ahora, no dentro de dos horas
    if not salas and (j := terminado()):         # ya esta hecho con este mismo juego: como mucho, falta el programa nuevo de la consola
        sys.path.insert(0, f'{AQUI}/hk3ds/tools')
        if not firma(juego) or j.get('juego', firma(juego)) == firma(juego):
            t0 = time.time(); poner_al_dia(carpeta_juego(), juego)
            if wup: solo_instalable(juego, comun)
            avisar(ev='terminado', carpeta=carpeta_wup() if wup else carpeta_juego(), seg=round(time.time() - t0)); return
    ec = f'{TR}/work/programa.json'; mia = marca_programa()
    try: e = json.load(open(ec, encoding='utf-8'))
    except (OSError, ValueError): e = {}
    if e.get('marca') != mia or not os.path.isdir(f'{TR}/programa'): cambiar_programa(e, mia, ec)
    P = f'{TR}/programa'
    AQUI = P; HD = f'{AQUI}/herramientas/hd720'; sys.path.insert(0, f'{AQUI}/hk3ds/tools')
    import hk3ds_setup as S
    if not S.data_folder(juego): raise Fallo('juego', juego)
    if wup: PASOS.append(('instalable', 60))
    M = Marcha(); N = n or cuantas(); anotar(f'  {N} salas a la vez'); ya = extraido(juego)
    if not os.path.isfile(f'{TR}/terminado.json') and not ya and libre(TR) < (HACEN_FALTA_GB + INSTALABLE_GB * wup) * 1e9: avisar(ev='poco_espacio', libre=round(gb(libre(TR)), 1), hacen=HACEN_FALTA_GB + INSTALABLE_GB * wup)
    M.empieza('herramientas'); exe = None if ya else asset_ripper(); ff = ffmpeg(); M.listo('herramientas')
    os.environ['PATH'] = ff.replace('/', '\\') + os.pathsep + os.environ['PATH']; os.environ['HK_FFMPEG'] = ff
    if ya: M.ya('extraer')
    else:
        [borrar(f'{TR}/{x}') for x in ('work/done', 'work/obj', 'work/rooms', 'work/yaml', 'romfs', 'capas720', 'hojas720', 'videos720', 'terminado.json')]
        M.empieza('extraer'); extraer(juego, exe); M.listo('extraer')
    preparar_build(salas); PARTE.update(objects=('objetos', .02, 1), rooms=('salas', 0, .75), install=('salas', .75, .98), pack=('empacar', 0, .7), particles=('empacar', .7, .93), tables=('empacar', .93, 1), decorados=('decorados', 0, 1))
    def paso(p, *L):
        L = [x for x in L if not B.is_done(x[0])]
        if not L: M.ya(p); return
        M.empieza(p)
        try: [hacer(*x) for x in L]
        except Fallo as e: e.mas.setdefault('paso', p); raise
        M.listo(p)
    try:
        paso('indices', ('index', indices), ('lookups', B.step_lookups))
        paso('objetos', ('objects', B.step_objects))
        paso('salas', ('rooms', B.step_rooms), ('install', B.step_install))
        paso('empacar', ('pack', B.step_pack), ('mascaras', mascaras), ('particles', B.step_particles), ('tables', B.step_tables))
        # a la vez: los menus, el sonido y los videos (de uno en uno), y los decorados (todas las demas manos)
        mal = []
        def aparte():
            try:
                paso('juego', ('gamedata', B.step_gamedata)); paso('videos', ('videos', videos))
            except BaseException as e: mal.append(e)
        h = threading.Thread(target=aparte); h.start()
        os.makedirs(f'{TR}/capas720', exist_ok=True)
        con = [r for r in B.rooms_list() if os.path.isfile(f'{B.W}/rooms/{r}.room')]
        try: paso('decorados', ('decorados', lambda log: por_salas('decorados', log, hornear, con, max(1, B.OPT['jobs'] - 1))))
        except BaseException as e: mal.append(e)
        h.join()
        if mal: raise mal[0]
        paso('dibujos', ('hojas_gfx', dibujos_gfx), ('hojas_salas', dibujos_salas))
        M.empieza('final'); terminar(juego, not salas); M.listo('final')
        if wup:
            M.empieza('instalable')
            if not os.path.isfile(f'{TR}/portada/bootMovie.h264'): pelicula(f'{TR}/work/portada/mascara.png')
            hacer_instalable(comun); M.listo('instalable')
    finally: B.close_workers()
    anotar(f'TERMINADO en {time.time() - M.t0:.0f} s'); avisar(ev='terminado', carpeta=carpeta_wup() if wup else carpeta_juego(), seg=round(time.time() - M.t0))


# ---------------------------------------------------------------- la SD
class Directo:
    """lee un archivo de la tarjeta de verdad, sin lo que Windows guarda en memoria"""
    def __init__(s, p):
        k32.CreateFileW.restype = ctypes.c_void_p; k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        k32.ReadFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]; k32.VirtualAlloc.restype = ctypes.c_void_p; k32.CloseHandle.argtypes = [ctypes.c_void_p]
        k32.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32]
        s.h = k32.CreateFileW(p, 0x80000000, 1, None, 3, 0x20000000 | 0x08000000, None); s.T = 4 << 20
        if s.h in (None, ctypes.c_void_p(-1).value): raise ctypes.WinError()
        s.b = k32.VirtualAlloc(None, s.T, 0x3000, 4); s.n = ctypes.c_uint32()
    def leer(s):
        if not k32.ReadFile(s.h, s.b, s.T, ctypes.byref(s.n), None): raise ctypes.WinError()
        return ctypes.string_at(s.b, s.n.value)
    def cerrar(s): k32.CloseHandle(s.h); k32.VirtualFree(s.b, 0, 0x8000)


def actualizar(trabajo, unidad, juego):
    pc = False; A = f"{os.path.abspath(unidad).replace(chr(92), '/').rstrip('/')}/wiiu/apps/HollowKnight" if unidad else None; n = []
    if trabajo and os.path.isfile(f'{trabajo}/terminado.json'): abrir(trabajo); anotar(f'\n==== {time.strftime("%Y-%m-%d %H:%M")}  actualizar'); pc = os.path.isfile(f'{carpeta_juego()}/datos/datos.idx')
    if not pc and not A: raise Fallo('sin_terminar')
    if pc and poner_al_dia(carpeta_juego(), juego): n.append('pc')
    if A:
        if not os.path.isfile(f'{A}/datos/datos.idx'): raise Fallo('sin_sd', unidad)
        try: poner_al_dia(A, juego, True) and n.append('sd')
        except OSError as e: anotar(traceback.format_exc()); raise Fallo('sd_error', str(e))
    avisar(ev='actualizado', cambio=n)


def a_sd(trabajo, unidad, formato=None):
    abrir(trabajo); suave(); wup = formato == 'wup'; C = carpeta_wup() if wup else carpeta_juego()
    # el indice de lo que se copia va siempre al final: sin el, lo que quede a medias no parece entero
    sub, indice, mios = ('', 'title.tmd', r'[0-9a-f]{8}\.(app|h3)(\.nuevo)?|title\.(tmd|tik|cert)\.nuevo') if wup else ('datos/', 'datos/datos.idx', r'd\d{3}\.pak(\.nuevo)?|datos\.idx\.nuevo')
    if not os.path.isfile(f'{TR}/terminado.json') or not os.path.isfile(f'{C}/{indice}'): raise Fallo('sin_terminar')
    raiz = os.path.abspath(unidad).replace('\\', '/').rstrip('/'); A = f'{raiz}/install/HollowKnightWiiU' if wup else f'{raiz}/wiiu/apps/HollowKnight'
    if not os.path.isdir(raiz + '/'): raise Fallo('sin_sd', unidad)
    anotar(f'\n==== {time.strftime("%Y-%m-%d %H:%M")}  a la SD: {A}')
    if not wup: poner_al_dia(C)
    F = [sub + f for f in sorted(os.listdir(f'{C}/{sub}')) if sub + f != indice] + ['hollowknight.wuhb'] * (not wup) + [indice]; F = {f: os.path.getsize(f'{C}/{f}') for f in F}
    tam = lambda p: os.path.getsize(p) if os.path.isfile(p) else 0
    def huella(p, directo, paso):
        h = hashlib.blake2b(); f = Directo(p.replace('/', '\\')) if directo else open(p, 'rb', buffering=0)
        try:
            while b := (f.leer() if directo else f.read(4 << 20)): h.update(b); paso(len(b))
        finally: f.cerrar() if directo else f.close()
        return h.digest()
    try:
        os.makedirs(f'{A}/{sub}', exist_ok=True)
        # lo de una version anterior que ya no hace falta (solo paquetes de este programa) y lo que quedo a medias
        for f in os.listdir(f'{A}/{sub}'):
            if re.fullmatch(mios, f, re.I) and sub + f not in F: os.remove(f'{A}/{sub}{f}')
        # si el indice es el mismo (o falta, porque se corto la copia), lo que ya esta bien no se copia otra vez; si es otro, va todo
        def lee(p): return open(p, 'rb').read() if os.path.isfile(p) else None
        otro = lee(f'{A}/{indice}') not in (None, lee(f'{C}/{indice}')); mira = [f for f in F if not otro and tam(f'{A}/{f}') == F[f]]; iguales = set(); TT = 2 * sum(F[f] for f in mira); vv = [0, 0.0, time.time()]
        def mirando(n):
            vv[0] += n; t = time.time()
            if t - vv[1] > .3: vv[1] = t; avisar(ev='copia', que='comparar', p=round(vv[0] / TT, 4), falta=round((TT - vv[0]) * (t - vv[2]) / vv[0]))
        for f in mira:
            if huella(f'{A}/{f}', True, mirando) == huella(f'{C}/{f}', False, mirando): iguales.add(f)
        L = [f for f in F if f not in iguales]; tot = sum(F[f] for f in L); hay = shutil.disk_usage(raiz + '/').free + sum(tam(f'{A}/{f}') for f in L)
        if hay < tot + 20e6: raise Fallo('sd_llena', '', hacen=round(gb(tot), 1), hay=round(gb(hay), 1))
        if any(f.endswith(('.pak', '.app', '.h3')) for f in L) and os.path.isfile(f'{A}/{indice}'): os.remove(f'{A}/{indice}'); L = [f for f in L if f != indice] + [indice]; tot = sum(F[f] for f in L)
        van = [0]; t0 = u = time.time()
        def paso(n):
            nonlocal u
            van[0] += n
            if time.time() - u > .3: u = time.time(); avisar(ev='copia', p=round(van[0] / max(1, 2 * tot), 4), mb=round(van[0] / 2e6), de=round(tot / 1e6), falta=round((2 * tot - van[0]) * (u - t0) / van[0]))
        for f in L:
            h = hashlib.blake2b(); d = f'{A}/{f}'
            if os.path.isfile(d): os.remove(d)
            with open(f'{C}/{f}', 'rb', buffering=0) as x, open(d + '.nuevo', 'wb', buffering=0) as y:
                while b := x.read(4 << 20): y.write(b); h.update(b); paso(len(b))
                os.fsync(y.fileno())
            if huella(d + '.nuevo', True, paso) != h.digest(): raise Fallo('sd_mala', f)
            os.replace(d + '.nuevo', d)
    except OSError as e:
        anotar(traceback.format_exc()); raise Fallo('sd_error', str(e))
    otros = [f for f in os.listdir(A) if f != 'datos' and f not in F]
    anotar(f'  {len(L)} archivos, {tot / 1e6:.0f} MB copiados y releidos en {time.time() - t0:.0f} s; ya estaban {len(iguales)}; sin tocar: {", ".join(otros) or "nada"}'); avisar(ev='copiado', mb=round(tot / 1e6), seg=round(time.time() - t0), sin_tocar=len(otros))


def limpiar(trabajo):
    abrir(trabajo)
    if not os.path.isfile(f'{TR}/terminado.json'): raise Fallo('sin_terminar')
    a = libre(TR)
    for x in ('hkdata', 'export', 'romfs', 'capas720', 'hojas720', 'videos720', 'programa', 'herramientas'): borrar(f'{TR}/{x}')
    abrir.llave.close(); borrar(f'{TR}/work'); anotar('limpieza hecha'); avisar(ev='limpio', gb=max(0.0, round(gb(libre(TR) - a), 1)))


def es_ssd(raiz):
    """si la unidad no tiene cabezal que mover (son cientos de miles de archivos pequenos: en un disco duro tarda mucho mas)"""
    k32.CreateFileW.restype = ctypes.c_void_p; k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    h = k32.CreateFileW('\\\\.\\' + raiz[:2], 0, 3, None, 3, 0, None)
    if h in (None, ctypes.c_void_p(-1).value): return False
    q = struct.pack('<III', 7, 0, 0); r = ctypes.create_string_buffer(12); n = ctypes.c_uint32()       # StorageDeviceSeekPenaltyProperty
    ok = k32.DeviceIoControl(ctypes.c_void_p(h), 0x2D1400, q, 12, r, 12, ctypes.byref(n), None); k32.CloseHandle(ctypes.c_void_p(h)); return bool(ok and n.value >= 9 and not r.raw[8])


def buscar():
    sys.path.insert(0, f'{AQUI}/hk3ds/tools')
    import hk3ds_setup as S
    d = sorted(S.fixed_drives(), key=lambda x: (-(x[1] > (HACEN_FALTA_GB + 15) * 1e9 and es_ssd(x[0])), -x[1]));  avisar(ev='buscar', juegos=[{'de': a, 'ruta': os.path.abspath(b)} for a, b in S.find_game()], trabajo=os.path.join(d[0][0] if d else 'C:\\', 'HollowKnightWiiU'), hacen=HACEN_FALTA_GB, instalable=INSTALABLE_GB, a_la_vez=cuantas(), hilos=os.cpu_count())


def main(a):
    o = {a[i][2:]: a[i + 1] for i in range(1, len(a) - 1, 2)}
    if a[0] == 'buscar': buscar()
    elif a[0] == 'crear': crear(o['juego'], o['trabajo'], int(o.get('a-la-vez', 0)), o.get('salas'), o.get('formato'), o.get('otp'))
    elif a[0] == 'actualizar': actualizar(o.get('trabajo'), o.get('unidad'), o.get('juego'))
    elif a[0] == 'sd': a_sd(o['trabajo'], o['unidad'], o.get('formato'))
    elif a[0] == 'limpiar': limpiar(o['trabajo'])
    else: raise SystemExit(__doc__)


if __name__ == '__main__':
    try: main(sys.argv[1:] or ['?'])
    except Fallo as e:
        anotar(f'FALLO {e.codigo}: {e.detalle}'); avisar(ev='error', codigo=e.codigo, detalle=e.detalle, **e.mas); sys.exit(1)
    except SystemExit: raise
    except BaseException as e:
        t = traceback.format_exc(); anotar(t); avisar(ev='error', codigo='interno', detalle=t[-1500:]); sys.exit(1)
