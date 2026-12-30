// Lo que video.c pide de libjpeg-turbo, hecho con stb_image (source/jpeg.c)
#pragma once
typedef void *tjhandle;
enum { TJPF_RGB = 0, TJFLAG_FASTDCT = 2048, TJFLAG_FASTUPSAMPLE = 256 };
tjhandle tjInitDecompress(void);
int tjDecompress2(tjhandle h, const unsigned char *jpg, unsigned long n, unsigned char *dst, int w, int pitch, int alto, int fmt, int flags);
