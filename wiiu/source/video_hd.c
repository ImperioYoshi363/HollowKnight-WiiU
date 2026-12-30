// Cinematicas a 720p: H.264 por hardware (decodificador.c) y el sombreador NV12 (dibujo.c). Todo desde el hilo principal.
#include "hkw_video.h"
#include "decodificador.h"
#include "interno.h"
#include <gx2/event.h>
#include <string.h>

#define US 10000        // tiempo de un cuadro para el decodificador: solo sirve para saber cual es cada uno
static struct { bool hay; FrameNV12 f; } ahora, sigue; static int vieja[2] = { -1, -1 };

static void olvidar(void) { memset(&ahora, 0, sizeof ahora); memset(&sigue, 0, sizeof sigue); vieja[0] = vieja[1] = -1; }
bool hkw_video_abrir(int w, int h) {
    olvidar(); return dec_abrir(w, h) == 0;
}
bool hkw_video_reabrir(void) { olvidar(); return dec_reabrir() == 0; }
void hkw_video_cerrar(void) {
    if (!dec_abierto()) return;
    if (ahora.hay) GX2DrawDone();        // la GPU todavia puede estar leyendo el ultimo
    uint32_t us, e; dec_estad(&us, &e); hkw_log("video: %u us por cuadro, %u errores", (unsigned)us, (unsigned)e);
    dec_fin(); olvidar();
}
bool hkw_video_lugar(void) { return dec_hay_lugar(); }
void hkw_video_meter(const u8 *d, u32 n, int c) { dec_meter(d, n, (int64_t)c * US); }
void hkw_video_vaciar(void) { dec_vaciar(); }
int hkw_video_poner(int c) {
    // un cuadro que se quita puede seguir en la GPU: se devuelve al decodificador dos vueltas despues
    dec_soltar(vieja[1]); vieja[1] = vieja[0]; vieja[0] = -1;
    bool dibujado = true;
    for (;;) {
        if (!sigue.hay && !(sigue.hay = dec_sacar(&sigue.f))) break;
        if (ahora.hay && sigue.f.ptsUs / US > c) break;
        if (ahora.hay) { if (dibujado) vieja[0] = ahora.f.buf; else dec_soltar(ahora.f.buf); }
        ahora = sigue; sigue.hay = false; dibujado = false;
    }
    return ahora.hay ? (int)(ahora.f.ptsUs / US) : -1;
}
void hkw_video_dibujar(void) {
    const FrameNV12 *f = &ahora.f; if (!ahora.hay) return;
#ifdef GUION        // en las pruebas: que cuadro es y su brillo medio
    static int n; if (n++ % 60 == 0) { u32 b = 0, c = 0; for (int y = 0; y < 720; y += 16) for (int x = 0; x < 1280; x += 16) { b += f->y[y * f->pitch + x]; c++; }
        hkw_log("video: cuadro %d, brillo %u, %dx%d corte %d %d %d %d", (int)(f->ptsUs / US), (unsigned)(b / c), f->width, f->height, f->cropLeft, f->cropRight, f->cropTop, f->cropBottom); }
#endif
    dibujo_nv12(f->y, f->uv, f->width, (f->height + 15) & ~15, f->pitch, f->width - f->cropLeft - f->cropRight, f->height - f->cropTop - f->cropBottom);
}
