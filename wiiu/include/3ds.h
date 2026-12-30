// La parte de libctru que usa HK3DS, hecha sobre la Wii U (wut). El motor incluye <3ds.h> y no se entera.
// Implementado en source/plataforma.c (tiempo, hilos, controles, archivos) y source/sonido.c (ndsp).
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <coreinit/mutex.h>
#include <coreinit/event.h>

typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
typedef int8_t s8; typedef int16_t s16; typedef int32_t s32; typedef int64_t s64;
typedef s32 Result; typedef u32 Handle;
#define R_SUCCEEDED(r) ((r) >= 0)
#define R_FAILED(r) ((r) < 0)
#define CUR_THREAD_HANDLE 0xFFFF8000
#define U64_MAX UINT64_MAX

// ---- controles
enum {
    KEY_A = 1 << 0, KEY_B = 1 << 1, KEY_SELECT = 1 << 2, KEY_START = 1 << 3, KEY_DRIGHT = 1 << 4, KEY_DLEFT = 1 << 5,
    KEY_DUP = 1 << 6, KEY_DDOWN = 1 << 7, KEY_R = 1 << 8, KEY_L = 1 << 9, KEY_X = 1 << 10, KEY_Y = 1 << 11,
    KEY_ZL = 1 << 14, KEY_ZR = 1 << 15, KEY_TOUCH = 1 << 20,
    KEY_CSTICK_RIGHT = 1 << 24, KEY_CSTICK_LEFT = 1 << 25, KEY_CSTICK_UP = 1 << 26, KEY_CSTICK_DOWN = 1 << 27,
    KEY_CPAD_RIGHT = 1 << 28, KEY_CPAD_LEFT = 1 << 29, KEY_CPAD_UP = 1 << 30, KEY_CPAD_DOWN = 1u << 31,
};
typedef struct { s16 dx, dy; } circlePosition;
typedef struct { u16 px, py; } touchPosition;
void hidScanInput(void); u32 hidKeysDown(void); u32 hidKeysHeld(void); u32 hidKeysUp(void);
void hidCircleRead(circlePosition *); void hidTouchRead(touchPosition *);

// ---- sistema
typedef enum { GFX_TOP = 0, GFX_BOTTOM = 1 } gfxScreen_t;
typedef enum { GFX_LEFT = 0, GFX_RIGHT = 1 } gfx3dSide_t;
bool aptMainLoop(void);
void gfxInitDefault(void); void gfxSetWide(bool w); void gfxExit(void); void gspWaitForVBlank(void);
void *consoleInit(gfxScreen_t, void *);
void osSetSpeedupEnable(bool); u64 osGetTime(void); u64 svcGetSystemTick(void);
void svcSleepThread(s64 ns);
Result svcGetThreadPriority(s32 *out, Handle h);
static inline Result APT_CheckNew3DS(bool *n) { *n = true; return 0; }

typedef enum { APTHOOK_ONSUSPEND = 0, APTHOOK_ONRESTORE, APTHOOK_ONSLEEP, APTHOOK_ONWAKEUP, APTHOOK_ONEXIT, APTHOOK_COUNT } APT_HookType;
typedef void (*aptHookFn)(APT_HookType hook, void *param);
typedef struct tag_aptHookCookie { struct tag_aptHookCookie *next; aptHookFn callback; void *param; } aptHookCookie;
void aptHook(aptHookCookie *c, aptHookFn fn, void *p); void aptUnhook(aptHookCookie *c);

// ---- memoria: en la Wii U no hay memoria "lineal" aparte; siempre hay de sobra para lo que pide el motor
void *linearAlloc(size_t n); void linearFree(void *p);
static inline u32 linearSpaceFree(void) { return 256u << 20; }
u32 envGetHeapSize(void);        // la memoria que de verdad hay para malloc (plataforma.c)
static inline u32 envGetLinearHeapSize(void) { return 256u << 20; }
Result GSPGPU_FlushDataCache(const void *p, u32 n);          // el motor avisa asi que escribio una textura
static inline Result DSP_FlushDataCache(const void *p, u32 n) { (void)p; (void)n; return 0; }   // mezcla la CPU

// ---- datos del juego: romfs:/ y sdmc:/ son dispositivos propios (plataforma.c)
typedef struct { int x; } FS_Path;
enum { ARCHIVE_SDMC = 9, PATH_EMPTY = 1, PATH_ASCII = 3, FS_OPEN_READ = 1 };
static inline FS_Path fsMakePath(int t, const void *p) { (void)t; (void)p; return (FS_Path){ 0 }; }
static inline Result FSUSER_OpenFileDirectly(Handle *o, int a, FS_Path b, FS_Path c, u32 f, u32 at) { (void)o; (void)a; (void)b; (void)c; (void)f; (void)at; return -1; }
static inline Result FSFILE_Close(Handle h) { (void)h; return 0; }
static inline Result romfsMountFromFile(Handle h, u32 o, const char *n) { (void)h; (void)o; (void)n; return -1; }
static inline Result romfsMountSelf(const char *n) { (void)n; return 0; }
static inline Result romfsUnmount(const char *n) { (void)n; return 0; }
static inline Result romfsInit(void) { return 0; }
static inline Result romfsExit(void) { return 0; }

// ---- hilos
typedef OSMutex LightLock;
typedef OSEvent LightEvent;
enum { RESET_ONESHOT = 0 };
static inline void LightLock_Init(LightLock *l) { OSInitMutex(l); }
static inline void LightLock_Lock(LightLock *l) { OSLockMutex(l); }
static inline void LightLock_Unlock(LightLock *l) { OSUnlockMutex(l); }
static inline void LightEvent_Init(LightEvent *e, int t) { (void)t; OSInitEvent(e, FALSE, OS_EVENT_MODE_AUTO); }
static inline void LightEvent_Signal(LightEvent *e) { OSSignalEvent(e); }
static inline void LightEvent_Wait(LightEvent *e) { OSWaitEvent(e); }
typedef struct HiloWiiU *Thread;
typedef void (*ThreadFunc)(void *);
Thread threadCreate(ThreadFunc f, void *a, size_t pila, int prio, int nucleo, bool suelto);
Result threadJoin(Thread t, u64 espera); void threadFree(Thread t);

// ---- ndsp (sonido.c: un mezclador propio sobre AX)
typedef enum { NDSP_WBUF_FREE = 0, NDSP_WBUF_QUEUED, NDSP_WBUF_PLAYING, NDSP_WBUF_DONE } ndspWbufStatus;
typedef struct ndspWaveBuf {
    union { s16 *data_pcm16; void *data_vaddr; };
    u32 nsamples; void *adpcm; u32 offset; bool looping; volatile u8 status; u16 sequence_id; struct ndspWaveBuf *next;
} ndspWaveBuf;
enum { NDSP_OUTPUT_STEREO = 1, NDSP_INTERP_LINEAR = 1, NDSP_FORMAT_MONO_PCM16 = 5, NDSP_FORMAT_STEREO_PCM16 = 10 };
Result ndspInit(void); void ndspExit(void); void ndspSetOutputMode(int m); void ndspSetCallback(void (*cb)(void *), void *d);
void ndspChnReset(int c); void ndspChnSetInterp(int c, int i); void ndspChnSetRate(int c, float r);
void ndspChnSetFormat(int c, int f); void ndspChnSetMix(int c, float *m);
void ndspChnWaveBufAdd(int c, ndspWaveBuf *b); void ndspChnWaveBufClear(int c); bool ndspChnIsPlaying(int c);
