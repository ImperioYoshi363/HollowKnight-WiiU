"""El icono del programa (icono.ico): un GamePad dibujado aqui, nada del juego."""
from PIL import Image, ImageDraw, ImageFilter
import os
G = 1024; im = Image.new('RGBA', (G, G)); d = ImageDraw.Draw(im)
fondo = Image.new('RGBA', (G, G))
for y in range(G):
    t = y / G; ImageDraw.Draw(fondo).line([(0, y), (G, y)], (int(38 - 20 * t), int(58 - 32 * t), int(104 - 52 * t), 255))
m = Image.new('L', (G, G)); ImageDraw.Draw(m).rounded_rectangle((24, 24, G - 24, G - 24), 220, 255); im.paste(fondo, (0, 0), m)
luz = Image.new('RGBA', (G, G)); ImageDraw.Draw(luz).ellipse((330, 330, 694, 694), fill=(150, 205, 255, 190)); luz = luz.filter(ImageFilter.GaussianBlur(90)); im.alpha_composite(Image.composite(luz, Image.new('RGBA', (G, G)), m))
c = (238, 245, 255, 255); o = (18, 28, 54, 255)
d = ImageDraw.Draw(im); d.rounded_rectangle((110, 300, 914, 744), 120, c); d.rounded_rectangle((300, 366, 724, 678), 26, o)
d.ellipse((168, 380, 254, 466), o); d.ellipse((770, 380, 856, 466), o)
d.rounded_rectangle((196, 522, 226, 632), 10, o); d.rounded_rectangle((156, 562, 266, 592), 10, o)
for x, y in ((813, 528), (813, 624), (765, 576), (861, 576)): d.ellipse((x - 21, y - 21, x + 21, y + 21), o)
f = (156, 203, 255, 255); d.rounded_rectangle((482, 412, 542, 548), 16, f); d.polygon([(418, 530), (606, 530), (512, 634)], f)      # una flecha: "mételo en la consola"
im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icono.ico'), sizes=[(s, s) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
import sys
if len(sys.argv) > 1: im.resize((256, 256), Image.LANCZOS).save(sys.argv[1])
