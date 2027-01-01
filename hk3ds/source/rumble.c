// The controller's rumble. The game sends its own patterns to each controller; here it is a strength for a while, and the
// platform turns it into what its motor can do (wiiu/source/plataforma.c)
#include "rumble.h"
#include <stdio.h>
#include <stdlib.h>
bool g_rumble = true;
static struct { float f, t; } q[4];       // what is going on: the strongest is felt
void rumble(float force, float seconds) {
    if (!g_rumble || force <= 0) return;
    int k = 0;
    for (int i = 0; i < 4; i++) { if (q[i].t > 0 && q[i].f == force) { if (seconds > q[i].t) q[i].t = seconds; return; } if (q[i].t < q[k].t) k = i; }
    q[k].f = force; q[k].t = seconds;
}
void rumble_update(float dt) {
    float f = 0;
    for (int i = 0; i < 4; i++) if (q[i].t > 0) { if (q[i].f > f) f = q[i].f; q[i].t -= dt; }
    if (!g_rumble) f = 0;
#ifdef __HOST__
    { static float was; static int fr; fr++; if (f != was && getenv("HK_RUMBLETRACE")) fprintf(stderr, "[rumble %d] %.2f\n", fr, f); was = f; }
#endif
    plat_rumble(f);
}
void rumble_stop(void) { for (int i = 0; i < 4; i++) q[i].t = 0; plat_rumble(0); }
#ifndef __WIIU__
void plat_rumble(float force) { (void)force; }
#endif
