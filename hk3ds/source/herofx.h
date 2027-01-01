// The effects of the Knight's moves (herofx.c)
#pragma once
#include <stdbool.h>
#include "uo.h"
void hfx_room(const char *room);                 // what the ground of this room is made of (before its objects start)
void hfx_environment(int type);                  // EnviroRegion: in
void hfx_environment_back(void);                 // and out
const char *hfx_footsteps(bool walk);            // the footsteps' loop for this ground
void hfx_jump(void);
void hfx_wall_jump(void);
void hfx_double_jump(void);
void hfx_land(bool hard);                        // with the soft landing's sound
void hfx_dash(bool shadow, bool down);
void hfx_dash_end(void);
void hfx_left_ground(void);
void hfx_on_ground(void);
void hfx_attack(int dir);                        // 0 side, 1 up, 2 down: sparks if the nail meets a wall
void hfx_update(float dt, bool stepping);        // HeroController.Update
void hfx_end_frame(void);
// the prefabs' own components (C_HEROFX, C_KEEPSCALE)
void hfx_comp_enable(UObj *o, UComp *c);
void hfx_comp_update(UObj *o, UComp *c, float dt);
void hfx_keep_scale(UObj *o, UComp *c);
// uo.c
int uo_knight_prefab(const char *field);         // the prefab in a HeroController field (-1: none)
int uo_knight_template(const char *key);         // one of the Knight's prefabs by GUID
UObj *uo_knight_child(const char *name);
bool uo_nonthunker_at(float x, float y);         // the terrain object there gives no sparks (NonThunker)
