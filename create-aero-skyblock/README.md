# Create: Aero Skyblock

A world type for **Minecraft 1.21.1 / NeoForge** that turns Create and Create Aeronautics into a skyblock.
You start on a small island in the void. Build up with Create, then build an airship and fly
to floating islands for more resources.

## Requirements
- NeoForge 21.1.x for Minecraft 1.21.1
- Create 6.x (required)
- Create Aeronautics (optional but intended; extra airship parts show up in wreck loot when it's installed)

## Install & play
1. Put `dist/create-aero-skyblock-1.0.0.jar` in your `mods` folder next to Create and Create Aeronautics.
2. Create a world → **More World Options** → **World Type: Create Aero Skyblock**.
3. Open the chest on the starting island.

## What generates
| Thing | Where | What's there |
|---|---|---|
| Spawn island | 0, 64, 0 | Grass/dirt, an oak tree, starter chest (lava, ice, sapling, seeds, iron, andesite alloy, wrench) |
| Ore island | everywhere, y 40–150 | Stone with coal, iron, copper, **zinc**, gold, redstone, lapis, diamond |
| Sand island | everywhere, y 50–130 | Sand, sandstone, clay, a pond, sugar cane, cactus |
| Forest island | everywhere, y 60–140 | Oak/birch/spruce/jungle trees, flowers, pumpkin, melon, sheep, cows, chicken, pig |
| Portal island | rare, y 30–110 | A ruined end portal (12 empty frames) plus a stronghold chest |
| Airship wreck | rarer, y 90–190 | Crashed airship with 2 loot chests: zinc, brass, Create parts, Aeronautics parts |

Islands are spread out roughly 70–200 blocks apart. Bridging works for your first neighbour, but you
need airships to explore properly. The Nether and End are vanilla.

## Extra recipes (to make skyblock Create possible)
- 2 cobblestone + 2 gravel (checkerboard) → 2 andesite (for andesite alloy)
- 2 cobblestone + 1 flint → 2 gravel (until you have a crusher)

## Customising
- **Island shapes:** edit `tools/gen_structures.py` and run `./build.sh`.
- **How common islands are:** `src/data/aeroskyblock/worldgen/structure_set/*.json` (`spacing` / `separation` in chunks).
- **Island heights:** `src/data/aeroskyblock/worldgen/structure/*.json` (`start_height`).
- **Loot:** `src/data/aeroskyblock/loot_table/chests/`.
- **Aeronautics items in wrecks:** `src/data/aeroskyblock/tags/item/aeronautics_loot.json`. Entries are
  `required: false`, so a wrong or missing ID is simply skipped.

## How it works
It's a code-free (`lowcodefml`) NeoForge mod. It contains only data:
- a world preset: a void superflat overworld using a custom `aeroskyblock:sky_void` biome whose only
  structures are the islands,
- jigsaw structures that generate at fixed heights in the void,
- a tick function that places the spawn island once in Create Aero Skyblock worlds, sets world spawn,
  sets `spawnRadius` to 0 and greets new players. It turns itself off in other world types.
