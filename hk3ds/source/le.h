#pragma once
// The converted data (and texture memory as the 3DS lays it out) is little-endian. On a little-endian machine all of this
// is a plain copy; a big-endian one (the Wii U) swaps.
#include <stdint.h>
#include <string.h>
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__
#define LE16(v) ((uint16_t)__builtin_bswap16((uint16_t)(v)))
#define LE32(v) ((uint32_t)__builtin_bswap32((uint32_t)(v)))
static inline void le_load(void *d, const void *s, size_t n) { for (size_t i = 0; i < n; i++) ((uint8_t *)d)[i] = ((const uint8_t *)s)[n - 1 - i]; }
#else
#define LE16(v) ((uint16_t)(v))
#define LE32(v) ((uint32_t)(v))
#define le_load(d, s, n) memcpy(d, s, n)
#endif
