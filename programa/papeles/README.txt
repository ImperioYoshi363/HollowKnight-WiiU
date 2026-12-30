HOLLOW KNIGHT FOR WII U 1.0
===========================

Turns your PC copy of Hollow Knight (Steam or GOG) into a game for your Wii U, at 720p. Nothing of the game is included:
everything comes from your copy and stays on your PC.

What you need
- Hollow Knight installed on the PC, Windows version.
- Windows 10 or 11, 64-bit. Preferably 16 GB of memory or more.
- About 25 GB free on the disk while it is created; preferably an SSD.
- An internet connection the first time (it downloads about 250 MB).
- A Wii U with Aroma and about 6 GB free on its SD card.
Nothing else has to be installed: Python is already inside, and the program downloads AssetRipper and FFmpeg.

How to use it
1. Extract the whole .zip to a folder. The program and the "motor" folder must stay together.
2. Open "Hollow Knight para Wii U.exe" and choose your language. It is not signed, so Windows may warn that it does not know it:
   "More info", then "Run anyway".
3. Check that it found your game and press Create. It takes about 2 hours on a 6-core PC with 16 GB of memory,
   and 4 to 6 (estimated) on a 4-core one with 8 GB. The window shows the time left.
   You can stop it, close the window or turn the PC off: next time it carries on where it left off.
4. When it finishes, put your Wii U's SD card in the PC, choose it and press Copy to the SD card. Every file is read back to
   check it. If you already had the game, your saves and settings are not touched.
5. Eject the card from Windows, put it in the Wii U and open Hollow Knight from the console's menu.

Afterwards
- "Delete temporary files" frees the space used by the conversion and keeps the finished game.
- You can also copy it by hand: in the work folder, "Hollow Knight Wii U" has the wiiu folder ready for the root of the SD card.

If something fails
- Press Carry on again: sometimes that is enough. If memory runs short, close other programs and choose the Light speed.
- "registro.txt", in the work folder, has the details (in Spanish).
- If AssetRipper cannot extract the game, use "Verify integrity of game files" in Steam. Modded copies may fail.

A fan project, not affiliated with Team Cherry or Nintendo. Hollow Knight belongs to Team Cherry: buy the game.
Free software, GPL-3.0 or later. Built on HK3DS, by silviognotti (github.com/silviognotti/HK3DS), who made all this possible.
Everything else it uses is in THIRD_PARTY_NOTICES.md.
