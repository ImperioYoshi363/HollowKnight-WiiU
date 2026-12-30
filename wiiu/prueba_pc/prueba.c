// La Wii U de mentira para probar en la PC la capa de dibujo y de sonido con el motor de verdad:
//   HK_SCRIPT, HK_SHOTS, HK_OUT, HK_START... como en host.c;  HKW_1A1=1 dibuja a 400x240 para comparar con el original;
//   HKW_WAV=archivo.wav guarda el sonido.
#include "../source/sonido.c"
#include <gx2/draw.h>
#include <windows.h>
#include <fcntl.h>
#include <math.h>
#undef fopen
int stbi_write_png(const char *, int, int, int, const void *, int); long host_frame(void); void orig_C3D_FrameEnd(int);
extern int _fmode; __attribute__((constructor)) static void binario(void) { _fmode = _O_BINARY; }
int g_pantallasCambiadas;
void hkw_log(const char *f, ...) { va_list a; va_start(a, f); vfprintf(stderr, f, a); va_end(a); fputc('\n', stderr); }
bool hkw_al_frente(void) { return true; }
bool dibujo_iniciar(void);
__attribute__((constructor(65535))) static void arrancar(void) { if (!dibujo_iniciar()) { fprintf(stderr, "dibujo_iniciar fallo\n"); exit(3); } }

void OSInitMutex(OSMutex *m) { m->h = malloc(sizeof(CRITICAL_SECTION)); InitializeCriticalSection(m->h); }
void OSLockMutex(OSMutex *m) { EnterCriticalSection(m->h); }
void OSUnlockMutex(OSMutex *m) { LeaveCriticalSection(m->h); }
void OSInitEvent(OSEvent *e, BOOL v, int modo) { (void)modo; e->h = CreateEvent(NULL, FALSE, v, NULL); }
void OSSignalEvent(OSEvent *e) { SetEvent(e->h); }
void OSWaitEvent(OSEvent *e) { WaitForSingleObject(e->h, INFINITE); }
struct HiloWiiU { HANDLE h; ThreadFunc f; void *a; };
static DWORD WINAPI hilo_pc(void *v) { struct HiloWiiU *t = v; t->f(t->a); return 0; }
Thread threadCreate(ThreadFunc f, void *a, size_t p, int pr, int n, bool s) { (void)pr; (void)n; (void)s; struct HiloWiiU *t = malloc(sizeof *t); t->f = f; t->a = a; t->h = CreateThread(NULL, p, hilo_pc, t, 0, NULL); return t; }
Result threadJoin(Thread t, u64 e) { (void)e; WaitForSingleObject(t->h, INFINITE); return 0; }
void threadFree(Thread t) { free(t); }
void aptHook(aptHookCookie *c, aptHookFn f, void *p) { (void)c; (void)f; (void)p; }
void aptUnhook(aptHookCookie *c) { (void)c; }

// ---- pantallas y triangulos
typedef struct { int w, h; float (*px)[3]; GX2ColorBuffer cb; } Pant;
static Pant pant[2]; static Pant *cur; static bool sumarLuz, esFoto; static float P[16]; static u32 sx, sy, sw, sh;
static const GX2Texture *tex; static int filtro; static const u8 *vb; static u32 paso;
long g_triangulos, g_lotes;
BOOL WHBGfxInit(void) {
    bool uno = getenv("HKW_1A1") != NULL; int t[2][2] = { { uno ? 400 : 1280, uno ? 240 : 720 }, { uno ? 320 : 854, uno ? 240 : 480 } };
    for (int i = 0; i < 2; i++) { pant[i].w = t[i][0]; pant[i].h = t[i][1]; pant[i].px = calloc(t[i][0] * t[i][1], sizeof(float[3])); pant[i].cb.surface.width = t[i][0]; pant[i].cb.surface.height = t[i][1]; }
    return TRUE;
}
void WHBGfxShutdown(void) {}
GX2ColorBuffer *WHBGfxGetTVColourBuffer(void) { return &pant[0].cb; }
GX2ColorBuffer *WHBGfxGetDRCColourBuffer(void) { return &pant[1].cb; }
void GX2CalcSurfaceSizeAndAlignment(GX2Surface *s) { s->pitch = (s->width + 63) & ~63u; s->imageSize = s->format == GX2_SURFACE_FORMAT_UNORM_BC3 ? s->width * ((s->height + 31) & ~31u) : s->pitch * s->height * 4; s->alignment = 256; }
const GX2UniformVar *GX2GetVertexUniformVar(void *v, const char *n) { static GX2UniformVar u; (void)v; (void)n; return &u; }
void GX2SetPixelTexture(const GX2Texture *t, int u) { (void)u; tex = t; }
void GX2SetPixelSampler(const GX2Sampler *s, int u) { (void)u; filtro = s->lineal; }
void GX2SetAttribBuffer(int i, u32 n, u32 p, const void *d) { (void)i; (void)n; paso = p; vb = d; }
void GX2SetBlendControl(int r, int a, int b, int c, BOOL u, int d, int e, int f) { (void)r; (void)a; (void)c; (void)u; (void)d; (void)e; (void)f; sumarLuz = b == GX2_BLEND_MODE_ONE; }
void GX2SetVertexUniformReg(u32 o, u32 n, const void *d) { (void)o; memcpy(P, d, n * 4); }
void GX2SetScissor(u32 x, u32 y, u32 w, u32 h) { sx = x; sy = y; sw = w; sh = h; }
static u32 bc3(const u8 *in, int i) {        // un texel de un bloque BC3, como 0xRRGGBBAA
    int t[8] = { in[0], in[1] }, p[4][3]; if (t[0] > t[1]) for (int k = 1; k < 7; k++) t[k + 1] = ((7 - k) * t[0] + k * t[1]) / 7; else { for (int k = 1; k < 5; k++) t[k + 1] = ((5 - k) * t[0] + k * t[1]) / 5; t[6] = 0; t[7] = 255; }
    u64 a = 0; for (int k = 0; k < 6; k++) a |= (u64)in[2 + k] << (8 * k);
    for (int e = 0; e < 2; e++) { int v = in[8 + 2 * e] | in[9 + 2 * e] << 8, r = v >> 11, g = v >> 5 & 63, b = v & 31; p[e][0] = r << 3 | r >> 2; p[e][1] = g << 2 | g >> 4; p[e][2] = b << 3 | b >> 2; }
    for (int k = 0; k < 3; k++) { p[2][k] = (2 * p[0][k] + p[1][k]) / 3; p[3][k] = (p[0][k] + 2 * p[1][k]) / 3; }
    int c = (in[12 + i / 4] >> (2 * (i % 4))) & 3; return (u32)p[c][0] << 24 | p[c][1] << 16 | p[c][2] << 8 | t[a >> (3 * i) & 7];
}
static void texel(int x, int y, float o[4]) {
    const GX2Surface *s = &tex->surface; if (x < 0) x = 0; if (y < 0) y = 0; if (x >= (int)s->width) x = s->width - 1; if (y >= (int)s->height) y = s->height - 1;
    u32 v;
    if (s->format == GX2_SURFACE_FORMAT_UNORM_BC3) {      // en mosaico: grupos de 8x8 bloques, como los lee la GPU de la Wii U
        int bx = x / 4, by = y / 4, k = (by & 1) | (bx & 1) << 1 | (bx >> 1 & 1) << 2 | (bx >> 2 & 1) << 3 | (by >> 1 & 1) << 4 | (by >> 2 & 1) << 5;
        v = bc3((const u8 *)s->image + (((by / 8) * (s->width / 32) + bx / 8) * 64 + k) * 16, (y % 4) * 4 + x % 4); }
    else { v = ((const u32 *)s->image)[y * s->pitch + x]; if (s->swizzle) v = __builtin_bswap32(v); }
    float c[6] = { (v >> 24) / 255.f, (v >> 16 & 255) / 255.f, (v >> 8 & 255) / 255.f, (v & 255) / 255.f, 0, 1 };
    for (int i = 0; i < 4; i++) o[i] = c[tex->compMap >> (24 - 8 * i) & 255];
}
static void muestra(float u, float v, float o[4]) {
    u *= tex->surface.width; v *= tex->surface.height;
    if (!filtro) { texel((int)floorf(u), (int)floorf(v), o); return; }
    u -= .5f; v -= .5f; int x = (int)floorf(u), y = (int)floorf(v); float fx = u - x, fy = v - y, a[4], b[4], c[4], d[4];
    texel(x, y, a); texel(x + 1, y, b); texel(x, y + 1, c); texel(x + 1, y + 1, d);
    for (int i = 0; i < 4; i++) o[i] = (a[i] * (1 - fx) + b[i] * fx) * (1 - fy) + (c[i] * (1 - fx) + d[i] * fx) * fy;
}
static double borde(const double *a, const double *b, double x, double y) { return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]); }
static bool izq_arriba(const double *a, const double *b) { return a[1] > b[1] || (a[1] == b[1] && b[0] > a[0]); }
static void triangulo(const u8 *v0) {
    double p[3][2]; float uv[3][2], col[3][4];
    for (int i = 0; i < 3; i++) {
        const u8 *v = v0 + i * paso; float q[2]; memcpy(q, v, 8); memcpy(uv[i], v + 12, 8); for (int k = 0; k < 4; k++) col[i][k] = v[8 + k] / 255.f;
        float cx = q[0] * P[0] + q[1] * P[4] + P[12], cy = q[0] * P[1] + q[1] * P[5] + P[13];
        p[i][0] = (cx + 1) / 2 * cur->w; p[i][1] = (1 - cy) / 2 * cur->h;
    }
    int a = 0, b = 1, c = 2; double S = borde(p[0], p[1], p[2][0], p[2][1]); if (S == 0) return;
    if (S < 0) { b = 2; c = 1; S = -S; }
    double x0 = fmin(p[0][0], fmin(p[1][0], p[2][0])), x1 = fmax(p[0][0], fmax(p[1][0], p[2][0])), y0 = fmin(p[0][1], fmin(p[1][1], p[2][1])), y1 = fmax(p[0][1], fmax(p[1][1], p[2][1]));
    int X0 = (int)fmax(floor(x0), sx), X1 = (int)fmin(ceil(x1), sx + sw), Y0 = (int)fmax(floor(y0), sy), Y1 = (int)fmin(ceil(y1), sy + sh);
    for (int y = Y0; y < Y1; y++) for (int x = X0; x < X1; x++) {
        double X = x + .5, Y = y + .5, wa = borde(p[b], p[c], X, Y), wb = borde(p[c], p[a], X, Y), wc = borde(p[a], p[b], X, Y);
        if (wa < 0 || wb < 0 || wc < 0) continue;
        if ((wa == 0 && !izq_arriba(p[b], p[c])) || (wb == 0 && !izq_arriba(p[c], p[a])) || (wc == 0 && !izq_arriba(p[a], p[b]))) continue;
        float l[3]; l[a] = wa / S; l[b] = wb / S; l[c] = wc / S; float t[4], u = 0, v = 0, k[4] = { 0 };
        for (int i = 0; i < 3; i++) { u += l[i] * uv[i][0]; v += l[i] * uv[i][1]; for (int j = 0; j < 4; j++) k[j] += l[i] * col[i][j]; }
        muestra(u, v, t); for (int j = 0; j < 4; j++) t[j] *= k[j];
        float *d = cur->px[y * cur->w + x];
        for (int j = 0; j < 3; j++) { float r = t[j] * t[3] + d[j] * (sumarLuz ? 1 : 1 - t[3]); d[j] = r > 1 ? 1 : r; }
    }
}
void GX2DrawEx(int m, u32 n, u32 o, u32 i) { (void)m; (void)i; g_lotes++; g_triangulos += n / 3; if (esFoto) for (u32 k = 0; k + 2 < n; k += 3) triangulo(vb + (o + k) * paso); }
void WHBGfxClearColor(float r, float g, float b, float a) { (void)a; for (int i = 0; i < cur->w * cur->h; i++) { cur->px[i][0] = r; cur->px[i][1] = g; cur->px[i][2] = b; } }
void WHBGfxBeginRenderTV(void) { cur = &pant[0]; }
void WHBGfxBeginRenderDRC(void) { cur = &pant[1]; }
void WHBGfxFinishRenderTV(void) {}
void WHBGfxFinishRenderDRC(void) {}
void WHBGfxBeginRender(void) {
    esFoto = false; const char *s = getenv("HK_SHOTS"); long f = host_frame();
    while (s && *s) { if (strtol(s, (char **)&s, 10) == f) esFoto = true; if (*s == ',') s++; else break; }
}
static FILE *wav; static double wavT; static u32 wavN;
static void sonido_cuadro(void) {
    const char *n = getenv("HKW_WAV"); if (!n || !iniciado) return;
    if (!wav) { wav = fopen(n, "wb"); u8 h[44] = { 0 }; fwrite(h, 1, 44, wav); }
    for (wavT += 800; wavT >= BLOQUE; wavT -= BLOQUE) {
        bloque(0); s16 o[BLOQUE * 2]; for (int i = 0; i < BLOQUE; i++) { o[2 * i] = anillo[0][i]; o[2 * i + 1] = anillo[1][i]; }
        fwrite(o, 4, BLOQUE, wav); wavN += BLOQUE; if (aviso) aviso(avisoDato);
    }
    Sleep(1);     // que el hilo que descomprime la musica pueda seguir el paso
    struct { char a[4]; u32 b; char c[8]; u32 d; u16 e, f; u32 g, h; u16 i, j; char k[4]; u32 l; } h = { "RIFF", 36 + wavN * 4, "WAVEfmt ", 16, 1, 2, 48000, 192000, 4, 16, "data", wavN * 4 };
    memcpy(h.a, "RIFF", 4); memcpy(h.k, "data", 4); long p = ftell(wav); fseek(wav, 0, SEEK_SET); fwrite(&h, 1, 44, wav); fseek(wav, p, SEEK_SET);
}
void WHBGfxFinishRender(void) {
    if (esFoto) for (int i = 0; i < 2; i++) {
        u8 *o = malloc(pant[i].w * pant[i].h * 3); for (int k = 0; k < pant[i].w * pant[i].h * 3; k++) { float v = ((float *)pant[i].px)[k]; o[k] = (u8)(v < 0 ? 0 : v > 1 ? 255 : v * 255); }
        char p[300]; snprintf(p, sizeof p, "%s/w%05ld_%s.png", getenv("HK_OUT") ? getenv("HK_OUT") : "shots", host_frame(), i ? "gamepad" : "tele");
        stbi_write_png(p, pant[i].w, pant[i].h, 3, o, pant[i].w * 3); free(o);
        if (i) fprintf(stderr, "cuadro %ld: %ld triangulos en %ld lotes\n", host_frame(), g_triangulos, g_lotes);
    }
    g_triangulos = g_lotes = 0;
    sonido_cuadro();
    orig_C3D_FrameEnd(0);
}
