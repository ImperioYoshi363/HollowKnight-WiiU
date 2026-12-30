// Lo minimo de GX2/WHBGfx/AX/coreinit para correr dibujo.c y sonido.c en la PC (las cuentas las hace prueba.c)
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
typedef int BOOL;
#define TRUE 1
#define FALSE 0
// coreinit
typedef struct { void *h; } OSMutex; typedef struct { void *h; } OSEvent; typedef struct { int x; } OSThread;
enum { OS_EVENT_MODE_AUTO = 1, OS_THREAD_ATTRIB_AFFINITY_CPU2 = 4 };
void OSInitMutex(OSMutex *); void OSLockMutex(OSMutex *); void OSUnlockMutex(OSMutex *);
void OSInitEvent(OSEvent *, BOOL, int); void OSSignalEvent(OSEvent *); void OSWaitEvent(OSEvent *);
#define OSMillisecondsToTicks(x) (x)
static inline void OSSleepTicks(int64_t t) { (void)t; }
static inline BOOL OSCreateThread(OSThread *t, int (*f)(int, void *), int n, char *a, void *p, uint32_t s, int pr, int at) { (void)t; (void)f; (void)n; (void)a; (void)p; (void)s; (void)pr; (void)at; return TRUE; }
static inline void OSResumeThread(OSThread *t) { (void)t; }
static inline void OSJoinThread(OSThread *t, int *r) { (void)t; (void)r; }
#define DCStoreRange(p, n) ((void)(p))
#define DCFlushRange(p, n) ((void)(p))
// GX2
enum { GX2_SURFACE_DIM_TEXTURE_2D, GX2_SURFACE_USE_TEXTURE, GX2_SURFACE_FORMAT_UNORM_R8_G8_B8_A8, GX2_SURFACE_FORMAT_UNORM_BC3, GX2_TILE_MODE_LINEAR_ALIGNED, GX2_TILE_MODE_TILED_1D_THIN1 };
enum { GX2_SQ_SEL_R, GX2_SQ_SEL_G, GX2_SQ_SEL_B, GX2_SQ_SEL_A, GX2_SQ_SEL_0, GX2_SQ_SEL_1 };
#define GX2_COMP_MAP(x, y, z, w) (((x) << 24) | ((y) << 16) | ((z) << 8) | (w))
enum { GX2_ATTRIB_FORMAT_FLOAT_32_32 = 1, GX2_ATTRIB_FORMAT_UNORM_8_8_8_8, GX2_TEX_CLAMP_MODE_CLAMP, GX2_TEX_XY_FILTER_MODE_POINT, GX2_TEX_XY_FILTER_MODE_LINEAR,
    GX2_INVALIDATE_MODE_CPU_TEXTURE, GX2_INVALIDATE_MODE_TEXTURE, GX2_INVALIDATE_MODE_CPU_ATTRIBUTE_BUFFER, GX2_PRIMITIVE_MODE_TRIANGLES, GX2_LOGIC_OP_COPY, GX2_RENDER_TARGET_0,
    GX2_BLEND_MODE_ONE, GX2_BLEND_MODE_SRC_ALPHA, GX2_BLEND_MODE_INV_SRC_ALPHA, GX2_BLEND_COMBINE_MODE_ADD, GX2_COMPARE_FUNC_ALWAYS, GX2_FRONT_FACE_CCW };
#define GX2_VERTEX_BUFFER_ALIGNMENT 0x40
typedef struct { int dim, use, format, tileMode; uint32_t width, height, depth, mipLevels, pitch, imageSize, alignment, swizzle; void *image; } GX2Surface;
typedef struct { GX2Surface surface; uint32_t viewNumSlices, viewNumMips, compMap; } GX2Texture;
typedef struct { GX2Surface surface; } GX2ColorBuffer;
typedef struct { int lineal; } GX2Sampler;
typedef struct { const char *name; uint32_t offset; } GX2UniformVar;
typedef struct { int fetchShader; void *vertexShader, *pixelShader; } WHBGfxShaderGroup;
void GX2CalcSurfaceSizeAndAlignment(GX2Surface *); 
static inline void GX2InitTextureRegs(GX2Texture *t) { (void)t; }
static inline void GX2Invalidate(int m, void *p, uint32_t n) { (void)m; (void)p; (void)n; }
static inline void GX2InitSampler(GX2Sampler *s, int c, int f) { (void)c; s->lineal = f == GX2_TEX_XY_FILTER_MODE_LINEAR; }
void GX2SetPixelTexture(const GX2Texture *, int); void GX2SetPixelSampler(const GX2Sampler *, int);
void GX2SetAttribBuffer(int, uint32_t, uint32_t, const void *); void GX2DrawEx(int, uint32_t, uint32_t, uint32_t);
#define GX2SetColorControl(a, b, c, d) ((void)0)
void GX2SetBlendControl(int, int, int, int, BOOL, int, int, int);
#define GX2SetFetchShader(x) ((void)(x))
#define GX2SetVertexShader(x) ((void)(x))
#define GX2SetPixelShader(x) ((void)(x))
#define GX2SetDepthOnlyControl(a, b, c) ((void)0)
#define GX2SetCullOnlyControl(a, b, c) ((void)0)
void GX2SetVertexUniformReg(uint32_t, uint32_t, const void *); void GX2SetScissor(uint32_t, uint32_t, uint32_t, uint32_t);
const GX2UniformVar *GX2GetVertexUniformVar(void *, const char *);
BOOL WHBGfxInit(void); void WHBGfxShutdown(void);
#define WHBGfxLoadGFDShaderGroup(g, i, d) ((void)(d), TRUE)
#define WHBGfxInitShaderAttribute(g, n, b, o, f) ((void)0)
#define WHBGfxInitFetchShader(g) TRUE
#define WHBGfxFreeShaderGroup(g) ((void)(g))
GX2ColorBuffer *WHBGfxGetTVColourBuffer(void); GX2ColorBuffer *WHBGfxGetDRCColourBuffer(void);
void WHBGfxBeginRender(void); void WHBGfxFinishRender(void); void WHBGfxBeginRenderTV(void); void WHBGfxBeginRenderDRC(void);
void WHBGfxFinishRenderTV(void); void WHBGfxFinishRenderDRC(void); void WHBGfxClearColor(float, float, float, float);
#define GX2DrawDone() ((void)0)
// AX
typedef struct { int x; } AXVoice;
typedef struct { int dataType, loopingEnabled; uint32_t loopOffset, endOffset, currentOffset; const void *data; } AXVoiceOffsets;
typedef struct { uint16_t volume; int16_t delta; } AXVoiceVeData;
typedef struct { struct { uint16_t volume; int16_t delta; } bus[4]; } AXVoiceDeviceMixData;
enum { AX_VOICE_FORMAT_LPCM16, AX_VOICE_LOOP_ENABLED, AX_DEVICE_TYPE_TV, AX_DEVICE_TYPE_DRC, AX_VOICE_SRC_TYPE_LINEAR, AX_VOICE_STATE_PLAYING, AX_VOICE_STATE_STOPPED };
#define AXIsInit() 1
#define AXGetInputSamplesPerSec() 48000
static inline AXVoice *AXAcquireVoice(int p, void *a, void *b) { static AXVoice v; (void)p; (void)a; (void)b; return &v; }
#define AXFreeVoice(v) ((void)(v))
#define AXVoiceBegin(v) ((void)(v))
#define AXVoiceEnd(v) ((void)(v))
#define AXSetVoiceOffsets(v, o) ((void)(o))
#define AXSetVoiceVe(v, o) ((void)(o))
#define AXSetVoiceDeviceMix(v, d, i, m) ((void)(m))
#define AXSetVoiceSrcType(v, t) ((void)0)
#define AXSetVoiceSrcRatio(v, r) ((void)(r))
#define AXSetVoiceState(v, s) ((void)0)
#define AXGetVoiceCurrentOffsetEx(v, p) 0
