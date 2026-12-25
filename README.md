# 1200-in-1

Native recompilation of the NES pirate multicart **1200-in-1**, built with [NESRecomp](https://github.com/mstan/nesrecomp). The cartridge uses mapper 227.

![Icon](assets/icon.png)

The handbook is in [docs/README.md](docs/README.md): playing, building from your own ROM, packaging, RecompLauncher, the icon, and how to continue the port. The documentation is in English.

This project targets **macOS** and **Linux**, including the Steam Deck. There is no Windows package.

## How to play

You need your own copy of *1200-in-1*. The release does not include the ROM or generated game C.

The qualified dump is `1200-in-1 (J) [p1].nes` (mapper 227, CRC32 `6c78df22`).

With RecompLauncher, install a release and choose that dump. The first start builds the game on your computer from that ROM. Later starts play it.

Without RecompLauncher, open the macOS app or the Linux AppImage and choose the ROM, or:

```sh
./In1200Recomp --rom "/path/to/1200-in-1 (J) [p1].nes"
```

`--rom=path` as a single argument does not work.

The first start needs CMake, a C compiler, Python 3.11 or newer, and SDL2. On a Mac: `xcode-select --install` and `brew install cmake ninja sdl2 python`. The app finds those Homebrew tools when Finder starts it.

The game starts in borderless fullscreen. The cartridge menu starts the highlighted game with Select and Start. Escape or the PlayStation / Guide button returns from a game to that list, and closes the program from the list. F10 or the right shoulder opens the in-game menu.

Saves and settings stay next to the program, except under RecompLauncher, which keeps them in its data folder. The usual folder is `recompdata` beside the install.

## Build

The Linux and macOS player kits do not take a ROM. Do not commit a dump or the generated C. The first start builds the game from your own `.nes`.

```sh
git submodule update --init --recursive
./build-docker.sh
./build-macos.sh
```

To play immediately from a local dump:

```sh
python3 tools/prepare.py --rom "game/1200-in-1 (J) [p1].nes"
./build/game/In1200Recomp "game/1200-in-1 (J) [p1].nes"
```

GitHub CI is `.github/workflows/linux.yml` and `.github/workflows/macos.yml`: they check the repository and build the player kit, and they never need a ROM. See [docs/RELEASING.md](docs/RELEASING.md) and [docs/BUILDING.md](docs/BUILDING.md).

`patches/mapper-227.patch` is applied on configure when mapper 227 is missing from the NESRecomp checkout.
