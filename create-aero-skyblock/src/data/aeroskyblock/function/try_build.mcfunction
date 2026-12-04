# Wait until the spawn chunk is loaded.
execute in minecraft:overworld unless loaded 0 64 0 run return 0
# Not our world type? Remember that and never check again.
execute in minecraft:overworld unless biome 0 64 0 aeroskyblock:sky_void run return run scoreboard players set #not_skyblock aerosb 1
# Place the airship island (x/z -7..7, y 60..79); retried next tick if it fails.
execute in minecraft:overworld store success score #spawn_built aerosb run place template aeroskyblock:spawn_island -7 60 -7
execute unless score #spawn_built aerosb matches 1 run return 0
# Sky dock: a fixed platform you always respawn on, even if the airship flies off.
execute in minecraft:overworld run fill 8 64 -2 12 64 2 minecraft:stone_bricks
execute in minecraft:overworld run fill 9 63 -1 11 63 1 minecraft:stone_bricks
execute in minecraft:overworld run fill 10 62 0 10 62 0 minecraft:stone_brick_wall
execute in minecraft:overworld run fill 12 65 -2 12 65 2 minecraft:spruce_fence
execute in minecraft:overworld run fill 8 65 -2 12 65 -2 minecraft:spruce_fence
execute in minecraft:overworld run fill 8 65 2 12 65 2 minecraft:spruce_fence
execute in minecraft:overworld run setblock 12 66 -2 minecraft:lantern
execute in minecraft:overworld run setblock 12 66 2 minecraft:lantern
execute in minecraft:overworld run setworldspawn 10 65 0
gamerule spawnRadius 0
# Turn the island + balloon into a Create Aeronautics (Sable) physics object.
execute in minecraft:overworld run sable assemble area -7 60 -7 7 79 7
