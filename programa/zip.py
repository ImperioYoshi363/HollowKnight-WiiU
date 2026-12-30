"""salida/Hollow Knight para Wii U -> salida/Hollow-Knight-para-Wii-U-<version>.zip  (sin __pycache__; se comprueba que no queden huecos en los textos)"""
import os, sys, zipfile, re
A = os.path.dirname(os.path.abspath(__file__)); N = 'Hollow Knight para Wii U'; D = f'{A}/salida/{N}'; V = '1.0'; Z = f'{A}/salida/Hollow-Knight-para-Wii-U-{V}.zip'
for f in ('LEEME.txt', 'README.txt'):
    h = re.findall('@@[A-Z_]+@@', open(f'{D}/{f}', encoding='utf-8').read())
    if h: print('OJO: faltan datos en', f, h)
L = sorted(os.path.join(d, f) for d, _, fs in os.walk(D) for f in fs if '__pycache__' not in d and not f.endswith(('.pyc', '.ini', '.log')))
with zipfile.ZipFile(Z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in L: z.write(p, f'{N}/' + os.path.relpath(p, D).replace('\\', '/'))
print(len(L), 'archivos,', os.path.getsize(Z) // 10**6, 'MB; la ruta mas larga:', max(len(os.path.relpath(p, D)) for p in L))
