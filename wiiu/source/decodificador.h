// Decodificador H.264 por hardware de la Wii U (h264.rpl de wut), para videos con cuadros B: la salida puede venir en
// otro orden que la entrada, y cada cuadro sale con el tiempo que le toca. Los cuadros son NV12: plano Y ("pitch" bytes
// por renglon) y despues el plano UV (U y V intercalados, la mitad de alto).
// Todo desde el hilo principal y solo con la app al frente: con el menu HOME abierto las funciones del decodificador no
// regresan (visto en GreenU).
#pragma once
#include <stdint.h>

typedef struct
{
   const uint8_t *y;
   const uint8_t *uv;
   int32_t width, height, pitch;
   int32_t cropLeft, cropRight, cropTop, cropBottom;
   int64_t ptsUs;
   int buf; // para dec_soltar
} FrameNV12;

// Pide la memoria (una vez, al arrancar). 0 si funciono.
int dec_reservar(int ancho, int alto);
// Lo deja listo para un video; si ya estaba abierto por el anterior, sigue tal cual. 0 si funciono.
int dec_abrir(int ancho, int alto);
// Lo cierra y lo abre de nuevo en la misma memoria. 0 si funciono.
int dec_reabrir(void);
int dec_abierto(void);
// Se acabo un video: queda abierto para el siguiente. Los cuadros que se sacaron dejan de valer.
void dec_fin(void);
// Cierra y suelta la memoria. Solo con la app al frente.
void dec_terminar(void);

// 1 si hay donde poner otro cuadro (si no, primero hay que soltar alguno).
int dec_hay_lugar(void);
// Decodifica un cuadro (Annex B). 0 si funciono; si no, el codigo de H264DECExecute.
int32_t dec_meter(const uint8_t *au, uint32_t len, int64_t ptsUs);
// Al final del video: que salgan los cuadros que se quedaron adentro.
void dec_vaciar(void);
// El siguiente cuadro que salio (hay que soltarlo con dec_soltar despues de usarlo). 0 si no hay.
int dec_sacar(FrameNV12 *f);
void dec_soltar(int buf);
// Promedio de lo que tarda un cuadro, en microsegundos, y cuantos han fallado en este video.
void dec_estad(uint32_t *us, uint32_t *errores);
