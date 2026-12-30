#!/bin/sh
# Hace el programa de Windows -> salida/Hollow Knight para Wii U/   (Git Bash o MSYS2; csc viene con Windows)
#   sh construir.sh             todo         sh construir.sh ventana    solo la ventana         sh construir.sh codigo    sin volver a copiar Python
# Antes: compilar el juego de la Wii U a 720p (make -C wiiu P720=1) y tener herramientas/venv.
set -e
cd "$(dirname "$0")"; D="salida/Hollow Knight para Wii U"; mkdir -p "$D"
B=../herramientas/hd720/bc3; [ -f $B.dll ] || PATH=/ucrt64/bin:/c/msys64/ucrt64/bin:$PATH gcc -O3 -march=x86-64-v2 -shared -static -o $B.dll $B.c
case "$1" in ventana) ;; codigo) ../herramientas/venv/Scripts/python.exe -X utf8 armar.py "$D" --solo-codigo;; *) ../herramientas/venv/Scripts/python.exe -X utf8 armar.py "$D";; esac
F=C:/Windows/Microsoft.NET/Framework64/v4.0.30319
MSYS2_ARG_CONV_EXCL='*' MSYS_NO_PATHCONV=1 "$F/csc.exe" /nologo /utf8output /codepage:65001 /optimize+ /target:winexe /platform:x64 "/out:$D/Hollow Knight para Wii U.exe" \
    /win32icon:ventana/icono.ico /win32manifest:ventana/app.manifest /resource:ventana/ventana.xaml,ventana.xaml /resource:ventana/icono.ico,icono.ico \
    /r:$F/WPF/PresentationFramework.dll /r:$F/WPF/PresentationCore.dll /r:$F/WPF/WindowsBase.dll /r:$F/WPF/UIAutomationTypes.dll /r:$F/System.Xaml.dll /r:$F/System.Web.Extensions.dll \
    'ventana\App.cs' 'ventana\Textos.cs'
cp papeles/LICENSE.txt "$D/"; for f in README.txt LEEME.txt THIRD_PARTY_NOTICES.md; do sed 's/\r*$/\r/' papeles/$f > "$D/$f"; done; mkdir -p "$D/licencias"; cp papeles/licencias/* "$D/licencias/"
[ "$1" = ventana ] || ls -la "$D"
