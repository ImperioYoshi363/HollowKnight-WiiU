"""El programa se actualiza a mitad de una conversion: lo que build_objs.py apunto (uoroots) no se pierde, aunque el cambio se corte en
cualquier punto.  cambio.py <carpeta del motor, sin python> <carpeta temporal nueva>"""
import sys, os, json, shutil
M, T = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'conversor'))
import constructor as C
C.TR = T.replace('\\', '/'); C.AQUI = f'{C.TR}/motor'; ec = f'{C.TR}/work/programa.json'; U = 'hk3ds/tools/data/uoroots'; mal = 0
os.makedirs(f'{C.TR}/work'); shutil.copytree(M, C.AQUI, ignore=lambda d, fs: [f for f in fs if f in ('python', '__pycache__')]); original = open(f'{C.AQUI}/{U}/Abyss_03_c.txt', encoding='utf-8').read()
def ve(ok, q):
    global mal
    mal += not ok; print('bien' if ok else 'MAL ', q)
def leer():
    try: return json.load(open(ec))
    except OSError: return {}
def sala(): return open(f'{C.TR}/programa/{U}/Abyss_03_c.txt', encoding='utf-8').read()
def preparar(marca):
    C.cambiar_programa(leer(), marca, ec); open(f'{C.TR}/programa/{U}/Abyss_03_c.txt', 'w', encoding='utf-8').write('APUNTADO\n'); os.makedirs(f'{C.TR}/work/done/objects.rooms', exist_ok=True)
C.cambiar_programa(leer(), 'v0', ec); ve(sala() == original, 'carpeta nueva: los de fabrica'); preparar('v1')
C.cambiar_programa(leer(), 'v2', ec); ve(sala() == 'APUNTADO\n' and leer() == {'marca': 'v2', 'conversor': C.CONVERSOR}, 'version nueva: conserva lo apuntado')
ve(not os.path.exists(f'{C.TR}/work/uoroots'), 'no deja copias sueltas')
# cortar en cada operacion de disco del cambio, una por una
class Corte(BaseException): pass
real = {k: getattr(m, n) for k, (m, n) in {'copytree': (shutil, 'copytree'), 'replace': (os, 'replace'), 'borrar': (C, 'borrar'), 'remove': (os, 'remove')}.items()}; donde = {'copytree': shutil, 'replace': os, 'borrar': C, 'remove': os}
corte = 0; v = 3
while True:
    corte += 1; v += 1; van = [0]
    def tramposo(k):
        def f(*a, **q):
            van[0] += 1
            if van[0] == corte:
                if k == 'copytree': real[k](*a, **q); os.path.isfile(f'{a[1]}/constructor.py') and real['remove'](f'{a[1]}/constructor.py')       # a medio copiar
                if k == 'borrar' and os.path.isdir(a[0]) and os.path.isdir(f'{a[0]}/hk3ds'): shutil.rmtree(f'{a[0]}/hk3ds')                   # a medio borrar
                raise Corte
            return real[k](*a, **q)
        return f
    for k in ('copytree', 'replace', 'borrar'): setattr(donde[k], k, tramposo(k))
    try: C.cambiar_programa(leer(), f'v{v}', ec); entero = True
    except Corte: entero = False
    for k in real: setattr(donde[k], k, real[k])
    if entero: break
    if leer().get('marca') != f'v{v}' or not os.path.isdir(f'{C.TR}/programa'): C.cambiar_programa(leer(), f'v{v}', ec)
    ve(sala() == 'APUNTADO\n' and os.path.isfile(f'{C.TR}/programa/constructor.py') and os.path.isdir(f'{C.TR}/work/done/objects.rooms'), f'cortado en la operacion {corte}: al volver, sigue lo apuntado')
real['borrar'](f'{C.TR}/programa'); C.cambiar_programa(leer(), 'v90', ec); ve(sala() == original and not os.path.isdir(f'{C.TR}/work/done'), 'alguien borro la carpeta programa: rehace desde los objetos, no sigue con datos malos')
preparar('v91'); C.CONVERSOR += 1; C.cambiar_programa(leer(), 'v92', ec); ve(sala() == original and not os.path.isdir(f'{C.TR}/work/done') and leer()['conversor'] == C.CONVERSOR, 'otra version de la conversion: empieza de nuevo')
print('FALLOS', mal, f'({corte - 1} cortes)')
