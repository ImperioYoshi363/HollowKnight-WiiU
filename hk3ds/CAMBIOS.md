# What changed here from HK3DS 1.2.8

This folder is [HK3DS](https://github.com/silviognotti/HK3DS) by silviognotti and its contributors, commit `2b3acbb` (v1.2.8), MIT.
Left out: `.github`, `cia`, `install` and `setup` (its 3DS installers). Changed for the Wii U version:

- `source/le.h` (new), `audio.c`, `room.c`, `uo.c`, `gfx.c`: the data is little-endian and the Wii U is not.
- `source/room.c`, `room.h`, `gfx.c`, `gfx.h`, behind `HK_720`: scenery at 48 texels per unit in 256x256 BC3 tiles, sprites at 720p.
- `source/video.c`: the cutscenes can be H.264 at 720p (the player is `wiiu/source/video_hd.c`).
- `tools/cache_yaml.py` (new) with hooks in `fsm_extract.py`, `hk_extract_room.py` and `hkcommon.py`: each parsed scene is kept on
  disk, only when `HK_CACHE` is set. `hkcommon.py` also writes its lookup tables whole or not at all.
