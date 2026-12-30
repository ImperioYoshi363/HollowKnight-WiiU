// Compresor BC3 (DXT5) para los decorados a 720p. gcc -O3 -march=x86-64-v2 -shared -o bc3.dll bc3.c
// El color de cada bloque se ajusta pesando por la opacidad: los texeles transparentes no ensucian los bordes.
#include <stdint.h>
#include <string.h>
#include <math.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
static inline int lim(int v, int m) { return v < 0 ? 0 : v > m ? m : v; }
static inline u16 a565(const float c[3]) { return (u16)(lim((int)(c[0] * 31 / 255 + .5f), 31) << 11 | lim((int)(c[1] * 63 / 255 + .5f), 63) << 5 | lim((int)(c[2] * 31 / 255 + .5f), 31)); }
static inline void de565(u16 v, int c[3]) { int r = v >> 11, g = v >> 5 & 63, b = v & 31; c[0] = r << 3 | r >> 2; c[1] = g << 2 | g >> 4; c[2] = b << 3 | b >> 2; }
static float indices(const u8 px[16][4], const float w[16], u16 c0, u16 c1, u8 ix[16]) {
    int p[4][3]; de565(c0, p[0]); de565(c1, p[1]); float tot = 0;
    for (int k = 0; k < 3; k++) { p[2][k] = (2 * p[0][k] + p[1][k]) / 3; p[3][k] = (p[0][k] + 2 * p[1][k]) / 3; }
    for (int i = 0; i < 16; i++) {
        int mejor = 1 << 30, m = 0;
        for (int j = 0; j < 4; j++) { int r = px[i][0] - p[j][0], g = px[i][1] - p[j][1], b = px[i][2] - p[j][2], d = 3 * r * r + 6 * g * g + b * b; if (d < mejor) { mejor = d; m = j; } }
        ix[i] = m; tot += w[i] * mejor;
    }
    return tot;
}
static void color(const u8 px[16][4], u8 *out) {
    float w[16], sw = 0, m[3] = { 0 }, cov[6] = { 0 };
    for (int i = 0; i < 16; i++) { w[i] = px[i][3] / 255.0f; sw += w[i]; }
    if (sw < 1e-3f) { sw = 0; for (int i = 0; i < 16; i++) { w[i] = px[i][0] | px[i][1] | px[i][2] ? 1 : 0; sw += w[i]; } }      // invisible: el color que le dejo sangrar(), para el filtro del bloque vecino
    if (sw < 1e-3f) { memset(out, 0, 8); return; }
    for (int i = 0; i < 16; i++) for (int k = 0; k < 3; k++) m[k] += w[i] * px[i][k] / sw;
    for (int i = 0; i < 16; i++) { float r = px[i][0] - m[0], g = px[i][1] - m[1], b = px[i][2] - m[2];
        cov[0] += w[i] * r * r; cov[1] += w[i] * r * g; cov[2] += w[i] * r * b; cov[3] += w[i] * g * g; cov[4] += w[i] * g * b; cov[5] += w[i] * b * b; }
    float v[3] = { .58f, .6f, .55f };
    for (int it = 0; it < 6; it++) { float a = cov[0] * v[0] + cov[1] * v[1] + cov[2] * v[2], b = cov[1] * v[0] + cov[3] * v[1] + cov[4] * v[2], c = cov[2] * v[0] + cov[4] * v[1] + cov[5] * v[2];
        float n = sqrtf(a * a + b * b + c * c); if (n < 1e-6f) break; v[0] = a / n; v[1] = b / n; v[2] = c / n; }
    float lo = 1e9f, hi = -1e9f;
    for (int i = 0; i < 16; i++) if (w[i] > .02f) { float d = (px[i][0] - m[0]) * v[0] + (px[i][1] - m[1]) * v[1] + (px[i][2] - m[2]) * v[2]; if (d < lo) lo = d; if (d > hi) hi = d; }
    if (hi < lo) lo = hi = 0;
    float in = (hi - lo) / 16, e0[3], e1[3]; for (int k = 0; k < 3; k++) { e0[k] = m[k] + v[k] * (hi - in); e1[k] = m[k] + v[k] * (lo + in); }
    u16 c0 = a565(e0), c1 = a565(e1); u8 ix[16]; float err = indices(px, w, c0, c1, ix);
    for (int it = 0; it < 3; it++) {                        // extremos por minimos cuadrados con los indices actuales
        static const float A[4] = { 1, 0, 2 / 3.f, 1 / 3.f }; float aa = 0, bb = 0, ab = 0, xa[3] = { 0 }, xb[3] = { 0 };
        for (int i = 0; i < 16; i++) { float a = A[ix[i]], b = 1 - a; aa += w[i] * a * a; bb += w[i] * b * b; ab += w[i] * a * b;
            for (int k = 0; k < 3; k++) { xa[k] += w[i] * a * px[i][k]; xb[k] += w[i] * b * px[i][k]; } }
        float det = aa * bb - ab * ab; if (fabsf(det) < 1e-4f) break;
        for (int k = 0; k < 3; k++) { e0[k] = (xa[k] * bb - xb[k] * ab) / det; e1[k] = (xb[k] * aa - xa[k] * ab) / det; }
        u16 d0 = a565(e0), d1 = a565(e1); u8 jx[16]; float e = indices(px, w, d0, d1, jx);
        if (e >= err) break;
        err = e; c0 = d0; c1 = d1; memcpy(ix, jx, 16);
    }
    u32 b = 0; for (int i = 0; i < 16; i++) b |= (u32)ix[i] << (2 * i);
    out[0] = c0; out[1] = c0 >> 8; out[2] = c1; out[3] = c1 >> 8; for (int k = 0; k < 4; k++) out[4 + k] = b >> (8 * k);
}
static int alfa_modo(const u8 px[16][4], int a0, int a1, u8 ix[16]) {
    int t[8] = { a0, a1 }, tot = 0;
    if (a0 > a1) for (int k = 1; k < 7; k++) t[k + 1] = ((7 - k) * a0 + k * a1) / 7;
    else { for (int k = 1; k < 5; k++) t[k + 1] = ((5 - k) * a0 + k * a1) / 5; t[6] = 0; t[7] = 255; }
    for (int i = 0; i < 16; i++) { int mejor = 1 << 30; for (int j = 0; j < 8; j++) { int d = px[i][3] - t[j]; d *= d; if (d < mejor) { mejor = d; ix[i] = j; } } tot += mejor; }
    return tot;
}
static void alfa(const u8 px[16][4], u8 *out) {
    int lo = 255, hi = 0, l2 = 255, h2 = 0;
    for (int i = 0; i < 16; i++) { int a = px[i][3]; if (a < lo) lo = a; if (a > hi) hi = a; if (a > 0 && a < 255) { if (a < l2) l2 = a; if (a > h2) h2 = a; } }
    u8 x[16], y[16]; int a0 = hi, a1 = lo, e = alfa_modo(px, hi, lo, x);
    if (e && h2 >= l2) { int f = alfa_modo(px, l2, h2, y); if (f < e) { a0 = l2; a1 = h2; memcpy(x, y, 16); } }
    u64 b = 0; for (int i = 0; i < 16; i++) b |= (u64)x[i] << (3 * i);
    out[0] = a0; out[1] = a1; for (int k = 0; k < 6; k++) out[2 + k] = b >> (8 * k);
}
// los texeles invisibles que tocan el dibujo toman su color: el filtro bilineal ya no mezcla el borde con negro
__declspec(dllexport) void sangrar(u8 *rgba, int paso, int w, int h) {
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { u8 *p = rgba + (size_t)y * paso + x * 4; if (p[3]) continue;
        int s[4] = { 0 }; for (int j = y ? -1 : 0; j <= (y < h - 1); j++) for (int i = x ? -1 : 0; i <= (x < w - 1); i++) { const u8 *q = p + j * paso + i * 4; if (q[3]) { for (int k = 0; k < 3; k++) s[k] += q[k] * q[3]; s[3] += q[3]; } }
        if (s[3]) for (int k = 0; k < 3; k++) p[k] = (s[k] + s[3] / 2) / s[3]; }
}
__declspec(dllexport) void bc3_tile(const u8 *rgba, int paso, int w, int h, u8 *out) {
    for (int y = 0; y < h; y += 4) for (int x = 0; x < w; x += 4) { u8 px[16][4];
        for (int j = 0; j < 4; j++) memcpy(px[j * 4], rgba + (y + j) * paso + x * 4, 16);
        alfa(px, out); color(px, out + 8); out += 16; }
}
__declspec(dllexport) void bc3_abrir(const u8 *in, int w, int h, u8 *rgba) {
    for (int y = 0; y < h; y += 4) for (int x = 0; x < w; x += 4, in += 16) {
        int t[8] = { in[0], in[1] }, p[4][3]; if (t[0] > t[1]) for (int k = 1; k < 7; k++) t[k + 1] = ((7 - k) * t[0] + k * t[1]) / 7; else { for (int k = 1; k < 5; k++) t[k + 1] = ((5 - k) * t[0] + k * t[1]) / 5; t[6] = 0; t[7] = 255; }
        u64 a = 0; for (int k = 0; k < 6; k++) a |= (u64)in[2 + k] << (8 * k);
        de565(in[8] | in[9] << 8, p[0]); de565(in[10] | in[11] << 8, p[1]); for (int k = 0; k < 3; k++) { p[2][k] = (2 * p[0][k] + p[1][k]) / 3; p[3][k] = (p[0][k] + 2 * p[1][k]) / 3; }
        u32 b = in[12] | in[13] << 8 | in[14] << 16 | (u32)in[15] << 24;
        for (int i = 0; i < 16; i++) { u8 *o = rgba + ((y + i / 4) * w + x + i % 4) * 4; int c = b >> (2 * i) & 3; o[0] = p[c][0]; o[1] = p[c][1]; o[2] = p[c][2]; o[3] = t[a >> (3 * i) & 7]; }
    }
}
// por bloque de 1/8 de azulejo: hay algo / todo opaco (con el margen del filtro bilineal, como learn_blocks en room.c)
__declspec(dllexport) void bloques(const u8 *rgba, int paso, int T, u64 *hay, u64 *opaco) {
    int B = T / 8; u64 e = 0, o = 0;
    for (int by = 0; by < 8; by++) for (int bx = 0; bx < 8; bx++) { int mn = 255, mx = 0;
        for (int y = 0; y < B; y++) { const u8 *p = rgba + (by * B + y) * paso + bx * B * 4 + 3; for (int x = 0; x < B; x++, p += 4) { if (*p < mn) mn = *p; if (*p > mx) mx = *p; } }
        if (mx) e |= 1ull << (by * 8 + bx); if (mn == 255) o |= 1ull << (by * 8 + bx); }
    #define CRECE(m) ({ u64 _m = (m), _h = _m | ((_m << 1) & ~0x0101010101010101ull) | ((_m >> 1) & ~0x8080808080808080ull); _h | _h << 8 | _h >> 8; })
    *hay = CRECE(e); *opaco = ~CRECE(~o);
}
// ---------------------------------------------------------------- composicion de las capas (float premultiplicado)
#define EXP __declspec(dllexport)
EXP void componer(float *cv, int W, int H, const u8 *s, int sw, int sh, int x0, int y0, int suma, u8 *tocado, int T) {
    int dx0 = x0 < 0 ? 0 : x0, dy0 = y0 < 0 ? 0 : y0, dx1 = x0 + sw > W ? W : x0 + sw, dy1 = y0 + sh > H ? H : y0 + sh;
    if (dx1 <= dx0 || dy1 <= dy0) return;
    for (int t = dx0 / T; t <= (dx1 - 1) / T; t++) tocado[t] = 1;
    for (int y = dy0; y < dy1; y++) { float *d = cv + ((size_t)y * W + dx0) * 4; const u8 *p = s + ((size_t)(y - y0) * sw + (dx0 - x0)) * 4;
        for (int x = dx0; x < dx1; x++, d += 4, p += 4) { if (!p[3]) continue;
            float a = p[3] * (1 / 255.f), k = a * (1 / 255.f);
            if (suma) { for (int c = 0; c < 3; c++) d[c] += p[c] * k; if (a * .6f > d[3]) d[3] = a * .6f; }
            else { float q = 1 - a; d[0] = p[0] * k + d[0] * q; d[1] = p[1] * k + d[1] * q; d[2] = p[2] * k + d[2] * q; d[3] = a + d[3] * q; } } }
}
// un azulejo acabado: color sin premultiplicar, correccion de color de la escena, a 8 bits. info: alfa max, alfa min, mayor diferencia de un canal, color medio
static inline float unidad(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
static inline void grad(float *c, const float *lut, float sat) {
    float o[3]; for (int k = 0; k < 3; k++) o[k] = lut[k * 256 + (int)(unidad(c[k]) * 255 + .5f)];
    float l = o[0] * .22f + o[1] * .707f + o[2] * .071f; for (int k = 0; k < 3; k++) c[k] = unidad(l + (o[k] - l) * sat);
}
EXP void acabar(const float *cv, int W, int x0, int y0, int T, int suma, const float *lut, float sat, u8 *out, int *info) {
    int mn[4] = { 255, 255, 255, 255 }, mx[4] = { 0 }; float cero[3] = { 0 }; if (lut) grad(cero, lut, sat);
    for (int y = 0; y < T; y++) { const float *p = cv + ((size_t)(y + y0) * W + x0) * 4;
        for (int x = 0; x < T; x++, p += 4, out += 4) { float c[3], a = unidad(p[3]);
            if (suma) { for (int k = 0; k < 3; k++) c[k] = unidad(p[k]);
                if (lut) { grad(c, lut, sat); for (int k = 0; k < 3; k++) c[k] = unidad(c[k] - cero[k]); }
                a = c[0] > .5f / 255 || c[1] > .5f / 255 || c[2] > .5f / 255; if (!a) c[0] = c[1] = c[2] = 0; }
            else { if (a > 1e-4f) for (int k = 0; k < 3; k++) c[k] = unidad(p[k] / a); else c[0] = c[1] = c[2] = 0; if (lut) grad(c, lut, sat); }
            for (int k = 0; k < 4; k++) { int v = (int)((k < 3 ? c[k] : a) * 255 + .5f); out[k] = v; if (v < mn[k]) mn[k] = v; if (v > mx[k]) mx[k] = v; } } }
    info[0] = mx[3]; info[1] = mn[3]; info[2] = 0; for (int k = 0; k < 4; k++) { if (mx[k] - mn[k] > info[2]) info[2] = mx[k] - mn[k]; info[3 + k] = (mx[k] + mn[k]) / 2; }
}
EXP void desenfocar(float *cv, float *tmp, int W, int H, float sg) {        // gauss separable con los bordes repetidos
    int r = (int)ceilf(sg * 3); float k[64], s = 0; for (int i = -r; i <= r; i++) s += k[i + r] = expf(-i * i / (2 * sg * sg)); for (int i = 0; i <= 2 * r; i++) k[i] /= s;
    memset(tmp, 0, (size_t)W * H * 16);
    for (int y = 0; y < H; y++) for (int i = -r; i <= r; i++) { int q = y + i < 0 ? 0 : y + i >= H ? H - 1 : y + i; const float *a = cv + (size_t)q * W * 4; float *d = tmp + (size_t)y * W * 4, w = k[i + r]; for (int x = 0; x < W * 4; x++) d[x] += w * a[x]; }
    for (int y = 0; y < H; y++) { const float *a = tmp + (size_t)y * W * 4; float *d = cv + (size_t)y * W * 4;
        for (int x = 0; x < W; x++) { float o[4] = { 0 }; for (int i = -r; i <= r; i++) { int q = x + i < 0 ? 0 : x + i >= W ? W - 1 : x + i; for (int c = 0; c < 4; c++) o[c] += k[i + r] * a[q * 4 + c]; } memcpy(d + x * 4, o, 16); } }
}
