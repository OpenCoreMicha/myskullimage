# Build the spawn airship once (only in Create Aero Skyblock worlds), then greet new players.
execute unless score #spawn_built aerosb matches 1 unless score #not_skyblock aerosb matches 1 run function aeroskyblock:try_build
execute if score #spawn_built aerosb matches 1 as @a[tag=!aerosb.joined] run function aeroskyblock:first_join
# Floating islands become physics objects once a player comes within 80 blocks.
execute as @e[type=minecraft:marker,tag=aerosb.island] at @s if entity @a[distance=..80] run function aeroskyblock:assemble_marker
