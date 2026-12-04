# Build the spawn island once (only in Create Aero Skyblock worlds), then greet new players.
execute unless score #spawn_built aerosb matches 1 unless score #not_skyblock aerosb matches 1 run function aeroskyblock:try_build
execute if score #spawn_built aerosb matches 1 as @a[tag=!aerosb.joined] run function aeroskyblock:first_join
