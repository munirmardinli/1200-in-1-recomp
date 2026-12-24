/* Title host extras for 1200-in-1.
 *
 * The cartridge menu starts a game with Select and Start, so those buttons
 * stay with the NES pad. Escape and the PlayStation / Xbox / Steam Guide
 * button pulse the cartridge reset: mapper 227 returns to the game list.
 * The same press on the list closes the program. The runtime menu stays on
 * F10 and the right shoulder.
 */
#include "cyc_host_extras.h"
#include "cyc_input.h"
#include "cpu6502.h"
#include "hw_internal.h"
#include "hw_mapper.h"

#include <SDL.h>
#include <stddef.h>

static const CycInputProfile PROFILE = {
    .id = "1200-in-1-couch",
    .shortcut_pad = {
        [CYC_SC_MENU] = "rightshoulder",
        [CYC_SC_FULLSCREEN] = "none",
    },
};

static int want_leave;
static int menu_known;
static int in_game;
static int stable_frames;
static uint16_t menu_latch;
static uint16_t stable_addr;

static void request_quit(void)
{
    SDL_Event quit;
    SDL_zero(quit);
    quit.type = SDL_QUIT;
    SDL_PushEvent(&quit);
}

/* Mapper 227 stores the latched address in the low and high bytes. Power-on
 * and reset write $8000. The menu then writes a short bank sequence and holds
 * the last address while the list is shown. A later change starts a game. */
static uint16_t latched_addr(void)
{
    return (uint16_t)hw_cart.m.latch | ((uint16_t)hw_cart.m.chr1 << 8);
}

static void note_menu(void)
{
    uint16_t addr;

    if (hw_cart.mapper != 227) return;
    addr = latched_addr();
    if (in_game) return;
    if (addr == stable_addr) {
        if (stable_frames < 1000) stable_frames++;
    } else {
        stable_addr = addr;
        stable_frames = 0;
    }
    if (!menu_known && stable_frames >= 20 && addr != 0x8000) {
        menu_latch = addr;
        menu_known = 1;
    } else if (menu_known && addr != menu_latch && addr != 0x8000) {
        in_game = 1;
    }
}

static int on_game_list(void)
{
    if (hw_cart.mapper != 227) return 0;
    note_menu();
    return !in_game;
}

static void cart_reset(void)
{
    hw_cart_power_on();
    menu_known = 0;
    in_game = 0;
    stable_frames = 0;
    stable_addr = 0;
    cpu.jammed = 0;
    cpu.nmi_edge = 0;
    cpu.do_nmi = 0;
    cpu.do_irq = 0;
    cpu.do_reset = 1;
}

static void on_event(void *ctx, const void *raw, int player)
{
    const SDL_Event *ev = (const SDL_Event *)raw;
    (void)ctx;
    (void)player;
    if (!ev) return;
    if (ev->type == SDL_KEYDOWN && !ev->key.repeat &&
        ev->key.keysym.sym == SDLK_ESCAPE) {
        want_leave = 1;
        return;
    }
    if (ev->type == SDL_CONTROLLERBUTTONDOWN &&
        ev->cbutton.button == SDL_CONTROLLER_BUTTON_GUIDE) {
        want_leave = 1;
    }
}

static void frame_begin(void *ctx)
{
    (void)ctx;
    note_menu();
    if (!want_leave) return;
    want_leave = 0;
    if (on_game_list()) request_quit();
    else cart_reset();
}

static const CycHostExtras EXTRAS = {
    .input_profile = &PROFILE,
    .event = on_event,
    .frame_begin = frame_begin,
};

const CycHostExtras *cyc_host_extras(void)
{
    return &EXTRAS;
}
