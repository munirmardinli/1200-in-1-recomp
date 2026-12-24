# Packaging

The player package contains the sources, the mapper patch, and the launcher. It does not contain the ROM or generated game C.

```sh
python3 tools/make_icon.py
python3 tools/player_kit.py package
```

Linux writes `dist/In1200Recomp-v<version>-linux-x86_64.AppImage`. macOS writes a zip and a dmg.

The first start on the player's computer compiles the game from their `.nes`. That machine needs CMake, a compiler, Python 3, and SDL2.

Check a package with:

```sh
python3 tools/player_kit.py smoke dist/In1200Recomp-v0.1.0-macos-arm64.zip
python3 tools/check_package.py dist/In1200Recomp-v0.1.0-macos-arm64.zip
```
