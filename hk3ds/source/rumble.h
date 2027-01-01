// The controller's rumble (rumble.c): what shakes the camera shakes it too, as in the game
#pragma once
#include <stdbool.h>
extern bool g_rumble;                     // Options: Controller Rumble
void rumble(float force, float seconds);  // 0..1; a weaker one doesn't cut a stronger one short
void rumble_update(float dt);             // every frame, whatever is on screen
void rumble_stop(void);                   // a load, the end of the game
void plat_rumble(float force);            // the console's side: this strong from now on (0: still)
