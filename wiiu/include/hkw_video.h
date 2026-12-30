// Cinematicas en H.264 con el decodificador de la Wii U (video_hd.c); las usa ../hk3ds/source/video.c
#pragma once
#include <3ds.h>
#include <stdbool.h>
bool hkw_video_abrir(int w, int h);
bool hkw_video_reabrir(void);                           // si abrio pero no da imagen: cerrarlo y abrirlo de nuevo
void hkw_video_cerrar(void);
bool hkw_video_lugar(void);                             // cabe otro cuadro
void hkw_video_meter(const u8 *d, u32 n, int cuadro);   // en orden
void hkw_video_vaciar(void);                            // ya no hay mas: que salgan los que faltan
int hkw_video_poner(int cuadro);                        // deja puesto el ultimo que no pase de "cuadro"; cual es, o -1
void hkw_video_dibujar(void);                           // en toda la pantalla (16:9), tambien en las barras de los lados
bool hkw_al_frente(void);                               // false: el menu HOME esta delante y todo espera
