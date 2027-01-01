"""Empaqueta la carpeta de un titulo (code/, content/, meta/) como instalable de Wii U (title.tmd, title.tik, title.cert, *.app, *.h3).
Uso: python wup.py <carpeta del titulo> <carpeta de salida> <otp.bin> [carpeta de los paquetes del juego: va en content/datos]
La clave comun sale del otp.bin de la propia consola: solo se usa en memoria, ni se muestra ni se guarda.
El formato es el de los titulos oficiales; el orden de los contenidos, el de NUSPacker (timogus, GPLv3)."""
import hashlib, multiprocessing, os, re, struct, sys, threading, time
from concurrent.futures import ProcessPoolExecutor, wait
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

SECTOR, BLOQUE, UTIL = 0x8000, 0x10000, 0xFC00        # bloque con hashes = 0x400 de hashes + 0xFC00 de datos
MAXIMO = int(0xBFFFFFFF * 0.975)                      # lo mas que cabe en un .app
sha1 = lambda b: hashlib.sha1(b).digest()
sha256 = lambda b: hashlib.sha256(b).digest()
arriba = lambda n, a: (n + a - 1) // a * a
HUELLA = '3b4011e584ae694f'                           # comienzo del sha256 de la clave comun: dice si un otp.bin es de una Wii U, y de aqui no se puede sacar la clave

class Error(Exception): pass

def llave(otp):
    """la clave comun de un otp.bin, si de verdad es de una Wii U"""
    with open(otp, 'rb') as f: o = f.read(1025)
    if len(o) != 1024 or sha256(o[0xE0:0xF0]).hex()[:16] != HUELLA: raise Error('ese otp.bin no vale: tiene que medir 1024 bytes y salir de una Wii U')
    return o[0xE0:0xF0]

LEIDO = None                                          # lo que llevan leido entre todos los procesos
def contar(v):
    global LEIDO; LEIDO = v
    threading.Thread(target=lambda: (multiprocessing.parent_process().join(), os._exit(1)), daemon=True).start()      # si el principal se corta, este tambien
def leido(n):
    if LEIDO is not None:
        with LEIDO.get_lock(): LEIDO.value += n
def repartido(fn, L, procesos, total, avance):
    """fn sobre cada uno de L en varios procesos; va diciendo cuanto lleva, de 0 a 1"""
    v = multiprocessing.Value('Q', 0)
    with ProcessPoolExecutor(procesos, initializer=contar, initargs=(v,)) as p:
        F = [p.submit(fn, x) for x in L]; faltan = set(F)
        while faltan:
            hechos, faltan = wait(faltan, .3)
            if any(f.exception() for f in hechos): [f.cancel() for f in faltan]; break
            if avance: avance(min(1.0, v.value / max(1, total)))
    return [f.result() for f in F if not f.cancelled()]

def cifrar(clave, iv, datos):
    c = Cipher(algorithms.AES(clave), modes.CBC(iv)).encryptor(); return c.update(datos) + c.finalize()

class Entrada:
    def __init__(s, nombre, ruta=None, hijos=None): s.nombre, s.ruta, s.hijos = nombre, ruta, hijos; s.tam = os.path.getsize(ruta) if ruta else 0; s.desp = 0; s.cont = None
class Contenido:
    def __init__(s, n, conHash, grupo, dueno, marca): s.n, s.conHash, s.grupo, s.dueno, s.marca = n, conHash, grupo, dueno, marca; s.archivos = []; s.datos = 0; s.tam = 0; s.hash = bytes(20)

def leer(carpeta):
    n = sorted(os.listdir(carpeta), key=str.lower); r = []
    for x in n:
        p = os.path.join(carpeta, x)
        if os.path.isfile(p): r.append(Entrada(x, p))
    for x in n:
        p = os.path.join(carpeta, x)
        if os.path.isdir(p): r.append(Entrada(x, hijos=leer(p)))
    return r

def repartir(raiz, idTitulo):
    conts = [Contenido(0, False, 0, 0, 0)]; grupo = (idTitulo >> 8) & 0xFFFF
    def regla(patron, conHash, grupo, dueno, marca, unoPorArchivo=False):
        primero = [None]; actual = [None]
        def nuevo(): c = Contenido(len(conts), conHash, grupo, dueno, marca); conts.append(c); return c
        def ver(ruta, e):
            if e.hijos is None:
                if not re.fullmatch(patron, ruta) or e.cont: return None
                c = actual[0]
                if c is None or unoPorArchivo or (c.archivos and c.datos + arriba(e.tam, 32) > MAXIMO): c = actual[0] = nuevo(); primero[0] = primero[0] or c
                e.cont = c; e.desp = c.datos; c.archivos.append(e); c.datos += arriba(e.tam, 32); return c
            r = None
            for x in e.hijos: r = ver(f'{ruta}/{x.nombre}', x) or r
            if r: e.cont = r if unoPorArchivo else primero[0]
            return r
        for x in raiz.hijos: ver('/' + x.nombre, x)
    regla(r'/code/app\.xml', False, 0, 0, 0); regla(r'/code/cos\.xml', False, 0, 0, 0); regla(r'/meta/meta\.xml', True, 0x400, 0, 0x40)
    regla(r'/meta/(?!bootLogoTex|bootMovie|Manual).*\.(tga|btsnd)', True, 0x400, 0, 0x40); regla(r'/meta/bootMovie\.h264', True, 0x400, 0, 0x40); regla(r'/meta/bootLogoTex\.tga', True, 0x400, 0, 0x40)
    regla(r'/code/.*\.rp[xl]', False, 0, 0, 0, True); regla(r'/content/.*', True, grupo, idTitulo, 0x400)
    def falta(r, e):
        if e.cont is None: raise Error(f'sin sitio en el paquete (o carpeta vacia): {r}')
        for x in e.hijos or []: falta(f'{r}/{x.nombre}', x)
    for x in raiz.hijos: falta('/' + x.nombre, x)
    return conts

def trozos(c, n):
    """Los datos del contenido en trozos de n bytes; el ultimo, relleno con ceros"""
    b = bytearray()
    for e in c.archivos:
        with open(e.ruta, 'rb') as f:
            van = 0
            while (d := f.read(1 << 22)):
                van += len(d); leido(len(d)); b += d; i = 0
                while len(b) - i >= n: yield bytes(b[i:i + n]); i += n
                del b[:i]
        if van != e.tam: raise Error(f'cambio mientras se leia: {e.ruta}')
        b += bytes(arriba(e.tam, 32) - e.tam)
    i = 0
    while len(b) - i >= n: yield bytes(b[i:i + n]); i += n
    if len(b) > i: yield bytes(b[i:]) + bytes(n - len(b) + i)

def empacar(c, clave, destino):
    if not c.conHash:
        iv = struct.pack('>H14x', c.n); cif = Cipher(algorithms.AES(clave), modes.CBC(iv)).encryptor(); h = hashlib.sha1()
        with open(destino + '.app', 'wb') as f:
            for d in trozos(c, SECTOR): h.update(d); f.write(cif.update(d)); c.tam += SECTOR
        c.hash = h.digest(); return
    tabla = lambda hs, i: b''.join(hs[i * 16:i * 16 + 16]).ljust(320, b'\0')
    h0 = [sha1(d) for d in trozos(c, UTIL)]
    sube = lambda hs: [sha1(tabla(hs, i)) for i in range((len(hs) + 15) // 16)]
    h1 = sube(h0); h2 = sube(h1); h3 = sube(h2)
    with open(destino + '.app', 'wb') as f:
        for i, d in enumerate(trozos(c, UTIL)):
            f.write(cifrar(clave, bytes(16), (tabla(h0, i // 16) + tabla(h1, i // 256) + tabla(h2, i // 4096)).ljust(0x400, b'\0')))
            f.write(cifrar(clave, h0[i][:16], d)); c.tam += BLOQUE
    with open(destino + '.h3', 'wb') as f: f.write(b''.join(h3))
    c.hash = sha1(b''.join(h3))

def una(x):
    c, clave, destino = x; t = time.time(); empacar(c, clave, destino); return c.tam, c.hash, time.time() - t

def hacer_fst(raiz, conts):
    filas, nombres = [], bytearray()
    def poner(e, padre):
        i = len(filas); filas.append(None); pos = len(nombres); nombres.extend(e.nombre.encode() + b'\0')
        if e.hijos is None: filas[i] = struct.pack('>IIIHH', pos, e.desp >> 5, e.tam, e.cont.marca, e.cont.n); return
        for x in e.hijos: poner(x, i)
        filas[i] = struct.pack('>IIIHH', 1 << 24 | pos, padre, len(filas), e.cont.marca if e.cont else 0, e.cont.n if e.cont else 0)
    poner(raiz, 0)
    cab = b''; sitio = 0
    for c in conts:
        if c.n == 0: cab += struct.pack('>IIQIB11x', 0, 0, 0, 0, 0); sitio = 2; continue
        sect = (c.datos + SECTOR - 1) // SECTOR; cab += struct.pack('>IIQIB11x', sitio, sect, c.dueno, c.grupo, 2 if c.conHash else 1); sitio += c.tam // SECTOR
    f = b'FST\0' + struct.pack('>II20x', 0x20, len(conts)) + cab + b''.join(filas) + bytes(nombres); f = f.ljust(arriba(len(f), SECTOR), b'\0')
    if len(f) > SECTOR: raise Error('el indice no cabe en 32 KB')
    return f

def empaquetar(titulo, salida, comun, datos=None, avance=None, dice=print):
    """comun: lo que da llave(). datos: los paquetes del juego, que se leen de donde estan y van en content/datos"""
    with open(os.path.join(titulo, 'code', 'app.xml'), encoding='utf-8') as f: app = f.read()
    # sin alguno de estos el titulo se instala, pero la consola no lo abre (error 157-1101)
    falta = [x for x in 'meta.xml iconTex.tga bootTvTex.tga bootDrcTex.tga bootLogoTex.tga bootMovie.h264 bootSound.btsnd'.split() if not os.path.isfile(os.path.join(titulo, 'meta', x))]
    if falta: raise Error('faltan en meta/: ' + ', '.join(falta))
    campo = lambda n: int(re.search(rf'<{n} [^>]*>([0-9A-Fa-f]+)<', app)[1], 16)
    ident = campo('title_id'); ivId = struct.pack('>Q8x', ident)
    if os.path.exists(salida): raise Error(f'ya existe: {salida}')
    raiz = Entrada('', hijos=leer(titulo))
    if datos: next(x for x in raiz.hijos if x.nombre == 'content').hijos.append(Entrada('datos', hijos=leer(datos)))
    conts = repartir(raiz, ident); os.makedirs(salida)
    clave = sha256(b'HollowKnight-WiiU' + struct.pack('>Q', ident))[:16]; donde = lambda c: os.path.join(salida, f'{c.n:08X}')
    total = sum(e.tam * (1 + c.conHash) for c in conts for e in c.archivos)
    for c, (c.tam, c.hash, seg) in zip(conts[1:], repartido(una, [(c, clave, donde(c)) for c in conts[1:]], min(3, os.cpu_count() or 1), total, avance)):
        dice(f'{c.n:08X}.app  {c.tam / 1e6:9.2f} MB  {len(c.archivos):3} archivos  {seg:.1f} s')
    fst = hacer_fst(raiz, conts); conts[0].hash, conts[0].tam = sha1(fst), len(fst)
    with open(donde(conts[0]) + '.app', 'wb') as f: f.write(cifrar(clave, bytes(16), fst))
    lista = b''.join(struct.pack('>IHHQ20s12x', c.n, c.n, 0x2003 if c.conHash else 0x2001, c.tam, c.hash) for c in conts)
    infos = (struct.pack('>HH', 0, len(conts)) + sha256(lista)).ljust(64 * 0x24, b'\0')
    firma = struct.pack('>I', 0x00010004)
    tmd = firma.ljust(0x140, b'\0') + b'Root-CA00000003-CP0000000b'.ljust(0x40, b'\0')
    tmd += struct.pack('>4BQQIHIQ50xIHHHH', 1, 0, 0, 0, campo('os_version'), ident, 0x100, campo('group_id') & 0xFFFF, campo('app_type'), 0, 0, campo('title_version'), len(conts), 0, 0)
    tmd += sha256(infos) + infos + lista; assert len(tmd) == 0xB04 + 0x30 * len(conts)
    tik = firma.ljust(0x140, b'\0') + b'Root-CA00000003-XS0000000c'.ljust(0x7C, b'\0') + b'\1\0\0' + cifrar(comun, ivId, clave)
    tik += b'\0' + b'\0\5' + sha256(clave)[:6] + bytes(4) + struct.pack('>Q', ident) + bytes.fromhex('00000011000000000000000000000005') + bytes(0xB0)
    tik += bytes.fromhex('00010014000000AC000000140001001400000000000000280000000100000084000000840003000000000000FFFFFF01') + bytes(0x7C); assert len(tik) == 0x350
    cert = bytearray(0xA00)
    for p, v in ((0, b'\0\1\0\3'), (0x400, b'\0\1\0\4'), (0x700, b'\0\1\0\4'), (0x240, b'Root'), (0x280, b'\0\0\0\1CA00000003'), (0x540, b'Root-CA00000003'),
                 (0x580, b'\0\0\0\1CP0000000b'), (0x840, b'Root-CA00000003'), (0x880, b'\0\0\0\1XS0000000c')): cert[p:p + len(v)] = v
    for n, b in (('title.tmd', tmd), ('title.tik', tik), ('title.cert', bytes(cert))):
        with open(os.path.join(salida, n), 'wb') as f: f.write(b)
    dice(f'titulo {ident:016X}: {len(conts)} contenidos, {sum(c.tam for c in conts) / 1e6:.2f} MB, en {salida}')

if __name__ == '__main__':
    if len(sys.argv) not in (4, 5): raise SystemExit(__doc__)
    try: empaquetar(sys.argv[1], sys.argv[2], llave(sys.argv[3]), *sys.argv[4:])
    except Error as e: raise SystemExit(str(e))
