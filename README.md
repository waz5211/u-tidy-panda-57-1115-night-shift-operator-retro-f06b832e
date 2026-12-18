# Night Shift Operator: Retro-Futuristic Mission Patch

[![make.fun · u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/waz5211/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/waz5211/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A single-file, standard-library-only Python program that renders an original
retro-futuristic mission patch for an autonomous night-shift AI operator:
a domed robot head with glowing amber eyes and a star-tipped antenna, set
against a crescent moon and a teal orbit ring, inside a stitched circular
patch in navy, cream, burnt orange, teal and amber. Lettering
("NIGHT SHIFT" / "OPERATOR") uses a chunky bitmap font defined in code.
The image is rasterised at 2x and downsampled for smooth edges, then
written with a hand-rolled PNG encoder — no third-party packages needed.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024 PNG). Set `OUTPUT_DIR` to write
elsewhere, e.g. `OUTPUT_DIR=/tmp/out python3 main.py`.
