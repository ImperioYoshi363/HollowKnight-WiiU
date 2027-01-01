// What the Knight's moves raise around him: the dust, grass, bone or splashes of a jump, a landing, a dash and his
// running (JumpEffects, SoftLandEffect, HardLandEffect, DashEffect and the "Run Effects" script: one prefab each, which
// picks its part by what the ground is made of), the dash's burst and trail, the shadow dash's, the double jump's wings,
// the wall jump's puff, the wall slide's dust, and the sparks of the nail on a wall (HeroController.CheckForTerrainThunk).
// The prefabs are the HeroController's own fields: looked up through them, since their GUIDs change with every conversion.
#include "rumble.h"
#include "hero.h"
#include "uo.h"
#include "pd.h"
#include "charms.h"
#include "audio.h"
#include "world.h"
#include "particles.h"
#include "json.h"
#include "fsm.h"
#include "herofx.h"
#include "enviro.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static float fr(float a, float b) { return a + (b - a) * ((float)rand() / (float)RAND_MAX); }
static UObj *runFx;                       // "Run Effects", on the Knight while he runs
static bool dashTrail, shadowTrail, slideDust, fallTrail;
static float thunkT; static int thunkDir;
static int slideSnd = -1, fallSnd = -1; static float slideT, fallVol; static bool clawed, touched;

/* ---------------- the ground ---------------- */
void hfx_room(const char *room) {        // SceneManager.Start
    char k[64]; snprintf(k, sizeof k, " %s ", room); int t = 0;
    for (unsigned i = 0; i < sizeof ENVIRO / sizeof *ENVIRO; i++) if (strstr(ENVIRO[i].rooms, k)) t = ENVIRO[i].type;
    pd_set_int("environmentTypeDefault", t); hfx_environment(t);
    game_cam_event("CANCEL SHAKE"); rumble_stop();
    runFx = NULL; dashTrail = shadowTrail = slideDust = fallTrail = false; thunkT = 0;    // (uo_unload took the objects away)
}
void hfx_environment(int type) { pd_set_int("environmentType", type); }      // EnviroRegion
void hfx_environment_back(void) { pd_set_int("environmentType", pd_int("environmentTypeDefault")); }
const char *hfx_footsteps(bool walk) {   // HeroController.checkEnvironment
    int e = pd_int("environmentType");
    if (e == 3 || e == 6) return "hero_run_footsteps_water";
    if (walk) return "hero_walk_footsteps_stone";
    return e == 1 || e == 7 ? "hero_run_footsteps_grass" : e == 2 ? "hero_run_footsteps_bones" : e == 4 ? "hero_run_footsteps_metal" : "hero_run_footsteps_stone";
}

/* ---------------- the prefabs ---------------- */
static UObj *spawn(const char *field, float x, float y) {
    int ti = uo_knight_prefab(field); UObj *o = ti >= 0 ? uo_spawn(ti, x, y, 0) : NULL;
    if (o) o->lz = 0;                    // at the Knight's depth
    return o;
}
typedef struct { float t, fallT; bool fall, trail; } HFX;
static UObj *part(UObj *o, UComp *c, const char *k) {
    int i = jint(jget(jget(c->f, k), "o"), -1); return i >= 0 && i < o->treeN ? o->treeArr[i] : NULL;
}
static void show(UObj *o) { if (o) o->activeSelf = true; }        // (the tree is still starting: start_tree enables what is active)
// OnEnable of the four classes, as the prefab is spawned: everything off but what belongs to this ground
void hfx_comp_enable(UObj *o, UComp *c) {
    if (!c->st) c->st = calloc(1, sizeof(HFX));
    HFX *h = c->st; memset(h, 0, sizeof *h); h->t = 1.0f;
    int e = pd_int("environmentType"); char kind = c->cls[0];
    for (UObj *q = o->child; q; q = q->next) q->activeSelf = false;
    if (kind == 'H') {
        static const char *F[] = { "dustObj", "grassObj", "boneObj", "spaObj", "metalObj", NULL, "wetObj" };
        h->t = 1.5f;
        if (e >= 0 && e < 7 && F[e]) { UObj *q = part(o, c, F[e]); show(q); for (UObj *k = q ? q->child : NULL; k; k = k->next) k->activeSelf = true; }
        return;
    }
    if (kind == 'D') {
        if (e == 6) return;
        if (e == 3) { show(part(o, c, "waterCut")); return; }
        show(part(o, c, "heroDashPuff")); show(part(o, c, e == 1 ? "dashGrass" : e == 2 ? "dashBone" : "dashDust"));
        return;
    }
    if (e == 6) { UObj *s = part(o, c, "splash"); show(s); if (s && (rand() & 1)) s->sx = -s->sx; return; }
    if (e == 3 || (kind == 'S' && e == 5)) return;
    show(part(o, c, e == 1 ? "grassEffects" : e == 2 ? "boneEffects" : "dustEffects"));
    if (e == 1) h->t = 1.4f;
    if (kind == 'J') {
        UObj *p = part(o, c, "jumpPuff"), *tr = part(o, c, "dustTrail");
        if (p) { p->rz = P.vx * -3.0f + 2.6f; show(p); }
        show(tr); h->trail = tr != NULL; h->fall = true; h->fallT = 0.1f;
        if (tr) uo_set_world_pos(tr, P.x, P.y - 1.5f);
    }
}
void hfx_comp_update(UObj *o, UComp *c, float dt) {
    HFX *h = c->st; if (!h) return;
    if (h->fall) {
        if (h->fallT >= 0) h->fallT -= dt;
        else if (P.vy <= 0) { UObj *p = part(o, c, "jumpPuff"), *tr = part(o, c, "dustTrail"); if (p) uo_set_active(p, false); if (tr) particles_obj_play(tr, false); h->fall = false; }
    }
    if (h->trail) { UObj *tr = part(o, c, "dustTrail"); if (tr) uo_set_world_pos(tr, P.x, P.y - 1.5f); }
    if ((h->t -= dt) <= 0) uo_destroy(o);
}
// KeepWorldScalePositive / SetParticleScale: an emitter isn't mirrored when the Knight (or the effect it is part of) turns
void hfx_keep_scale(UObj *o, UComp *c) {
    if (c->cls[0] == 'K') { if (uo_wsx(o) < 0) o->sx = -o->sx; return; }
    UObj *p = o->parent; if (p && jbool(jget(c->f, "grandParent"), false)) p = p->parent; else if (p && jbool(jget(c->f, "greatGrandParent"), false)) p = p->parent ? p->parent->parent : NULL;
    if (!o->parent) { if (o->sx < 0) o->sx = -o->sx; }
    else if (p && ((p->sx < 0) != (o->sx < 0))) o->sx = -o->sx;
}

/* ---------------- HeroController ---------------- */
static void emission(const char *child, bool on, bool *now) {
    if (*now == on) return;
    *now = on; particles_obj_emission(uo_knight_child(child), on);
}
void hfx_jump(void) { spawn("jumpEffectPrefab", P.x, P.y); }
void hfx_wall_jump(void) {
    UObj *w = uo_knight_child("Wall Puff"), *b = uo_knight_child("Dash Burst");
    if (w) uo_set_active(w, true);
    if (b) uo_send_event(b, "CANCEL");
}
void hfx_double_jump(void) {
    UObj *w = uo_knight_child("Double J Wings"), *f = uo_knight_child("White Flash DJ");
    if (w) uo_set_active(w, true);
    if (f) { f->lz = 0.9f; uo_set_active(f, true); }       // behind the terrain, like the Knight's own light: it shone over the black rock
}
void hfx_land(bool hard) {
    int e = pd_int("environmentType");
    if (!hard) {
        if (e != 5) sfx_play(e == 3 || e == 6 ? "hero_land_shallow_splash" : "hero_land_soft", 0.8f);
        spawn("softLandingEffectPrefab", P.x, P.y); return;
    }
    UObj *o = spawn("hardLandingEffectPrefab", P.x, P.y); if (!o || e > 2) return;
    UComp *c = uo_comp(o, C_HEROFX); JVal *p = c ? jget(jget(c->f, "particleRockPrefab"), "prefab") : NULL;      // pebbles thrown to both sides
    int ti = p && p->t == J_STR ? uo_knight_template(p->s) : -1; if (ti < 0) return;
    for (int side = 0; side < 2; side++) for (int n = 2 + (rand() & 1); n > 0; n--) {
        UObj *g = uo_spawn(ti, P.x, P.y - 0.9f, 0); if (!g) return;
        float a = (side ? fr(40, 85) : fr(95, 140)) * (float)M_PI / 180, v = fr(12, 15);
        g->rb.vx = cosf(a) * v; g->rb.vy = sinf(a) * v;
    }
}
void hfx_dash(bool shadow, bool down) {
    UObj *b = uo_knight_child("Dash Burst"); rumble(0.3f, 0.08f);
    if (b) { b->lx = down ? -0.07f : 4.11f; b->ly = down ? 3.74f : -0.55f; b->lz = down ? 0.01f : 0.001f; b->rz = down ? 90 : 0; }
    if (shadow) {
        UObj *s = down ? spawn("shadowdashDownBurstPrefab", P.x, P.y + 3.5f) : spawn("shadowdashBurstPrefab", P.x + (P.facing > 0 ? -5.21f : 5.21f), P.y - 0.58f);
        if (s) { s->lz = 0.00101f; if (down) s->rz = 90; else s->sx = P.facing > 0 ? -1.919591f : 1.919591f; }
        UObj *r = uo_knight_child("Shadow Recharge"); if (r) { uo_set_active(r, true); uo_send_event(r, "RESET"); }
        emission("Shadow Dash Blobs", true, &shadowTrail);
        spawn("shadowRingPrefab", P.x, P.y);
        return;
    }
    if (b) uo_send_event(b, "PLAY");
    emission("Dash Ash", true, &dashTrail);
    if (P.c.onGround) { UObj *d = spawn("backDashPrefab", P.x, P.y); if (d) d->sx = P.facing > 0 ? 1 : -1; }
}
void hfx_dash_end(void) { emission("Dash Ash", false, &dashTrail); emission("Shadow Dash Blobs", false, &shadowTrail); }
void hfx_left_ground(void) {       // OnCollisionExit: off an edge, not a jump
    if (fallTrail) return;
    fallTrail = true;
    if (pd_int("environmentType") != 6) { UObj *t = uo_knight_child("Fall Trail"); if (t) uo_send_event(t, "PLAY"); }
}
void hfx_on_ground(void) { fallTrail = false; }
void hfx_attack(int dir) { thunkDir = dir; thunkT = 0.12f; }

// the box cast of CheckForTerrainThunk, as three rays across the box
static void thunk(float dt) {
    if (thunkT <= 0) return;
    thunkT -= dt;
    float k = 1 + (charm_act(18) ? 0.2f : 0) + (charm_act(13) ? 0.3f : 0), d = (thunkDir ? 1.5f : 2.0f) * k, best = 1e9f, bx = 0, by = 0;
    float dx = thunkDir ? 0 : (P.c.facingRight != P.c.wallSliding ? 1 : -1), dy = thunkDir == 1 ? 1 : thunkDir == 2 ? -1 : 0;
    float cy = P.y + COL_OFF_Y, ox = P.x, oy = thunkDir == 0 ? cy + 0.25f : thunkDir == 1 ? cy + HALF_H : cy - HALF_H;
    for (int i = -1; i <= 1; i++) {
        float x = ox + (dy ? i * 0.2f : 0), y = oy + (dx ? i * 0.2f : 0), h;
        if (w_raycast(x, y, dx, dy, d + 0.225f, &h) && h < best - 0.01f) { best = h; bx = x + dx * h; by = y + dy * h; }
    }
    if (best > 1e8f || uo_nonthunker_at(bx + dx * 0.05f, by + dy * 0.05f)) return;
    thunkT = 0; rumble(0.35f, 0.07f);
    UObj *s = spawn("nailTerrainImpactEffectPrefab", bx, by); if (s) s->rz = fr(0, 360);
}
static void run_stop(void) {
    if (!runFx) return;
    if (!runFx->destroyed && runFx->used) { uo_send_event(runFx, "RUN STOP"); uo_set_parent(runFx, NULL, false); }
    runFx = NULL;
}
static void run_fx(bool stepping) {       // UpdateRunEffect
    bool moving = fabsf(P.vx) > 0.1f;
    if (!stepping || !moving) { run_stop(); return; }
    if (runFx || !uo_hero()) return;
    runFx = spawn("runEffectPrefab", P.x, P.y); if (!runFx) return;
    uo_set_parent(runFx, uo_hero(), true); runFx->lz = 0; runFx->sx = runFx->sy = 1;
}
static void slide_stop(void) { if (slideSnd >= 0) sfx_stop(slideSnd); slideSnd = -1; slideT = 0; }
static void fall_stop(void) { game_cam_rumble("RumblingFall", false); if (fallSnd >= 0) sfx_loop_stop(fallSnd); fallSnd = -1; fallVol = 0; }
void hfx_update(float dt, bool stepping) {
    touched = true;
    thunk(dt);
    run_fx(stepping);
    if (P.c.onGround) hfx_on_ground();
    bool sl = P.c.wallSliding;
    emission("Wallslide Dust", sl, &slideDust);
    if (sl && !clawed) sfx_play("hero_mantis_claw", 1.0f);
    clawed = sl;
    if (!sl) slide_stop();
    else if (slideSnd < 0 && (slideT += dt) > 0.1f) slideSnd = sfx_play("hero_wall_slide", 1.0f);
    if (!P.c.willHardLand || !P.c.falling) fall_stop();                   // StartFallRumble: the wind of a long fall
    else {
        game_cam_rumble("RumblingFall", true);
        if (fallSnd < 0) { fallVol = 0; fallSnd = sfx_loop_start("hero_falling", 0.01f, 1.0f); }
        if (fallSnd >= 0 && fallVol < 1) { fallVol += dt / 0.7f; if (fallVol > 1) fallVol = 1; sfx_loop_volume(fallSnd, fallVol); }
    }
}
void hfx_end_frame(void) {       // a frame the Knight didn't update (pause, a menu): silent, and no longer running
    if (!touched) { slide_stop(); fall_stop(); if (!P.in.leftH && !P.in.rightH) run_stop(); }
    touched = false;
}
