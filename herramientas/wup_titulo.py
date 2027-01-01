"""Arma la carpeta de un titulo de Wii U (code/, content/, meta/) a partir del .rpx y las imagenes del .wuhb.
Uso: python wup_titulo.py <juego.rpx> <carpeta con icon.png, splash_tv.png, splash_drc.png y mascara_original.png> <carpeta de salida>
Los paquetes del juego, para el completo, se le dan a wup.py. Con --prueba, los datos se leen de la SD."""
import os, shutil, struct, subprocess, sys
from PIL import Image

ID = 0x0005000010484B00                     # 484B = "HK": lejos de los titulos de tienda (0005000010100000-0005000010220000)
GRUPO = (ID >> 8) & 0xFFFF
NOMBRE, AUTOR, CODIGO = 'Hollow Knight', 'HK3DS', 'WUP-P-HKWU'
IDIOMAS = 'ja en fr de it es zhs ko nl pt ru zht'.split()
CAB = '<?xml version="1.0" encoding="utf-8"?>\n'

def nodo(n, tipo, largo, v): return f'  <{n} type="{tipo}" length="{largo}">{v}</{n}>\n'
def u(n, v): return nodo(n, 'unsignedInt', 4, v)
def h(n, v, b=4): return nodo(n, 'hexBinary', b, f'{v:0{b * 2}X}')
def t(n, v, b): return nodo(n, 'string', b, v)

def app_xml():
    return (CAB + '<app type="complex" access="777">\n' + u('version', 1) + h('os_version', 0x000500101000400A, 8) + h('title_id', ID, 8)
            + h('title_version', 0, 2) + u('sdk_version', 21212) + h('app_type', 0x80000000) + h('group_id', GRUPO) + h('os_mask', 0, 32) + '</app>\n')

def cos_xml(rpx):
    # memoria como la que da Aroma a un .wuhb (1 GB, sin generar codigo); permisos completos: la SD los necesita
    s = CAB + '<app type="complex" access="777">\n' + u('version', 1) + u('cmdFlags', 0) + t('argstr', rpx, 4096)
    s += h('avail_size', 0) + h('codegen_size', 0) + h('codegen_core', 1) + h('max_size', 0x40000000) + h('max_codesize', 0x02000000)
    s += '  <permissions type="complex">\n'
    for i, g in enumerate([1, 3, 9, 12, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]):
        s += f'  <p{i} type="complex">\n' + u('group', g) + h('mask', 0xFFFFFFFFFFFFFFFF, 8) + f'  </p{i}>\n'
    s += '  </permissions>\n'
    for n in ('default_stack', 'default_redzone'):
        for i in range(3): s += h(f'{n}{i}_size', 0)
    for i in range(3): s += h(f'exception_stack{i}_size', 0x1000)
    return s + '</app>\n'

def meta_xml():
    s = CAB + '<menu type="complex" access="777">\n' + u('version', 1) + t('product_code', CODIGO, 32) + t('content_platform', 'WUP', 32)
    s += t('company_code', '0001', 8) + t('mastering_date', '', 32) + u('logo_type', 0)
    for n in 'app_launch_type invisible_flag no_managed_flag no_event_log no_icon_database'.split(): s += h(n, 0)
    s += h('launching_flag', 4) + h('install_flag', 0) + u('closing_msg', 1) + u('title_version', 0) + h('title_id', ID, 8) + h('group_id', GRUPO)
    s += h('boss_id', 0, 8) + h('os_version', 0x000500101000400A, 8) + h('app_size', 0, 8)
    # las partidas van en la SD: la consola solo reserva 4 MB
    s += h('common_save_size', 0x400000, 8) + h('account_save_size', 0, 8) + h('common_boss_size', 0, 8) + h('account_boss_size', 0, 8)
    s += u('save_no_rollback', 0) + h('join_game_id', 0) + h('join_game_mode_mask', 0, 8) + u('bg_daemon_enable', 1)
    for n in 'olv_accesskey wood_tin e_manual e_manual_version'.split(): s += u(n, 0)
    s += h('region', 0xFFFFFFFF)
    for n, v in zip('cero esrb bbfc usk pegi_gen pegi_fin pegi_prt pegi_bbfc cob grb cgsrr oflc reserved0 reserved1 reserved2 reserved3'.split(),
                    [128, 128, 192, 128, 128, 192, 128, 128, 128, 128, 128, 128, 192, 192, 192, 192]): s += u('pc_' + n, v)
    for n in 'nunchaku classic urcc board usb_keyboard etc'.split(): s += u('ext_dev_' + n, int(n == 'urcc'))      # urcc = Pro Controller
    s += t('ext_dev_etc_name', '', 512) + u('eula_version', 0) + u('drc_use', 1) + u('network_use', 0) + u('online_account_use', 0) + u('direct_boot', 0)
    for i, v in enumerate([0x00010002, 0, 0, 0, 0, 0, 3, 0]): s += h(f'reserved_flag{i}', v)
    for n, v, b in (('longname', NOMBRE, 512), ('shortname', NOMBRE, 256), ('publisher', AUTOR, 256)):
        for i in IDIOMAS: s += t(f'{n}_{i}', v, b)
    for i in range(32): s += h(f'add_on_unique_id{i}', 0)
    return s + '</menu>\n'

def tga(im, tam, bits, destino):
    im = im.convert('RGBA' if bits == 32 else 'RGB')
    if im.size != tam: im = im.resize(tam, Image.LANCZOS)
    d = im.tobytes('raw', 'BGRA' if bits == 32 else 'BGR', 0, -1)      # de abajo arriba, como las del sistema
    cab = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, *tam, bits, 8 if bits == 32 else 0)
    with open(destino, 'wb') as f: f.write(cab + d + bytes(8) + b'TRUEVISION-XFILE.\0')

FFMPEG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ffmpeg', 'bin', 'ffmpeg.exe')
def pelicula(mascara, destino, ffmpeg=FFMPEG):
    # La consola no abre un titulo sin bootMovie.h264 (error 157-1101; Cemu no lo mira). Va en una franja blanca bajo la portada.
    # Como las oficiales: 256x128, 62 cuadros a 29.97, H.264 High 2.0 con x264 a 512 kbit/s. Aqui la mascara aparece y se queda
    m = mascara.convert('RGBA'); m = m.crop(m.getbbox()); al = 112; m = m.resize((round(m.width * al / m.height), al), Image.LANCZOS); d = b''
    for i in range(62):
        t = min(1, max(0, (i - 4) / 18)); t = t * t * (3 - 2 * t); f = Image.new('RGB', (256, 128), 'white')
        f.paste(m, ((256 - m.width) // 2, 8 + round(10 * (1 - t))), m.getchannel('A').point(lambda a: round(a * t))); d += f.tobytes()
    subprocess.run([ffmpeg, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '256x128', '-r', '2997/100', '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
                    '-profile:v', 'high', '-level:v', '2.0', '-b:v', '512k', '-pix_fmt', 'yuv420p', '-x264-params', 'ref=3:bframes=3:b-pyramid=2:keyint=250:scenecut=40:threads=1',
                    '-f', 'h264', destino], input=d, check=True, capture_output=True, creationflags=0x08000000)

def sonido(destino, segundos=6):
    # 0 = tele y GamePad, 0 = desde donde repite, y luego PCM de 16 bits estereo a 48 kHz: silencio
    with open(destino, 'wb') as f: f.write(struct.pack('>II', 0, 0) + bytes(48000 * 4 * segundos))

def armar(rpx, imagenes, salida, prueba=False):
    """en imagenes, ademas de icon.png y las dos pantallas: bootMovie.h264 ya hecha, o mascara_original.png para hacerla"""
    if os.path.exists(salida): raise FileExistsError(salida)
    for c in ('code', 'content', 'meta'): os.makedirs(os.path.join(salida, c))
    nombre = 'hollowknight.rpx'; shutil.copyfile(rpx, os.path.join(salida, 'code', nombre))
    for r, s in (('code/app.xml', app_xml()), ('code/cos.xml', cos_xml(nombre)), ('meta/meta.xml', meta_xml())):
        with open(os.path.join(salida, r), 'w', encoding='utf-8', newline='\n') as f: f.write(s)
    a = lambda n: Image.open(os.path.join(imagenes, n)); m = lambda n: os.path.join(salida, 'meta', n)
    tga(a('icon.png'), (128, 128), 32, m('iconTex.tga')); tga(a('splash_tv.png'), (1280, 720), 24, m('bootTvTex.tga'))
    tga(a('splash_drc.png'), (854, 480), 24, m('bootDrcTex.tga')); tga(Image.new('RGBA', (170, 42), (255, 255, 255, 0)), (170, 42), 32, m('bootLogoTex.tga'))
    hecha = os.path.join(imagenes, 'bootMovie.h264'); shutil.copyfile(hecha, m('bootMovie.h264')) if os.path.isfile(hecha) else pelicula(a('mascara_original.png'), m('bootMovie.h264')); sonido(m('bootSound.btsnd'))
    if prueba:
        with open(os.path.join(salida, 'content', 'leeme.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('Instalable de prueba: los datos del juego se leen de SD:/wiiu/apps/HollowKnight/datos\n')

if __name__ == '__main__':
    if len(sys.argv) not in (4, 5): raise SystemExit(__doc__)
    armar(*sys.argv[1:4], '--prueba' in sys.argv); print('titulo %016X armado en %s' % (ID, sys.argv[3]))
