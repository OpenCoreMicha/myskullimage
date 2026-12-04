# Wait until the spawn chunk is loaded.
execute in minecraft:overworld unless loaded 0 64 0 run return 0
# Not our world type? Remember that and never check again.
execute in minecraft:overworld unless biome 0 64 0 aeroskyblock:sky_void run return run scoreboard players set #not_skyblock aerosb 1
# Place the island; retried next tick if it fails.
execute in minecraft:overworld store success score #spawn_built aerosb run place template aeroskyblock:spawn_island -6 60 -6
execute if score #spawn_built aerosb matches 1 in minecraft:overworld run setworldspawn 0 65 0
execute if score #spawn_built aerosb matches 1 run gamerule spawnRadius 0
