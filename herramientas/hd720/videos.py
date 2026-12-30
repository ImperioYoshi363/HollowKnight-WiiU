"""Cinematicas a 720p para el decodificador H.264 de la Wii U, desde los videos originales (1080p).
Uso: HKDATA=... python videos.py <datos> [Nombre ...]     -> <datos>/videos720/<Nombre>.hkv
.hkv: "HKV2", u16 ancho, u16 alto, f32 cuadros por segundo, u32 cuadros, u32 posiciones[cuadros + 1], y los cuadros en
H.264 Annex B (todo en little endian, como el HKV1 de build_video.py, que lleva JPEG).
Colores en BT.601 de rango completo, que es lo que espera el sombreador; sin cuadros B: salen en el orden en que entran."""
import sys, os, re, struct, subprocess, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'hk3ds', 'tools'))
from build_video import ref_assets
D = os.path.abspath(sys.argv[1]); S = f'{D}/videos720'; os.makedirs(S, exist_ok=True)
B = os.environ.get('HK_FFMPEG') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ffmpeg', 'bin')
def datos_de(p):
    r = subprocess.run([f'{B}/ffprobe.exe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate,color_range', '-of', 'default=nw=1', p], capture_output=True, text=True, check=True).stdout
    d = dict(l.split('=', 1) for l in r.split()); a, b = d['r_frame_rate'].split('/'); return int(d['width']), int(d['height']), int(a) / int(b), d['color_range'] == 'pc'
def unidades(b):
    """los NAL, juntados por cuadro; cada cuadro empieza con un delimitador (tipo 9), que se quita junto con los SEI (6)"""
    p = [m.start() for m in re.finditer(b'\0\0\1', b)] + [len(b)]; c = []
    for i, j in zip(p, p[1:]):
        n = b[i + 3:j]; n = n.rstrip(b'\0') if j < len(b) else n; t = n[0] & 31
        if t == 9: c.append(b'')
        elif t != 6: c[-1] += b'\0\0\0\1' + n
    return c
def convertir(x):
    n, clip = x; w, h, fps, pc = datos_de(clip); W, H = 1280, 720
    # los que no son 16:9 llevan barras negras: todos quedan del mismo tamano
    a = max(w, -(-h * 16 // 9)); a += a & 1; b = max(h, -(-a * 9 // 16)); b += b & 1; marco = f'pad={a}:{b}:(ow-iw)/2:(oh-ih)/2,' if abs(w * 9 - h * 16) > 16 else ''
    f = marco + f'scale={W}:{H}:flags=lanczos+accurate_rnd+full_chroma_int:in_color_matrix=bt709:in_range={"pc" if pc else "tv"}:out_color_matrix=bt601:out_range=pc,format=yuv420p'
    b = subprocess.run([f'{B}/ffmpeg.exe', '-v', 'error', '-i', clip, '-an', '-vf', f, '-r', str(fps), '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-profile:v', 'high', '-level', '4.0', '-threads', '3',
        '-x264-params', 'bframes=0:ref=3:keyint=60:slices=1:aud=1:fullrange=on:colormatrix=smpte170m:vbv-maxrate=16000:vbv-bufsize=8000', '-f', 'h264', '-'], capture_output=True)
    if b.returncode or b.stderr: raise SystemExit(f'{n}: {b.stderr.decode(errors="replace")[:400]}')
    c = unidades(b.stdout); assert c and all(c), n; pos = 16 + 4 * (len(c) + 1); q = []
    for u in c: q.append(pos); pos += len(u)
    q.append(pos)
    with open(f'{S}/{n}.tmp', 'wb') as g: g.write(b'HKV2' + struct.pack('<HHfI', W, H, fps, len(c)) + struct.pack(f'<{len(q)}I', *q) + b''.join(c))
    os.replace(f'{S}/{n}.tmp', f'{S}/{n}.hkv')
    print(f'{n}: {len(c)} cuadros {W}x{H} a {fps:g}, {pos / 1e6:.1f} MB, {pos * 8 / 1e6 / (len(c) / fps):.1f} Mbps, el mayor {max(map(len, c)) // 1024} KB', flush=True)
    return pos
if __name__ == '__main__':
    t = time.time(); r = ref_assets(); solo = sys.argv[2:]; L = [(n, c) for n, (c, _) in r.items() if not solo or n in solo]
    L.sort(key=lambda x: -os.path.getsize(x[1]))
    with ThreadPoolExecutor(4) as e: T = sum(e.map(convertir, L))
    print(f'LISTO: {len(L)} videos, {T / 1e6:.0f} MB, {time.time() - t:.0f} s')
