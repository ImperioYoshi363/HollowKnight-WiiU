// Los datos del juego en pocos archivos grandes (herramientas/empaquetar.py) con un indice que se queda en la memoria.
// En la SD, abrir un archivo de una carpeta con miles obliga a la consola a recorrerla: unos 0,8 s si el archivo no esta.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
bool paquete_abrir(const char *carpeta);                        // carpeta/datos.idx + carpeta/d000.pak ...
int paquete_buscar(const char *nombre);                         // "rooms/Town.obj" -> su numero, o -1
uint32_t paquete_tam(int i);
int paquete_leer(int i, uint32_t pos, void *a, uint32_t n);     // bytes leidos, o -1. Se puede llamar desde varios hilos
const char *paquete_en_carpeta(const char *carpeta, int *it);   // recorre los nombres de una carpeta ("rooms"); NULL al acabar
typedef struct { uint32_t lecturas, ms; uint64_t bytes; } PaqueteCuenta;
extern volatile PaqueteCuenta paquete_cuenta;                    // lo leido de la SD hasta ahora, para el registro
