# RecompLauncher

`recomplauncher.json` tells RecompLauncher how to install this title.

The launcher asks for the player's `.nes`, then runs:

```text
In1200Recomp --prepare --rom <dump>
```

Later starts run:

```text
In1200Recomp --rom <dump>
```

When RecompLauncher sets `RECOMPLAUNCHER_DATA`, saves and the prepared game live in that folder. A start without that variable uses the usual data folder for the platform, or `recompdata` beside an AppImage.

The GitHub repository name in the manifest is `munirmardinli/1200-in-1-recomp`. Change it if the remote uses another name.
