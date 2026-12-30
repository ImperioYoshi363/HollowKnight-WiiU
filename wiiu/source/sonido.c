// ndsp sobre AX: un mezclador de 24 canales (PCM de 16 bits) a 48 kHz. Dos voces de AX (izquierda y derecha) tocan en
// bucle un anillo cada una; un hilo escribe unos 30 ms por delante de lo que suena.
#include "3ds.h"
#include "interno.h"

#include <coreinit/cache.h>
#include <coreinit/thread.h>
#include <coreinit/time.h>
#include <sndcore2/core.h>
#include <sndcore2/device.h>
#include <sndcore2/voice.h>

#include <malloc.h>
#include <string.h>

#define CANALES 24
#define ANILLO 7680          // muestras: 160 ms
#define BLOQUE 240           // 5 ms, como el cuadro de sonido de la 3DS
#define DELANTE 1440         // 30 ms

typedef struct { int canales; float rate, vol[2]; ndspWaveBuf *cola; double pos; } Canal;
static Canal ch[CANALES];
static OSMutex cerrojo; static void (*aviso)(void *); static void *avisoDato;
static AXVoice *voz[2]; static s16 *anillo[2];
static OSThread hilo; static u8 pila[32 * 1024] __attribute__((aligned(16))); static volatile bool seguir; static bool iniciado;

static void sumar(Canal *c, float *izq, float *der) {
    double paso = c->rate / 48000.0;
    for (int i = 0; i < BLOQUE && c->cola; i++) {
        ndspWaveBuf *b = c->cola; b->status = NDSP_WBUF_PLAYING;
        u32 k = (u32)c->pos; float f = (float)(c->pos - k); int nc = c->canales;
        const s16 *a = b->data_pcm16 + (size_t)k * nc, *s;      // s: la muestra siguiente, aunque sea del bufer que sigue
        if (k + 1 < b->nsamples) s = a + nc; else if (b->looping) s = b->data_pcm16; else if (b->next) s = b->next->data_pcm16; else s = a;
        float l = a[0] + (s[0] - a[0]) * f, r = nc == 2 ? a[1] + (s[1] - a[1]) * f : l;
        izq[i] += l * c->vol[0]; der[i] += r * c->vol[1];
        c->pos += paso;
        while (c->cola && c->pos >= c->cola->nsamples) {
            b = c->cola;
            if (!b->nsamples) c->pos = 0; else c->pos -= b->nsamples;
            if (b->looping && b->nsamples) continue;
            c->cola = b->next; b->next = NULL; b->status = NDSP_WBUF_DONE;
            if (!c->cola) c->pos = 0;
        }
    }
}
static inline s16 tope(float v) { return v > 32767 ? 32767 : v < -32768 ? -32768 : (s16)v; }
static void bloque(u32 en) {
    float l[BLOQUE] = { 0 }, r[BLOQUE] = { 0 };
    OSLockMutex(&cerrojo);
    for (int c = 0; c < CANALES; c++) if (ch[c].cola) sumar(&ch[c], l, r);
    OSUnlockMutex(&cerrojo);
    for (int i = 0; i < BLOQUE; i++) { anillo[0][en + i] = tope(l[i]); anillo[1][en + i] = tope(r[i]); }
    DCStoreRange(&anillo[0][en], BLOQUE * 2); DCStoreRange(&anillo[1][en], BLOQUE * 2);
}
static int mezclador(int n, void *v) {
    (void)n; (void)v; u32 escrito = DELANTE;       // el anillo empieza en silencio
    while (seguir) {
        u32 suena = AXGetVoiceCurrentOffsetEx(voz[0], anillo[0]) % ANILLO;
        u32 falta = (escrito + ANILLO - suena) % ANILLO;
        if (falta > ANILLO / 2) { escrito = (suena / BLOQUE * BLOQUE + BLOQUE * 2) % ANILLO; falta = BLOQUE; }     // se quedo atras
        while (falta < DELANTE) { bloque(escrito); escrito = (escrito + BLOQUE) % ANILLO; falta += BLOQUE; if (aviso) aviso(avisoDato); }
        OSSleepTicks(OSMillisecondsToTicks(3));
    }
    return 0;
}
static void voz_lista(int c, float tasa) {
    AXVoiceOffsets o = { .dataType = AX_VOICE_FORMAT_LPCM16, .loopingEnabled = AX_VOICE_LOOP_ENABLED, .loopOffset = 0, .endOffset = ANILLO - 1, .currentOffset = 0, .data = anillo[c] };
    AXSetVoiceOffsets(voz[c], &o);
    AXVoiceVeData ve = { .volume = 0x8000, .delta = 0 }; AXSetVoiceVe(voz[c], &ve);
    AXVoiceDeviceMixData m[6]; memset(m, 0, sizeof m); m[c].bus[0].volume = 0x8000;       // tele y GamePad
    AXSetVoiceDeviceMix(voz[c], AX_DEVICE_TYPE_TV, 0, m); AXSetVoiceDeviceMix(voz[c], AX_DEVICE_TYPE_DRC, 0, m);
    AXSetVoiceSrcType(voz[c], AX_VOICE_SRC_TYPE_LINEAR); AXSetVoiceSrcRatio(voz[c], tasa);
}

Result ndspInit(void) {
    if (!AXIsInit()) return -1;
    OSInitMutex(&cerrojo); memset(ch, 0, sizeof ch);
    for (int c = 0; c < CANALES; c++) ndspChnReset(c);
    for (int c = 0; c < 2; c++) {
        anillo[c] = memalign(0x40, ANILLO * 2); voz[c] = AXAcquireVoice(31, NULL, NULL);
        if (!anillo[c] || !voz[c]) { hkw_log("sonido: AX no dio voces"); return -1; }
        memset(anillo[c], 0, ANILLO * 2); DCFlushRange(anillo[c], ANILLO * 2);
    }
    u32 hz = AXGetInputSamplesPerSec();
    AXVoiceBegin(voz[0]); AXVoiceBegin(voz[1]);
    for (int c = 0; c < 2; c++) voz_lista(c, hz ? 48000.f / hz : 1);
    AXSetVoiceState(voz[0], AX_VOICE_STATE_PLAYING); AXSetVoiceState(voz[1], AX_VOICE_STATE_PLAYING);     // juntas
    AXVoiceEnd(voz[1]); AXVoiceEnd(voz[0]);
    seguir = true;
    if (!OSCreateThread(&hilo, mezclador, 0, NULL, pila + sizeof pila, sizeof pila, 8, OS_THREAD_ATTRIB_AFFINITY_CPU2)) return -1;
    OSResumeThread(&hilo); iniciado = true;
    return 0;
}
void ndspExit(void) {
    if (!iniciado) return;
    seguir = false; OSJoinThread(&hilo, NULL); iniciado = false;
    for (int c = 0; c < 2; c++) {
        AXVoiceBegin(voz[c]); AXSetVoiceState(voz[c], AX_VOICE_STATE_STOPPED); AXVoiceEnd(voz[c]); AXFreeVoice(voz[c]); voz[c] = NULL;
    }
}
void ndspSetOutputMode(int m) { (void)m; }
void ndspSetCallback(void (*cb)(void *), void *d) { avisoDato = d; aviso = cb; }
void ndspChnSetInterp(int c, int i) { (void)c; (void)i; }
#define CON(c) for (bool _u = (c) >= 0 && (c) < CANALES && (OSLockMutex(&cerrojo), true); _u; _u = false, OSUnlockMutex(&cerrojo))
static void soltar(Canal *c) { for (ndspWaveBuf *b = c->cola, *s; b; b = s) { s = b->next; b->next = NULL; b->status = NDSP_WBUF_FREE; } c->cola = NULL; c->pos = 0; }
void ndspChnReset(int c) { CON(c) { soltar(&ch[c]); ch[c] = (Canal){ .canales = 1, .rate = 32728, .vol = { 1, 1 } }; } }
void ndspChnSetRate(int c, float r) { CON(c) ch[c].rate = r; }
void ndspChnSetFormat(int c, int f) { CON(c) ch[c].canales = f == NDSP_FORMAT_STEREO_PCM16 ? 2 : 1; }
void ndspChnSetMix(int c, float *m) { CON(c) { ch[c].vol[0] = m[0]; ch[c].vol[1] = m[1]; } }
void ndspChnWaveBufClear(int c) { CON(c) soltar(&ch[c]); }
void ndspChnWaveBufAdd(int c, ndspWaveBuf *b) {
    if (!b->nsamples) { b->status = NDSP_WBUF_DONE; return; }
    CON(c) { b->next = NULL; b->status = NDSP_WBUF_QUEUED; ndspWaveBuf **q = &ch[c].cola; while (*q) q = &(*q)->next; *q = b; }
}
bool ndspChnIsPlaying(int c) { bool s = false; CON(c) s = ch[c].cola != NULL; return s; }
