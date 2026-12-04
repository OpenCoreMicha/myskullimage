# Create: Aero Skyblock

A world type for **Minecraft 1.21.1 / NeoForge** that turns Create and Create Aeronautics into a skyblock.
You start on a small island in the void. Build up with Create, then build an airship and fly
to floating islands for more resources.

## Requirements
- NeoForge 21.1.x for Minecraft 1.21.1
- Create 6.x (required)
- Create Aeronautics 1.3+ (required; it bundles Create Simulated and needs the Sable physics mod)

## Install & play
1. Put `dist/create-aero-skyblock-1.0.0.jar` in your `mods` folder next to Create and Create Aeronautics.
2. Create a world → **More World Options** → **World Type: Create Aero Skyblock**.
3. Open the chest on the starting island.

## What generates
| Thing | Where | What's there |
|---|---|---|
| Spawn airship | 0, 64, 0 | Your island is a **physics airship**: giant 13×13 hot air balloon, 2 Hot Air Burners + throttle lever, Levitite rim on the balloon, Physics Assembler, oak tree, starter chest |
| Sky dock | 10, 64, 0 | Fixed stone platform next to the ship. You (re)spawn here, so you're safe even if the airship drifts away |
| Ore island ⚙ | everywhere, y 40–150 | Stone with coal, iron, copper, **zinc**, gold, redstone, lapis, diamond |
| Sand island ⚙ | everywhere, y 50–130 | Sand, sandstone, clay, a pond, sugar cane, cactus |
| Forest island ⚙ | everywhere, y 60–140 | Oak/birch/spruce/jungle trees, flowers, pumpkin, melon, sheep, cows, chicken, pig |
| Portal island | rare, y 30–110 | A ruined end portal (12 empty frames) plus a stronghold chest |
| Airship wreck | rarer, y 90–190 | Crashed airship with 2 loot chests: zinc, brass, Create parts, Aeronautics parts |

⚙ = becomes a physics object when you get within 80 blocks. It floats on a "sky crystal" heart
(budding amethyst) in the middle of its surface – mine it out and the island sinks into the void. You can push it, glue
thrusters to it, or merge it onto your airship with a slime ball. Portal islands and wrecks stay fixed.

Islands are spread out roughly 70–200 blocks apart. Bridging works for your first neighbour, but you
need airships to explore properly. The Nether and End are vanilla.

## Flying the spawn airship
- Pull the **throttle lever** between the two burners: more signal = more hot air = more lift.
- The Levitite rim at the bottom of the balloon keeps it hovering, so it won't fall when the burners are off.
- There are no propellers yet: build propeller bearings + sails to move sideways.
- Use the **Physics Assembler** on the deck (hold right-click and drag) to disassemble it back into normal blocks.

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
- a tick function that places the spawn airship and dock once in Create Aero Skyblock worlds, sets
  world spawn, then runs `sable assemble area` to make the ship a physics object. It turns itself off
  in other world types.
- island templates carry an invisible marker entity; when a player is near and the island is loaded,
  `function/islands/<island>.mcfunction` runs `sable assemble area` around it.
- `floating_materials/sky_crystal.json` + `physics_block_properties/sky_crystal.json` give budding
  amethyst a Sable lift of 50 (Levitite is 10). Floating blocks carry 1.5× each island's mass and always sit
  above its centre of mass (the generator checks this), so islands hang from them and don't flip.
