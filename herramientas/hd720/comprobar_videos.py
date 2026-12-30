"""Comprueba los .hkv de 720p: los decodifica en la PC y los compara con el original (parecido SSIM, 1 = identico).
Uso: python comprobar_videos.py <datos> <carpeta temporal>"""
import sys, os, re, struct, subprocess
from concurrent.futures import ThreadPoolExecutor
D, T = [os.path.abspath(x) for x in sys.argv[1:3]]; B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ffmpeg', 'bin')
def uno(f):
    n = f[:-4]; x = open(f'{D}/videos720/{f}', 'rb').read(); m, w, h, fps, k = struct.unpack_from('<4sHHfI', x); q = struct.unpack_from(f'<{k + 1}I', x, 16); assert m == b'HKV2' and q[-1] == len(x) and list(q) == sorted(q)
    # cada cuadro lleva un solo NAL de imagen, y el primero ademas sus parametros (7 y 8)
    t0 = [x[q[0] + i.end()] & 31 for i in re.finditer(b'\0\0\1', x[q[0]:q[1]])]
    varios = sum(sum((x[a + i.end()] & 31) in (1, 5) for i in re.finditer(b'\0\0\1', x[a:b])) != 1 for a, b in zip(q, q[1:]))
    p = f'{T}/{n}.264'; open(p, 'wb').write(x[q[0]:])
    o = f'{D}/hkdata/ex/VideoClip/{n}.mp4'
    r = subprocess.run([f'{B}/ffmpeg.exe', '-hide_banner', '-r', str(fps), '-f', 'h264', '-i', p, '-i', o, '-lavfi',
        '[1:v]pad=max(iw\\,ceil(ih*16/9/2)*2):max(ih\\,ceil(iw*9/16/2)*2):(ow-iw)/2:(oh-ih)/2,scale=1280:720:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt601:out_range=pc,format=yuv420p,setpts=PTS-STARTPTS[o];[0:v]setpts=PTS-STARTPTS[v];[v][o]ssim', '-f', 'null', '-'], capture_output=True, text=True, errors='replace').stderr
    s = re.findall(r'SSIM.*All:([\d.]+)', r); c = re.findall(r'frame=\s*(\d+)', r)
    return f'{n}: {k} cuadros, decodificados {c[-1] if c else "?"}, SSIM {s[-1] if s else r[-300:]}; NAL del primero {t0}; con otra cosa que un NAL de imagen: {varios}'
with ThreadPoolExecutor(5) as e:
    for l in e.map(uno, sorted(f for f in os.listdir(f'{D}/videos720') if f.endswith('.hkv'))): print(l, flush=True)
