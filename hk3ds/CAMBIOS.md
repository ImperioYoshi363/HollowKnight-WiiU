# What changed here from HK3DS 1.2.8

This folder is [HK3DS](https://github.com/silviognotti/HK3DS) by silviognotti and its contributors, commit `2b3acbb` (v1.2.8), MIT.
Left out: `.github`, `cia`, `install` and `setup` (its 3DS installers). Changed for the Wii U version:

- `source/le.h` (new), `audio.c`, `room.c`, `uo.c`, `gfx.c`: the data is little-endian and the Wii U is not.
- `source/room.c`, `room.h`, `gfx.c`, `gfx.h`, behind `HK_720`: scenery at 48 texels per unit in 256x256 BC3 tiles, sprites at 720p.
- `source/video.c`: the cutscenes can be H.264 at 720p (the player is `wiiu/source/video_hd.c`).
- `tools/cache_yaml.py` (new) with hooks in `fsm_extract.py`, `hk_extract_room.py` and `hkcommon.py`: each parsed scene is kept on
  disk, only when `HK_CACHE` is set. `hkcommon.py` also writes its lookup tables whole or not at all.
- 1.1, enemies come back (`comps.c`, `comps2.c`, `fsm_actions.c`, `game.c`): semi-persistent state is reset on death, at every bench
  (the ones with their own script too) and when a save is continued, as `GameManager.ResetSemiPersistentItems` does; the Colosseum
  saves nobody as dead, and two enemies with the same name in a room no longer count as one.
- 1.1, missing effects (`comps.c`, `uo.c`, `hero.c`, `game.c`): the strike and slash cut on enemies, the crack and sparks when the
  Knight is hit, his body on spikes and acid with the fade after it, and the whole Hero Death sequence. The converter leaves out
  the particle systems of the Knight's own objects, so `uo.c` carries the settings of the ones these need.
- 1.1, the item message (`msgs.c`): the picture of spells and abilities, the fleur, the button in use and the prefab's timing.
- 1.1, for the TV (`map.c`, `game.c`, `inv.c`, `wiiu/source/dibujo.c`): the map while Quick Map is held, and the inventory's lists.
- 1.2, prefabs found by name (`uo.c`): AssetRipper gives prefabs new ids on every export, so the ids written in 1.1 only worked with
  one conversion. They are now read from `HeroController`'s own fields.
- 1.2, the Knight's effects (`herofx.c`, `herofx.h`, `enviro.h`, `knight_ps.h`, all new; hooks in `hero.c`, `comps*.c`): dust by kind
  of ground, dash, shadow dash, double and wall jump, wall slide, sparks of the nail on walls, footsteps by kind of ground.
- 1.2, flashes (`flash.c`, new; `gfx.c`, `uo.c`): `SpriteFlash` with its colours, and the Knight's blink to black after a hit.
- 1.2, enemy deaths (`comps3.c`): `EnemyDeathEffects` by kind of enemy, with its sounds; the Dream Nail's occasional essence.
- 1.2, camera shake (`game.c`, `fsm_actions.c`, `uo.c`): the `CameraShake` FSM's events, which mostly went nowhere before.
- 1.2, controller rumble (`rumble.c`, `rumble.h`, new; `wiiu/source/plataforma.c`), with its option in both menus.
- 1.2, `particles.c`: 1200 particles at once instead of the New 3DS's 420.
- 1.2, `dialogue.c`: a hidden prompt frees its slot; after the eighth in one room "Rest", "Listen" and the rest no longer showed.
