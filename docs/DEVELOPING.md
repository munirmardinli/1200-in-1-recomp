# Developing

This project is a title for [NESRecomp](https://github.com/mstan/nesrecomp). The engine stays in the submodule. Title rules and the mapper 227 patch stay here.

## Layout

| Path | Role |
| --- | --- |
| `title.toml` | Name, id, executable name, icon |
| `game.toml` | Cycle recompiler settings |
| `src/host_extras.c` | Return to the cartridge list with Escape or the Guide button; menu on F10 / right shoulder |
| `patches/mapper-227.patch` | Mapper 227 board for the 1200-in-1 cart |
| `recomplauncher.json` | Contract with RecompLauncher |
| `packaging/` | Release package and Linux desktop file |
| `assets/` | Original icon |
| `tools/` | ROM check, prepare, player kit, repository checks |
| `docs/` | This handbook |
| `nesrecomp/`, `recomp-ui/` | Submodules |
| `build/` | Generated C and the built program; do not commit |
| `game/` | Local ROM; do not commit |

Fixed values for this title:

- Name: 1200-in-1
- Qualified dump: `1200-in-1 (J) [p1].nes`
- Size: 524304
- CRC32: `6c78df22`
- Mapper: 227
- PRG: 512 KiB
- CHR: 8 KiB RAM
- Players: 2

## Mapper 227

Upstream NESRecomp does not implement mapper 227. The patch adds the address-latch board used by this multicart: UNROM-like, NROM-128 and NROM-256 modes, H/V mirroring, and CHR RAM. The solder-pad menu select is not modeled.

After a clean submodule checkout, configure applies `patches/mapper-227.patch` from the NESRecomp tree.

## Known gaps

- The multicart menu and individual games still need playtesting.
- Uncovered 6502 paths fall back to the cycle interpreter.
- Steam Deck first-start compile needs a compiler toolchain on the Deck or in a distrobox.
- No Windows build.
