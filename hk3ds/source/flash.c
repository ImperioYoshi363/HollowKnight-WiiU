// SpriteFlash: the colour an object is washed in for a moment when it is hit, dies, heals... (orange for the infected, white
// for the rest), rising to its strength, staying and fading, once or over and over until CancelFlash
#include "uo.h"
#include <string.h>
#include <math.h>
typedef struct { const char *fn; float col[3], amount, up, stay, down; int repeat; } FlashDef;
static const FlashDef F[] = {
    { "FlashingSuperDash", { 1, 1, 1 }, 0.7f, 0.1f, 0.01f, 0.1f, 1 },
    { "FlashingGhostWounded", { 1, 1, 1 }, 0.7f, 0.5f, 0.01f, 0.5f, 1 },
    { "FlashingWhiteStay", { 1, 1, 1 }, 0.6f, 0.01f, 999, 0.01f, 1 },
    { "FlashingWhiteStayMoth", { 1, 1, 1 }, 0.6f, 2, 9999, 2, 1 },
    { "FlashingFury", { 0.71f, 0.18f, 0.18f }, 0.75f, 0.25f, 0.01f, 0.25f, 1 },
    { "FlashingOrange", { 1, 0.31f, 0 }, 0.7f, 0.1f, 0.01f, 0.1f, 1 },
    { "flashInfected", { 1, 0.31f, 0 }, 0.9f, 0.01f, 0.01f, 0.25f, 0 },
    { "flashDung", { 0.45f, 0.27f, 0 }, 0.9f, 0.01f, 0.01f, 0.25f, 0 },
    { "flashDungQuick", { 0.45f, 0.27f, 0 }, 0.75f, 0.001f, 0.05f, 0.1f, 0 },
    { "flashSporeQuick", { 0.95f, 0.9f, 0.15f }, 0.75f, 0.001f, 0.05f, 0.1f, 0 },
    { "flashWhiteQuick", { 1, 1, 1 }, 1, 0.001f, 0.05f, 0.001f, 0 },
    { "flashInfectedLong", { 1, 0.31f, 0 }, 0.9f, 0.01f, 0.25f, 0.35f, 0 },
    { "flashArmoured", { 1, 1, 1 }, 0.9f, 0.01f, 0.01f, 0.25f, 0 },
    { "flashBenchRest", { 1, 1, 1 }, 0.7f, 0.01f, 0.1f, 0.75f, 0 },
    { "flashDreamImpact", { 1, 1, 1 }, 0.9f, 0.01f, 0.25f, 0.75f, 0 },
    { "flashMothDepart", { 1, 1, 1 }, 0.75f, 1.9f, 1, 0.25f, 0 },
    { "flashSoulGet", { 1, 1, 1 }, 0.5f, 0.01f, 0.01f, 0.25f, 0 },
    { "flashShadeGet", { 0, 0, 0 }, 0.5f, 0.01f, 0.01f, 0.25f, 0 },
    { "flashWhiteLong", { 1, 1, 1 }, 1, 0.01f, 0.01f, 2, 0 },
    { "flashOvercharmed", { 0.72f, 0.376f, 0.72f }, 0.75f, 0.2f, 0.01f, 0.5f, 0 },
    { "flashFocusHeal", { 1, 1, 1 }, 0.85f, 0.01f, 0.01f, 0.35f, 0 },
    { "flashFocusGet", { 1, 1, 1 }, 0.5f, 0.01f, 0.01f, 0.35f, 0 },
    { "flashWhitePulse", { 1, 1, 1 }, 0.35f, 0.5f, 0.01f, 0.75f, 0 },
    { "flashHealBlue", { 0, 0.584f, 1 }, 0.75f, 0.01f, 0.01f, 0.5f, 0 },
    { "FlashShadowRecharge", { 0, 0, 0 }, 0.75f, 0.01f, 0.01f, 0.35f, 0 },
    { "flashInfectedLoop", { 1, 0.31f, 0 }, 0.9f, 0.2f, 0.01f, 0.2f, 1 },
    { "FlashGrimmflame", { 1, 0.25f, 0.25f }, 0.75f, 0.01f, 0.01f, 1, 0 },
    { "FlashGrimmHit", { 1, 0.25f, 0.25f }, 0.75f, 0.01f, 0.01f, 0.25f, 0 },
};
bool uo_flash(UObj *o, const char *fn) {       // false: not one of SpriteFlash's methods
    if (!fn) return false;
    if (!strcmp(fn, "CancelFlash")) { if (o) o->flash = 0; return true; }
    for (unsigned i = 0; i < sizeof F / sizeof *F; i++) if (!strcmp(F[i].fn, fn)) {
        if (o) { o->flashK = (unsigned char)i; o->flashT = 0; o->flash = F[i].repeat ? 1e6f : F[i].up + F[i].stay + F[i].down; }
        return true;
    }
    return false;
}
void uo_flash_update(UObj *o, float dt) { o->flashT += dt; if (o->flash < 1e5f) o->flash -= dt; }
float uo_flash_now(const UObj *o, float col[3]) {      // how much of the colour shows now, 0..1
    if (o->flash <= 0) return 0;
    const FlashDef *d = &F[o->flashK]; float t = o->flashT, all = d->up + d->stay + d->down;
    if (d->repeat) t = fmodf(t, all);
    memcpy(col, d->col, sizeof d->col);
    if (t < d->up) return d->amount * t / d->up;
    t -= d->up; if (t < d->stay) return d->amount;
    t -= d->stay; return t < d->down ? d->amount * (1 - t / d->down) : 0;
}
