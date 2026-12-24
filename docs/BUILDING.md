# Building from source

The player-kit build does not take a ROM. The repository does not contain the game.

A local playable build does take your own dump.

## Get the source

The project uses two submodules:

- `nesrecomp` — recompiler and runtime
- `recomp-ui` — the launcher and in-game menu

```sh
git submodule update --init --recursive
```

## Tools

Python 3.11 or newer, CMake 3.20 or newer, Ninja, a C/C++ compiler, and SDL2.

**macOS**

```sh
xcode-select --install
brew install cmake ninja sdl2
```

**Linux, Debian or Ubuntu**

```sh
sudo apt install build-essential cmake ninja-build python3 pkg-config libsdl2-dev
```

**Linux, in Docker**

```sh
./build-docker.sh
```

The script writes the Linux player kit into `dist/`. No ROM is mounted.

## Playable local build

Keep your dump in `game/`. That folder is ignored by git.

```sh
python3 tools/prepare.py --rom "game/1200-in-1 (J) [p1].nes"
./build/game/In1200Recomp "game/1200-in-1 (J) [p1].nes"
```

On a Mac, `./build-macos.sh --play` does the same playable build after packaging is not requested. The player kit itself is `./build-macos.sh`.

## What not to commit

`.gitignore` keeps out, among other things:

- `game/**` except `.gitkeep`
- `*.nes`
- `build/`, `saves/`, `dist/`, `recompdata/`

Generated C stays on the player's computer after the first start and does not belong in the repository.

`patches/mapper-227.patch` adds mapper 227 to NESRecomp. `CMakeLists.txt` applies the patch at configure time if the submodule does not already contain it.
