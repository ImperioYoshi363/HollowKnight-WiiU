// Se incluye a la fuerza en todo: rutas de host.c y lo que falta en Windows
#pragma once
#include <stdio.h>
#include <stdlib.h>
#include <malloc.h>
#include <dirent.h>
#include <sys/stat.h>
#include <direct.h>
#define memalign(a, n) malloc(n)       // en la prueba nadie necesita la alineacion
struct mallinfo2 { size_t uordblks, hblkhd; };
static inline struct mallinfo2 mallinfo2(void) { return (struct mallinfo2){ 0 }; }
static inline int mkdir2(const char *p, int m) { (void)m; return _mkdir(p); }
#include <fcntl.h>
extern int _fmode;
#ifndef PRUEBA_HOST
FILE *host_fopen(const char *p, const char *m); int host_mkdir(const char *p, int mode); DIR *host_opendir(const char *p);
#define fopen host_fopen
#define mkdir host_mkdir
#define opendir host_opendir
#endif
#ifdef PRUEBA_HOST
__attribute__((constructor)) static void modo_binario(void) { _fmode = _O_BINARY; }
#endif
