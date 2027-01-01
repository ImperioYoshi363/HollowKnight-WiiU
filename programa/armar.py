"""Junta el motor del programa (Python, los conversores y el codigo de la Wii U ya compilado) en una carpeta.
Uso: python armar.py <carpeta de salida> [--solo-codigo]        --solo-codigo: no vuelve a copiar Python
Nada de esto sale del juego: se comprueba al final que no se haya colado ningun archivo suyo."""
import sys, os, shutil, subprocess, io, tarfile
A = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(A); S = os.path.abspath(sys.argv[1]); solo = '--solo-codigo' in sys.argv; M = f'{S}/motor'
def copiar(de, a, quitar=()):
    if os.path.isdir(de): shutil.copytree(de, a, dirs_exist_ok=True, ignore=lambda d, fs: [f for f in fs if f in quitar or f == '__pycache__' or f.endswith(('.pyc', '.bak'))])
    else: os.makedirs(os.path.dirname(a), exist_ok=True); shutil.copyfile(de, a)
for d in ('hk3ds', 'herramientas', 'consola'):
    if os.path.isdir(f'{M}/{d}'): shutil.rmtree(f'{M}/{d}')
for f in ('constructor.py', 'sala.py', 'sonido_videos.py'): copiar(f'{A}/conversor/{f}', f'{M}/{f}')
H = f'{R}/hk3ds'; copiar(f'{H}/LICENSE', f'{M}/hk3ds/LICENSE')
for f in os.listdir(f'{H}/tools'):
    if f.endswith('.py'): copiar(f'{H}/tools/{f}', f'{M}/hk3ds/tools/{f}')
copiar(f'{H}/tools/winfix', f'{M}/hk3ds/tools/winfix')
# tools/data tal como viene en HK3DS: build_objs.py reescribe uoroots al convertir
t = subprocess.run(['git', '-C', f'{H}/tools/data', 'archive', '--format=tar', 'HEAD', '.'], stdout=subprocess.PIPE, check=True).stdout
tarfile.open(fileobj=io.BytesIO(t)).extractall(f'{M}/hk3ds/tools/data', filter='data')
for f in os.listdir(f'{H}/source'):
    if f.endswith(('.c', '.h')): copiar(f'{H}/source/{f}', f'{M}/hk3ds/source/{f}')
for f in ('hornear.py', 'hojas.py', 'suave.py', 'videos.py', 'portada.py', 'bc3.c', 'bc3.dll'): copiar(f'{R}/herramientas/hd720/{f}', f'{M}/herramientas/hd720/{f}')
for f in ('wup.py', 'wup_titulo.py', 'wup_ver.py'): copiar(f'{R}/herramientas/{f}', f'{M}/herramientas/wup/{f}')
copiar(f'{R}/wiiu/hollowknight720.rpx', f'{M}/consola/hollowknight.rpx'); copiar(f"{os.environ.get('DEVKITPRO_WIN', 'C:/devkitPro')}/tools/bin/wuhbtool.exe", f'{M}/consola/wuhbtool.exe')
if not solo:
    P = os.path.dirname(os.path.realpath(sys._base_executable)); V = f'{R}/herramientas/venv/Lib/site-packages'; D = f'{M}/python'
    if os.path.isdir(D): shutil.rmtree(D)
    for f in ('python.exe', 'python3.dll', 'python314.dll', 'vcruntime140.dll', 'vcruntime140_1.dll', 'LICENSE.txt'): copiar(f'{P}/{f}', f'{D}/{f}')
    copiar(f'{P}/DLLs', f'{D}/DLLs', ('_tkinter.pyd', 'tcl90.dll', 'tcl9tk90.dll', 'libtommath.dll', 'python_lib.cat', 'py.ico', 'pyc.ico', 'pyd.ico', *[f for f in os.listdir(f'{P}/DLLs') if 'test' in f]))
    copiar(f'{P}/Lib', f'{D}/Lib', ('test', 'tests', 'idlelib', 'tkinter', 'turtledemo', 'ensurepip', 'site-packages', 'turtle.py', 'pydoc_data'))
    for f in sorted(os.listdir(V)):
        if f.lower().startswith(('numpy', 'pil', 'yaml', '_yaml', 'pyyaml', 'cryptography', 'cffi', '_cffi', 'pycparser')): copiar(f'{V}/{f}', f'{D}/Lib/site-packages/{f}', ('tests', 'f2py', 'include', '_examples'))
mal = [os.path.join(d, f) for d, _, fs in os.walk(S) for f in fs if f.lower().endswith(('.png', '.jpg', '.ogg', '.wav', '.spr', '.lyr', '.pak', '.idx', '.unity', '.prefab', '.asset', '.wuhb', '.romfs', '.room', '.obj', '.hkv', '.mp4', '.ttf', '.otf'))]
if mal: sys.exit(f'hay archivos que no deberian ir: {mal[:8]}')
print('motor:', sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(M) for f in fs) // 10**6, 'MB')
