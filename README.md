# Hollow Knight for Wii U

A Windows program that turns **your own PC copy of Hollow Knight** (Steam or GOG) into a game for your **Wii U**, at 720p.
[Léeme en español](LEEME.md)

![The program at work](docs/window_en.png)

> **No game files are included.** This repository has only the program and the Wii U port's code. Everything else is converted
> on your PC from your own copy, and stays there. Hollow Knight and all of its art, music and text belong to Team Cherry:
> buy the game to use this. Unofficial, non-commercial fan project, not affiliated with Team Cherry or Nintendo. Please don't
> upload the converted game.

It stands on [HK3DS](https://github.com/silviognotti/HK3DS), the Hollow Knight port for the Nintendo 3DS by silviognotti and
its contributors. The game's engine and the conversion of its data are their work; this project takes them to the Wii U, with
720p art and the opening cutscenes in 720p video.

## What you need

- Hollow Knight installed on the PC, Windows version.
- Windows 10 or 11, 64-bit. Preferably 16 GB of memory or more.
- About 25 GB free on the disk while it is created (31 for the installable); preferably an SSD.
- An internet connection the first time (it downloads about 250 MB).
- A Wii U with [Aroma](https://aroma.foryour.cafe/) and about 6 GB free on its SD card. [The installable](#the-two-formats) also
  works with Tiramisu, and needs your console's `otp.bin`.

### Do I have to install anything else?

**No, only the game.** You do not need Python, .NET, devkitPro, a compiler or any emulator:

| Piece | Where it comes from |
|---|---|
| Hollow Knight for Windows | **You install it**, from your Steam or GOG library |
| Python 3.14 with NumPy, Pillow, PyYAML and cryptography | Inside the zip. It does not touch a Python you already have |
| The Wii U program, already compiled, and wuhbtool | Inside the zip |
| AssetRipper 2.0.0 and FFmpeg | The program downloads them by itself the first time, into its work folder |
| .NET Framework 4 | Already part of Windows 10 and 11 |

## How long it takes

| PC | Creating the game |
|---|---|
| 6 cores (Ryzen 5 5600X), 16 GB of memory, SSD | **about 2 hours** (measured, with other heavy work running during the first half) |
| The same PC on the *Light* speed, to keep using it meanwhile | 3 to 4 hours (estimated) |
| 4 cores, 8 GB of memory, SSD | 4 to 6 hours (estimated) |

On a hard disk instead of an SSD it takes longer. Apart from that, count the first download (about 250 MB) and copying the game to
the SD card: about 10 minutes, checking included, with the card used here. The window shows the time left, and you can stop and
carry on later without losing what is done.

## How to use it

1. Download the zip from [Releases](https://github.com/ImperioYoshi363/HollowKnight-WiiU/releases) and extract the whole of it.
2. Open `Hollow Knight para Wii U.exe` and choose your language (English, Spanish, Portuguese or French).
3. Check that it found your game, choose [the format](#the-two-formats) and press **Create**. It takes
   [about 2 hours on a 6-core PC](#how-long-it-takes). You can stop it, close the window or turn the PC off, and it carries on
   where it left off.
4. Put your Wii U's SD card in the PC, choose it and press **Copy to the SD card**. Every file is read back to check it. If
   you already had the game, your saves and settings are not touched.
5. Put the card in the Wii U and open Hollow Knight from the console's menu. If it is the installable, [install it](#installing-it)
   first.

The program is not signed, so Windows may warn that it does not know it. The first time, it downloads
[AssetRipper](https://github.com/AssetRipper/AssetRipper) and [FFmpeg](https://ffmpeg.org) from their own pages.

### The two formats

| | App on the SD card (`.wuhb`) | Installable (WUP) |
|---|---|---|
| Where it lives | On the SD card | On the console or its USB drive |
| Works with | Aroma | Aroma and Tiramisu |
| What it needs | Nothing else | Your console's `otp.bin` |
| Saves | On the SD card | On the SD card, the same ones |

You can make both. Once the game is converted, the installable takes about a minute.

**`otp.bin`** holds your own console's keys, and the Wii U only installs what is encrypted with them.
[Dumpling](https://github.com/dumpling-app/dumpling) gets it, with the option for the files needed to play online with Cemu, and leaves
it on the card, in `dumpling/Online Files`. With the card in the PC, the program finds it by itself. It only reads it: it does not
copy, keep or send it. Do not give it to anyone, and do not share the installable, because it has the whole game inside.

### Installing it

1. The program copies the installable to `install/HollowKnightWiiU` on the card.
2. Install that folder on the console or its USB drive, with about 6 GB free: on Aroma, with NUSspli (**Install content**); on
   Tiramisu, with WUP Installer GX2.
3. Once you have opened it, you can delete that folder from the card. Do not delete `wiiu/apps/HollowKnight`: your saves are there.
   Always play with the card in.

If you get error 199-9999, the signature patches are missing; on Aroma they are `01_sigpatches.rpx`, in
`wiiu/environments/aroma/modules/setup`.

### If you already created it with an earlier version

**There is no need to convert it again.** Download the new version, put your Wii U's SD card in the PC, open the program and press
**Update**: it only replaces the console program, in a few seconds, on the card and on the PC. It works even if you deleted everything
from the PC, and your saves and settings are not touched. To get the installable, choose that format: it uses the game already on the PC.

## Controls

It plays with the GamePad or with a Wii U Pro Controller. The buttons can be changed in Options.

| Button | What it does |
|---|---|
| B / Y / A / R | Jump / nail / focus and cast / dash |
| X / ZR / ZL | Dream Nail / Quick Cast / Crystal Heart |
| **Hold L** | **The map, on the TV** (the GamePad always shows it). While holding it, − goes round this area, all of Hallownest and a close view, which the right stick moves |
| − / + | Inventory and charms / pause |
| Press the left stick | Swaps what the TV and the GamePad show |

Touching the map on the GamePad also switches between the area and all of Hallownest, and places Iselda's markers.

## Tested so far

- **On a real Wii U** (Aroma): the game made by these same converters, about 60 FPS, with fast loading, the opening cutscenes in
  720p and saving. Nobody has played it from start to end on the console yet.
- **The installable, on the same console**, with both Aroma and Tiramisu: it installs, opens and saves. The one tested was made with
  the same packer the program has.
- **The Windows program, from scratch**, on one PC (Windows 11) with the Steam copy of the game, version 1.5.12620: it was stopped
  and resumed on purpose, and the result was compared with the game tested on the console. Scenery, collisions, videos and sound
  effects are identical; the rest only changes in the order and the names that AssetRipper gives in each extraction.
- All 480 rooms start on the PC test bench, and the game made from scratch boots in Cemu 2.6 at 60 FPS (Cemu needs
  `--force-interpreter`).

Not tried yet: the GOG copy, other PCs, other versions of the game, and the automatic downloads from the real pages (only from a
test server). If a step fails, `registro.txt` in the work folder has the details; reports are welcome.

## Building it

This is only for changing the code; to play, use the zip from Releases. Here you do have to install these:

| Program | Version used | What for |
|---|---|---|
| [devkitPro](https://devkitpro.org/wiki/Getting_Started) with `pacman -S wiiu-dev` | devkitPPC r51 (GCC 16.2.0), wut 1.9.2 | the Wii U program and wuhbtool |
| [Python](https://www.python.org/downloads/) for Windows, 64-bit | 3.14.10 (it has to be 3.14) | the conversion; it is copied into the program |
| [MSYS2](https://www.msys2.org) with `pacman -S mingw-w64-ucrt-x86_64-gcc` | GCC 16.2.0 | `bc3.dll`, the texture compressor |
| [Git for Windows](https://git-scm.com/download/win) | 2.49 | getting the code, and building the program |
| .NET Framework 4 | part of Windows | its `csc.exe` compiles the window |

In Git Bash or MSYS2:

```
make -C wiiu P720=1                    # in devkitPro's shell -> wiiu/hollowknight720.rpx
python -m venv herramientas/venv
herramientas/venv/Scripts/python.exe -m pip install -r programa/requirements.txt
sh programa/construir.sh               # -> programa/salida/Hollow Knight para Wii U/
```

| Folder | What it is |
|---|---|
| `programa/` | the Windows program: `ventana/` (C#, WPF), `conversor/` (the conversion from start to end) and `pruebas/` (its tests) |
| `herramientas/hd720/` | the 720p scenery, characters and cutscenes |
| `herramientas/wup*.py` | the installable: the title, its encryption, and an independent checker |
| `wiiu/` | the Wii U layer: graphics (GX2), sound, controls, H.264 cutscenes and the data packs |
| `hk3ds/` | HK3DS 1.2.8 (commit `2b3acbb`), without its 3DS installers, with the changes listed in [CAMBIOS.md](hk3ds/CAMBIOS.md) |

The comments in this project's own code are in Spanish.

## Credits

- **Team Cherry** made Hollow Knight. This is only a way to play your own copy on another console.
- **[HK3DS](https://github.com/silviognotti/HK3DS)**, by **silviognotti** and its contributors (MIT): the game's engine and the
  conversion of its data. Without their work this would not exist.
- **[moonlight-wiiu](https://github.com/GaryOderNichts/moonlight-wiiu)**, by **GaryOderNichts** (GPL-3.0): the cutscenes' shader and
  how to use the Wii U's video decoder.
- **[SDL](https://github.com/devkitPro/SDL)** for Wii U (zlib): the shader that draws the rest.
- **[devkitPro](https://devkitpro.org)**: wut, devkitPPC and wuhbtool, the tools every Wii U homebrew is made with.
- **[AssetRipper](https://github.com/AssetRipper/AssetRipper)** (GPL-3.0) and **[FFmpeg](https://ffmpeg.org)** with x264 (GPL): they extract
  the game and convert its videos and sound.
- **[NUSPacker](https://github.com/Maschell/nuspacker)**, by timogus and Maschell (GPL-3.0), and [WiiUBrew](https://wiiubrew.org): what a
  Wii U installable is like inside. The packer here is this project's own.
- stb (Sean Barrett), libdeflate (Eric Biggers), tinf (Joergen Ibsen), newlib, Python, NumPy, Pillow, PyYAML, cryptography, and
  Cemu and Aroma, used to test it.

The full list, with versions and licence texts, is in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Licence

GPL-3.0-or-later ([LICENSE](LICENSE)); HK3DS keeps its MIT licence ([text](hk3ds/LICENSE)). They cover the code only, never Hollow
Knight or its assets.
