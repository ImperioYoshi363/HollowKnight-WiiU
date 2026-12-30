"""Icono y pantallas de carga de la version 720p, con el arte de la copia del juego que hay en esta PC (no se distribuye).
Uso: python portada.py <mascara.png> <library_hero.jpg> <logo.png> <salida>
  mascara: el icono de 256x256 de hollow_knight.exe; los otros dos, los de la biblioteca de Steam (appcache/librarycache/367520).
  Sin library_hero.jpg (copias que no son de Steam) se pone "-" y el fondo se hace con la mascara."""
import sys
from PIL import Image, ImageFilter, ImageChops
mas, hero, logo, sal = sys.argv[1:5]; LZ = Image.LANCZOS
def resplandor(t, centro, borde, cx=.5, cy=.5, r=.75):
    w, h = t; im = Image.new('RGB', t); p = im.load()
    for y in range(h):
        for x in range(w):
            d = min(1, (((x / w - cx) ** 2 + ((y / h - cy) * h / w) ** 2) ** .5) / r); d = d * d * (3 - 2 * d); p[x, y] = tuple(round(a + (b - a) * d) for a, b in zip(centro, borde))
    return im
# icono: a 4x y luego reducido, con un halo detras para que se lea en pequeno
m = Image.open(mas).convert('RGBA'); m = m.crop(m.getbbox()); T = 512; e = T * .80 / max(m.size); m = m.resize((round(m.width * e), round(m.height * e)), LZ)
i = resplandor((T, T), (58, 104, 176), (6, 10, 30), r=.72); pos = ((T - m.width) // 2, (T - m.height) // 2)
h = Image.new('L', (T, T)); h.paste(m.getchannel('A'), pos); h = h.filter(ImageFilter.GaussianBlur(26)).point(lambda v: v * 150 // 255); i.paste((150, 200, 255), (0, 0), h); i.paste(m, pos, m)
i.resize((128, 128), LZ).save(f'{sal}/icon.png')
# pantalla de carga: el Caballero a la derecha y el titulo a la izquierda, como en la portada
if hero != '-': f = Image.open(hero).convert('RGB'); an = f.height * 16 / 9; x0 = min(490 * f.width / 1920, f.width - an); f = f.resize((1280, 720), LZ, box=(x0, 0, x0 + an, f.height))
else:
    f = resplandor((1280, 720), (44, 74, 128), (6, 9, 26), cx=.74, r=.62); q = Image.open(mas).convert('RGBA'); q = q.crop(q.getbbox()); e = 330 / max(q.size); q = q.resize((round(q.width * e), round(q.height * e)), LZ); p = (947 - q.width // 2, 360 - q.height // 2)
    h = Image.new('L', f.size); h.paste(q.getchannel('A'), p); h = h.filter(ImageFilter.GaussianBlur(40)).point(lambda v: v * 130 // 255); f.paste((150, 200, 255), (0, 0), h); f.paste(q, p, q)
g = Image.open(logo).convert('RGBA'); g = g.crop(g.getbbox()); e = 520 / g.width; g = g.resize((520, round(g.height * e)), LZ)
def poner(f, g, x, y, s):
    n = Image.new('L', f.size); n.paste(g.getchannel('A'), (x, y)); n = n.filter(ImageFilter.GaussianBlur(s)).point(lambda v: min(255, v * 200 // 255)); f.paste((4, 8, 34), (0, 0), n); f.paste(g, (x, y), g)
poner(f, g, 40, 350 - g.height // 2, 22); f.save(f'{sal}/splash_tv.png'); f.resize((854, 480), LZ).save(f'{sal}/splash_drc.png')
