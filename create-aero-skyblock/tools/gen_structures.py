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

    def entity(self, x, y, z, eid):
        self.entities.append(((x, y, z), eid))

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
        for (x, y, z), eid in self.entities:
            bx, by, bz = x - mn[0], y - mn[1], z - mn[2]
            ents.append({
                "blockPos": List(3, [Int(bx), Int(by), Int(bz)]),
                "pos": List(6, [Double(bx + 0.5), Double(by), Double(bz + 0.5)]),
                "nbt": {"id": eid, "PersistenceRequired": Byte(1)},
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

# ---------------------------------------------------------------- islands
def build_spawn():
    t = Template(); rng = random.Random(1)
    def pick(d, r):
        if d == 0: return "minecraft:grass_block[snowy=false]"
        if d <= 2: return "minecraft:dirt"
        return "minecraft:stone" if r.random() < 0.85 else "minecraft:cobblestone"
    blob(t, 6, 6, 4, 5.0, 5, rng, pick, roughness=0.6)
    # Guarantee a solid 3x3 spawn pad in the middle.
    for x in range(5, 8):
        for z in range(5, 8):
            t.set(x, 4, z, "minecraft:grass_block[snowy=false]"); t.set(x, 3, z, "minecraft:dirt")
    tree(t, 3, 5, 8, "minecraft:oak_log", "minecraft:oak_leaves", 5)
    t.set(9, 5, 5, *chest("aeroskyblock:chests/starter", "west"))
    t.set(8, 5, 8, "minecraft:torch")
    # Fixed 13x13 footprint: placed at -6,60,-6 the 3x3 pad centre (6,4,6) lands on 0,64,0.
    t.save("spawn_island", fixed_size=(13, 12, 13))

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
    # broken mast + torn balloon (wool), vanilla blocks only so it loads without Aeronautics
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
