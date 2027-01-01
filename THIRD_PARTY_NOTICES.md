# Credits and licences / Créditos y licencias

**Hollow Knight for Wii U** is free software under the GNU General Public License, version 3 or later (LICENSE). It covers
the code only. **Hollow Knight, its art, music, text and code belong to Team Cherry** and are not included: everything comes from
the user's own copy and stays on the user's PC. Please buy the game. Unofficial fan project, not affiliated with, or endorsed by,
Team Cherry, Nintendo, Valve, GOG or any of the projects below.

*Este proyecto es software libre, GPL-3.0 o posterior, y solo cubre el código. Hollow Knight es de Team Cherry y no se incluye
nada suyo. Abajo está todo aquello en lo que se basa o que contiene, con su licencia. Los textos están en `programa/papeles/licencias/`.*

## What it is based on / En qué se basa

| Project | What it gives | Licence |
|---|---|---|
| **[HK3DS](https://github.com/silviognotti/HK3DS)** 1.2.8, by silviognotti and its contributors | The heart of all this: the Hollow Knight engine written for the Nintendo 3DS and the tools that convert the game's data. Changed here for the Wii U ([CAMBIOS.md](hk3ds/CAMBIOS.md)) | MIT ([text](programa/papeles/licencias/HK3DS-MIT.txt)) |
| **[moonlight-wiiu](https://github.com/GaryOderNichts/moonlight-wiiu)**, by GaryOderNichts and the Moonlight project | The shader that shows the cutscenes (NV12 to RGB, with other colour constants), and how to set up the Wii U's H.264 decoder | GPL-3.0 ([text](LICENSE)) |
| **[SDL](https://github.com/devkitPro/SDL)** 2.32.10 for Wii U, by Sam Lantinga and contributors | The shader that draws everything else (`textureShader`, unchanged) | zlib ([text](programa/papeles/licencias/SDL2-zlib.txt)) |
| **[wut](https://github.com/devkitPro/wut)** 1.9.2 and **[devkitPPC](https://devkitpro.org)**, by devkitPro and the wut authors | The Wii U SDK and its compiler | zlib ([text](programa/papeles/licencias/wut-zlib.txt)) |
| **[libctru](https://github.com/devkitPro/libctru)**, **[citro3d and citro2d](https://github.com/devkitPro/citro2d)**, by devkitPro and contributors | The 3DS functions HK3DS calls. Only their names and behaviour: they are written again here on top of the Wii U's own | zlib (no code included) |

## Inside the Wii U program / Dentro del programa de Wii U (`motor/consola/hollowknight.rpx`)

HK3DS, the moonlight-wiiu and SDL shaders and wut, as above, and also:

| Software | Licence |
|---|---|
| **[stb_vorbis](https://github.com/nothings/stb)** 1.22 and **stb_image**, by Sean Barrett and contributors | MIT or public domain ([text](programa/papeles/licencias/stb.txt)) |
| **[libdeflate](https://github.com/ebiggers/libdeflate)**, by Eric Biggers | MIT ([text](programa/papeles/licencias/libdeflate-MIT.txt)) |
| **[tinf](https://github.com/jibsen/tinf)**, by Joergen Ibsen | zlib ([text](programa/papeles/licencias/tinf-zlib.txt)) |
| **[newlib](https://sourceware.org/newlib/)**, the C library, by Red Hat and many others | BSD and similar ([text](programa/papeles/licencias/newlib.txt)) |
| **libgcc**, from [GCC](https://gcc.gnu.org), by the Free Software Foundation | GPL-3.0 with the GCC Runtime Library Exception ([text](programa/papeles/licencias/gcc-runtime-exception.txt)) |

## Inside the Windows program / Dentro del programa de Windows (`motor/`)

| Software | Where | Licence |
|---|---|---|
| **HK3DS**'s tools, changed | `hk3ds` | MIT ([text](programa/papeles/licencias/HK3DS-MIT.txt)) |
| **wuhbtool**, from [wut-tools](https://github.com/devkitPro/wut-tools/tree/v1.3.5) 1.3.5 by devkitPro, unchanged. That link has its source | `consola/wuhbtool.exe` | GPL-2.0 ([text](programa/papeles/licencias/wut-tools-GPL-2.0.txt)) |
| **[Python](https://www.python.org)** 3.14, by the Python Software Foundation, with OpenSSL (Apache-2.0), SQLite (public domain), libffi (MIT), zlib, bzip2, XZ Utils, zstd and Microsoft's C runtime | `python` | PSF-2.0 and others (text in `motor/python/LICENSE.txt`) |
| **[NumPy](https://numpy.org)** 2.6.0, by the NumPy developers, with OpenBLAS | `python/Lib/site-packages` | BSD-3-Clause and others |
| **[Pillow](https://python-pillow.org)** 13.0.0, by Jeffrey A. Clark and contributors, with the image libraries it lists | `python/Lib/site-packages` | MIT-CMU and others |
| **[PyYAML](https://pyyaml.org)** 6.0.5, by Kirill Simonov, Ingy döt Net and contributors, with LibYAML | `python/Lib/site-packages` | MIT |
| **[cryptography](https://cryptography.io)** 51.0.1, by the Python Cryptographic Authority, with OpenSSL. It encrypts the installable | `python/Lib/site-packages` | Apache-2.0 or BSD-3-Clause |
| **[cffi](https://cffi.readthedocs.io)** 2.1.1 (Armin Rigo, Maciej Fijalkowski) and **[pycparser](https://github.com/eliben/pycparser)** 3.12 (Eli Bendersky) | `python/Lib/site-packages` | MIT-0; BSD-3-Clause |
| **mingw-w64**'s runtime and **libgcc** | in `herramientas/hd720/bc3.dll` | [runtime](programa/papeles/licencias/mingw-w64-runtime.txt); GPL-3.0 with [exception](programa/papeles/licencias/gcc-runtime-exception.txt) |

The text of each Python package is in its own `*.dist-info/licenses` folder.

## Downloaded when it runs, from their own pages / Se descargan al usarlo, de sus páginas

| Program | What for | Licence |
|---|---|---|
| **[AssetRipper](https://github.com/AssetRipper/AssetRipper)** 2.0.0, by ds5678 and contributors | Extracts the game's data | GPL-3.0 |
| **[FFmpeg](https://ffmpeg.org)**, with **[x264](https://www.videolan.org/developers/x264.html)** (VideoLAN) and **libvorbis** (Xiph.Org), built by [BtbN](https://github.com/BtbN/FFmpeg-Builds) or [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) | Converts the cutscenes and the sound | GPL-3.0 (these builds) |

## Used to make and test it / Usados para hacerlo y probarlo

[Cemu](https://cemu.info) (MPL-2.0) and [Aroma](https://aroma.foryour.cafe/), and [Mesa](https://www.mesa3d.org)'s R600 driver (MIT)
as the reference for how the Wii U's graphics chip lays out its textures. Nothing of them is included.
The program that makes the installable (`herramientas/wup/`) is this project's own. The format and the order of its contents follow
**[NUSPacker](https://github.com/Maschell/nuspacker)** by timogus and Maschell (GPL-3.0), and the documentation on
[WiiUBrew](https://wiiubrew.org). None of their code is included, and no key of any console either.
The H.264 player comes from the same author's [GreenU](https://github.com/ImperioYoshi363/GreenU) and
[UForce](https://github.com/ImperioYoshi363/UForce) (GPL-3.0).

Thank you to all of them. / Gracias a todos ellos.
