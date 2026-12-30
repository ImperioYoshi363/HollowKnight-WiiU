// Ver paquete.h. Formato de datos.idx (big endian): "HKP1", u32 archivos, u32 bytes de nombres,
// luego por archivo {u32 nombre, u32 paquete, u32 posicion, u32 tamano} en orden de strcmp, y los nombres acabados en 0.
#include "paquete.h"
#include <fcntl.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>
#ifdef __WIIU__
#include <coreinit/mutex.h>
#include <coreinit/time.h>
static OSMutex cerrojo;
#define ENTRAR() OSLockMutex(&cerrojo)
#define SALIR() OSUnlockMutex(&cerrojo)
#define AHORA() ((uint64_t)OSGetSystemTime())
#define MS(t) ((uint32_t)OSTicksToMilliseconds(t))
#define O_BINARY 0
#define ALINEADA(n) memalign(64, n)
#else
#define ENTRAR() ((void)0)
#define SALIR() ((void)0)
#define AHORA() 0ull
#define MS(t) 0u
#define ALINEADA(n) malloc(n)
#endif

#define BLOQUE (128u << 10)
#define NBLOQUES 64           // 8 MB de lo ultimo leido
#define SEGUIDOS 4            // en una lectura larga y seguida se piden 512 KB de una vez
#define NABIERTOS 16

typedef struct { uint32_t nombre, paq, pos, tam; } Entrada;
static Entrada *ent; static char *nombres; static uint32_t nent;
static char base[160];
static struct { int paq, fd; uint32_t uso; } ab[NABIERTOS];
static struct { int paq; uint32_t num, tam, uso; } bl[NBLOQUES];
static uint8_t *mem, *largo; static uint32_t reloj;
volatile PaqueteCuenta paquete_cuenta;

static uint32_t be(uint32_t v) { const uint8_t *b = (const uint8_t *)&v; return (uint32_t)b[0] << 24 | b[1] << 16 | b[2] << 8 | b[3]; }

bool paquete_abrir(const char *carpeta) {
    char p[200]; snprintf(p, sizeof p, "%s/datos.idx", carpeta);
    FILE *f = fopen(p, "rb"); if (!f) return false;
    uint32_t h[3]; bool ok = fread(h, 1, 12, f) == 12 && !memcmp(h, "HKP1", 4);
    if (ok) {
        uint32_t n = be(h[1]), nn = be(h[2]);
        ent = malloc(n * sizeof *ent); nombres = malloc(nn + 1);
        ok = ent && nombres && fread(ent, sizeof *ent, n, f) == n && fread(nombres, 1, nn, f) == nn;
        if (ok) { nombres[nn] = 0; nent = n; for (uint32_t i = 0; i < n; i++) { ent[i].nombre = be(ent[i].nombre); ent[i].paq = be(ent[i].paq); ent[i].pos = be(ent[i].pos); ent[i].tam = be(ent[i].tam); } }
    }
    fclose(f);
    if (ok) { mem = ALINEADA(NBLOQUES * BLOQUE); largo = ALINEADA(SEGUIDOS * BLOQUE); ok = mem && largo; }
    if (!ok) { free(ent); free(nombres); ent = NULL; nombres = NULL; nent = 0; return false; }
    snprintf(base, sizeof base, "%s", carpeta);
    for (int i = 0; i < NABIERTOS; i++) ab[i].fd = -1;
    for (int i = 0; i < NBLOQUES; i++) bl[i].paq = -1;
#ifdef __WIIU__
    OSInitMutex(&cerrojo);
#endif
    return true;
}

int paquete_buscar(const char *n) {
    int a = 0, b = (int)nent - 1;
    while (a <= b) {
        int m = (a + b) / 2, c = strcmp(n, nombres + ent[m].nombre);
        if (!c) return m;
        if (c < 0) b = m - 1; else a = m + 1;
    }
    // Las salas distinguen mayusculas, como en la 3DS (room_resolve busca su nombre de verdad); lo demas, como en la SD, no
    size_t L = strlen(n);
    if (L > 5 && !strcmp(n + L - 5, ".room")) return -1;
    static uint32_t *orden;      // los numeros por nombre sin mayusculas
    ENTRAR();
    if (!orden) {
        uint32_t *o = malloc(nent * sizeof *o); if (!o) { SALIR(); return -1; }
        for (uint32_t i = 0; i < nent; i++) o[i] = i;
        for (uint32_t s = nent / 2; s > 0; s /= 2) for (uint32_t i = s; i < nent; i++) {     // (Shell: una sola vez)
            uint32_t v = o[i], j = i; while (j >= s && strcasecmp(nombres + ent[o[j - s]].nombre, nombres + ent[v].nombre) > 0) { o[j] = o[j - s]; j -= s; } o[j] = v; }
        orden = o;
    }
    SALIR();
    for (a = 0, b = (int)nent - 1; a <= b;) {
        int m = (a + b) / 2, c = strcasecmp(n, nombres + ent[orden[m]].nombre);
        if (!c) return (int)orden[m];
        if (c < 0) b = m - 1; else a = m + 1;
    }
    return -1;
}
uint32_t paquete_tam(int i) { return ent[i].tam; }

static int archivo(int paq) {       // el descriptor de un paquete, abierto si hace falta
    int k = 0;
    for (int i = 0; i < NABIERTOS; i++) { if (ab[i].fd >= 0 && ab[i].paq == paq) { ab[i].uso = ++reloj; return ab[i].fd; } if (ab[k].fd >= 0 && (ab[i].fd < 0 || ab[i].uso < ab[k].uso)) k = i; }
    if (ab[k].fd >= 0) close(ab[k].fd);
    char p[200]; snprintf(p, sizeof p, "%s/d%03d.pak", base, paq);
    ab[k].fd = open(p, O_RDONLY | O_BINARY); ab[k].paq = paq; ab[k].uso = ++reloj;
    return ab[k].fd;
}
static int de_disco(int paq, uint32_t num, uint8_t *a, uint32_t n) {
    for (int intento = 0; intento < 2; intento++) {
        int fd = archivo(paq); if (fd < 0) return -1;
        uint64_t t = AHORA(); uint32_t v = 0; bool mal = lseek(fd, (off_t)num * BLOQUE, SEEK_SET) < 0;
        while (!mal && v < n) { int r = (int)read(fd, a + v, n - v); if (r < 0) mal = true; else if (!r) break; else v += r; }
        static uint64_t suma; suma += AHORA() - t; paquete_cuenta.ms = MS(suma); paquete_cuenta.lecturas++; paquete_cuenta.bytes += v;
        if (!mal) return (int)v;
        for (int i = 0; i < NABIERTOS; i++) if (ab[i].fd == fd) { close(fd); ab[i].fd = -1; }      // se vuelve a abrir una vez
    }
    return -1;
}
static int hueco(void) { int k = 0; for (int i = 1; i < NBLOQUES; i++) if (bl[i].paq < 0 ? bl[k].paq >= 0 : bl[k].paq >= 0 && bl[i].uso < bl[k].uso) k = i; return k; }
static int tener(int paq, uint32_t num) { for (int i = 0; i < NBLOQUES; i++) if (bl[i].paq == paq && bl[i].num == num) return i; return -1; }

int paquete_leer(int i, uint32_t pos, void *a, uint32_t n) {
    if (i < 0 || (uint32_t)i >= nent) return -1;
    const Entrada *e = &ent[i]; if (pos >= e->tam) return 0;
    if (n > e->tam - pos) n = e->tam - pos;
    uint8_t *d = a; uint32_t hecho = 0; static int uPaq = -1; static uint32_t uNum;
    ENTRAR();
    while (hecho < n) {
        uint32_t q = e->pos + pos + hecho, num = q / BLOQUE, des = q % BLOQUE; int k = tener(e->paq, num);
        if (k < 0) {
            // cuantos bloques seguidos: varios si ya se venia leyendo el anterior y al archivo le quedan
            uint32_t fin = (e->pos + e->tam - 1) / BLOQUE, nb = 1;
            if (uPaq == (int)e->paq && uNum + 1 == num) while (nb < SEGUIDOS && num + nb <= fin && tener(e->paq, num + nb) < 0) nb++;
            uint8_t *t = largo; if (nb == 1) { k = hueco(); bl[k].paq = -1; t = mem + (size_t)k * BLOQUE; }
            int v = de_disco(e->paq, num, t, nb * BLOQUE);
            if (v < 0) { SALIR(); return hecho ? (int)hecho : -1; }
            for (uint32_t b = 0; b < nb; b++) {
                int z = nb == 1 ? k : hueco(); uint32_t tam = (uint32_t)v > b * BLOQUE ? (uint32_t)v - b * BLOQUE : 0; if (tam > BLOQUE) tam = BLOQUE;
                if (nb > 1) memcpy(mem + (size_t)z * BLOQUE, largo + (size_t)b * BLOQUE, tam);
                bl[z].paq = e->paq; bl[z].num = num + b; bl[z].tam = tam; bl[z].uso = ++reloj; if (!b) k = z;
            }
            uPaq = e->paq; uNum = num + nb - 1;
        }
        bl[k].uso = ++reloj;
        if (bl[k].tam <= des) break;       // paquete cortado
        uint32_t m = bl[k].tam - des; if (m > n - hecho) m = n - hecho;
        memcpy(d + hecho, mem + (size_t)k * BLOQUE + des, m); hecho += m;
    }
    SALIR();
    return (int)hecho;
}

const char *paquete_en_carpeta(const char *c, int *it) {
    size_t L = strlen(c); while (L && c[L - 1] == '/') L--;
    for (; (uint32_t)*it < nent; (*it)++) {
        const char *n = nombres + ent[*it].nombre;
        if (!strncmp(n, c, L) && n[L] == '/' && !strchr(n + L + 1, '/')) { (*it)++; return n + L + 1; }
    }
    return NULL;
}
