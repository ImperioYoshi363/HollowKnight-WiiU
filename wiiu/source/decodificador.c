#include "decodificador.h"

#include "interno.h"
#define registro hkw_log

#include <coreinit/cache.h>
#include <coreinit/thread.h>
#include <coreinit/time.h>
#include <h264/decode.h>

#include <malloc.h>
#include <stdio.h>
#include <string.h>

#define CUADROS       14 // los que se ven o esperan turno (hasta 4) y los que el decodificador guarda para ordenar
#define BITSTREAM_MAX (4 * 1024 * 1024)
#define PENDIENTES    64

enum
{
   LIBRE,
   DENTRO, // se le dio al decodificador y todavia no sale
   AFUERA, // salio: esta en la cola de salida o lo tiene el reproductor
};

static void *sMem;
static uint32_t sMemTam;
static uint8_t *sBits;
static uint32_t sCuadroBytes;
static struct
{
   uint8_t *mem;
   int estado;
   uint32_t turno; // cuando se le dio al decodificador
} sC[CUADROS];
static uint32_t sTurno;

static FrameNV12 sSalida[CUADROS]; // cola de salida
static int sSalidaN;
static int64_t sPend[PENDIENTES]; // tiempos que entraron y no han salido, en orden
static int sPendN;
static uint32_t sTiempoBien, sTiempoMal; // el decodificador devolvio (o no) uno de los tiempos que se le dieron
static uint64_t sTicks;
static uint32_t sDecodificados, sErrores, sSinDueno;

static void pend_meter(int64_t t)
{
   if (sPendN == PENDIENTES) { // cuadros que nunca salieron
      memmove(sPend, sPend + 1, (PENDIENTES - 1) * sizeof(sPend[0]));
      sPendN--;
   }
   int i = sPendN++;
   while (i > 0 && sPend[i - 1] > t) {
      sPend[i] = sPend[i - 1];
      i--;
   }
   sPend[i] = t;
}

// El tiempo del cuadro que sale: el que diga el decodificador si es uno de los que se le dieron; si no, el menor de los
// que faltan (los cuadros salen en el orden en que se ven).
static int64_t pend_sacar(double t)
{
   if (!sPendN) {
      return (int64_t)t;
   }
   int k = 0, bien = 0;
   for (int i = 0; i < sPendN && !bien; i++) {
      double dif = (double)sPend[i] - t;
      if (dif < 1.0 && dif > -1.0) {
         k = i;
         bien = 1;
      }
   }
   if (bien) {
      sTiempoBien++;
   } else {
      sTiempoMal++;
   }
   int64_t r = sPend[k];
   memmove(sPend + k, sPend + k + 1, (size_t)(sPendN - k - 1) * sizeof(sPend[0]));
   sPendN--;
   return r;
}

// Lo llama la biblioteca dentro de H264DECExecute y H264DECFlush cuando salen cuadros.
static void al_salir(H264DecodeOutput *out)
{
   for (int i = 0; out && out->decodeResults && i < out->frameCount; i++) {
      const H264DecodeResult *r = out->decodeResults[i];
      if (!r || !r->framebuffer) {
         continue;
      }
      int b = 0;
      while (b < CUADROS && sC[b].mem != (uint8_t *)r->framebuffer) {
         b++;
      }
      int64_t pts = pend_sacar(r->timestamp);
      if (b == CUADROS || sC[b].estado != DENTRO || sSalidaN == CUADROS) {
         sSinDueno++;
         continue;
      }
      FrameNV12 *f = &sSalida[sSalidaN++];
      memset(f, 0, sizeof(*f));
      f->width = r->width;
      f->height = r->height;
      f->pitch = r->nextLine;
      if (r->cropEnableFlag) {
         f->cropLeft = r->cropLeft;
         f->cropRight = r->cropRight;
         f->cropTop = r->cropTop;
         f->cropBottom = r->cropBottom;
      }
      f->y = sC[b].mem;
      // el plano UV va justo despues del plano Y, con el alto redondeado a 16 (como en moonlight-wiiu)
      f->uv = f->y + (uint32_t)f->pitch * (((uint32_t)f->height + 15) & ~15u);
      f->ptsUs = pts;
      f->buf = b;
      sC[b].estado = AFUERA;
   }
}

// ---- abrir y cerrar
// En la consola, la segunda cinematica no abria: H264DECOpen (o lo de alrededor) daba 0x1060000 sobre memoria nueva,
// recien cerrada la primera. Por eso la memoria se pide una sola vez, al arrancar; ningun bloque cruza un limite de
// 256 MB (la biblioteca tiene una revision de "segmentos"), y entre un video y otro el decodificador sigue abierto: el
// siguiente empieza con su propio cuadro clave. Reabrir queda como segunda opcion.
static int sAbierto;
static int sAncho, sAlto;

static int cruza(const void *p, uint32_t n)
{
   return (((uint32_t)p ^ ((uint32_t)p + n - 1)) >> 28) != 0;
}

static void *pedir(uint32_t alineado, uint32_t n)
{
   void *mal[4], *p = NULL;
   int k = 0;
   while (k < 4 && (p = memalign(alineado, n)) != NULL && (cruza(p, n) || H264DECCheckMemSegmentation(p, n) != H264_ERROR_OK)) {
      registro("decodificador: %p no sirve (%u KB), se pide otro bloque", p, (unsigned)(n / 1024));
      mal[k++] = p; // se suelta despues, para que no vuelva a tocar el mismo
      p = NULL;
   }
   while (k) {
      free(mal[--k]);
   }
   return p;
}

static void liberar(void)
{
   free(sMem);
   free(sBits);
   sMem = NULL;
   sBits = NULL;
   for (int i = 0; i < CUADROS; i++) {
      free(sC[i].mem);
   }
   memset(sC, 0, sizeof(sC));
   sSalidaN = sPendN = sAncho = sAlto = 0;
}

int dec_reservar(int ancho, int alto)
{
   int32_t w = (ancho + 15) & ~15, h = (alto + 15) & ~15;
   if (sMem && sAncho == w && sAlto == h) {
      return 0;
   }
   dec_terminar();
   uint32_t pitch = ((uint32_t)w + 255) & ~255u, falta = 0;
   H264Error e = H264DECMemoryRequirement(100, 42, w, h, &falta);
   if (e != H264_ERROR_OK || !falta) {
      registro("decodificador: la consola no acepta video de %dx%d (0x%X)", ancho, alto, (unsigned)e);
      return -1;
   }
   sMemTam = falta;
   sCuadroBytes = pitch * (uint32_t)h * 3 / 2;
   sMem = pedir(0x400, sMemTam);
   sBits = pedir(0x400, BITSTREAM_MAX);
   int bien = sMem && sBits;
   for (int i = 0; i < CUADROS && bien; i++) {
      sC[i].mem = pedir(0x1000, sCuadroBytes);
      bien = sC[i].mem != NULL;
      if (bien) {
         memset(sC[i].mem, 0x10, pitch * (uint32_t)h);
         memset(sC[i].mem + pitch * (uint32_t)h, 0x80, sCuadroBytes - pitch * (uint32_t)h);
         DCFlushRange(sC[i].mem, sCuadroBytes); // desde aqui solo escribe el decodificador y solo lee la GPU
      }
   }
   if (!bien) {
      registro("decodificador: sin memoria para el video de %dx%d", ancho, alto);
      liberar();
      return -1;
   }
   sAncho = w;
   sAlto = h;
   registro("decodificador %dx%d: %u KB en %p, %d cuadros de %u KB", (int)w, (int)h, (unsigned)(sMemTam / 1024), sMem, CUADROS,
            (unsigned)(sCuadroBytes / 1024));
   return 0;
}

static int empezar(void)
{
   const char *paso = "InitParam";
   int abierto = 0;
   H264Error e = H264DECInitParam((int32_t)sMemTam, sMem);
   if (e == H264_ERROR_OK) {
      paso = "SetParam";
      e = H264DECSetParam_FPTR_OUTPUT(sMem, al_salir);
   }
   if (e == H264_ERROR_OK) {
      e = H264DECSetParam_OUTPUT_PER_FRAME(sMem, 1);
   }
   if (e == H264_ERROR_OK) {
      paso = "Open";
      e = H264DECOpen(sMem);
      abierto = e == H264_ERROR_OK;
   }
   if (e == H264_ERROR_OK) {
      paso = "Begin";
      e = H264DECBegin(sMem);
   }
#ifdef GUION
   extern int g_fallosDec; // en las pruebas: como si la consola se negara estas veces
   if (e == H264_ERROR_OK && g_fallosDec > 0) {
      g_fallosDec--;
      e = (H264Error)0x1060000;
      paso = "(fallo de prueba)";
   }
#endif
   if (e != H264_ERROR_OK) {
      registro("decodificador: %s fallo con 0x%X", paso, (unsigned)e);
      if (abierto) {
         H264DECClose(sMem);
      }
      return -1;
   }
   sAbierto = 1;
   return 0;
}

static void parar(void)
{
   if (!sAbierto) {
      return;
   }
   H264Error a = H264DECFlush(sMem), b = H264DECEnd(sMem), c = H264DECClose(sMem);
   sAbierto = 0;
   if (a != H264_ERROR_OK || b != H264_ERROR_OK || c != H264_ERROR_OK) {
      registro("decodificador: al cerrar, Flush 0x%X, End 0x%X, Close 0x%X", (unsigned)a, (unsigned)b, (unsigned)c);
   }
}

static void todo_libre(void)
{
   for (int i = 0; i < CUADROS; i++) {
      sC[i].estado = LIBRE;
   }
   sSalidaN = sPendN = 0;
   sTurno = sTiempoBien = sTiempoMal = sDecodificados = sErrores = sSinDueno = 0;
   sTicks = 0;
}

int dec_abrir(int ancho, int alto)
{
   if (dec_reservar(ancho, alto) != 0) {
      return -1;
   }
   if (sAbierto) {
      todo_libre();
      return 0;
   }
   return dec_reabrir();
}

int dec_reabrir(void)
{
   if (!sMem) {
      return -1;
   }
   parar();
   todo_libre();
   for (int i = 0; i < 4; i++) {
      if (i) {
         OSSleepTicks(OSMillisecondsToTicks(30));
      }
      if (empezar() == 0) {
         if (i) {
            registro("decodificador: abierto al intento %d", i + 1);
         }
         return 0;
      }
   }
   return -1;
}

void dec_terminar(void)
{
   parar();
   liberar();
}

void dec_fin(void)
{
   // lo que se quedo adentro no puede salir a mitad del siguiente video
   int dentro = 0;
   for (int i = 0; i < CUADROS; i++) {
      dentro += sC[i].estado == DENTRO;
   }
   if (sAbierto && dentro) {
      H264DECFlush(sMem);
   }
   registro("decodificador: %u cuadros, %u errores, tiempos propios %u de %u, %u sin dueño, %d adentro al terminar", (unsigned)sDecodificados,
            (unsigned)sErrores, (unsigned)sTiempoBien, (unsigned)(sTiempoBien + sTiempoMal), (unsigned)sSinDueno, dentro);
   if (sErrores) {
      parar(); // si algo fue mal, el siguiente empieza de cero
   }
   todo_libre();
}

int dec_abierto(void)
{
   return sAbierto;
}

static int lugar(void)
{
   int viejo = -1;
   for (int i = 0; i < CUADROS; i++) {
      if (sC[i].estado == LIBRE) {
         return i;
      }
      if (sC[i].estado == DENTRO && (viejo < 0 || sC[i].turno < sC[viejo].turno)) {
         viejo = i;
      }
   }
   // Todos ocupados y uno lleva mas de 6 cuadros adentro (H.264 no necesita guardar tantos para ordenar lo que hace
   // TikTok): ese no va a salir.
   return viejo >= 0 && sTurno - sC[viejo].turno > 6 ? viejo : -1;
}

int dec_hay_lugar(void)
{
   return sAbierto && sSalidaN < CUADROS - 1 && lugar() >= 0;
}

int32_t dec_meter(const uint8_t *au, uint32_t len, int64_t ptsUs)
{
   int b = sAbierto ? lugar() : -1;
   if (b < 0 || !len || len > BITSTREAM_MAX) {
      return -1;
   }
   memcpy(sBits, au, len);
   DCFlushRange(sBits, len);
   sC[b].estado = DENTRO;
   sC[b].turno = ++sTurno;
   pend_meter(ptsUs);
   OSTime t0 = OSGetTime();
   H264Error e = H264DECSetBitstream(sMem, sBits, len, (double)ptsUs);
   if (e == H264_ERROR_OK) {
      e = H264DECExecute(sMem, sC[b].mem);
   }
   sTicks += (uint64_t)(OSGetTime() - t0);
   sDecodificados++;
   if (((uint32_t)e & ~0xFFu) != 0) { // los codigos de 0 a 0xFF dicen que cuadro salio (igual que en UForce)
      if (sErrores++ < 10) {
         registro("decodificador: fallo con 0x%X (%u bytes)", (unsigned)e, (unsigned)len);
      }
      return (int32_t)e;
   }
   return 0;
}

void dec_vaciar(void)
{
   int dentro = 0;
   for (int i = 0; i < CUADROS; i++) {
      dentro += sC[i].estado == DENTRO;
   }
   if (sAbierto && dentro) {
      H264DECFlush(sMem);
   }
}

int dec_sacar(FrameNV12 *f)
{
   if (!sSalidaN) {
      return 0;
   }
   *f = sSalida[0];
   memmove(sSalida, sSalida + 1, (size_t)(--sSalidaN) * sizeof(sSalida[0]));
   return 1;
}

void dec_soltar(int buf)
{
   if (buf >= 0 && buf < CUADROS && sC[buf].estado == AFUERA) {
      sC[buf].estado = LIBRE;
   }
}

void dec_estad(uint32_t *us, uint32_t *errores)
{
   *us = sDecodificados ? (uint32_t)(OSTicksToMicroseconds(sTicks) / sDecodificados) : 0;
   *errores = sErrores;
}
