# Playing

This program is a native recompilation of the NES multicart **1200-in-1**. It does not include the game. You need your own copy.

## What you need

- Your own `.nes` dump of this cartridge.
- A Linux or macOS release, or a build you made yourself. See [Building](BUILDING.md).
- No BIOS.

The qualified dump is:

- File: `1200-in-1 (J) [p1].nes`
- Size: `524304`
- CRC32: `6c78df22`
- Mapper: 227

A different dump may or may not boot. For further work, start with this exact image.

`--rom=path` does not work. The option and the path are two arguments: `--rom`, then the path.

## Linux and Steam Deck

The Linux release is `In1200Recomp-v0.1.5-linux-x86_64.AppImage`. GitHub builds it without a ROM. Open the AppImage, choose your `.nes`, and the first start builds the game from that dump.

```sh
chmod +x In1200Recomp-v0.1.5-linux-x86_64.AppImage
./In1200Recomp-v0.1.5-linux-x86_64.AppImage
```

You can also pass the ROM on the command line:

```sh
./In1200Recomp-v0.1.5-linux-x86_64.AppImage --rom "/path/to/1200-in-1 (J) [p1].nes"
```

On a Steam Deck, switch to Desktop Mode, copy the AppImage and your `.nes` onto the Deck, then add the AppImage as a non-Steam game. The first start asks for the `.nes`. It also needs CMake, Ninja or Make, a C compiler, Python 3, SDL2, and `zenity` or `kdialog` for the file chooser. Desktop Mode can install those with the package manager or a distrobox.

Steam Deck controls use the Deck gamepad through SDL. Keyboard defaults follow the NESRecomp runner.

## macOS

Open `In1200Recomp.app`. The first start asks for the `.nes`, then builds the game from that dump. Later starts reuse that ROM and open the launcher. If the saved dump is gone, or the game has to be built again, the app asks for the `.nes` again.

```sh
./In1200Recomp.app/Contents/MacOS/In1200Recomp --rom "/path/to/1200-in-1 (J) [p1].nes"
```

The first start needs the Xcode command-line tools, CMake, Python 3.11 or newer, and SDL2. The app looks in Homebrew (`/opt/homebrew` or `/usr/local`) even when Finder starts it.

## Display

The game starts in borderless fullscreen. That is a built-in display setting, not a mod. F11 leaves or enters fullscreen. The launcher and the in-game menu can change it too.

## Controls

Player 1 defaults are the NESRecomp desktop bindings: arrow keys or a gamepad for the pad, Z/X or the face buttons for B/A, Enter for Start, Shift for Select. Change them in the runner menu when the window is open.

The cartridge menu starts the highlighted game with Select and Start. Escape or the PlayStation / Guide button returns from a game to that list. The same press on the list closes the program. F10 or the right shoulder opens the in-game menu.

## Saves

This dump has no battery. Games that used passwords still use those passwords. Save states, if the runner writes them, stay in the data folder.
