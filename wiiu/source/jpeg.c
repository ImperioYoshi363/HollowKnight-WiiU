#include <stdlib.h>
#include <string.h>
#include "turbojpeg.h"
#define STB_IMAGE_IMPLEMENTATION
#define STBI_ONLY_JPEG
#define STBI_NO_STDIO
#define STBI_NO_THREAD_LOCALS
#include "../../hk3ds/host/stb_image.h"

tjhandle tjInitDecompress(void) { static int uno; return &uno; }
int tjDecompress2(tjhandle h, const unsigned char *jpg, unsigned long n, unsigned char *dst, int w, int pitch, int alto, int fmt, int flags) {
    (void)h; (void)fmt; (void)flags;
    int iw, ih, c; unsigned char *px = stbi_load_from_memory(jpg, (int)n, &iw, &ih, &c, 3);
    if (!px) return -1;
    if (iw != w || ih != alto) { stbi_image_free(px); return -1; }
    for (int y = 0; y < alto; y++) memcpy(dst + (size_t)y * pitch, px + (size_t)y * w * 3, (size_t)w * 3);
    stbi_image_free(px);
    return 0;
}
