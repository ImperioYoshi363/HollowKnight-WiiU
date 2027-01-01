HOLLOW KNIGHT FOR WII U 1.2
===========================

Turns your PC copy of Hollow Knight (Steam or GOG) into a game for your Wii U, at 720p. Nothing of the game is included:
everything comes from your copy and stays on your PC.

What you need
- Hollow Knight installed on the PC, Windows version.
- Windows 10 or 11, 64-bit. Preferably 16 GB of memory or more.
- About 25 GB free on the disk while it is created (31 for the installable); preferably an SSD.
- An internet connection the first time (it downloads about 250 MB).
- A Wii U with Aroma, or with Tiramisu if you choose the installable, and about 6 GB free on its SD card.
Nothing else has to be installed: Python is already inside, and the program downloads AssetRipper and FFmpeg.

The two formats
- App on the SD card (.wuhb): it is copied to the card and played from there. This is the simplest. It needs Aroma.
- Installable (WUP): it is installed on the console or its USB drive, and opens from the menu on both Aroma and Tiramisu. It needs
  your console's otp.bin (see below) and about 6 GB free where you install it.
They are the same game and use the same saves, which are always on the SD card. You can make both: once the game is converted, the
second one takes about a minute.

How to use it
1. Extract the whole .zip to a folder. The program and the "motor" folder must stay together.
2. Open "Hollow Knight para Wii U.exe" and choose your language. It is not signed, so Windows may warn that it does not know it:
   "More info", then "Run anyway".
3. Check that it found your game, choose the format and press Create. It takes about 2 hours on a 6-core PC with 16 GB of memory,
   and 4 to 6 (estimated) on a 4-core one with 8 GB. The window shows the time left.
   You can stop it, close the window or turn the PC off: next time it carries on where it left off.
4. When it finishes, put your Wii U's SD card in the PC, choose it and press Copy to the SD card. Every file is read back to
   check it. If you already had the game, your saves and settings are not touched.
5. Eject the card from Windows and put it in the Wii U. With the .wuhb, open Hollow Knight from the console's menu.
   With the installable, install it first.

Installing it on the console (installable only)
- The program copies it to install/HollowKnightWiiU on the card. Install that folder:
    Aroma:    NUSspli, "Install content". If you do not see the folder, X switches between SD and USB.
    Tiramisu: WUP Installer GX2.
- Do not turn the console off or take the card out while it installs.
- Once you have opened it, you can delete install/HollowKnightWiiU from the card. If you used the .wuhb before, also
  wiiu/apps/HollowKnight/datos and hollowknight.wuhb.
- Do not delete the rest of wiiu/apps/HollowKnight: your saves are there (save1.dat...). Always play with the card in.

The otp.bin file
- It holds your own console's keys; the Wii U only installs what is encrypted with them. The Dumpling app gets it, with the option
  for the files needed to play online with Cemu, and leaves it on the SD card, in dumpling/Online Files.
- With the card in the PC, the program finds it by itself. It only reads it: it does not copy, keep or send it.
- Do not give it to anyone, or ask for someone else's. Do not share the installable either: it has the whole game inside.

If you already created it with an earlier version
- There is no need to convert it again. Put the SD card in the PC, open this program and press Update: it only replaces the console
  program, in a few seconds, on the card and on the PC. It works even if you deleted everything from the PC. Saves and settings are
  not touched.
- To get the installable, choose that format and press Create the installable: it uses the game that is already on the PC and takes
  about a minute. If you deleted it from the PC, it has to be converted again.

Afterwards
- "Delete temporary files" frees the space used by the conversion and keeps the finished game.
- You can also copy it by hand: in the work folder, "Hollow Knight Wii U" has the wiiu folder ready for the root of the SD card,
  and "Hollow Knight Wii U (WUP)" has the install folder.

On the console
- It plays with the GamePad or with a Wii U Pro Controller.
- Hold L to see the map on the TV. While holding it, "-" changes the view and the right stick moves the close one.
- Press the left stick to swap what the TV and the GamePad show.
- The rumble can be turned off in Options, in the main menu or while paused.

If something fails
- Press Carry on again: sometimes that is enough. If memory runs short, close other programs and choose the Light speed.
- "registro.txt", in the work folder, has the details (in Spanish).
- If AssetRipper cannot extract the game, use "Verify integrity of game files" in Steam. Modded copies may fail.
- Error 199-9999 when installing or opening it: the signature patches are missing. On Aroma that is 01_sigpatches.rpx, in
  wiiu/environments/aroma/modules/setup on the card.
- "Faltan los datos del juego" (the game's data is missing): the console could not read the datos folder on the card (.wuhb only).

A fan project, not affiliated with Team Cherry or Nintendo. Hollow Knight belongs to Team Cherry: buy the game.
Free software, GPL-3.0 or later. Built on HK3DS, by silviognotti (github.com/silviognotti/HK3DS), who made all this possible.
Everything else it uses is in THIRD_PARTY_NOTICES.md.
