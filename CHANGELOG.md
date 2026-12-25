# Changelog

## 0.1.5

- Opening the app asks for the `.nes` whenever the game still needs to be built, including Linux and Steam Deck.
- A saved ROM path from an earlier start no longer skips that chooser.
- The macOS disk image is created again if `hdiutil` reports that the volume is busy.

## 0.1.4

- A later start reuses the ROM already chosen, instead of stopping on the file dialog.
- The first start copies the launcher fonts and images next to the built program, so the emulator launcher can draw.
- The first start shows that the game is being built.

## 0.1.3

- The first start applies the mapper 227 patch from the NESRecomp tree, so the build works from the player data folder.

## 0.1.2

- Select and Start stay with the cartridge menu. Escape or the controller Guide button returns from a game to the 1200-in-1 list, and closes the program from the list. F10 or the right shoulder opens the in-game menu.

## 0.1.1

- The game starts in borderless fullscreen. Escape, the controller Guide button, or Select+Start quits. F10 or the right shoulder opens the in-game menu.

## 0.1.0

- First native recompilation of the 1200-in-1 NES multicart (`1200-in-1 (J) [p1]`).
- Mapper 227 support in the NESRecomp cycle runtime, applied from `patches/mapper-227.patch`.
- macOS and Linux (including Steam Deck) player kits. The ROM is not included. The first start builds the game from the player's own `.nes`.
- RecompLauncher manifest, original icon, and an English handbook in `docs/`.
- GitHub CI is `.github/workflows/linux.yml` and `.github/workflows/macos.yml`. They check the repository and build the player kit. They never need a ROM.
- The macOS app finds Homebrew CMake, Python 3.11+, and SDL2 when started from Finder.
