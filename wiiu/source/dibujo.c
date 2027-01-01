// citro2d sobre GX2 (WHBGfx). Un solo sombreador: color = textura * color del vertice (sombreador.h).
// citro2d ademas puede llevar un sprite hacia un color (C2D_TintSolid). Eso se arma con dos vistas de la misma
// textura: la normal y "forma" (rojo, verde y azul fijos en 1 y su transparencia), que pinta la silueta de un color.
#include "citro2d.h"
#include "interno.h"
#include "sombreador.h"
#ifndef PRUEBA_PC
#include "sombreador_nv12.h"
#endif
#include "../../hk3ds/source/le.h"

#include <coreinit/cache.h>
#include <gx2/draw.h>
#include <gx2/enum.h>
#include <gx2/mem.h>
#include <gx2/registers.h>
#include <gx2/sampler.h>
#include <gx2/shaders.h>
#include <gx2/event.h>
#include <gx2/texture.h>
#include <gx2/utils.h>
#include <whb/gfx.h>

#include <malloc.h>
#include <math.h>
#include <string.h>

#define MARCA 0x484B5458u          // delante de los texeles, para reconocer la textura en GSPGPU_FlushDataCache
#define ARENA (8u << 20)           // vertices de un cuadro

typedef struct { float x, y; u8 c[4]; float u, v; } Vert;
struct TexGX2 { GX2Texture color, forma; bool sucia, lineal; };
typedef struct { u32 marca; struct TexGX2 *g; } Cabeza;      // ocupa los 64 bytes de antes de los texeles
static void vaciar(void);

static WHBGfxShaderGroup grupo, grupoNv12; static bool hayNv12; static u32 uProy; static bool listo;
static GX2Sampler mPunto, mLineal;
static C3D_Tex blanca;
static u8 *arena; static u32 arenaUsada;
static Vert *lote; static u32 loteN; static const GX2Texture *loteTex; static bool loteLineal;
static bool aditivo; static C2D_TintMode modo = C2D_TintSolid;
static bool saltar = true, mostrado; static int escena = -1;     // escena: 0 tele, 1 GamePad, -1 ninguna
static u32 fondo[2]; static float proyeccion[16];
static C3D_RenderTarget destinos[2] = { { 0 }, { 1 } };

// ---------------------------------------------------------------- texturas
// con el menu HOME delante no se le puede mandar nada a la GPU: solo se vacia la cache del procesador, y al volver se
// invalida todo de una vez
static bool porInvalidar;
static void volcar(void *p, u32 n) {
    if (hkw_al_frente()) GX2Invalidate(GX2_INVALIDATE_MODE_CPU_TEXTURE, p, n); else { DCFlushRange(p, n); porInvalidar = true; }
}
static int bytes_de(GPU_TEXCOLOR f) { return f == GPU_RGBA8 ? 4 : f == GPU_RGB8 ? 3 : f == GPU_A8 ? 1 : 2; }
static void superficie_en(GX2Texture *t, u32 w, u32 h, u32 mapa, int formato, int orden) {
    memset(t, 0, sizeof *t);
    t->surface.dim = GX2_SURFACE_DIM_TEXTURE_2D; t->surface.use = GX2_SURFACE_USE_TEXTURE;
    t->surface.format = formato; t->surface.tileMode = orden;
    t->surface.width = w; t->surface.height = h; t->surface.depth = 1; t->surface.mipLevels = 1;
    t->viewNumSlices = 1; t->viewNumMips = 1; t->compMap = mapa;
    GX2CalcSurfaceSizeAndAlignment(&t->surface); GX2InitTextureRegs(t);
}
static void superficie(GX2Texture *t, u32 w, u32 h, u32 mapa, int formato) { superficie_en(t, w, h, mapa, formato, GX2_TILE_MODE_LINEAR_ALIGNED); }

// Graficos a 720p: el motor escribe los texeles por renglones en t->data y avisa con C3D_TexFlush.
//   RGBA8: la GPU los lee tal cual.
//   BC3: esta GPU no lee texturas comprimidas por renglones (en la consola se cuelga; Cemu si las acepta): tienen que ir en
//   mosaico. C3D_TexFlush las reordena ahi mismo, en grupos de 8x8 bloques (GX2_TILE_MODE_TILED_1D_THIN1).
//   Con "blando" (la GPU se colgo la vez pasada, ver vigilar_bc3) se descomprimen a RGBA8, que ocupa cuatro veces mas.
static bool blando;
static bool directa(GPU_TEXCOLOR f) { return f == GPU_HKW_BC3 || f == GPU_HKW_RGBA8; }
static bool iniciar_directa(C3D_Tex *t, u16 w, u16 h, GPU_TEXCOLOR f) {
    struct TexGX2 *g = calloc(1, sizeof *g); if (!g) return false;
    bool bc = f == GPU_HKW_BC3 && !blando;
    int formato = bc ? GX2_SURFACE_FORMAT_UNORM_BC3 : GX2_SURFACE_FORMAT_UNORM_R8_G8_B8_A8, orden = bc ? GX2_TILE_MODE_TILED_1D_THIN1 : GX2_TILE_MODE_LINEAR_ALIGNED;
    superficie_en(&g->color, w, h, GX2_COMP_MAP(GX2_SQ_SEL_R, GX2_SQ_SEL_G, GX2_SQ_SEL_B, GX2_SQ_SEL_A), formato, orden);
    superficie_en(&g->forma, w, h, GX2_COMP_MAP(GX2_SQ_SEL_1, GX2_SQ_SEL_1, GX2_SQ_SEL_1, GX2_SQ_SEL_A), formato, orden);
#ifdef PRUEBA_PC
    g->color.surface.swizzle = g->forma.surface.swizzle = !bc;       // la Wii U de mentira: bytes R G B A en vez de palabras
#endif
    u32 n = f == GPU_HKW_BC3 ? (u32)w * h : (u32)w * h * 4, hay = g->color.surface.imageSize, quiere = bc ? (u32)w * ((h + 31u) & ~31u) : (u32)w * h * 4;
    if (hay != quiere || g->color.surface.tileMode != orden || (bc && w % 32)) {
        static int dicho; if (dicho++ < 3) hkw_log("textura %ux%u formato %d: %u bytes en vez de %u", w, h, f, (unsigned)hay, (unsigned)quiere);
        free(g); return false;
    }
    g->color.surface.image = memalign(g->color.surface.alignment, hay); if (!g->color.surface.image) { free(g); return false; }
    memset(g->color.surface.image, 0, hay); volcar(g->color.surface.image, hay);
    g->forma.surface.image = g->color.surface.image;
    // blando: el BC3 se escribe al final de la misma memoria y se descomprime desde el principio (nunca pisa lo que falta)
    t->data = (u8 *)g->color.surface.image + (f == GPU_HKW_BC3 && blando ? hay - n : 0);
    t->gx = g; t->width = w; t->height = h; t->fmt = f; t->size = n;
    return true;
}
// los bloques de BC3 (16 bytes) de renglones a mosaico: dentro de cada grupo de 8x8, el orden en que los lee la GPU
static void a_mosaico(u8 *d, u32 w, u32 h) {
    static u8 orden[64], *franja; static u32 cabe; u32 wb = w / 4, hb = (h + 3) / 4, fila = wb * 16;
    if (!orden[63]) for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++)
        orden[y * 8 + x] = (y & 1) | (x & 1) << 1 | (x & 2) << 1 | (x & 4) << 1 | (y & 2) << 3 | (y & 4) << 3;
    if (cabe < fila * 8) { free(franja); franja = memalign(64, fila * 8); cabe = franja ? fila * 8 : 0; if (!franja) return; }
    for (u32 y = 0; y < hb; y += 8, d += fila * 8) {
        u32 k = hb - y < 8 ? hb - y : 8; memcpy(franja, d, fila * k); if (k < 8) memset(franja + fila * k, 0, fila * (8 - k));
        for (u32 x = 0; x < wb; x += 8) {
            u64 *o = (u64 *)(d + x * 8 * 16);
            for (u32 j = 0; j < 8; j++) { const u64 *q = (const u64 *)(franja + fila * j + x * 16); const u8 *p = orden + j * 8;
                for (int i = 0; i < 8; i++) { o[p[i] * 2] = q[i * 2]; o[p[i] * 2 + 1] = q[i * 2 + 1]; } }
        }
    }
}
static void descomprimir(u8 *base, const u8 *in, u32 w, u32 h) {
    static u8 *renglon; static u32 cabe; u32 wb = w / 4;
    if (cabe < wb * 16) { free(renglon); renglon = malloc(wb * 16); cabe = renglon ? wb * 16 : 0; if (!renglon) return; }
    for (u32 y = 0; y < h / 4; y++, in += wb * 16) {
        memcpy(renglon, in, wb * 16);      // el ultimo renglon de bloques se pisa a si mismo
        for (u32 x = 0; x < wb; x++) {
            const u8 *b = renglon + x * 16; u8 a[8] = { b[0], b[1] }, p[4][3];
            if (b[0] > b[1]) for (int k = 1; k < 7; k++) a[k + 1] = ((7 - k) * b[0] + k * b[1]) / 7; else { for (int k = 1; k < 5; k++) a[k + 1] = ((5 - k) * b[0] + k * b[1]) / 5; a[6] = 0; a[7] = 255; }
            for (int e = 0; e < 2; e++) { u32 v = b[8 + 2 * e] | b[9 + 2 * e] << 8, R = v >> 11, G = v >> 5 & 63, B = v & 31; p[e][0] = R << 3 | R >> 2; p[e][1] = G << 2 | G >> 4; p[e][2] = B << 3 | B >> 2; }
            for (int k = 0; k < 3; k++) { p[2][k] = (2 * p[0][k] + p[1][k]) / 3; p[3][k] = (p[0][k] + 2 * p[1][k]) / 3; }
            u32 a0 = b[2] | b[3] << 8 | b[4] << 16, a1 = b[5] | b[6] << 8 | b[7] << 16;
            for (int j = 0; j < 4; j++) { u8 *o = base + ((y * 4 + j) * w + x * 4) * 4; u32 q = j < 2 ? a0 >> (12 * j) : a1 >> (12 * (j - 2)), c = b[12 + j];
                for (int i = 0; i < 4; i++, o += 4, q >>= 3, c >>= 2) { const u8 *r = p[c & 3]; o[0] = r[0]; o[1] = r[1]; o[2] = r[2]; o[3] = a[q & 7]; } }
        }
    }
}
// el motor acaba de escribir la textura entera
void C3D_TexFlush(C3D_Tex *t) {
    if (!t->gx || !directa(t->fmt)) { GSPGPU_FlushDataCache(t->data, t->size); return; }
    GX2Surface *s = &t->gx->color.surface;
    if (t->fmt == GPU_HKW_BC3) { if (blando) descomprimir(s->image, t->data, t->width, t->height); else a_mosaico(t->data, t->width, t->height); }
    volcar(s->image, s->imageSize);
}

// Por si la GPU se cuelga con las texturas comprimidas: antes de dibujar la primera se deja un aviso en la SD, que se
// quita cuando la GPU ha terminado de verdad 30 cuadros. Si al arrancar el aviso sigue ahi, esta vez van sin comprimir.
#ifndef PRUEBA_PC
static int vigila;      // 0 sin usar todavia, 1.. cuadros dibujados, -1 listo
static void vigilar_bc3(const GX2Texture *t) { if (!vigila && t->surface.format == GX2_SURFACE_FORMAT_UNORM_BC3) { vigila = 1; hkw_aviso_gpu(1); } }
static void vigilar_cuadro(void) {
    if (vigila <= 0 || ++vigila < 32) return;
    // con la GPU colgada los cuadros se piden pero ya no se muestran
    vigila = -1; uint32_t a = 0, b = 0; OSTime c, d; GX2GetSwapStatus(&a, &b, &c, &d); bool bien = a >= 25 && b + 3 >= a;
    if (bien) hkw_aviso_gpu(0);
    hkw_log("texturas comprimidas: %s (%u cuadros pedidos, %u mostrados)", bien ? "la GPU las lee bien" : "LA GPU NO TERMINA", (unsigned)a, (unsigned)b);
}
#else
#define vigilar_bc3(t) ((void)0)
#define vigilar_cuadro() ((void)0)
#endif
bool C3D_TexInit(C3D_Tex *t, u16 w, u16 h, GPU_TEXCOLOR f) {
    memset(t, 0, sizeof *t);
    if (directa(f)) return iniciar_directa(t, w, h, f);
    u32 n = (u32)w * h * bytes_de(f);
    u8 *b = memalign(64, 64 + n); struct TexGX2 *g = calloc(1, sizeof *g);
    if (b && g) {
        superficie(&g->color, w, h, GX2_COMP_MAP(GX2_SQ_SEL_R, GX2_SQ_SEL_G, GX2_SQ_SEL_B, GX2_SQ_SEL_A), GX2_SURFACE_FORMAT_UNORM_R8_G8_B8_A8);
        superficie(&g->forma, w, h, GX2_COMP_MAP(GX2_SQ_SEL_1, GX2_SQ_SEL_1, GX2_SQ_SEL_1, GX2_SQ_SEL_A), GX2_SURFACE_FORMAT_UNORM_R8_G8_B8_A8);
        g->color.surface.image = g->forma.surface.image = memalign(g->color.surface.alignment, g->color.surface.imageSize);
    }
    if (!b || !g || !g->color.surface.image) { free(b); free(g); return false; }
    memset(b, 0, 64 + n);
    t->data = b + 64; t->gx = g; t->width = w; t->height = h; t->fmt = f; t->size = n;
    Cabeza *c = (Cabeza *)b; c->marca = MARCA; c->g = g;
    g->sucia = true;
    return true;
}
void C3D_TexDelete(C3D_Tex *t) {
    if (!t->data) return;
    if (!saltar) { vaciar(); GX2DrawDone(); }      // a mitad de un cuadro la GPU todavia puede estar leyendola
    if (directa(t->fmt)) { free(t->gx->color.surface.image); free(t->gx); t->data = NULL; t->gx = NULL; return; }
    Cabeza *c = (Cabeza *)((u8 *)t->data - 64); c->marca = 0;
    free(t->gx->color.surface.image); free(t->gx); free(c);
    t->data = NULL; t->gx = NULL;
}
void C3D_TexSetFilter(C3D_Tex *t, int mag, int min) { (void)min; if (t->gx) t->gx->lineal = mag == GPU_LINEAR; }
Result GSPGPU_FlushDataCache(const void *p, u32 n) {
    (void)n; const Cabeza *c = (const Cabeza *)((const u8 *)p - 64);
    if (c->marca == MARCA) c->g->sucia = true;
    return 0;
}
// de los cuadros de 8x8 en orden Morton de la 3DS a renglones de 32 bits
static void subir(const C3D_Tex *t) {
    static u8 mx[64], my[64];
    if (!mx[63]) for (int i = 0; i < 64; i++) { mx[i] = (i & 1) | ((i >> 1) & 2) | ((i >> 2) & 4); my[i] = ((i >> 1) & 1) | ((i >> 2) & 2) | ((i >> 3) & 4); }
    GX2Surface *s = &t->gx->color.surface; u32 paso = s->pitch, *d = s->image; const u8 *o = t->data;
    for (u32 y = 0; y < t->height; y += 8) for (u32 x = 0; x < t->width; x += 8) {
        u32 *c = d + y * paso + x;
        for (int i = 0; i < 64; i++) {
            u32 v;
            switch (t->fmt) {
                case GPU_RGBA8: v = LE32(*(const u32 *)o); o += 4; break;
                case GPU_RGBA4: { u32 q = LE16(*(const u16 *)o); o += 2; v = (q & 0xF000) << 12 | (q & 0xF00) << 8 | (q & 0xF0) << 4 | (q & 0xF); v |= v << 4; break; }
                case GPU_RGB565: { u32 q = LE16(*(const u16 *)o); o += 2; u32 r = q >> 11, g = q >> 5 & 63, b = q & 31;
                    v = (r << 3 | r >> 2) << 24 | (g << 2 | g >> 4) << 16 | (b << 3 | b >> 2) << 8 | 255; break; }
                case GPU_RGBA5551: { u32 q = LE16(*(const u16 *)o); o += 2; u32 r = q >> 11, g = q >> 6 & 31, b = q >> 1 & 31;
                    v = (r << 3 | r >> 2) << 24 | (g << 3 | g >> 2) << 16 | (b << 3 | b >> 2) << 8 | ((q & 1) ? 255 : 0); break; }
                case GPU_A8: v = *o++; break;
                default: v = 0xFFFFFFFF;
            }
            c[my[i] * paso + mx[i]] = v;
        }
    }
    volcar(s->image, s->imageSize);
    t->gx->sucia = false;
}

// ---------------------------------------------------------------- arranque
bool dibujo_iniciar(void) {
#ifdef PRUEBA_PC
    blando = getenv("HKW_BLANDO") != NULL;
#else
    blando = hkw_aviso_gpu(-1);
    if (blando) hkw_log("la GPU se colgo la vez pasada con las texturas comprimidas: van sin comprimir (borrar %s para volver a probar)", "aviso_gpu.txt");
#endif
    if (!WHBGfxInit()) return false;
    if (!WHBGfxLoadGFDShaderGroup(&grupo, 0, sombreador_gsh)) return false;
    WHBGfxInitShaderAttribute(&grupo, "a_position", 0, 0, GX2_ATTRIB_FORMAT_FLOAT_32_32);
    WHBGfxInitShaderAttribute(&grupo, "a_color", 0, 8, GX2_ATTRIB_FORMAT_UNORM_8_8_8_8);
    WHBGfxInitShaderAttribute(&grupo, "a_texcoord", 0, 12, GX2_ATTRIB_FORMAT_FLOAT_32_32);
    if (!WHBGfxInitFetchShader(&grupo)) return false;
    const GX2UniformVar *u = GX2GetVertexUniformVar(grupo.vertexShader, "u_projection"); if (!u) return false;
    uProy = u->offset;
    GX2InitSampler(&mPunto, GX2_TEX_CLAMP_MODE_CLAMP, GX2_TEX_XY_FILTER_MODE_POINT);
    GX2InitSampler(&mLineal, GX2_TEX_CLAMP_MODE_CLAMP, GX2_TEX_XY_FILTER_MODE_LINEAR);
#ifndef PRUEBA_PC
    hayNv12 = WHBGfxLoadGFDShaderGroup(&grupoNv12, 0, nv12_gsh);
    if (hayNv12) {
        WHBGfxInitShaderAttribute(&grupoNv12, "in_pos", 0, 0, GX2_ATTRIB_FORMAT_FLOAT_32_32);
        WHBGfxInitShaderAttribute(&grupoNv12, "in_texCoord", 0, 8, GX2_ATTRIB_FORMAT_FLOAT_32_32);
        hayNv12 = WHBGfxInitFetchShader(&grupoNv12);
    }
    if (!hayNv12) hkw_log("sin el sombreador de las cinematicas");
#endif
    arena = memalign(GX2_VERTEX_BUFFER_ALIGNMENT, ARENA);
    if (!arena || !C3D_TexInit(&blanca, 8, 8, GPU_RGBA8)) return false;
    memset(blanca.data, 0xFF, blanca.size);
    GX2ColorBuffer *t = WHBGfxGetTVColourBuffer(), *g = WHBGfxGetDRCColourBuffer();
    hkw_log("GX2 listo: tele %ux%u, GamePad %ux%u", (unsigned)t->surface.width, (unsigned)t->surface.height, (unsigned)g->surface.width, (unsigned)g->surface.height);
    listo = true;
    return true;
}
void dibujo_terminar(void) {
    if (!listo) return;
    listo = false; saltar = true;
    C3D_TexDelete(&blanca); free(arena); arena = NULL;
    if (hayNv12) WHBGfxFreeShaderGroup(&grupoNv12);
    WHBGfxFreeShaderGroup(&grupo); WHBGfxShutdown();
}
bool C3D_Init(size_t s) { (void)s; return listo; }
void C3D_Fini(void) {}

// ---------------------------------------------------------------- cuadros y pantallas
static void vaciar(void) {
    if (!loteN) return;
    u32 n = loteN * sizeof(Vert);
    GX2Invalidate(GX2_INVALIDATE_MODE_CPU_ATTRIBUTE_BUFFER, lote, n);
    vigilar_bc3(loteTex); GX2SetPixelTexture(loteTex, 0); GX2SetPixelSampler(loteLineal ? &mLineal : &mPunto, 0);
    GX2SetAttribBuffer(0, n, sizeof(Vert), lote);
    GX2DrawEx(GX2_PRIMITIVE_MODE_TRIANGLES, loteN, 0, 1);
    loteN = 0;
}
static void mezcla(void) {
    GX2SetColorControl(GX2_LOGIC_OP_COPY, 0x01, FALSE, TRUE);
    GX2SetBlendControl(GX2_RENDER_TARGET_0, GX2_BLEND_MODE_SRC_ALPHA, aditivo ? GX2_BLEND_MODE_ONE : GX2_BLEND_MODE_INV_SRC_ALPHA, GX2_BLEND_COMBINE_MODE_ADD,
                       TRUE, GX2_BLEND_MODE_ONE, aditivo ? GX2_BLEND_MODE_ONE : GX2_BLEND_MODE_INV_SRC_ALPHA, GX2_BLEND_COMBINE_MODE_ADD);
}
void C3D_AlphaBlend(int opC, int opA, int srcC, int dstC, int srcA, int dstA) {
    (void)opC; (void)opA; (void)srcC; (void)srcA; (void)dstA;
    bool a = dstC == GPU_ONE;
    if (a == aditivo) return;
    if (!saltar) vaciar();
    aditivo = a;
    if (!saltar && escena >= 0) mezcla();
}
bool C2D_SetTintMode(C2D_TintMode m) { modo = m; return true; }      // el color va en los vertices: no corta el lote
static void terminar_escena(void) {
    if (escena < 0) return;
    vaciar();
    GX2ColorBuffer *cb = escena ? WHBGfxGetDRCColourBuffer() : WHBGfxGetTVColourBuffer();
    GX2SetScissor(0, 0, cb->surface.width, cb->surface.height);      // que el proximo borrado alcance toda la pantalla
    if (escena) WHBGfxFinishRenderDRC(); else WHBGfxFinishRenderTV();
    escena = -1;
}
void C3D_FrameBegin(int f) {
    (void)f; arenaUsada = 0; loteN = 0; escena = -1;
    saltar = !listo || !hkw_al_frente();      // sin la pantalla, esperar a la GPU podria no terminar nunca
    if (!saltar) {
        WHBGfxBeginRender();
        if (porInvalidar) { porInvalidar = false; GX2Invalidate(GX2_INVALIDATE_MODE_TEXTURE, NULL, 0xFFFFFFFF); }
    }
}
void C3D_FrameEnd(int f) {
    (void)f; if (saltar) { OSSleepTicks(OSMillisecondsToTicks(16)); return; }
    terminar_escena(); WHBGfxFinishRender(); saltar = true; mostrado = true; vigilar_cuadro();
}
C3D_RenderTarget *C2D_CreateScreenTarget(gfxScreen_t s, gfx3dSide_t side) { (void)side; return &destinos[s]; }
void C2D_TargetClear(C3D_RenderTarget *t, u32 c) { fondo[t->screen] = c; }
void C2D_SceneBegin(C3D_RenderTarget *t) {
    if (saltar) return;
    terminar_escena();
    int drc = t->screen ^ (g_pantallasCambiadas & 1);
    if (drc) WHBGfxBeginRenderDRC(); else WHBGfxBeginRenderTV();
    escena = drc;
    GX2ColorBuffer *cb = drc ? WHBGfxGetDRCColourBuffer() : WHBGfxGetTVColourBuffer();
    float W = cb->surface.width, H = cb->surface.height, w = t->screen ? 320 : 400, h = 240;
    float e = fminf(W / w, H / h), ox = (W - w * e) / 2, oy = (H - h * e) / 2;
    WHBGfxClearColor(0, 0, 0, 1);        // las barras quedan negras; el fondo de la sala va solo en el area de la 3DS
    float p[16] = { 2 * e / W, 0, 0, 0,  0, -2 * e / H, 0, 0,  0, 0, 1, 0,  2 * ox / W - 1, 1 - 2 * oy / H, 0, 1 }; memcpy(proyeccion, p, sizeof p);
    GX2SetFetchShader(&grupo.fetchShader); GX2SetVertexShader(grupo.vertexShader); GX2SetPixelShader(grupo.pixelShader);
    GX2SetVertexUniformReg(uProy, 16, p);
    GX2SetDepthOnlyControl(FALSE, FALSE, GX2_COMPARE_FUNC_ALWAYS);
    GX2SetCullOnlyControl(GX2_FRONT_FACE_CCW, FALSE, FALSE);
    GX2SetScissor((u32)ox, (u32)oy, (u32)(w * e), (u32)(h * e));     // lo que se sale de la pantalla de la 3DS no va a las barras
    mezcla();
    C2D_DrawRectSolid(0, 0, 0, w, h, fondo[t->screen] | 0xFF000000);
}

// lo que se dibuje desde aqui sale movido a (x, y) y a escala s en la misma pantalla; con s = 0 vuelve a lo normal
void hkw_vista(float x, float y, float s) {
    if (saltar) return;
    vaciar(); float p[16]; memcpy(p, proyeccion, sizeof p);
    if (s > 0) { p[12] += p[0] * x; p[13] += p[5] * y; p[0] *= s; p[5] *= s; }
    GX2SetVertexUniformReg(uProy, 16, p);
}

// ---------------------------------------------------------------- figuras
static Vert *pedir(const GX2Texture *t, bool lineal, u32 n) {
    if (loteN && (t != loteTex || lineal != loteLineal)) vaciar();
    if (arenaUsada + n * sizeof(Vert) > ARENA) return NULL;
    Vert *v = (Vert *)(arena + arenaUsada);
    if (!loteN) {     // cada lote empieza alineado para la GPU
        arenaUsada = (arenaUsada + GX2_VERTEX_BUFFER_ALIGNMENT - 1) & ~(GX2_VERTEX_BUFFER_ALIGNMENT - 1);
        if (arenaUsada + n * sizeof(Vert) > ARENA) return NULL;
        v = lote = (Vert *)(arena + arenaUsada); loteTex = t; loteLineal = lineal;
    }
    arenaUsada += n * sizeof(Vert); loteN += n;
    return v;
}
static inline void poner(Vert *v, const float p[2], const float t[2], u32 c) {
    v->x = p[0]; v->y = p[1]; v->u = t[0]; v->v = t[1];
    v->c[0] = c; v->c[1] = c >> 8; v->c[2] = c >> 16; v->c[3] = c >> 24;
}
// esquinas: arriba izq, arriba der, abajo izq, abajo der
static void cuatro(const GX2Texture *t, bool lineal, const float p[4][2], const float uv[4][2], const u32 c[4]) {
    static const u8 orden[6] = { 0, 1, 2, 1, 3, 2 };
    Vert *v = pedir(t, lineal, 6); if (!v) return;
    for (int i = 0; i < 6; i++) poner(&v[i], p[orden[i]], uv[orden[i]], c[orden[i]]);
}
static u32 mezclado(u32 c, float bl, float al, bool mult) {     // mult: 1 - bl + c * bl; si no, gris 1 - bl. Alfa: el de c por al
    float r[3]; for (int i = 0; i < 3; i++) r[i] = 1 - bl + (mult ? (c >> (8 * i) & 255) / 255.f * bl : 0);
    return C2D_Color32f(r[0], r[1], r[2], (c >> 24) / 255.f * al);
}
static void imagen(const C2D_Image *im, const float p[4][2], bool fx, bool fy, const C2D_ImageTint *ti) {
    struct TexGX2 *g = im->tex->gx; if (!g) return;
    if (g->sucia) { vaciar(); subir(im->tex); }
    const Tex3DS_SubTexture *s = im->subtex; float uv[4][2];
    for (int i = 0; i < 4; i++) {
        float a = (i & 1) ^ fx, b = (i >> 1) ^ fy, u, v;
        if (s->top < s->bottom) { u = s->top + (s->bottom - s->top) * b; v = s->left + (s->right - s->left) * a; }      // girada (tex3ds)
        else { u = s->left + (s->right - s->left) * a; v = s->top + (s->bottom - s->top) * b; }
        uv[i][0] = u; uv[i][1] = 1 - v;       // en la 3DS el renglon 0 de la memoria es v = 1
    }
    u32 c[4]; const float bl = ti ? ti->corners[0].blend : 0;
    if (!ti) { for (int i = 0; i < 4; i++) c[i] = 0xFFFFFFFF; cuatro(&g->color, g->lineal, p, uv, c); return; }
    if (modo == C2D_TintMult || bl <= 0) {
        for (int i = 0; i < 4; i++) c[i] = mezclado(ti->corners[i].color, ti->corners[i].blend, 1, true);
        cuatro(&g->color, g->lineal, p, uv, c); return;
    }
    if (bl < 1) {       // a medias (un destello): el sprite y encima su silueta
        for (int i = 0; i < 4; i++) c[i] = aditivo ? mezclado(ti->corners[i].color, ti->corners[i].blend, 1, false) : (ti->corners[i].color | 0xFFFFFF);
        cuatro(&g->color, g->lineal, p, uv, c);
    }
    for (int i = 0; i < 4; i++) { u32 q = ti->corners[i].color; c[i] = (q & 0xFFFFFF) | (u32)c2d_u8((q >> 24) / 255.f * fminf(1, ti->corners[i].blend)) << 24; }
    cuatro(&g->forma, g->lineal, p, uv, c);
}
bool C2D_DrawImageAt(C2D_Image im, float x, float y, float z, const C2D_ImageTint *ti, float sx, float sy) {
    (void)z; if (saltar || escena < 0) return false;
    float w = im.subtex->width * sx, h = im.subtex->height * sy, x1 = x + fabsf(w), y1 = y + fabsf(h);
    float p[4][2] = { { x, y }, { x1, y }, { x, y1 }, { x1, y1 } };
    imagen(&im, p, w < 0, h < 0, ti);
    return true;
}
bool C2D_DrawImage(C2D_Image im, const C2D_DrawParams *d, const C2D_ImageTint *ti) {
    if (saltar || escena < 0) return false;
    float w = fabsf(d->pos.w), h = fabsf(d->pos.h), cs = 1, sn = 0, p[4][2];
    if (d->angle != 0) { cs = cosf(d->angle); sn = sinf(d->angle); }
    for (int i = 0; i < 4; i++) {
        float a = ((i & 1) ? w : 0) - d->center.x, b = ((i >> 1) ? h : 0) - d->center.y;
        p[i][0] = a * cs - b * sn + d->pos.x; p[i][1] = a * sn + b * cs + d->pos.y;
    }
    imagen(&im, p, d->pos.w < 0, d->pos.h < 0, ti);
    return true;
}
static const float CENTRO[4][2] = { { .5f, .5f }, { .5f, .5f }, { .5f, .5f }, { .5f, .5f } };
bool C2D_DrawRectSolid(float x, float y, float z, float w, float h, u32 c) {
    (void)z; if (saltar || escena < 0) return false;
    if (blanca.gx->sucia) { vaciar(); subir(&blanca); }
    float p[4][2] = { { x, y }, { x + w, y }, { x, y + h }, { x + w, y + h } }; u32 k[4] = { c, c, c, c };
    cuatro(&blanca.gx->color, false, p, CENTRO, k);
    return true;
}
bool C2D_DrawTriangle(float x0, float y0, u32 c0, float x1, float y1, u32 c1, float x2, float y2, u32 c2, float z) {
    (void)z; if (saltar || escena < 0) return false;
    if (blanca.gx->sucia) { vaciar(); subir(&blanca); }
    Vert *v = pedir(&blanca.gx->color, false, 3); if (!v) return false;
    poner(&v[0], (float[2]){ x0, y0 }, CENTRO[0], c0); poner(&v[1], (float[2]){ x1, y1 }, CENTRO[0], c1); poner(&v[2], (float[2]){ x2, y2 }, CENTRO[0], c2);
    return true;
}

// Un cuadro de una cinematica (dos texturas: brillo, y color a la mitad), sin mezcla y ajustado a toda la pantalla
#ifndef PRUEBA_PC
void dibujo_nv12(const void *y, const void *uv, int an, int al, int paso, int vw, int vh) {
    if (saltar || escena < 0 || !hayNv12 || vw <= 0 || vh <= 0) return;
    vaciar();
    static GX2Texture ty[4], tc[4]; static int k; k = (k + 1) & 3;      // las del cuadro anterior siguen en uso
    superficie(&ty[k], an, al, GX2_COMP_MAP(GX2_SQ_SEL_R, GX2_SQ_SEL_0, GX2_SQ_SEL_0, GX2_SQ_SEL_1), GX2_SURFACE_FORMAT_UNORM_R8); ty[k].surface.image = (void *)y;
    superficie(&tc[k], an / 2, al / 2, GX2_COMP_MAP(GX2_SQ_SEL_R, GX2_SQ_SEL_G, GX2_SQ_SEL_0, GX2_SQ_SEL_1), GX2_SURFACE_FORMAT_UNORM_R8_G8); tc[k].surface.image = (void *)uv;
    static bool dicho; if (!dicho) { dicho = true; hkw_log("cuadro de video %dx%d, paso %d (GX2: %u y %u)", an, al, paso, (unsigned)ty[k].surface.pitch, (unsigned)tc[k].surface.pitch); }
    arenaUsada = (arenaUsada + GX2_VERTEX_BUFFER_ALIGNMENT - 1) & ~(GX2_VERTEX_BUFFER_ALIGNMENT - 1);
    if (arenaUsada + 64 > ARENA) return;
    GX2ColorBuffer *cb = escena ? WHBGfxGetDRCColourBuffer() : WHBGfxGetTVColourBuffer();
    float W = cb->surface.width, H = cb->surface.height, e = fminf(W / vw, H / vh), w = vw * e, h = vh * e, x = (W - w) / 2, yy = (H - h) / 2, u = (float)vw / an, v = (float)vh / al;
    float q[16] = { x, yy, 0, 0,  x + w, yy, u, 0,  x + w, yy + h, u, v,  x, yy + h, 0, v }, *a = (float *)(arena + arenaUsada);
    memcpy(a, q, sizeof q); arenaUsada += 64;
    GX2Invalidate(GX2_INVALIDATE_MODE_CPU_ATTRIBUTE_BUFFER, a, 64);
    GX2Invalidate(GX2_INVALIDATE_MODE_TEXTURE, (void *)y, (u32)((const u8 *)uv - (const u8 *)y) + tc[k].surface.imageSize);      // lo escribio el decodificador
    GX2SetFetchShader(&grupoNv12.fetchShader); GX2SetVertexShader(grupoNv12.vertexShader); GX2SetPixelShader(grupoNv12.pixelShader);
    const float pan[4] = { 1 / W, 1 / H }; GX2SetVertexUniformReg(0, 4, pan);      // u_screenSize; el registro entero: Cemu no acepta medio
    GX2SetScissor(0, 0, cb->surface.width, cb->surface.height);
    GX2SetColorControl(GX2_LOGIC_OP_COPY, 0x00, FALSE, TRUE);
    GX2SetPixelTexture(&ty[k], 0); GX2SetPixelTexture(&tc[k], 1); GX2SetPixelSampler(&mLineal, 0); GX2SetPixelSampler(&mLineal, 1);
    GX2SetAttribBuffer(0, 64, 16, a); GX2DrawEx(GX2_PRIMITIVE_MODE_QUADS, 4, 0, 1);
    // lo que siga en esta pantalla vuelve al sombreador del juego
    GX2SetFetchShader(&grupo.fetchShader); GX2SetVertexShader(grupo.vertexShader); GX2SetPixelShader(grupo.pixelShader);
    GX2SetVertexUniformReg(uProy, 16, proyeccion); mezcla();
}
#endif

// Mientras se carga una sala el motor no dibuja: unas motas que giran en una esquina, y la otra pantalla queda como estaba
void dibujo_cargando(void) {
    if (!listo || !saltar || !mostrado || !hkw_al_frente()) return;
    static u32 paso; paso++;
    C3D_FrameBegin(0); if (saltar) return;
    u32 f = fondo[GFX_TOP]; bool ad = aditivo; aditivo = false; fondo[GFX_TOP] = 0xFF000000;
    C2D_SceneBegin(&destinos[GFX_TOP]);
    for (int i = 0; i < 8; i++) {
        float g = i * 0.7853982f, x = 376 + cosf(g) * 7, y = 218 + sinf(g) * 7; int k = (int)(paso - i) & 7;
        C2D_DrawRectSolid(x - 1.25f, y - 1.25f, 0, 2.5f, 2.5f, (u32)(230 - k * 26) << 24 | 0xFFFFFF);
    }
    terminar_escena(); aditivo = ad; fondo[GFX_TOP] = f;
    if (g_pantallasCambiadas & 1) { WHBGfxBeginRenderTV(); WHBGfxFinishRenderTV(); } else { WHBGfxBeginRenderDRC(); WHBGfxFinishRenderDRC(); }
    WHBGfxFinishRender(); saltar = true;
}
bool dibujo_libre(void) { return saltar; }
