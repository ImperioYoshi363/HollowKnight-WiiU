"""Hojas de dibujos (personajes, objetos, interfaz, letras) a 720p: 3 texeles por pixel de la 3DS, a lo ancho y a lo alto, en BC3.
Uso: python hojas.py <romfs> <destino> gfx [hoja ...]        las de gfx/ (Caballero, enemigos, vida, letras, mapa...)
     python hojas.py <romfs> <destino> salas <a la vez> [sala ...]   los objetos de cada sala; sigue por donde se quedo
Usa los mismos programas de hk3ds/tools que las hojas normales y comprueba que salen los mismos nombres y animaciones.
Pagina de 720p en HKSP: formato 5 (BC3 por filas), densidad a lo ancho en su byte y a lo alto en el u16 que sobraba;
un cuadro con densidad propia la lleva en su ultimo u16 (byte bajo a lo ancho, byte alto a lo alto)."""
import os, sys, struct, zlib, math, ctypes, collections, time
AQUI = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(AQUI, '..', '..', 'hk3ds', 'tools')
sys.path.insert(0, TOOLS); os.environ['HK_XD'] = '1'
import numpy as np
from PIL import Image
import texpack
D = 3
dll = ctypes.CDLL(os.path.join(AQUI, 'bc3.dll')); P = ctypes.c_void_p; I = ctypes.c_int
dll.bc3_tile.argtypes = [P, I, I, I, P]; dll.sangrar.argtypes = [P, I, I, I]
sys.path.insert(0, AQUI); import suave
normal = suave.hacer(texpack.premul_resize)


class Doble(Image.Image):
    """una imagen del tamano normal que ademas lleva la de 720p (.hd)"""


def con_hd(im, hd):
    q = Doble(); q._im = im.im; q._mode = im.mode; q._size = im.size; q.hd = hd; return q


def premul_resize(im, w, h):
    w, h = max(1, w), max(1, h)
    # nunca mas detalle del que tiene el original, salvo para llegar al multiplo exacto
    return con_hd(normal(im, w, h), normal(im, w * D, h * D))


texpack.premul_resize = premul_resize
import build_sprites as BS
from tk2d import collection_by_guid, collection_texture, render_sprite


def ajustar(im, ox, oy):
    """tamano y posicion multiplos de 3 (columnas y filas transparentes), para que en pixeles de la 3DS salgan enteros"""
    iz, ar = ox % D, oy % D; w, h = iz + im.width, ar + im.height; w += -w % D; h += -h % D
    if (w, h) == im.size: return im, ox, oy
    q = Image.new('RGBA', (w, h), (0, 0, 0, 0)); q.paste(im, (iz, ar)); return q, ox - iz, oy - ar


_atlas = collections.OrderedDict()
def atlas(p):
    if p in _atlas: _atlas.move_to_end(p); return _atlas[p]
    _atlas[p] = im = Image.open(p).convert('RGBA')
    while len(_atlas) > 6 and sum(i.width * i.height for i in _atlas.values()) > 50e6: _atlas.popitem(last=False)
    return im


_cuadros = collections.OrderedDict(); _peso = [0]
def cuadro_tk2d(g, sid, s):
    k = (g, sid, s)
    if k in _cuadros: _cuadros.move_to_end(k); return _cuadros[k]
    coll = collection_by_guid(g); r = (Image.new('RGBA', (D, D)), 0, 0)
    if coll and sid < len(coll['sprites']):
        spr = coll['sprites'][sid]; tp = collection_texture(coll, spr['mat'])
        if tp and spr['uvs']:
            im, x0, y1, w, h = render_sprite(atlas(tp), spr); u = s / BS.TK2D_TEXEL * D
            r = ajustar(normal(im, max(1, round(w * u)), max(1, round(h * u))), round(x0 * u), round(-y1 * u))
    _cuadros[k] = r; _peso[0] += r[0].width * r[0].height
    while _peso[0] > 60e6: v = _cuadros.popitem(last=False)[1][0]; _peso[0] -= v.width * v.height
    return r


def empaquetar(tams, W):
    """estantes; cada cuadro en bloques de 4 y con al menos un texel libre a la derecha y debajo"""
    orden = sorted(range(len(tams)), key=lambda i: (-tams[i][1], -tams[i][0])); sitio = [None] * len(tams); pags = []
    for i in orden:
        w, h = (tams[i][0] + 4) // 4 * 4, (tams[i][1] + 4) // 4 * 4; assert w <= 4096 and h <= 4096, tams[i]
        for n, p in enumerate(pags):
            if w > p['W']: continue
            for e in p['e']:
                if h <= e[1] and e[2] + w <= p['W']: sitio[i] = (n, e[2], e[0]); e[2] += w; break
            else:
                if p['alto'] + h > 2048: continue
                sitio[i] = (n, 0, p['alto']); p['e'].append([p['alto'], h, w]); p['alto'] += h
            break
        else:
            pw = W if w <= W else (w + 255) // 256 * 256
            pags.append(dict(W=pw, alto=h, e=[[0, h, w]])); sitio[i] = (len(pags) - 1, 0, 0)
    return pags, sitio


class Hoja(BS.SpriteSet):
    def add_image(self, im, ox, oy, key=None, dens=0):
        if key is not None and key in self.key2frame: return self.key2frame[key]
        hd = getattr(im, 'hd', None)
        if hd is not None: self.frames.append(ajustar(hd, int(ox) * D, int(oy) * D)); d = 0
        elif getattr(self, 'crudo', False): self.frames.append((im, ox, oy)); d = 0        # ya viene a 720p y ajustada
        else: self.frames.append((im, int(ox), int(oy))); d = 1
        n = len(self.frames) - 1
        if d: self.frame_dens[n] = 1 | 1 << 8
        if key is not None: self.key2frame[key] = n
        return n

    def add_tk2d_frame(self, g, sid, scale=None):
        k = (g, sid, scale)
        if k in self.key2frame: return self.key2frame[k]
        self.crudo = True
        try: return self.add_image(*cuadro_tk2d(g, sid, scale or self.scale), k)
        finally: self.crudo = False

    def write(self, path, fmt=0, maxsize=1024):
        tams = [f[0].size for f in self.frames]; area = sum((w + 4) * (h + 4) for w, h in tams)
        W = 256
        while W < 2048 and (W * W < area or W < max((t[0] for t in tams if t[0] < 2048), default=0) + 4): W *= 2
        pags, sitio = empaquetar(tams, W); lienzos = [np.zeros((p['alto'], p['W'], 4), np.uint8) for p in pags]
        for (im, _, _), (n, x, y) in zip(self.frames, sitio): lienzos[n][y:y + im.height, x:x + im.width] = np.asarray(im.convert('RGBA'))
        o = [b'HKSP', struct.pack('<HHHH', len(pags), len(self.frames), len(self.anims), len(self.names))]
        for a in lienzos:
            h, w, _ = a.shape; dll.sangrar(a.ctypes.data, w * 4, w, h); q = np.empty(w * h, np.uint8); dll.bc3_tile(a.ctypes.data, w * 4, w, h, q.ctypes.data)
            o.append(struct.pack('<HHBBHI', w, h, 5, D, D, w * h)); o.append(q.tobytes())
        for i, ((im, ox, oy), (n, x, y)) in enumerate(zip(self.frames, sitio)):
            o.append(struct.pack('<HHHHHhhH', n, x, y, im.width, im.height, ox, oy, self.frame_dens.get(i, 0)))
        todos = []
        for name, fps, wrap, ls, fr in self.anims:
            o.append(struct.pack('<32sfBBHHH', name.encode()[:31], fps, wrap, ls, len(todos), len(fr), 0)); todos += fr
        o += [struct.pack('<HH', f, t) for f, t in todos] + [struct.pack('<32sHH', n.encode()[:31], f, 0) for n, f in self.names]
        d = b''.join(o); os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + '.parcial', 'wb') as fp: fp.write(b'HKZ1' + struct.pack('<I', len(d)) + zlib.compress(d, 7))
        os.replace(path + '.parcial', path)
        self.info = f'{len(pags)} pag {[(p["W"], p["alto"]) for p in pags][:4]} {len(d) / 1e6:.1f} MB en memoria, {os.path.getsize(path) / 1e6:.1f} MB en disco'


BS.SpriteSet = Hoja


def nombres(p):
    d = open(p, 'rb').read()
    if d[:4] == b'HKZ1': d = zlib.decompress(d[8:])
    n, nf, na, nn = struct.unpack_from('<4H', d, 4); o = 12
    for _ in range(n): o += 12 + struct.unpack_from('<I', d, o + 8)[0]
    o += nf * 16; an = {}; tot = 0
    for _ in range(na):
        fps, wr, ls, pr, cu = struct.unpack_from('<fBBHH', d, o + 32); an[d[o:o + 32].split(b'\0')[0]] = (round(fps, 3), wr, ls, cu); tot += cu; o += 44
    o += tot * 4
    return an, {d[o + 36 * i:o + 36 * i + 32].split(b'\0')[0] for i in range(nn)}


def comprobar(a, b):
    """lo que tiene la hoja normal y le falta (o le cambia) a la de 720p"""
    (x, n), (y, m) = nombres(a), nombres(b)
    return [k.decode('latin-1') for k in x if x[k] != y.get(k)] + [k.decode('latin-1') for k in n - m]


# ---------------------------------------------------------------- las de gfx/
def letras(U, out, ttf, size, glow, tracking, cyr):
    """como build_ui.build_font: mismos anchos (el texto mide y parte igual), dibujadas a 3 veces el tamano"""
    from PIL import ImageDraw, ImageFont, ImageFilter
    from text_sheets import font_chars
    f1, f3 = ImageFont.truetype(ttf, size), ImageFont.truetype(ttf, size * D); h = sum(f1.getmetrics()); pad = 2 if glow else 0; s = Hoja(1.0)
    for c, ch in font_chars(cyr):
        adv = max(1, int(round(f1.getlength(ch))) + tracking); m = Image.new('L', ((adv + pad * 2) * D, (h + pad * 2) * D), 0)
        ImageDraw.Draw(m).text((pad * D, pad * D), ch, font=f3, fill=255)
        if glow: m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(m.filter(ImageFilter.GaussianBlur(1.5 * D)).point(lambda v: int(v * .5)))))
        im = Image.new('RGBA', m.size, (255, 255, 255, 0)); im.putalpha(m); s.crudo = True; s.add_named(f'c{c}', im, -pad * D, -pad * D); s.crudo = False
    s.write(out); return s


def hoja_gfx(n, R, S):
    g = f'{S}/gfx'; out = f'{g}/{n}.spr'
    if n == 'knight': BS.build_knight(out)
    elif n == 'enemies': BS.GEO_SCALE_STD = 1.0; BS.build_enemies(out)      # las monedas, a su tamano de verdad
    elif n == 'hud': BS.build_hud(out)
    elif n.startswith('font_'):
        import build_ui as U
        for name, ttf, size, glow, tr in U.FONTS + U.FONTS_RU:
            if name == n + '.spr': letras(U, out, U.font_file(ttf), size, glow, tr, name in [x[0] for x in U.FONTS_RU])
    elif n in ('ui', 'dialog'):
        import build_ui as U
        U.SpriteSet = Hoja
        if n == 'dialog': U.build_dialog(out)
        else:
            rv = U.RV.render_view
            def vista(esc, cx, cy, **k): a, s = rv(esc, cx, cy, 400 * D, 240 * D, **k); return con_hd(a.resize((400, 240), Image.BOX), a), s / D
            U.RV.render_view = vista; U.build_ui(out)
    elif n == 'icons':
        import build_icons as M
        M.SpriteSet = Hoja; M.main(g)
    elif n == 'areas':
        import runpy
        sys.argv = ['build_areas.py', g]; runpy.run_path(os.path.join(TOOLS, 'build_areas.py'), run_name='__main__')
    elif n == 'stagmenu':
        import build_stagmenu as M
        class H3(Hoja):
            def add_named(self, name, im, ox=0, oy=0, dens=0):
                a, x, y = ajustar(im, ox, oy); self.crudo = True; Hoja.add_named(self, name, a, x, y); self.crudo = False
        M.S = 15.0 * D; M.SpriteSet = H3; M.main(g)
    elif n in ('map', 'journal'):
        T = f'{S}/_{n}'; os.makedirs(f'{T}/gfx', exist_ok=True); os.makedirs(f'{T}/text', exist_ok=True)
        if n == 'map':
            import build_map as M
            M.SpriteSet = Hoja; M.main(T)
        else:
            import build_journal as M
            grande = Image.Image.resize
            def fit(im, h): k = h / im.height; w = max(1, int(round(im.width * k))); return con_hd(grande(im, (w, h), Image.LANCZOS), grande(im, (w * D, h * D), Image.LANCZOS))
            def resize(im, t, *a, **k): q = grande(im, t, *a, **k); return con_hd(q, grande(im, (t[0] * D, t[1] * D), *a, **k)) if im.mode == 'RGBA' else q
            M.SpriteSet = Hoja; M.fit = fit; Image.Image.resize = resize
            try: M.main(T)
            finally: Image.Image.resize = grande
        import shutil
        for d, _, fs in os.walk(f'{T}/gfx'):
            for f in fs: q = os.path.join(g, os.path.relpath(os.path.join(d, f), f'{T}/gfx')); os.makedirs(os.path.dirname(q), exist_ok=True); os.replace(os.path.join(d, f), q)
        shutil.rmtree(T)
    else: raise SystemExit('no conozco la hoja ' + n)
    return out


GFX = ['knight', 'enemies', 'hud', 'dialog', 'ui', 'font_menu', 'font_big', 'font_text', 'font_menu_ru', 'font_big_ru', 'font_text_ru', 'icons', 'areas', 'stagmenu', 'map', 'journal']
DE = {'map': ['map.spr', 'markers.spr'], 'journal': ['journal_icons.spr']}


# ---------------------------------------------------------------- los objetos de las salas
def sala(r, R, S):
    import io, contextlib
    import pack_objs_hd as M
    M.SpriteSet = Hoja; M.sheet_names = lambda p: tuple(set(x) for x in nombres(p)); t = time.time(); b = io.StringIO()
    with contextlib.redirect_stdout(b): ok = M.build(R, S, r)
    a, q = f'{R}/rooms/{r}_objs.spr', f'{S}/rooms/{r}_objs.spr'
    if not os.path.isfile(q): return None if not ok and 'no frames' in b.getvalue() else 'no se hizo: ' + b.getvalue()[-300:]
    f = comprobar(a, q)
    if f: os.remove(q); return f'le faltan {len(f)}: {f[:4]}'
    print(f'{r}: {os.path.getsize(q) / 1e6:.1f} MB, {time.time() - t:.0f} s', flush=True)


def obrero(R, S, cola, sal):
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = P; k.SetPriorityClass(P(k.GetCurrentProcess()), 0x4000)
    while True:
        r = cola.get()
        if r is None: return
        try: e = sala(r, R, S)
        except BaseException as x: e = f'{type(x).__name__}: {x}'
        sal.put((r, e))


if __name__ == '__main__':
    R, S, que = os.path.abspath(sys.argv[1]).replace('\\', '/'), os.path.abspath(sys.argv[2]).replace('\\', '/'), sys.argv[3]
    os.makedirs(f'{S}/gfx', exist_ok=True); os.makedirs(f'{S}/rooms', exist_ok=True); mal = 0
    if que == 'gfx':
        for n in sys.argv[4:] or GFX:
            t = time.time(); hoja_gfx(n, R, S)
            for f in DE.get(n, [n + '.spr']):
                falta = comprobar(f'{R}/gfx/{f}', f'{S}/gfx/{f}'); mal += bool(falta)
                print(f'== {f}: {os.path.getsize(f"{S}/gfx/{f}") / 1e6:.2f} MB, {time.time() - t:.0f} s,', f'LE FALTAN {len(falta)}: {falta[:5]}' if falta else 'mismos nombres y animaciones', flush=True)
        sys.exit(bool(mal))
    import multiprocessing as mp
    N = int(sys.argv[4]); ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    salas = sys.argv[5:] or [f[:-9] for f in sorted(os.listdir(f'{R}/rooms')) if f.endswith('_objs.spr')]
    todo = [r for r in salas if not os.path.isfile(f'{S}/rooms/{r}_objs.spr')]; cola, sal = mp.Queue(), mp.Queue(); t0 = time.time()
    for r in todo + [None] * N: cola.put(r)
    ps = [mp.Process(target=obrero, args=(R, S, cola, sal), daemon=True) for _ in range(min(N, max(1, len(todo))))]; [p.start() for p in ps]
    for _ in todo:
        while True:
            try: r, e = sal.get(timeout=20); break
            except Exception:
                if not any(p.is_alive() for p in ps): print('los procesos se cerraron antes de acabar'); sys.exit(2)
        if e: mal += 1; print(f'FALLO {r}: {e}', flush=True)
    print(f'HOJAS: {len(salas)} salas, fallos {mal}, {time.time() - t0:.0f} s', flush=True); sys.exit(bool(mal))
