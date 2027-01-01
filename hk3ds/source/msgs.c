// The big "item get" message (UI Msg Get Item.prefab, Msg Control FSM) for abilities and spells: prefix + item name and
// icon fade up (2.5s), then the button line and two description lines (3s), then a stop marker until Jump / Attack /
// Cast / Pause is pressed; then everything fades (1s) and GET ITEM MSG END is broadcast.
#include "msgs.h"
#include "fsm.h"
#include "game.h"
#include "hero.h"
#include "lang.h"
#include "audio.h"
#include "input.h"
#include "itemmsgs.h"
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

enum { M_NONE, M_WAIT_ITEM, M_TOP, M_BOT, M_STOP, M_DOWN };
static struct {
    int state; float t, total; UObj *o;
    const ItemMsg *m; int iconFrame, iconSet;
} G;

static void getitem_native(UObj *o, const char *ev) { (void)o; (void)ev; }

UObj *msg_create_getitem(FVar *sprite, const char *guid) {
    UObj *o = uo_alloc_pseudo("UI Msg Get Item"); if (!o) return NULL;
    o->native = getitem_native;
    static const char *n[] = { "Item" }; static const VType t[] = { V_STRING };
    Fsm *f = fsm_create_vars("Msg Control", o, n, t, 1);
    o->fsm = realloc(o->fsm, (o->nfsm + 1) * sizeof(Fsm *)); o->fsm[o->nfsm++] = f;
    memset(&G, 0, sizeof G);
    G.o = o; G.state = M_WAIT_ITEM; G.iconFrame = -1;
    if (guid && guid[0]) { G.iconFrame = uo_sprite_frame(guid); G.iconSet = 0; }
    else if (sprite) {
        if (sprite->b) { G.iconFrame = sprite->i; G.iconSet = (int)sprite->f; }
        else if (sprite->obj && sprite->obj->t == J_OBJ && jget(sprite->obj, "sprite")) { G.iconFrame = uo_sprite_frame(jget(sprite->obj, "sprite")->s); G.iconSet = 0; }
    }
    game_hud_out(true);
    return o;
}

void msgs_reset(void) { memset(&G, 0, sizeof G); }
// "Hunter's Journal updated" corner notice (JournalUpdateMsg)
static float journalT; static bool journalFull;
void msgs_journal_update(bool full) { journalT = 3.0f; journalFull = full; sfx_play("journal_update", 0.8f); }
bool msgs_busy(void) { return G.state != M_NONE; }

static const char *txt(const char *sheet, const char *key) { return sheet && key ? lang_get_or_key(key, sheet) : ""; }

void msgs_update(float dt) {
    if (journalT > 0) journalT -= dt;
    if (G.state == M_NONE) return;
    G.t += dt; G.total += dt;
    switch (G.state) {
    case M_WAIT_ITEM: {     // the FSM sets Msg Control's "Item" right after creating the message
        Fsm *f = G.o && G.o->nfsm ? G.o->fsm[0] : NULL; FVar *it = f ? fsm_var(f, "Item") : NULL;
        if (it && it->s[0]) {
            for (unsigned i = 0; i < sizeof ITEM_MSGS / sizeof *ITEM_MSGS; i++) if (!strcmp(ITEM_MSGS[i].item, it->s)) G.m = &ITEM_MSGS[i];
            G.state = M_TOP; G.t = G.total = 0;
            sfx_play("spell_information_screen", 1);
        } else if (G.t > 0.5f) { G.state = M_DOWN; G.t = 0; }
        break; }
    case M_TOP: if (G.t >= 2.5f) { G.state = M_BOT; G.t = 0; } break;
    case M_BOT: if (G.t >= 3.0f) { G.state = M_STOP; G.t = 0; } break;
    case M_STOP:
        if (G.t >= 0.25f && (gin.jumpP || gin.attackP || gin.castP || gin.submitP)) { G.state = M_DOWN; G.t = 0; sfx_play("button", 1); }
        break;
    case M_DOWN:
        if (G.t >= 1.0f) {
            G.state = M_NONE;
            game_hud_out(false);
            uo_broadcast("GET ITEM MSG END");
            if (G.o) uo_destroy(G.o);
            G.o = NULL;
        }
        break;
    }
}

// a button: a disc for the round ones, a rounded bar for the shoulders
static void disc(float x, float y, float r, u32 c) {
    for (int i = 0; i < 24; i++) { float a = i * 0.2617994f, b = a + 0.2617994f; C2D_DrawTriangle(x, y, c, x + cosf(a) * r, y + sinf(a) * r, c, x + cosf(b) * r, y + sinf(b) * r, c, 0.9f); }
}
static float key_width(const char *k) { float w = font_width(&A.fontText, k) * 0.9f + 8; return w < 17 ? 17 : w; }
static void draw_key(const char *k, float x, float y, float a) {      // x: its left side, y: its middle
    float w = key_width(k), cx = x + w / 2; u32 wh = C2D_Color32f(1, 1, 1, a), bl = C2D_Color32f(0.05f, 0.05f, 0.08f, a);
    for (int q = 0; q < 2; q++) { float r = q ? 7.2f : 8.5f, h = w / 2 - 8.5f; u32 c = q ? bl : wh;
        if (h > 0.5f) { C2D_DrawRectSolid(cx - h, y - r, 0.9f, 2 * h, 2 * r, c); disc(cx - h, y, r, c); disc(cx + h, y, r, c); } else disc(cx, y, r, c); }
    font_draw_centered(&A.fontText, k, cx, y - A.fontText.lineh * 0.45f, 0.9f, wh);
}
// centred, a line at a time, no wider than w; returns the y after the last one
static float centred_text(const char *t, float y, float w, float sc, u32 col) {
    char line[256]; int n = 0; const Font *f = &A.fontText;
    while (*t) {
        bool brk = t[0] == '\\' && t[1] == 'n';
        if (!brk && *t != '\n') {
            const char *e = t; while (*e && *e != ' ' && *e != '\n' && !(e[0] == '\\' && e[1] == 'n')) e++;
            int k = (int)(e - t), was = n; if (k > 120) k = 120;
            if (n + k + 2 > (int)sizeof line) { n = 0; was = 0; }
            if (n) line[n++] = ' ';
            memcpy(line + n, t, k); n += k; line[n] = 0;
            if (was && font_width(f, line) * sc > w) { line[was] = 0; font_draw_centered(f, line, TOP_W / 2, y, sc, col); y += f->lineh * sc; memmove(line, line + was + 1, n - was); n -= was + 1; }
            t = e; while (*t == ' ') t++;
            continue;
        }
        if (n) font_draw_centered(f, line, TOP_W / 2, y, sc, col);
        y += f->lineh * sc; n = 0; t += brk ? 2 : 1; while (*t == ' ') t++;
    }
    if (n) { font_draw_centered(f, line, TOP_W / 2, y, sc, col); y += f->lineh * sc; }
    return y;
}
static float up(float t) { return t < 0 ? 0 : t > 1 ? 1 : t; }
extern void dlg_draw_clip(const char *name, float t, float cx, float y, float sc, float a);
extern const char *game_action_key(const char *act);

void msgs_draw(void) {
    if (journalT > 0) {
        float a = journalT > 2.5f ? (3 - journalT) * 2 : journalT < 0.5f ? journalT * 2 : 1;
        const char *t = lang_get(journalFull ? "JOURNAL_ENTRY_COMPLETE" : "JOURNAL_UPDATED", "Journal");
        { const char *m = t ? t : (journalFull ? TR("Journal entry complete") : TR("Hunter's Journal updated"));
          font_draw(&A.fontText, m, TOP_W - 180, TOP_H - 26, font_fit(&A.fontText, m, 174, 0.9f), C2D_Color32f(1, 1, 1, a)); }
    }
    if (G.state == M_NONE || G.state == M_WAIT_ITEM) return;
    // each part's color_fader, as the prefab has them: the dark ground at once, the picture and the name half a second later,
    // the fleur opening under them; then the button's line, the description half a second later, and the stop mark
    float dn = G.state == M_DOWN ? 1 - up(G.t) : 1, bt = G.state == M_TOP ? 0 : G.state == M_BOT ? G.t : 9;
    float bg = up(G.total) * dn, ta = up(G.total - 0.5f) * dn, ba = up(bt) * dn, da = up(bt - 0.5f) * dn;
    C2D_DrawRectSolid(0, 0, 0.85f, TOP_W, TOP_H, C2D_Color32f(0, 0, 0, 0.766f * bg));
    const ItemMsg *m = G.m;
    if (G.iconFrame >= 0) {
        const SpriteSet *ss = G.iconSet == 1 ? game_icons() : uo_spriteset;
        if (ss) { const Frame *f = &ss->frames[G.iconFrame]; float s = 1.6f, k = fmaxf(f->w, f->h); if (k * s > 78) s = 78 / k; if (k * s < 40) s = fminf(40 / k, 2.5f);
                  spr_draw(ss, G.iconFrame, TOP_W / 2, 46, s, s, ta); }
    }
    if (!m) return;
    u32 ct = C2D_Color32f(1, 1, 1, ta), cb = C2D_Color32f(1, 1, 1, ba);
    font_draw_centered(&A.fontText, txt(m->prefixSheet, m->prefix), TOP_W / 2, 86, 1, ct);
    { const char *n = txt(m->nameSheet, m->name); font_draw_centered(&A.fontBig, n, TOP_W / 2, 100, font_fit(&A.fontBig, n, TOP_W - 24, 1), ct); }
    dlg_draw_clip("Ttl Bottom Appear", G.total, TOP_W / 2, 140, 0.7f, bg);
    // "Press (B) to ...": on one line, or the button's above when it doesn't fit
    const char *pr = txt(m->pressSheet, m->press), *m1 = txt(m->msg1Sheet, m->msg1), *key = m->action[0] ? game_action_key(m->action) : "";
    char l1[200]; snprintf(l1, sizeof l1, "%s", m1); for (int k = (int)strlen(l1); k > 0;) { if (l1[k - 1] == ' ' || l1[k - 1] == '\n') l1[--k] = 0; else if (k > 1 && l1[k - 2] == '\\' && l1[k - 1] == 'n') { k -= 2; l1[k] = 0; } else break; }
    float y = 154, lh = A.fontText.lineh, wp = pr[0] ? font_width(&A.fontText, pr) + 6 : 0, wk = key[0] ? key_width(key) + 6 : 0, w1 = font_width(&A.fontText, l1);
    if (wp + wk > 0) {
        bool one = wp + wk + w1 <= TOP_W - 20 && !strstr(l1, "\\n"); float x = TOP_W / 2 - (wp + wk + (one ? w1 : -6)) / 2;
        if (pr[0]) font_draw(&A.fontText, pr, x, y, 1, cb);
        if (key[0]) draw_key(key, x + wp, y + lh * 0.5f, ba);
        if (one) font_draw(&A.fontText, l1, x + wp + wk, y, 1, cb);
        y += lh + 2;
        if (!one) y = centred_text(l1, y, TOP_W - 24, 1, cb);
    } else y = centred_text(l1, y, TOP_W - 24, 1, cb);
    centred_text(txt(m->msg2Sheet, m->msg2), y + 2, TOP_W - 40, 0.9f, C2D_Color32f(1, 1, 1, da));
    if (G.state >= M_STOP) dlg_draw_clip("Dlg Stop Up", G.state == M_STOP ? G.t : 9, TOP_W / 2, 228, 1, G.state == M_STOP ? 1 : 1 - up(G.t / 0.15f));
}
