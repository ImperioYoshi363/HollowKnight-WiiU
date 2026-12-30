// make RASTRO=1: cada funcion del motor, al entrar, deja su direccion en rastro.bin desde que rastro_activo = 1 (para ubicar una caida)
#ifdef RASTRO
#include <coreinit/thread.h>
#include <fcntl.h>
#include <stdint.h>
#include <unistd.h>
#define NO __attribute__((no_instrument_function))
volatile int rastro_activo; static int fd = -1; static OSThread *yo; static uint32_t n;
NO void rastro_empezar(void) { if (fd < 0) { yo = OSGetCurrentThread(); fd = open("fs:/vol/external01/wiiu/apps/HollowKnight/rastro.bin", O_WRONLY | O_CREAT | O_TRUNC, 0666); rastro_activo = 1; } }
NO void __cyg_profile_func_enter(void *f, void *c) { (void)c; if (rastro_activo && OSGetCurrentThread() == yo && n < 400000) { rastro_activo = 0; uint32_t v = (uint32_t)f; write(fd, &v, 4); n++; rastro_activo = 1; } }
NO void __cyg_profile_func_exit(void *f, void *c) { (void)f; (void)c; }
#endif
