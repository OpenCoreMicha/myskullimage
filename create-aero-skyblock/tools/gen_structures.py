#!/usr/bin/env python3
"""Generates the structure templates (.nbt) for Create: Aero Skyblock.

Run:  python3 tools/gen_structures.py
Writes to src/data/aeroskyblock/structure/.
Edit the build_* functions to change what the islands look like.
"""
import gzip, io, math, os, random, struct

DATA_VERSION = 3955  # Minecraft 1.21.1
OUT = os.path.join(os.path.dirname(__file__), "..", "src", "data", "aeroskyblock", "structure")

# ---------------------------------------------------------------- tiny NBT writer
class Byte(int): pass
class Short(int): pass
class Int(int): pass
class Double(float): pass
class List(list):
    def __init__(self, tag_id, items=()):
        super().__init__(items); self.tag_id = tag_id

TAG = {Byte: 1, Short: 2, Int: 3, Double: 6, str: 8, List: 9, dict: 10}

def tag_id(v):
    for t, i in TAG.items():
        if type(v) is t: return i
    raise TypeError(type(v))

def w_payload(buf, v):
    t = type(v)
    if t is Byte: buf.write(struct.pack(">b", v))
    elif t is Short: buf.write(struct.pack(">h", v))
    elif t is Int: buf.write(struct.pack(">i", v))
    elif t is Double: buf.write(struct.pack(">d", v))
    elif t is str:
        b = v.encode("utf-8"); buf.write(struct.pack(">H", len(b))); buf.write(b)
    elif t is List:
        buf.write(struct.pack(">bi", v.tag_id if v else 0, len(v)))
        for x in v: w_payload(buf, x)
    elif t is dict:
        for k, x in v.items():
            buf.write(struct.pack(">b", tag_id(x))); w_payload(buf, k); w_payload(buf, x)
        buf.write(b"\x00")
    else: raise TypeError(t)

def write_nbt(path, root):
    buf = io.BytesIO()
    buf.write(b"\x0a"); w_payload(buf, ""); w_payload(buf, root)
    with gzip.open(path, "wb") as f: f.write(buf.getvalue())

# ---------------------------------------------------------------- template builder
class Template:
    def __init__(self):
        self.blocks = {}      # (x,y,z) -> (state_str, nbt or None)
        self.entities = []

    def set(self, x, y, z, state, nbt=None):
        self.blocks[(x, y, z)] = (state, nbt)

    def get(self, x, y, z):
        b = self.blocks.get((x, y, z)); return b[0] if b else None

    def entity(self, x, y, z, eid, tags=()):
        self.entities.append(((x, y, z), eid, tuple(tags)))

    def save(self, name, fixed_size=None):
        xs = [p[0] for p in self.blocks]; ys = [p[1] for p in self.blocks]; zs = [p[2] for p in self.blocks]
        mn = (min(xs), min(ys), min(zs))
        size = (max(xs) - mn[0] + 1, max(ys) - mn[1] + 1, max(zs) - mn[2] + 1)
        if fixed_size:  # keep coordinates as authored (origin 0,0,0)
            assert min(mn) >= 0 and all(a + b <= c for a, b, c in zip(mn, size, fixed_size)), (mn, size)
            mn, size = (0, 0, 0), fixed_size
        palette, index, blocks = [], {}, []
        for (x, y, z), (state, nbt) in sorted(self.blocks.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
            if state not in index:
                index[state] = len(palette)
                name_, _, props = state.partition("[")
                entry = {"Name": name_}
                if props:
                    entry["Properties"] = {k: v for k, v in (p.split("=") for p in props.rstrip("]").split(","))}
                palette.append(entry)
            b = {"pos": List(3, [Int(x - mn[0]), Int(y - mn[1]), Int(z - mn[2])]), "state": Int(index[state])}
            if nbt: b["nbt"] = nbt
            blocks.append(b)
        ents = []
        for (x, y, z), eid, tags in self.entities:
            bx, by, bz = x - mn[0], y - mn[1], z - mn[2]
            nbt = {"id": eid}
            if eid != "minecraft:marker": nbt["PersistenceRequired"] = Byte(1)
            if tags: nbt["Tags"] = List(8, list(tags))
            ents.append({
                "blockPos": List(3, [Int(bx), Int(by), Int(bz)]),
                "pos": List(6, [Double(bx + 0.5), Double(by), Double(bz + 0.5)]),
                "nbt": nbt,
            })
        root = {
            "DataVersion": Int(DATA_VERSION),
            "size": List(3, [Int(s) for s in size]),
            "palette": List(10, palette),
            "blocks": List(10, blocks),
            "entities": List(10, ents),
        }
        os.makedirs(OUT, exist_ok=True)
        write_nbt(os.path.join(OUT, name + ".nbt"), root)
        print(f"{name}: size {size}, {len(blocks)} blocks, {len(ents)} entities")
        return mn, size

def chest(loot, facing="south"):
    return (f"minecraft:chest[facing={facing},type=single,waterlogged=false]",
            {"id": "minecraft:chest", "LootTable": loot})

# ---------------------------------------------------------------- shapes
def blob(t, cx, cz, top_y, radius, depth, rng, pick, roughness=0.9):
    """Floating island: wide flat top tapering to a rough point underneath.
    pick(depth_from_top, rng) returns the block state for a position."""
    for d in range(depth):
        r = radius * (1 - (d / depth) ** 1.3) + 0.5
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            for z in range(int(cz - r) - 1, int(cz + r) + 2):
                dist = math.hypot(x - cx, z - cz)
                if dist <= r - rng.random() * roughness * (1 if d else 0.4):
                    t.set(x, top_y - d, z, pick(d, rng))

def tree(t, x, y, z, log, leaves, height=5):
    for i in range(height):
        t.set(x, y + i, z, f"{log}[axis=y]")
    lv = f"{leaves}[distance=1,persistent=true,waterlogged=false]"
    for dy in range(height - 2, height + 1):
        r = 2 if dy < height else 1
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) == r and abs(dz) == r and (dy == height or rng_tree.random() < 0.5):
                    continue
                if t.get(x + dx, y + dy, z + dz) is None:
                    t.set(x + dx, y + dy, z + dz, lv)
    t.set(x, y + height, z, lv)

rng_tree = random.Random(7)


# ---------------------------------------------------------------- physics (Sable / Create Aeronautics)
# Block masses follow Sable's data: #c:stones/cobble = 2 (heavy), logs/planks/chests = 0.5 (light),
# envelopes = 0.25 (super light), everything else 1. One Levitite block holds up ~10 mass
# (aeronautics:levitite lift_strength 10). We add 1.5x that so islands hover with a safety margin.
HEAVY = ("stone", "cobblestone", "mossy_cobblestone", "andesite", "diorite", "granite", "tuff",
         "deepslate", "obsidian")
LEVITITE = ("aeronautics:levitite", 10)   # (block, lift per block)
# Natural islands float on "sky crystal" (budding amethyst), which this mod gives a Sable floating
# material with lift 50 (data/aeroskyblock/floating_materials). It can't be picked up in survival,
# so it doesn't change players' own airships.
SKY_CORE = ("minecraft:budding_amethyst", 50)
FUNC_DIR = os.path.join(OUT, "..", "function", "islands")
PHYSICS_ISLANDS = []   # names that get an assemble function

def mass(state):
    name = state.split("[")[0].split(":")[1]
    if name in HEAVY: return 2.0
    if name.endswith(("_log", "_planks", "_slab", "_stairs")) or name in ("chest", "barrel"): return 0.5
    if name.endswith("envelope"): return 0.25
    if name in ("water", "lava", "torch", "short_grass", "dandelion", "poppy", "cornflower",
                "red_mushroom", "brown_mushroom", "dead_bush", "sugar_cane"): return 0.0
    return 1.0

def add_floaters(t, cands, core, group=lambda p: p):
    """Turn blocks from `cands` (best first) into a floating block until the structure is carried
    at 1.5x its mass. `group` keeps going until a whole group (e.g. a ring) is done so the lift stays
    balanced. The lift must sit ABOVE the centre of mass, or the island rolls over (lift at the
    bottom = balancing a pencil on its tip)."""
    block, lift = core
    n = 0
    while n < len(cands):
        total = sum(mass(st) for st, _ in t.blocks.values())
        if n * lift >= total * 1.5 and (n == 0 or group(cands[n]) != group(cands[n - 1])): break
        t.set(*cands[n], block); n += 1
    total = sum(mass(st) for st, _ in t.blocks.values())
    com_y = sum(mass(st) * p[1] for p, (st, _) in t.blocks.items()) / total
    lift_y = sum(p[1] for p in cands[:n]) / n
    assert lift_y >= com_y + 2.0 or block == LEVITITE[0] and lift_y >= com_y + 3, "lift too close to centre of mass"
    print(f"   {block} x{n}  mass {total:.0f}  centre of mass y={com_y:.1f}  lift y={lift_y:.1f}")
    assert n * lift >= total * 1.5, "not enough room for floating blocks"
    assert lift_y >= com_y + 1.0, "lift is not above the centre of mass: the island would flip"
    return n

def core_candidates(t, cx, cz, top_y):
    """The surface layer and the one under it, centre outwards: a crystal "heart" in the middle of
    the island, as high up as possible so the island hangs from it."""
    c = [p for p, (st, nbt) in t.blocks.items()
         if top_y - 1 <= p[1] <= top_y and nbt is None and mass(st) > 0 and "water" not in st
         and (p[1] < top_y or t.get(p[0], p[1] + 1, p[2]) is None)]   # nothing standing on it
    c.sort(key=lambda p: (-p[1], math.hypot(p[0] - cx, p[2] - cz)))
    return c

def physics_island(t, name, cx, cz, top_y):
    """Levitite core + a marker entity. When a player comes near, tick.mcfunction runs
    islands/<name>.mcfunction, which turns the whole island into a Sable physics object."""
    add_floaters(t, core_candidates(t, cx, cz, top_y), SKY_CORE,
                 group=lambda p: (p[1], round(math.hypot(p[0] - cx, p[2] - cz))))
    t.entity(cx, top_y + 1, cz, "minecraft:marker", ("aerosb.island", "aerosb." + name))
    mx, my, mz = cx, top_y + 1, cz
    R = max(max(abs(x - mx), abs(z - mz)) for x, y, z in t.blocks) + 1
    y0 = min(y for _, y, _ in t.blocks) - my - 1
    y1 = max(y for _, y, _ in t.blocks) - my + 1
    os.makedirs(FUNC_DIR, exist_ok=True)
    with open(os.path.join(FUNC_DIR, name + ".mcfunction"), "w") as f:
        f.write(f"""# Generated by tools/gen_structures.py: assemble the {name} into a physics object.
# Wait until every corner of the island is loaded.
execute unless loaded ~-{R} ~ ~-{R} run return 0
execute unless loaded ~{R} ~ ~{R} run return 0
execute unless loaded ~-{R} ~ ~{R} run return 0
execute unless loaded ~{R} ~ ~-{R} run return 0
sable assemble area ~-{R} ~{y0} ~-{R} ~{R} ~{y1} ~{R}
kill @s
""")
    PHYSICS_ISLANDS.append(name)

def write_dispatcher():
    with open(os.path.join(FUNC_DIR, "..", "assemble_marker.mcfunction"), "w") as f:
        f.write("# Generated by tools/gen_structures.py. Runs as an island marker, at its position.\n")
        for n in PHYSICS_ISLANDS:
            f.write(f"execute if entity @s[tag=aerosb.{n}] run return run function aeroskyblock:islands/{n}\n")
        f.write("kill @s\n")

# ---------------------------------------------------------------- islands
def build_spawn():
    """The starting island is an airship: a giant hot air balloon tied to the island with
    fence posts, two Hot Air Burners on a throttle lever, and a Levitite core that keeps it
    hovering. try_build.mcfunction assembles it into a physics object right after placing it."""
    t = Template(); rng = random.Random(1)
    C, TOP = 7, 4                      # island centre (x/z) and grass level in the template
    def pick(d, r):
        if d == 0: return "minecraft:grass_block[snowy=false]"
        if d <= 2: return "minecraft:dirt"
        return "minecraft:stone" if r.random() < 0.85 else "minecraft:cobblestone"
    blob(t, C, C, TOP, 6.0, 5, rng, pick, roughness=0.5)
    for x in range(C - 2, C + 3):      # solid deck in the middle
        for z in range(C - 2, C + 3):
            t.set(x, TOP, z, "minecraft:grass_block[snowy=false]"); t.set(x, TOP - 1, z, "minecraft:dirt")

    # --- burners + throttle lever (lever powers both burners next to it)
    t.set(C, TOP, C, "create:andesite_casing")
    t.set(C - 1, TOP, C, "create:andesite_casing"); t.set(C + 1, TOP, C, "create:andesite_casing")
    t.set(C - 1, TOP + 1, C, "aeronautics:adjustable_burner[powered=false,variant=fire]")
    t.set(C + 1, TOP + 1, C, "aeronautics:adjustable_burner[powered=false,variant=fire]")
    t.set(C, TOP + 1, C, "simulated:throttle_lever[face=floor,facing=south,inverted=false]")
    t.set(C, TOP + 1, C + 3, "simulated:physics_assembler[face=floor,facing=north]")

    # --- giant balloon: 13x13, open-bottomed with a lip, sealed roof
    B0, B1 = TOP + 7, TOP + 14         # lip level .. roof level
    lo, hi = C - 6, C + 6
    def corner(x, z): return x in (lo, hi) and z in (lo, hi)
    env = "aeronautics:white_envelope"
    for x in range(lo, hi + 1):
        for z in range(lo, hi + 1):
            if corner(x, z): continue
            edge = x in (lo, hi) or z in (lo, hi)
            if not (C - 2 <= x <= C + 2 and C - 2 <= z <= C + 2):
                t.set(x, B0, z, env)                          # lip around a 5x5 opening
            for y in range(B0 + 1, B1):
                if edge: t.set(x, y, z, env)                  # walls
            ring = max(abs(x - C), abs(z - C))
            t.set(x, B1 + (1 if ring <= 3 else 0), z, env)    # roof with a raised crown
    # stripes so it reads as a hot air balloon
    for x in range(lo, hi + 1):
        for z in range(lo, hi + 1):
            if (x in (lo, hi) or z in (lo, hi)) and not corner(x, z) and (x + z) % 4 == 0:
                for y in range(B0 + 1, B1): t.set(x, y, z, "aeronautics:red_envelope")

    # --- rigging: fence posts from the deck up to the balloon lip
    fence = "minecraft:spruce_fence[east=false,north=false,south=false,waterlogged=false,west=false]"
    for x, z in ((C - 3, C - 3), (C + 3, C - 3), (C - 3, C + 3), (C + 3, C + 3)):
        for y in range(TOP + 1, B0): t.set(x, y, z, fence)

    # --- deck life
    t.set(C + 4, TOP + 1, C, *chest("aeroskyblock:chests/starter", "west"))
    tree(t, C - 4, TOP + 1, C + 2, "minecraft:oak_log", "minecraft:oak_leaves", 4)
    t.set(C + 2, TOP + 1, C - 2, "minecraft:lantern[hanging=false,waterlogged=false]")

    # Levitite goes in the balloon's bottom rim, high above the island, in complete square rings
    # (inner ring first) so the ship hangs under it and stays level.
    lip = sorted((p for p, (st, _) in t.blocks.items() if p[1] == B0 and "envelope" in st),
                 key=lambda p: (max(abs(p[0] - C), abs(p[2] - C)), p))
    add_floaters(t, lip, LEVITITE, group=lambda p: max(abs(p[0] - C), abs(p[2] - C)))
    # Fixed 15x?x15 footprint: placed at -7,60,-7 the deck centre (7,4,7) lands on 0,64,0.
    t.save("spawn_island", fixed_size=(15, B1 + 2, 15))

def build_ore():
    t = Template(); rng = random.Random(2)
    ores = [("minecraft:coal_ore", 10), ("minecraft:iron_ore", 9), ("minecraft:copper_ore", 8),
            ("create:zinc_ore", 8), ("minecraft:gold_ore", 3), ("minecraft:redstone_ore", 4),
            ("minecraft:lapis_ore", 2), ("minecraft:diamond_ore", 1)]
    total = sum(w for _, w in ores)
    def pick(d, r):
        if d == 0:
            return r.choice(["minecraft:stone", "minecraft:cobblestone", "minecraft:gravel", "minecraft:andesite", "minecraft:mossy_cobblestone"])
        if r.random() < 0.22:
            n = r.uniform(0, total)
            for o, w in ores:
                n -= w
                if n <= 0: return o
        return r.choice(["minecraft:stone"] * 5 + ["minecraft:andesite", "minecraft:diorite", "minecraft:granite", "minecraft:tuff"])
    blob(t, 9, 9, 10, 8.0, 11, rng, pick)
    physics_island(t, "ore_island", 9, 9, 10)
    t.save("ore_island")

def build_sand():
    t = Template(); rng = random.Random(3)
    def pick(d, r):
        if d <= 1: return "minecraft:sand"
        if d <= 3: return "minecraft:sandstone"
        return "minecraft:clay" if r.random() < 0.15 else ("minecraft:red_sand" if r.random() < 0.1 else "minecraft:sandstone")
    blob(t, 8, 8, 8, 7.0, 9, rng, pick)
    # pond with sugar cane
    for x, z in ((7, 7), (8, 7), (7, 8), (8, 8)):
        t.set(x, 8, z, "minecraft:water[level=0]")
        t.set(x, 7, z, "minecraft:clay")
    for x, z in ((6, 7), (9, 8), (8, 6)):
        t.set(x, 9, z, "minecraft:sugar_cane[age=0]"); t.set(x, 10, z, "minecraft:sugar_cane[age=0]")
    for x, z in ((4, 9), (11, 6)):
        if t.get(x, 8, z) == "minecraft:sand":
            for i in range(3): t.set(x, 9 + i, z, "minecraft:cactus[age=0]")
    for x, z in ((5, 5), (10, 11), (3, 7)):
        if t.get(x, 8, z) == "minecraft:sand": t.set(x, 9, z, "minecraft:dead_bush")
    physics_island(t, "sand_island", 8, 8, 8)
    t.save("sand_island")

def build_forest():
    t = Template(); rng = random.Random(4)
    def pick(d, r):
        if d == 0: return "minecraft:grass_block[snowy=false]"
        if d <= 3: return "minecraft:dirt"
        return "minecraft:stone"
    blob(t, 10, 10, 9, 9.0, 10, rng, pick)
    tree(t, 6, 10, 7, "minecraft:oak_log", "minecraft:oak_leaves", 5)
    tree(t, 13, 10, 12, "minecraft:birch_log", "minecraft:birch_leaves", 6)
    tree(t, 8, 10, 14, "minecraft:spruce_log", "minecraft:spruce_leaves", 6)
    tree(t, 14, 10, 6, "minecraft:jungle_log", "minecraft:jungle_leaves", 5)
    deco = ["minecraft:short_grass", "minecraft:short_grass", "minecraft:dandelion", "minecraft:poppy",
            "minecraft:cornflower", "minecraft:red_mushroom", "minecraft:brown_mushroom"]
    for _ in range(40):
        x, z = rng.randint(2, 18), rng.randint(2, 18)
        if t.get(x, 9, z) == "minecraft:grass_block[snowy=false]" and t.get(x, 10, z) is None:
            t.set(x, 10, z, rng.choice(deco))
    for x, z, b in ((11, 9, "minecraft:pumpkin"), (9, 11, "minecraft:melon")):
        t.set(x, 10, z, b)
    for x, z, e in ((10, 10, "minecraft:sheep"), (11, 11, "minecraft:sheep"), (9, 9, "minecraft:cow"),
                    (12, 9, "minecraft:cow"), (10, 12, "minecraft:chicken"), (8, 10, "minecraft:pig")):
        t.set(x, 9, z, "minecraft:grass_block[snowy=false]")
        t.entity(x, 10, z, e)
    physics_island(t, "forest_island", 10, 10, 9)
    t.save("forest_island")

def build_portal():
    t = Template(); rng = random.Random(5)
    def pick(d, r):
        if d == 0: return r.choice(["minecraft:stone_bricks", "minecraft:cracked_stone_bricks", "minecraft:mossy_stone_bricks"])
        return r.choice(["minecraft:stone", "minecraft:stone", "minecraft:deepslate", "minecraft:obsidian"])
    blob(t, 7, 7, 6, 6.5, 8, rng, pick)
    # 3x3 hole ringed by 12 frames facing inward (x/z 5..9 ring, hole 6..8)
    for i in range(6, 9):
        t.set(i, 7, 5, "minecraft:end_portal_frame[eye=false,facing=south]")
        t.set(i, 7, 9, "minecraft:end_portal_frame[eye=false,facing=north]")
        t.set(5, 7, i, "minecraft:end_portal_frame[eye=false,facing=east]")
        t.set(9, 7, i, "minecraft:end_portal_frame[eye=false,facing=west]")
    t.set(2, 7, 7, *chest("minecraft:chests/stronghold_corridor", "east"))
    t.save("portal_island")

def build_wreck():
    t = Template(); rng = random.Random(6)
    # little rock the wreck crashed on
    blob(t, 8, 7, 3, 5.0, 6, rng, lambda d, r: "minecraft:cobblestone" if r.random() < 0.3 else "minecraft:stone")
    plank, slab = "minecraft:spruce_planks", "minecraft:spruce_slab[type=bottom,waterlogged=false]"
    # hull: 13 long (x 2..14), 5 wide (z 5..9), tilted by sinking the bow one block
    for x in range(2, 15):
        y0 = 4 if x > 5 else 3
        half = 1 if x in (2, 14) else 2
        for z in range(7 - half, 8 + half):
            if rng.random() < 0.12: continue        # holes
            t.set(x, y0, z, plank)
            if abs(z - 7) == half: t.set(x, y0 + 1, z, plank)
        if x % 3 == 0 and half == 2:
            t.set(x, y0 + 1, 7, slab)
    # broken mast + torn balloon (wool). The wreck stays a static ruin (not a physics object).
    for y in range(5, 10): t.set(8, y, 7, "minecraft:stripped_spruce_log[axis=y]")
    for x in range(5, 12):
        for z in range(5, 10):
            if rng.random() < 0.55: t.set(x, 10 + (x + z) % 2, z, rng.choice(["minecraft:white_wool", "minecraft:white_wool", "minecraft:light_gray_wool"]))
    t.set(13, 5, 7, "minecraft:copper_block")
    t.set(14, 5, 7, "minecraft:lightning_rod[facing=east,powered=false,waterlogged=false]")
    t.set(10, 5, 7, *chest("aeroskyblock:chests/airship_wreck", "west"))
    t.set(4, 4, 7, *chest("aeroskyblock:chests/airship_wreck", "east"))
    t.save("airship_wreck")

if __name__ == "__main__":
    build_spawn(); build_ore(); build_sand(); build_forest(); build_portal(); build_wreck()
    write_dispatcher()
