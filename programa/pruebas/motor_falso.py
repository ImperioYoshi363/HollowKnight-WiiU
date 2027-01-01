"""Hace como que es constructor.py, para probar la ventana en un minuto. FALSO=error:<codigo>|lento dice que pasa."""
import sys, json, time, os, subprocess, hashlib
def a(**k): print(json.dumps(k, ensure_ascii=False), flush=True)
o = {sys.argv[i][2:]: sys.argv[i + 1] for i in range(2, len(sys.argv) - 1, 2)}; F = os.environ.get('FALSO', ''); q = sys.argv[1]
open(os.environ['FALSO_REG'], 'a', encoding='utf-8').write(json.dumps([q, o], ensure_ascii=False) + '\n')
P = ['herramientas', 'extraer', 'indices', 'objetos', 'salas', 'empacar', 'juego', 'decorados', 'videos', 'dibujos', 'final']
if q == 'buscar':
    time.sleep(1); g = os.environ.get('FALSO_JUEGO'); a(ev='buscar', juegos=[{'de': 'Steam', 'ruta': g}] if g else [], trabajo=os.environ['FALSO_TRABAJO'], hacen=25, instalable=6, a_la_vez=6, hilos=12)
elif q == 'crear':
    W = o.get('formato') == 'wup'; P += ['instalable'] * W; a(ev='pasos', pasos=P); T = o['trabajo']; os.makedirs(T + '/work/done', exist_ok=True); open(T + '/registro.txt', 'a').write('registro de prueba\n')
    for i, p in enumerate(P):
        a(ev='paso', paso=p, estado='empieza')
        if p == 'juego': continue
        for k in range(1, 5):
            if p == 'herramientas': a(ev='avance', paso=p, p=k / 4, que='ffmpeg', mb=50 * k, de=200)
            elif p == 'extraer': a(ev='avance', paso=p, p=k / 4, que='leer')
            else: a(ev='avance', paso=p, p=k / 4, n=k * 120, de=480, sala='Town')
            if p == 'decorados': a(ev='avance', paso='juego', p=.4, n=None)
            a(ev='total', p=round((i + k / 4) / 11, 4), falta=None if i < 2 else (11 - i) * 1400); time.sleep(.12)
            if p == 'decorados' and k == 2:
                if F == 'lento': h = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)']); open(os.environ['FALSO_REG'], 'a').write(json.dumps(['hijo', h.pid]) + '\n'); time.sleep(600)
                if F.startswith('error:'): a(ev='error', codigo=F[6:], detalle='detalle de prueba', paso=p, que='ffmpeg'); sys.exit(1)
                if F == 'muere': sys.stderr.write('Traceback de prueba\n'); os._exit(3)
        if p == 'decorados': a(ev='paso', paso='juego', estado='listo', seg=1)
        a(ev='paso', paso=p, estado='listo', seg=1)
    C = T + '/Hollow Knight Wii U/wiiu/apps/HollowKnight'; os.makedirs(C, exist_ok=True); open(C + '/hollowknight.wuhb', 'wb').write(bytes(3_000_000)); os.makedirs(C + '/datos', exist_ok=True); open(C + '/datos/datos.idx', 'w').close(); os.makedirs(T + '/hkdata', exist_ok=True)
    json.dump({}, open(T + '/terminado.json', 'w'))
    if W: I = T + '/Hollow Knight Wii U (WUP)/install/HollowKnightWiiU'; os.makedirs(I, exist_ok=True); open(I + '/title.tmd', 'wb').write(bytes(5_200_000)); json.dump({'rpx': hashlib.sha1(open(os.path.dirname(os.path.abspath(__file__)) + '/consola/hollowknight.rpx', 'rb').read()).hexdigest()}, open(T + '/instalable.json', 'w'))
    a(ev='terminado', carpeta=C, seg=9)
elif q == 'sd':
    if F.startswith('error:'): a(ev='error', codigo=F[6:], detalle='', hacen=5.1, hay=2.3); sys.exit(1)
    for k in range(6): a(ev='copia', que='comparar', p=k / 6, falta=20); time.sleep(.15)
    for k in range(20): a(ev='copia', p=k / 20, mb=k, de=20, falta=300 - 15 * k); time.sleep(.15)
    a(ev='copiado', mb=20, seg=2, sin_tocar=3)
elif q == 'actualizar':
    if F.startswith('error:'): a(ev='error', codigo=F[6:], detalle=''); sys.exit(1)
    time.sleep(1.2); r = open(os.path.dirname(os.path.abspath(__file__)) + '/consola/hollowknight.rpx', 'rb').read(); n = []
    for k, c in (('pc', 'trabajo'), ('sd', 'unidad')):
        if c in o: C = o[c].rstrip('\\') + ('/Hollow Knight Wii U' if k == 'pc' else '') + '/wiiu/apps/HollowKnight/hollowknight.wuhb'; open(C, 'wb').write(b'WUHB' + bytes(74) + b'\2\0' + bytes(432) + r + b'mas'); n.append(k)
    a(ev='actualizado', cambio=n)
elif q == 'limpiar': time.sleep(1); os.rmdir(o['trabajo'] + '/hkdata'); a(ev='limpio', gb=17.4)
