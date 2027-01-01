// La Wii U debajo de HK3DS: arranque y cierre, menu HOME, archivos (romfs:/ y sdmc:/), tiempo, hilos y controles.
#include "3ds.h"
#include "interno.h"
#include "decodificador.h"
#include "paquete.h"

#include <coreinit/screen.h>
#include <coreinit/systeminfo.h>
#include <coreinit/thread.h>
#include <coreinit/time.h>
#include <padscore/kpad.h>
#include <padscore/wpad.h>
#include <proc_ui/procui.h>
#include <sndcore2/core.h>
#include <sysapp/launch.h>
#include <vpad/input.h>
#include <whb/log.h>
#include <whb/log_console.h>
#include <whb/log_udp.h>
#include <whb/proc.h>

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <malloc.h>
#include <math.h>
#include <stdarg.h>
#include <string.h>
#include <sys/iosupport.h>
#include <unistd.h>

#ifndef CARPETA
#define CARPETA "fs:/vol/external01/wiiu/apps/HollowKnight"
#endif

int hk_main(int argc, char **argv);      // el main() de hk3ds/source/main.c (el Makefile le cambia el nombre)
void hk_log(const char *fmt, ...);

void hkw_log(const char *fmt, ...) {
    char b[256]; va_list ap; va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
    WHBLogPrint(b); hk_log("wiiu: %s", b);
}

// el mayor bloque que malloc puede dar al arrancar: lo que el juego tiene para todo (texturas incluidas)
u32 envGetHeapSize(void) {
    static u32 n; if (n) return n;
    for (u32 m = 1008; m >= 64 && !n; m -= 16) { void *p = malloc((size_t)m << 20); if (p) { free(p); n = m << 20; } }
    return n;
}

// ---------------------------------------------------------------- romfs:/ y sdmc:/
// Dos dispositivos que solo cambian el principio de la ruta y pasan todo al de verdad, asi el motor queda igual:
//   romfs:/x              -> CARPETA/romfs/x en la SD o, si no esta ahi, /vol/content/x (dentro del .wuhb)
//   sdmc:/3ds/hk3ds/x     -> CARPETA/x (partidas, ajustes, log.txt)
static char baseDatos[128];

static const char *ruta(const char *p, char *out, size_t n) {
    if (!strncmp(p, "romfs:", 6)) { p += 6; while (*p == '/') p++; snprintf(out, n, "%s/%s", baseDatos, p); return out; }
    if (!strncmp(p, "sdmc:", 5)) p += 5;
    while (*p == '/') p++;
    if (!strncmp(p, "3ds/hk3ds", 9)) p += 9; else if (!strncmp(p, "3ds", 3)) p += 3;
    while (*p == '/') p++;
    snprintf(out, n, *p ? "%s/%s" : "%s", CARPETA, p);
    return out;
}
#define RUTA(p) ruta(p, (char[256]){ 0 }, 256)
#define DEV(r, e) ({ int _v = (e); if (_v < 0) (r)->_errno = errno; _v; })

// ---- romfs:/ cuando los datos van en paquetes (CARPETA/datos)
static bool enPaquete;
static char ultimo[48];            // el ultimo archivo que se abrio, para el registro
static void latido(void);
typedef struct { int i; u32 pos; } ArchPaq;
static int p_open(struct _reent *r, void *f, const char *p, int fl, int m) {
    (void)m; const char *n = p; if (!strncmp(n, "romfs:", 6)) n += 6; while (*n == '/') n++;
    latido();
    int i = (fl & O_ACCMODE) == O_RDONLY ? paquete_buscar(n) : -1;
    if (i < 0) { r->_errno = ENOENT; return -1; }
    snprintf(ultimo, sizeof ultimo, "%s", n);
    ((ArchPaq *)f)->i = i; ((ArchPaq *)f)->pos = 0; return 0;
}
static int p_close(struct _reent *r, void *f) { (void)r; (void)f; return 0; }
static ssize_t p_read(struct _reent *r, void *f, char *b, size_t n) {
    ArchPaq *a = f; int v = paquete_leer(a->i, a->pos, b, n); if (v < 0) { r->_errno = EIO; return -1; }
    a->pos += v; return v;
}
static off_t p_seek(struct _reent *r, void *f, off_t o, int w) {
    ArchPaq *a = f; off_t v = o + (w == SEEK_CUR ? (off_t)a->pos : w == SEEK_END ? (off_t)paquete_tam(a->i) : 0);
    if (v < 0) { r->_errno = EINVAL; return -1; }
    a->pos = (u32)v; return v;
}
static void p_datos(struct stat *s, int i) { memset(s, 0, sizeof *s); s->st_mode = S_IFREG | 0444; s->st_nlink = 1; s->st_size = paquete_tam(i); s->st_blksize = 32768; }
static int p_fstat(struct _reent *r, void *f, struct stat *s) { (void)r; p_datos(s, ((ArchPaq *)f)->i); return 0; }
static int p_stat(struct _reent *r, const char *p, struct stat *s) {
    if (!strncmp(p, "romfs:", 6)) p += 6; while (*p == '/') p++;
    int i = paquete_buscar(p); if (i < 0) { r->_errno = ENOENT; return -1; }
    p_datos(s, i); return 0;
}
typedef struct { int it; char c[32]; } CarpPaq;
static DIR_ITER *p_diropen(struct _reent *r, DIR_ITER *it, const char *p) {
    if (!strncmp(p, "romfs:", 6)) p += 6; while (*p == '/') p++;
    CarpPaq *c = it->dirStruct; c->it = 0; snprintf(c->c, sizeof c->c, "%s", p); int k = 0;
    if (!paquete_en_carpeta(c->c, &k)) { r->_errno = ENOENT; return NULL; }
    return it;
}
static int p_dirreset(struct _reent *r, DIR_ITER *it) { (void)r; ((CarpPaq *)it->dirStruct)->it = 0; return 0; }
static int p_dirnext(struct _reent *r, DIR_ITER *it, char *n, struct stat *s) {
    CarpPaq *c = it->dirStruct; const char *e = paquete_en_carpeta(c->c, &c->it); if (!e) { r->_errno = ENOENT; return -1; }
    strcpy(n, e); if (s) { memset(s, 0, sizeof *s); s->st_mode = S_IFREG; }
    return 0;
}
static int p_dirclose(struct _reent *r, DIR_ITER *it) { (void)r; (void)it; return 0; }
static const devoptab_t devPaquete = { .name = "romfs", .structSize = sizeof(ArchPaq), .open_r = p_open, .close_r = p_close, .read_r = p_read, .seek_r = p_seek,
    .fstat_r = p_fstat, .stat_r = p_stat, .lstat_r = p_stat, .dirStateSize = sizeof(CarpPaq), .diropen_r = p_diropen, .dirreset_r = p_dirreset, .dirnext_r = p_dirnext, .dirclose_r = p_dirclose };

// ---- archivos sueltos: sdmc:/ siempre, y romfs:/ si no hay paquetes
typedef struct { int fd; } Arch;
static int d_open(struct _reent *r, void *f, const char *p, int fl, int m) { int fd = DEV(r, open(RUTA(p), fl, m)); ((Arch *)f)->fd = fd; return fd < 0 ? -1 : 0; }
static int d_close(struct _reent *r, void *f) { return DEV(r, close(((Arch *)f)->fd)); }
static ssize_t d_write(struct _reent *r, void *f, const char *b, size_t n) { return DEV(r, write(((Arch *)f)->fd, b, n)); }
static ssize_t d_read(struct _reent *r, void *f, char *b, size_t n) { return DEV(r, read(((Arch *)f)->fd, b, n)); }
static off_t d_seek(struct _reent *r, void *f, off_t o, int w) { off_t v = lseek(((Arch *)f)->fd, o, w); if (v < 0) r->_errno = errno; return v; }
static int d_fstat(struct _reent *r, void *f, struct stat *s) { return DEV(r, fstat(((Arch *)f)->fd, s)); }
static int d_stat(struct _reent *r, const char *p, struct stat *s) { return DEV(r, stat(RUTA(p), s)); }
static int d_unlink(struct _reent *r, const char *p) { return DEV(r, unlink(RUTA(p))); }
static int d_rename(struct _reent *r, const char *a, const char *b) { char x[256], y[256]; return DEV(r, rename(ruta(a, x, sizeof x), ruta(b, y, sizeof y))); }
static int d_mkdir(struct _reent *r, const char *p, int m) { return DEV(r, mkdir(RUTA(p), m)); }
typedef struct { DIR *d; } Carp;
static DIR_ITER *d_diropen(struct _reent *r, DIR_ITER *it, const char *p) { DIR *d = opendir(RUTA(p)); if (!d) { r->_errno = errno; return NULL; } ((Carp *)it->dirStruct)->d = d; return it; }
static int d_dirreset(struct _reent *r, DIR_ITER *it) { (void)r; rewinddir(((Carp *)it->dirStruct)->d); return 0; }
static int d_dirnext(struct _reent *r, DIR_ITER *it, char *n, struct stat *s) {
    struct dirent *e = readdir(((Carp *)it->dirStruct)->d);
    if (!e) { r->_errno = ENOENT; return -1; }
    strcpy(n, e->d_name); if (s) { memset(s, 0, sizeof *s); s->st_mode = e->d_type == DT_DIR ? S_IFDIR : S_IFREG; }
    return 0;
}
static int d_dirclose(struct _reent *r, DIR_ITER *it) { return DEV(r, closedir(((Carp *)it->dirStruct)->d)); }
#define DISPOSITIVO(nom) { .name = nom, .structSize = sizeof(Arch), .open_r = d_open, .close_r = d_close, .write_r = d_write, \
    .read_r = d_read, .seek_r = d_seek, .fstat_r = d_fstat, .stat_r = d_stat, .lstat_r = d_stat, .unlink_r = d_unlink, .rename_r = d_rename, \
    .mkdir_r = d_mkdir, .dirStateSize = sizeof(Carp), .diropen_r = d_diropen, .dirreset_r = d_dirreset, .dirnext_r = d_dirnext, .dirclose_r = d_dirclose }
static const devoptab_t devRomfs = DISPOSITIVO("romfs"), devSdmc = DISPOSITIVO("sdmc");

static bool datos_buscar(void) {
    // instalado completo (WUP): los datos van dentro del titulo; si no, en la SD
    static const char *const paquetes[] = { "fs:/vol/content/datos", CARPETA "/datos" };
    for (int i = 0; i < 2; i++) if (paquete_abrir(paquetes[i])) { enPaquete = true; snprintf(baseDatos, sizeof baseDatos, "%s", paquetes[i]); return true; }
    static const char *const sitios[] = { CARPETA "/romfs", "fs:/vol/content" };
    for (int i = 0; i < 2; i++) {
        struct stat st; char p[160]; snprintf(p, sizeof p, "%s/gfx/ui.spr", sitios[i]);
        if (stat(p, &st) == 0) { snprintf(baseDatos, sizeof baseDatos, "%s", sitios[i]); return true; }
    }
    return false;
}

// ---------------------------------------------------------------- arranque, menu HOME y cierre
static volatile bool alFrente = true;
static bool corriendo = true;
static aptHookCookie *ganchos;
bool hkw_al_frente(void) { return alFrente; }

void aptHook(aptHookCookie *c, aptHookFn fn, void *p) { c->callback = fn; c->param = p; c->next = ganchos; ganchos = c; }
void aptUnhook(aptHookCookie *c) { for (aptHookCookie **q = &ganchos; *q; q = &(*q)->next) if (*q == c) { *q = c->next; return; } }
static void avisar(APT_HookType t) { for (aptHookCookie *c = ganchos; c; c = c->next) c->callback(t, c->param); }
void plat_rumble(float fuerza);
static uint32_t al_soltar(void *x) { (void)x; alFrente = false; plat_rumble(0); hkw_log("menu HOME"); avisar(APTHOOK_ONSUSPEND); return 0; }
static uint32_t al_volver(void *x) { (void)x; alFrente = true; hkw_log("de vuelta del menu HOME"); avisar(APTHOOK_ONRESTORE); return 0; }

// Los tirones (cuadros de mas de 60 ms) quedan en el registro con lo que se leyo de la SD en ese rato
static OSTime tCuadro, tLatido, tMarca; static OSThread *principal;
static void anotar_tiron(OSTime t) {
    static u32 ms0, lec0; static int n; u32 d = (u32)OSTicksToMilliseconds(t - tCuadro), ms = paquete_cuenta.ms, lec = paquete_cuenta.lecturas;
    if (tCuadro && d >= 60 && n < 150) { n++; hk_log("tiron: %u ms (SD %u ms en %u lecturas; ultimo archivo %s)", (unsigned)d, (unsigned)(ms - ms0), (unsigned)(lec - lec0), ultimo); }
    ms0 = ms; lec0 = lec;
}
bool aptMainLoop(void) {
    principal = OSGetCurrentThread(); anotar_tiron(OSGetSystemTime());
    if (corriendo) corriendo = WHBProcIsRunning();
    tCuadro = tLatido = OSGetSystemTime(); tMarca = 0;
    return corriendo;
}
// Se llama cada vez que el motor abre un archivo. En una carga larga atiende el menu HOME y mueve la senal de carga
static void latido(void) {
    if (!principal || OSGetCurrentThread() != principal || !tCuadro || !corriendo) return;
    OSTime t = OSGetSystemTime(); if (OSTicksToMilliseconds(t - tCuadro) < 700 || OSTicksToMilliseconds(t - tLatido) < 200) return;
    if (!dibujo_libre()) return;
    do corriendo = WHBProcIsRunning(); while (corriendo && !alFrente);      // en el menu HOME la carga espera
    if (corriendo) dibujo_cargando();
    tLatido = OSGetSystemTime();
}

// ---- el registro (log.txt) lo escribe otro hilo: abrir y cerrar el archivo costaba 10 ms por renglon
static char regBuf[2][16384]; static int regN, regCual; static OSMutex regCerrojo; static OSThread regHilo; static bool regListo; static volatile bool regFin;
static u8 regPila[16384] __attribute__((aligned(16)));
static void reg_vaciar(void) {
    static OSMutex uno; static bool ini; if (!ini) { OSInitMutex(&uno); ini = true; }
    OSLockMutex(&uno);
    OSLockMutex(&regCerrojo); char *b = regBuf[regCual]; int n = regN; regCual ^= 1; regN = 0; OSUnlockMutex(&regCerrojo);
    if (n) { FILE *f = fopen(CARPETA "/log.txt", "a"); if (f) { fwrite(b, 1, n, f); fclose(f); } }
    OSUnlockMutex(&uno);
}
static int reg_hilo(int a, void *b) { (void)a; (void)b; while (!regFin) { OSSleepTicks(OSMillisecondsToTicks(400)); reg_vaciar(); } return 0; }
void hkw_registro(const char *t) {
    if (!regListo) {
        OSInitMutex(&regCerrojo); regListo = true; reg_vaciar();
        remove(CARPETA "/log_prev.txt"); rename(CARPETA "/log.txt", CARPETA "/log_prev.txt");
        if (OSCreateThread(&regHilo, (OSThreadEntryPointFn)reg_hilo, 0, NULL, regPila + sizeof regPila, sizeof regPila, 24, OS_THREAD_ATTRIB_AFFINITY_CPU2)) OSResumeThread(&regHilo); else regFin = true;
    }
    OSLockMutex(&regCerrojo); int n = (int)strlen(t); if (regN + n <= (int)sizeof regBuf[0]) { memcpy(regBuf[regCual] + regN, t, n); regN += n; } OSUnlockMutex(&regCerrojo);
    if (regFin) reg_vaciar();
}
static void reg_cerrar(void) { if (!regListo) return; if (!regFin) { regFin = true; OSJoinThread(&regHilo, NULL); } reg_vaciar(); }
u32 hkw_sd_ms(void) { return paquete_cuenta.ms; }
u32 hkw_sd_mb(void) { return (u32)(paquete_cuenta.bytes >> 20); }

bool hkw_aviso_gpu(int que) {
    static const char *const p = CARPETA "/aviso_gpu.txt"; struct stat st;
    if (que < 0) return stat(p, &st) == 0;
    if (!que) return remove(p) == 0;
    FILE *f = fopen(p, "wb"); if (!f) return false;
    fputs("La GPU estaba dibujando las primeras texturas comprimidas. Si este archivo sigue aqui al arrancar, van sin comprimir.\n", f); fclose(f); return true;
}
void gfxInitDefault(void) {}
void gfxSetWide(bool w) { (void)w; }
void gfxExit(void) {}
void gspWaitForVBlank(void) { OSSleepTicks(OSMillisecondsToTicks(16)); }
void *consoleInit(gfxScreen_t s, void *c) { (void)s; (void)c; return NULL; }
void osSetSpeedupEnable(bool b) { (void)b; }

static void sin_datos(void) {
    WHBLogConsoleInit();
    WHBLogPrint("Hollow Knight (motor HK3DS) para Wii U");
    WHBLogPrint("");
    WHBLogPrint("Faltan los datos del juego. Copia la carpeta datos en");
    WHBLogPrint("  SD:" "/wiiu/apps/" "HollowKnight/datos");
    WHBLogPrint("");
    WHBLogPrint("Pulsa HOME para salir.");
    while (WHBProcIsRunning()) { WHBLogConsoleDraw(); OSSleepTicks(OSMillisecondsToTicks(50)); }
    WHBLogConsoleFree();
}

#ifdef GUION
int g_fallosDec;
#endif
int main(int argc, char **argv) {
    WHBProcInit();
    AXInitParams ax = { .renderer = AX_INIT_RENDERER_48KHZ, .pipeline = AX_INIT_PIPELINE_SINGLE };
    AXInitWithParams(&ax);               // tambien calla el sonido de carga de la consola
    WHBLogUdpInit();
    ProcUIRegisterCallback(PROCUI_CALLBACK_RELEASE, al_soltar, NULL, 100);
    ProcUIRegisterCallback(PROCUI_CALLBACK_ACQUIRE, al_volver, NULL, 100);
    KPADInit(); WPADEnableURCC(TRUE);
    mkdir("fs:/vol/external01/wiiu", 0777); mkdir("fs:/vol/external01/wiiu/apps", 0777); mkdir(CARPETA, 0777);
    if (!datos_buscar()) sin_datos();
    else {
        AddDevice(enPaquete ? &devPaquete : &devRomfs); AddDevice(&devSdmc);
        hkw_log("datos del juego en %s", baseDatos);
#ifdef GUION
        { FILE *f = fopen(CARPETA "/fallos_dec.txt", "rb"); if (f) { fscanf(f, "%d", &g_fallosDec); fclose(f); } }
#endif

        if (dibujo_iniciar()) { dec_reservar(1280, 720); hk_main(argc, argv); }      // la memoria de las cinematicas, antes que la del juego
        else hkw_log("no se pudo iniciar GX2");
        hkw_log("cerrando");
        if (corriendo && alFrente) dec_terminar();      // si se cierra desde el menu HOME, el decodificador se deja al sistema
        if (corriendo) { SYSLaunchMenu(); while (WHBProcIsRunning()) OSSleepTicks(OSMillisecondsToTicks(5)); }   // se salio desde el menu del juego
        dibujo_terminar(); reg_cerrar();
    }
    AXQuit();
    WHBLogUdpDeinit();
    WHBProcShutdown();
    return 0;
}

// ---------------------------------------------------------------- tiempo, memoria e hilos
u64 osGetTime(void) { return OSTicksToMilliseconds(OSGetSystemTime()); }
u64 svcGetSystemTick(void) { static double k; if (k == 0) k = 268111856.0 / (double)OSTimerClockSpeed; return (u64)((double)OSGetSystemTime() * k); }
void svcSleepThread(s64 ns) { OSSleepTicks(OSNanosecondsToTicks(ns)); }
Result svcGetThreadPriority(s32 *o, Handle h) { (void)h; *o = 0x30; return 0; }
void *linearAlloc(size_t n) { void *p = memalign(64, n); if (p) memset(p, 0, n); return p; }
void linearFree(void *p) { free(p); }

struct HiloWiiU { OSThread t; ThreadFunc f; void *a; void *pila; };
static int hilo(int n, void *v) { (void)n; struct HiloWiiU *h = v; h->f(h->a); return 0; }
Thread threadCreate(ThreadFunc f, void *a, size_t tam, int prio, int nucleo, bool suelto) {
    (void)suelto;
    // el juego corre en el nucleo 1 con prioridad 16; el sonido (audio.c) va al 0 y el que descomprime el fondo (room.c) al 2
    int p = 16 + (prio - 0x30); if (p < 12) p = 12; if (p > 24) p = 24;
    struct HiloWiiU *h = memalign(16, sizeof *h); if (!h) return NULL;
    memset(h, 0, sizeof *h); h->f = f; h->a = a; h->pila = memalign(16, tam);
    if (!h->pila || !OSCreateThread(&h->t, hilo, 1, (char *)h, (char *)h->pila + tam, tam, p, nucleo == 2 ? OS_THREAD_ATTRIB_AFFINITY_CPU2 : OS_THREAD_ATTRIB_AFFINITY_CPU0)) { free(h->pila); free(h); return NULL; }
    OSResumeThread(&h->t);
    return h;
}
Result threadJoin(Thread h, u64 e) { (void)e; OSJoinThread(&h->t, NULL); return 0; }
void threadFree(Thread h) { free(h->pila); free(h); }

// ---------------------------------------------------------------- controles: GamePad y hasta 4 controles Pro como uno solo
int g_pantallasCambiadas;
static u32 ahora, antes; static circlePosition palanca; static touchPosition toque;
static const struct { u32 vpad, pro, k3ds; } BOTON[] = {
    { VPAD_BUTTON_A, WPAD_PRO_BUTTON_A, KEY_A }, { VPAD_BUTTON_B, WPAD_PRO_BUTTON_B, KEY_B }, { VPAD_BUTTON_X, WPAD_PRO_BUTTON_X, KEY_X },
    { VPAD_BUTTON_Y, WPAD_PRO_BUTTON_Y, KEY_Y }, { VPAD_BUTTON_L, WPAD_PRO_BUTTON_L, KEY_L }, { VPAD_BUTTON_R, WPAD_PRO_BUTTON_R, KEY_R },
    { VPAD_BUTTON_ZL, WPAD_PRO_BUTTON_ZL, KEY_ZL }, { VPAD_BUTTON_ZR, WPAD_PRO_BUTTON_ZR, KEY_ZR }, { VPAD_BUTTON_PLUS, WPAD_PRO_BUTTON_PLUS, KEY_START },
    { VPAD_BUTTON_MINUS, WPAD_PRO_BUTTON_MINUS, KEY_SELECT }, { VPAD_BUTTON_UP, WPAD_PRO_BUTTON_UP, KEY_DUP }, { VPAD_BUTTON_DOWN, WPAD_PRO_BUTTON_DOWN, KEY_DDOWN },
    { VPAD_BUTTON_LEFT, WPAD_PRO_BUTTON_LEFT, KEY_DLEFT }, { VPAD_BUTTON_RIGHT, WPAD_PRO_BUTTON_RIGHT, KEY_DRIGHT },
};
#define NBOTON (sizeof BOTON / sizeof BOTON[0])

// Compilacion de prueba (make GUION=1): botones escritos en CARPETA/guion.txt, "cuadros:TECLA+TECLA;cuadros:;..." (como HK_SCRIPT)
#ifdef GUION
static u32 guion(void) {
    static const struct { const char *n; u32 k; } T[] = { { "A", KEY_A }, { "B", KEY_B }, { "X", KEY_X }, { "Y", KEY_Y }, { "L", KEY_L }, { "R", KEY_R }, { "ZL", KEY_ZL }, { "ZR", KEY_ZR },
        { "START", KEY_START }, { "SELECT", KEY_SELECT }, { "UP", KEY_DUP }, { "DOWN", KEY_DDOWN }, { "LEFT", KEY_DLEFT }, { "RIGHT", KEY_DRIGHT } };
    static char *t; static int queda; static u32 k; static bool fin;
    if (!t) { FILE *f = fopen(CARPETA "/guion.txt", "rb"); t = calloc(1, 8192); if (f) { fread(t, 1, 8191, f); fclose(f); } }
    while (!fin && queda <= 0) {
        if (*t < '0' || *t > '9') { fin = true; k = 0; hkw_log("guion: fin"); break; }
        queda = (int)strtol(t, &t, 10); k = 0; if (*t == ':') t++;
        while (*t && *t != ';') {
            char n[8]; int i = 0; while (*t && *t != ';' && *t != '+') { if (i < 7) n[i++] = *t; t++; } n[i] = 0; if (*t == '+') t++;
            for (unsigned j = 0; j < sizeof T / sizeof T[0]; j++) if (!strcmp(n, T[j].n)) k |= T[j].k;
        }
        if (*t == ';') t++;
    }
#ifdef RASTRO
    { extern void rastro_empezar(void); static int c; if (++c == 262) rastro_empezar(); }     // al empezar la partida
#endif
    queda--; return k;
}
#endif

// Vibra solo el control que se esta usando (ultimoPro: -1 el GamePad). Sus motores solo prenden o apagan: la fuerza se imita
// en el GamePad con la proporcion de bits de un patron a 120 Hz (se acaba solo en medio segundo si nadie lo renueva) y en
// el Pro con los cuadros de cada cuatro en que esta prendido
static int ultimoPro = -1; static bool proHay[4];
void plat_rumble(float f) {
    static float pad; static OSTime otra; static bool motor[4]; static unsigned cuadro;
    OSTime t = OSGetSystemTime(); float fp = ultimoPro < 0 ? f : 0;
    if (fp <= 0) { if (pad > 0) VPADStopMotor(VPAD_CHAN_0); }
    else if (pad <= 0 || fabsf(fp - pad) > 0.05f || t >= otra) {
        uint8_t patron[15] = { 0 }; float prop = 0.3f + 0.7f * fp, suma = 0.99f;
        for (int i = 0; i < 60; i++) { suma += prop; if (suma >= 1) { suma -= 1; patron[i / 8] |= (uint8_t)(0x80 >> (i % 8)); } }
        VPADControlMotor(VPAD_CHAN_0, patron, 60); otra = t + OSMillisecondsToTicks(400);
    }
    pad = fp; cuadro++;
    for (int c = 0; c < 4; c++) {
        bool si = f > 0 && c == ultimoPro && proHay[c] && (int)(cuadro % 4) < 1 + (int)(f * 3 + 0.5f);
        if (si != motor[c]) { if (proHay[c]) WPADControlMotor((WPADChan)c, si); motor[c] = si; }
    }
}

void hidScanInput(void) {
    static VPADStatus v; static struct { bool hay; u32 hold; KPADVec2D iz, de; } pro[4];
    VPADStatus nuevo; VPADReadError e = VPAD_READ_SUCCESS;
    if (VPADRead(VPAD_CHAN_0, &nuevo, 1, &e) > 0 && e == VPAD_READ_SUCCESS) v = nuevo;
    else if (e != VPAD_READ_NO_SAMPLES) memset(&v, 0, sizeof v);       // GamePad apagado o lejos
    u32 k = 0; float x = v.leftStick.x, y = v.leftStick.y, cx = v.rightStick.x, cy = v.rightStick.y; bool l3 = v.hold & VPAD_BUTTON_STICK_L;
    if (v.hold || hypotf(x, y) > 0.4f) ultimoPro = -1;
    for (unsigned i = 0; i < NBOTON; i++) if (v.hold & BOTON[i].vpad) k |= BOTON[i].k3ds;
    for (int c = 0; c < 4; c++) {
        WPADExtensionType tipo = 0; WPADError we = WPADProbe((WPADChan)c, &tipo);
        if (we != WPAD_ERROR_NOT_READY) {
            if (we != WPAD_ERROR_NONE || tipo != WPAD_EXT_PRO_CONTROLLER) memset(&pro[c], 0, sizeof pro[c]);
            else {
                KPADStatus s; KPADError ke = KPAD_ERROR_OK; pro[c].hay = true;
                if (KPADReadEx((KPADChan)c, &s, 1, &ke) > 0 && ke == KPAD_ERROR_OK && s.extensionType == WPAD_EXT_PRO_CONTROLLER) {
                    pro[c].hold = s.pro.hold; pro[c].iz = s.pro.leftStick; pro[c].de = s.pro.rightStick; }
            }
        }
        proHay[c] = pro[c].hay; if (!pro[c].hay) { if (ultimoPro == c) ultimoPro = -1; continue; }
        if (pro[c].hold || hypotf(pro[c].iz.x, pro[c].iz.y) > 0.4f) ultimoPro = c;
        for (unsigned i = 0; i < NBOTON; i++) if (pro[c].hold & BOTON[i].pro) k |= BOTON[i].k3ds;
        if (pro[c].hold & WPAD_PRO_BUTTON_STICK_L) l3 = true;
        if (hypotf(pro[c].iz.x, pro[c].iz.y) > hypotf(x, y)) { x = pro[c].iz.x; y = pro[c].iz.y; }
        if (hypotf(pro[c].de.x, pro[c].de.y) > hypotf(cx, cy)) { cx = pro[c].de.x; cy = pro[c].de.y; }
    }
    // la palanca llega a 1.0; la de la 3DS a unos 156, con las direcciones a partir de unos 40
    palanca.dx = (s16)(fmaxf(-1, fminf(1, x)) * 156); palanca.dy = (s16)(fmaxf(-1, fminf(1, y)) * 156);
    if (palanca.dx > 40) k |= KEY_CPAD_RIGHT; if (palanca.dx < -40) k |= KEY_CPAD_LEFT;
    if (palanca.dy > 40) k |= KEY_CPAD_UP; if (palanca.dy < -40) k |= KEY_CPAD_DOWN;
    if (cx > 0.5f) k |= KEY_CSTICK_RIGHT; if (cx < -0.5f) k |= KEY_CSTICK_LEFT;
    if (cy > 0.5f) k |= KEY_CSTICK_UP; if (cy < -0.5f) k |= KEY_CSTICK_DOWN;
    // toque: la pantalla de abajo ocupa 960x720 de los 1280x720 en que se calibra el GamePad
    VPADTouchData t; VPADGetTPCalibratedPoint(VPAD_CHAN_0, &t, &v.tpNormal);
    if (t.touched && t.validity == VPAD_VALID && !g_pantallasCambiadas) {
        int px = ((int)t.x - 160) / 3, py = (int)t.y / 3;
        if (px >= 0 && px < 320 && py >= 0 && py < 240) { k |= KEY_TOUCH; toque.px = (u16)px; toque.py = (u16)py; }
    }
    static bool l3antes; if (l3 && !l3antes) g_pantallasCambiadas ^= 1; l3antes = l3;
#ifdef GUION
    k |= guion();
#endif
    antes = ahora; ahora = k;
}
u32 hidKeysDown(void) { return ahora & ~antes; }
u32 hidKeysHeld(void) { return ahora; }
u32 hidKeysUp(void) { return antes & ~ahora; }
void hidCircleRead(circlePosition *c) { *c = palanca; }
void hidTouchRead(touchPosition *t) { *t = (ahora & KEY_TOUCH) ? toque : (touchPosition){ 0, 0 }; }
