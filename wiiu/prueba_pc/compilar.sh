#!/bin/sh
# Compila en la PC (msys2 ucrt64), solo lo que cambio: original.exe = el simulador de HK3DS; prueba.exe = el motor con la capa de la Wii U.
# Uso: sh compilar.sh <carpeta de salida>
export PATH=/c/msys64/ucrt64/bin:$PATH
A=$(cd "$(dirname "$0")" && pwd); H=$A/../../hk3ds; O=${1:-$A/build}; mkdir -p "$O/o1" "$O/o2"; O=$(cd "$O" && pwd)
generar() { cat > "$O/tmp" && { cmp -s "$O/tmp" "$1" || cp "$O/tmp" "$1"; }; }
sed 's/^#undef mkdir/#undef mkdir\n#define mkdir mkdir2/' "$H/host/host.c" | generar "$O/host_win.c"
# en la prueba el modo aditivo tiene que llegar a C3D_AlphaBlend, como en la consola
sed '/^void gfx_additive/,/^}/s/#ifdef __HOST__/#if 0/' "$H/source/gfx.c" | generar "$O/gfx_wiiu.c"
REN=; for f in C3D_TexInit C3D_TexDelete C2D_CreateScreenTarget C2D_SceneBegin C2D_TargetClear C3D_FrameBegin C3D_FrameEnd C2D_DrawImageAt C2D_DrawImage C2D_DrawTriangle C2D_DrawRectSolid GSPGPU_FlushDataCache; do REN="$REN -D$f=orig_$f"; done
cd "$H"
C1="gcc -O2 -w -D__HOST__ -DPRUEBA_HOST -include $A/prueba.h -Ihost -Isource"
C2="gcc -O2 -w -D__HOST__ -DHK_720 -include $A/prueba.h -I$A/falso -I$A/../include -Isource -idirafter host"
# los .h del motor cambian poco; si cambian, borrar la carpeta de salida
n=0
cc() { src=$1; obj=$2; shift 2; [ "$obj" -nt "$src" ] && return; ( "$@" -c "$src" -o "$obj" 2>&1 | head -12 ) & n=$((n + 1)); [ $((n % 10)) = 0 ] && wait; }
for f in source/*.c; do b=$(basename $f .c); [ $b = heaps ] && continue
  cc $f "$O/o1/$b.o" $C1
  [ $b = gfx ] && f="$O/gfx_wiiu.c"
  cc "$f" "$O/o2/$b.o" $C2
done
cc "$O/host_win.c" "$O/o1/host.o" $C1
cc "$O/host_win.c" "$O/o2/host.o" $C1 $REN
[ "$A/../source/sonido.c" -nt "$O/o2/prueba.o" ] && rm -f "$O/o2/prueba.o"
[ "$A/falso/gx2_falso.h" -nt "$O/o2/prueba.o" ] && rm -f "$O/o2/prueba.o" "$O/o2/dibujo.o"
cc "$A/../source/dibujo.c" "$O/o2/dibujo.o" gcc -DPRUEBA_PC -O2 -Wall -Wno-missing-braces -Wno-misleading-indentation -include $A/prueba.h -I$A/falso -I$A/../include
cc "$A/prueba.c" "$O/o2/prueba.o" gcc -O2 -w -include $A/prueba.h -I$A/falso -I$A/../include
wait
cd "$O"
( gcc o1/*.o -lm -lpthread -o original.exe 2>&1 | grep -v 'in function' | head -20 ) &
( gcc o2/*.o -lm -lpthread -o prueba.exe 2>&1 | grep -v 'in function' | head -20 ) &
wait; ls -la *.exe
