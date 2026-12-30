// Entre los archivos de la capa de la Wii U
#pragma once
#include <stdbool.h>
void hkw_log(const char *fmt, ...);
bool hkw_al_frente(void);          // false: el menu HOME tiene la pantalla, no se puede dibujar
bool dibujo_iniciar(void);
void dibujo_terminar(void);
extern int g_pantallasCambiadas;   // 1: el juego en el GamePad y el mapa en la tele (L3)
void dibujo_cargando(void);        // la senal de que se esta cargando
bool hkw_aviso_gpu(int que);       // 1 dejar el aviso en la SD, 0 quitarlo, -1 mirar si esta
// un cuadro NV12 en toda la pantalla. an, al, paso: de la memoria; vw, vh: lo que se ve
void dibujo_nv12(const void *y, const void *uv, int an, int al, int paso, int vw, int vh);
bool dibujo_libre(void);            // false: hay un cuadro a medias
