"""Las descargas de constructor.py contra un servidor de este PC: bien, cortada, pagina caida, zip danado y programa cambiado.  descargas.py <motor> <carpeta de trabajo> <carpeta de AssetRipper> <carpeta bin de ffmpeg>"""
import sys, os, io, threading, zipfile, shutil, http.server, json
M, T, AR, FF = map(os.path.abspath, sys.argv[1:5]); shutil.rmtree(T, ignore_errors=True); os.makedirs(T + '/herramientas'); sys.argv = ['x']; sys.path.insert(0, M)
import constructor as K
def zipdir(L):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_STORED) as z: [z.writestr(n, d) for n, d in L]
    return b.getvalue()
lee = lambda p: open(p, 'rb').read(); exe = lee(AR + '/AssetRipper.GUI.Free.exe'); buenos = {'/ar.zip': zipdir([('AssetRipper.GUI.Free.exe', exe), ('capstone.dll', lee(AR + '/capstone.dll'))]), '/ar_otro.zip': zipdir([('AssetRipper.GUI.Free.exe', exe[:-1] + b'x')]),
    '/ff.zip': zipdir([('ffmpeg-x/bin/ffmpeg.exe', lee(FF + '/ffmpeg.exe')), ('ffmpeg-x/bin/ffprobe.exe', lee(FF + '/ffprobe.exe')), ('ffmpeg-x/doc/ffmpeg.html', b'')])}
veces = {}
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        veces[s.path] = v = veces.get(s.path, 0) + 1; p = s.path; d = buenos.get(p.replace('/corta1', '').replace('/danado', ''))
        if d is None: s.send_error(404); return
        if p.startswith('/danado'): d = d[:5000] + b'\0' * 9000 + d[14000:]
        s.send_response(200); s.send_header('Content-Length', str(len(d))); s.end_headers(); s.wfile.write(d[:len(d) // 3] if p.startswith('/corta1') and v == 1 else d)
h = http.server.ThreadingHTTPServer(('127.0.0.1', 0), S); threading.Thread(target=h.serve_forever, daemon=True).start(); U = f'http://127.0.0.1:{h.server_port}'; mal = 0; av = []
K.TR = T.replace('\\', '/'); K.avisar = lambda **k: av.append(k); K.M = K.Marcha(); real = K.time.sleep; K.time.sleep = lambda s: real(min(s, .1))
def di(q, ok): global mal; mal += not ok; print('BIEN ' if ok else 'MAL  ', q)
def falla(f):
    try: f()
    except K.Fallo as e: return e.codigo, e.mas.get('que')
K.AR_URL = U + '/no.zip'; di('pagina caida: lo dice', falla(K.asset_ripper) == ('descarga', 'AssetRipper') and veces['/no.zip'] == 1)
K.AR_URL = U + '/danado/ar.zip'; di('zip danado: lo intenta 3 veces y lo dice', falla(K.asset_ripper) == ('descarga', 'AssetRipper') and veces['/danado/ar.zip'] == 3)
K.AR_URL = U + '/ar_otro.zip'; di('otro programa: no lo usa y lo borra', falla(K.asset_ripper) == ('descarga', 'AssetRipper') and not os.path.exists(T + '/herramientas/AssetRipper/AssetRipper.GUI.Free.exe'))
K.AR_URL = U + '/corta1/ar.zip'; r = K.asset_ripper(); di('descarga cortada: la repite y queda bien', os.path.isfile(r) and veces['/corta1/ar.zip'] == 2 and lee(r) == exe); di('la segunda vez no baja nada', K.asset_ripper() == r and veces['/corta1/ar.zip'] == 2)
K.FF_URLS = (U + '/no2.zip', U + '/ff.zip'); d = K.ffmpeg(); di('ffmpeg: si falla la primera pagina usa la otra', sorted(os.listdir(d)) == ['ffmpeg.exe', 'ffprobe.exe'] and K.sirve_ffmpeg(d)); di('avisa cuanto lleva', any(x.get('que') == 'ffmpeg' and x.get('de', 0) > 50 for x in av)); di('no deja restos', sorted(os.listdir(T + '/herramientas')) == ['AssetRipper', 'ffmpeg'])
print('FALLOS:', mal)
