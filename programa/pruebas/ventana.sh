#!/bin/sh
# Todas las partes de ventana.ps1 a la vez.  sh pruebas/ventana.sh <carpeta para las fotos> [partes...]
cd "$(dirname "$0")/.."; O="$1"; shift; E=$(cygpath -w "$PWD/salida/Hollow Knight para Wii U/Hollow Knight para Wii U.exe"); P=$(cygpath -w "$PWD/${PYDIR:-salida/Hollow Knight para Wii U/motor/python}")
mkdir -p "$O"; [ $# -gt 0 ] || set -- entero parar fallos faltan sd
for p in "$@"; do powershell.exe -NoProfile -ExecutionPolicy Bypass -File pruebas/ventana.ps1 "$E" "$(cygpath -w "$O")\\$p" "$P" $p > "$O/$p.txt" 2>&1 & done; wait
for p in "$@"; do echo "--- $p"; cat "$O/$p.txt"; done
