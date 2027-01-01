"""Comprueba un instalable de Wii U: lo descifra por su cuenta, repasa todas las sumas y compara cada archivo con la carpeta original.
Uso: python wup_ver.py <carpeta del instalable> <otp.bin> [carpeta del titulo [carpeta de los paquetes del juego]]"""
import hashlib, os, struct, sys
import wup
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
S1 = lambda b: hashlib.sha1(b).digest(); S2 = lambda b: hashlib.sha256(b).digest()
def des(k, iv, d): c = Cipher(algorithms.AES(k), modes.CBC(iv)).decryptor(); return c.update(d) + c.finalize()

def claro(ruta, k, idx, tam, h, conHash, mal):
    """Da los datos descifrados en orden y anota en mal lo que no cuadre"""
    if os.path.getsize(ruta + '.app') != tam: mal.append(f'{ruta}: mide otra cosa'); return
    with open(ruta + '.app', 'rb') as f:
        if not conHash:
            d = des(k, struct.pack('>H14x', idx), f.read())
            if S1(d) != h: mal.append(f'{ruta}: suma')
            yield d; return
        with open(ruta + '.h3', 'rb') as g: h3 = g.read()
        if S1(h3) != h or tam % 65536: mal.append(f'{ruta}: h3')
        for b in range(tam // 65536):
            q = f.read(65536); b % 64 or wup.leido(65536 * min(64, tam // 65536 - b)); t = des(k, bytes(16), q[:1024]); a = t[b % 16 * 20:][:20]; x = des(k, a[:16], q[1024:])
            if not (S1(x) == a and S1(t[:320]) == t[320 + b // 16 % 16 * 20:][:20] and S1(t[320:640]) == t[640 + b // 256 % 16 * 20:][:20] and S1(t[640:960]) == h3[b // 4096 * 20:][:20]): mal.append(f'{ruta}: bloque {b}'); return
            yield x

def contenido(x):
    """Repasa un contenido y saca la suma de cada archivo que lleva dentro"""
    ruta, k, idx, tam, h, conHash, archivos = x; mal = []; sumas = {}; pos = 0; cola = sorted(archivos, key=lambda a: a[1]); vivos = []
    for p, d, t in cola:
        if not t: sumas[p] = hashlib.sha256()
    cola = [a for a in cola if a[2]]
    for d in claro(ruta, k, idx, tam, h, conHash, mal):
        while cola and cola[0][1] < pos + len(d): vivos.append(cola.pop(0)); sumas[vivos[-1][0]] = hashlib.sha256()
        for p, a, t in vivos: sumas[p].update(memoryview(d)[max(0, a - pos):max(0, min(len(d), a + t - pos))])
        pos += len(d); vivos = [v for v in vivos if v[1] + v[2] > pos]
    if cola or vivos: mal.append(f'{ruta}: hay archivos que se salen')
    return mal, {p: s.hexdigest() for p, s in sumas.items()}

def suma(r):
    h = hashlib.sha256()
    with open(r, 'rb') as f:
        while d := f.read(1 << 22): h.update(d); wup.leido(len(d))
    return h.hexdigest()

def una(x): return contenido(x[1]) if x[0] else suma(x[1])

def revisar(P, comun, orig=None, datos=None, avance=None, dice=print):
    """la lista de lo que no cuadra; vacia si esta todo bien. Con orig (y datos, si van aparte) compara tambien cada archivo"""
    mal = []
    def si(x, q):
        if not x: mal.append(q)
    L = lambda n: open(os.path.join(P, n), 'rb').read()
    tmd, tik = L('title.tmd'), L('title.tik'); ident = tmd[0x18C:0x194]
    si(tik[0x1DC:0x1E4] == ident, 'el ticket es de otro titulo'); n = struct.unpack_from('>H', tmd, 0x1DE)[0]
    si(len(tmd) == 0xB04 + 48 * n, 'largo del tmd'); si(S2(tmd[0x204:0xB04]) == tmd[0x1E4:0x204], 'suma de los grupos'); si(S2(tmd[0xB04:]) == tmd[0x208:0x228], 'suma de la lista')
    si(struct.unpack_from('>H', tmd, 0x206)[0] == n, 'cuantos hay en el grupo')
    k = des(comun, ident + bytes(8), tik[0x1BF:0x1CF])
    reg = [struct.unpack_from('>IHHQ20s', tmd, 0xB04 + 48 * i) for i in range(n)]; ruta = lambda i: os.path.join(P, f'{reg[i][0]:08X}')
    f = b''.join(claro(ruta(0), k, reg[0][1], reg[0][3], reg[0][4], reg[0][2] & 2, mal)); si(f[:4] == b'FST\0', 'el indice no se descifra')
    if mal: return mal
    c = struct.unpack_from('>I', f, 8)[0]; si(c == n, 'contenidos del indice'); o = 32 + 32 * c; total = struct.unpack_from('>I', f, o + 8)[0]; s = o + 16 * total; sitio = 2
    for i in range(1, c):
        a, b, dueno, g, m = struct.unpack_from('>IIQIB', f, 32 + 32 * i); si(a == sitio, f'sitio del contenido {i}'); sitio += reg[i][3] // 32768; si(m == (2 if reg[i][2] & 2 else 1), f'clase del contenido {i}')
    porCont = {i: [] for i in range(n)}
    def entra(i, fin, r):
        while i < fin:
            q, a, b, marca, cont = struct.unpack_from('>IIIHH', f, o + 16 * i); p = r + '/' + f[s + (q & 0xFFFFFF):].split(b'\0', 1)[0].decode()
            if q >> 24 & 1: entra(i + 1, b, p); i = b
            else: porCont[cont].append((p, a * 32, b)); i += 1
        si(i == fin, f'carpeta {r} mal cerrada')
    entra(1, total, ''); vistos = {}
    real = {os.path.join(r, x)[len(orig):].replace('\\', '/'): os.path.join(r, x) for r, _, xs in os.walk(orig) for x in xs} if orig else {}
    if datos: real.update({'/content/datos/' + x: os.path.join(datos, x) for x in os.listdir(datos)})
    L = [(1, (ruta(i), k, reg[i][1], reg[i][3], reg[i][4], bool(reg[i][2] & 2), porCont[i])) for i in range(1, n)]
    R = wup.repartido(una, L + [(0, r) for r in real.values()], min(4, os.cpu_count() or 1), sum(r[3] for r in reg) + sum(map(os.path.getsize, real.values())), avance)
    for m, v in R[:len(L)]: mal.extend(m); vistos.update(v)
    if orig:
        si(set(real) == set(vistos), 'no son los mismos archivos')
        for p, x in zip(real, R[len(L):]): si(x == vistos.get(p), f'{p} cambio')
    for i in range(1, n): dice(f'  contenido {i}: {reg[i][3] / 1e6:9.2f} MB, {len(porCont[i])} archivos' + (f' ({porCont[i][0][0]})' if len(porCont[i]) == 1 else ''))
    dice(f'titulo {ident.hex().upper()} - {n} contenidos, {len(vistos)} archivos: ' + (f'{len(mal)} FALLOS' if mal else 'TODO BIEN')); return mal

if __name__ == '__main__':
    if len(sys.argv) not in (3, 4, 5): raise SystemExit(__doc__)
    try: mal = revisar(sys.argv[1], wup.llave(sys.argv[2]), *sys.argv[3:])
    except wup.Error as e: raise SystemExit(str(e))
    for q in mal: print('  MAL:', q)
    sys.exit(bool(mal))
