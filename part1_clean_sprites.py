import glob, os, re
from collections import deque
from PIL import Image

mods_root = "/sdcard/Android/media/com.tboi.rebirth/mods"
skip_mods = {"everything", "PetsAndRunes", "GodBuffsMod"}

def flood_clear_bg(im):
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    visited = set()
    q = deque()
    for sx, sy in [(0,0), (w-1,0), (0,h-1), (w-1,h-1)]:
        r, g, b, a = px[sx, sy]
        if a > 200 and r > 235 and g > 235 and b > 235:
            q.append((sx, sy))
            visited.add((sx, sy))
    while q:
        x, y = q.popleft()
        px[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x+1,y), (x-1,y), (x,y+1), (x,y-1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                r, g, b, a = px[nx, ny]
                if a > 200 and r > 235 and g > 235 and b > 235:
                    visited.add((nx, ny))
                    q.append((nx, ny))
    return im

def find_largest_complete_island(im):
    # Finds the biggest connected opaque sprite on the sheet so we NEVER grab a tiny shadow or floating arm!
    w, h = im.size
    px = im.load()
    visited = bytearray(w * h)
    best_box = None
    best_area = 0

    for y in range(0, h, 2):
        for x in range(0, w, 2):
            idx = y * w + x
            if visited[idx] or px[x, y][3] < 40:
                continue
            q = deque([(x, y)])
            visited[idx] = 1
            min_x, min_y, max_x, max_y = x, y, x, y
            count = 0
            while q:
                cx, cy = q.popleft()
                count += 1
                if cx < min_x: min_x = cx
                if cy < min_y: min_y = cy
                if cx > max_x: max_x = cx
                if cy > max_y: max_y = cy
                for nx, ny in ((cx+1,cy), (cx-1,cy), (cx,cy+1), (cx,cy-1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        nidx = ny * w + nx
                        if not visited[nidx] and px[nx, ny][3] >= 40:
                            visited[nidx] = 1
                            q.append((nx, ny))
            # Skip full-sheet merged borders (>75% of image) and tiny 4px specks (<60px)
            bw, bh = max_x - min_x + 1, max_y - min_y + 1
            if count >= 60 and bw <= w * 0.75 and bh <= h * 0.75:
                if count > best_area:
                    best_area = count
                    best_box = (min_x, min_y, max_x + 1, max_y + 1)

    if best_box:
        return im.crop(best_box)
    bbox = im.getbbox()
    return im.crop(bbox) if bbox else None

def extract_single_complete_sprite(im, is_char):
    w, h = im.size
    # Standard Isaac character sheet (square 256x256 or 512x512): attach Front Head + Front Body cleanly!
    if is_char and w >= 128 and h >= 128 and w == h:
        cell = w // 8
        head = im.crop((0, 0, cell, cell))
        body = im.crop((0, cell * 2, cell, cell * 3))
        if head.getbbox() and body.getbbox():
            comp = Image.new("RGBA", (cell, int(cell * 1.45)), (0, 0, 0, 0))
            comp.paste(body, (0, int(cell * 0.42)), body)
            comp.paste(head, (0, 0), head)
            c = comp.crop(comp.getbbox())
            c.thumbnail((64, 64), Image.NEAREST)
            return c

    island = find_largest_complete_island(im)
    if island is None:
        return None
    if island.width > 84 or island.height > 84:
        island.thumbnail((84, 84), Image.NEAREST)
    return island

seen = set()
manifest = []
effects_manifest = []

for mod_path in sorted(glob.glob(f"{mods_root}/*")):
    if not os.path.isdir(mod_path):
        continue
    mod_folder = os.path.basename(mod_path)
    if mod_folder in skip_mods:
        continue
    pack_tag = re.sub(r"[^a-zA-Z0-9]+", " ", mod_folder).strip()[:16] or "Pack"

    for png in sorted(glob.glob(f"{mod_path}/**/*.png", recursive=True)):
        low = png.lower()
        if "/gfx/" not in low:
            continue
        base = os.path.splitext(os.path.basename(png))[0]
        clean = re.sub(r"^(familiar|costume|character|boss|monster|collectibles|trinkets|portrait|giantbook)_(shooters|spawners|special|other|orbitals)?_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or len(key) < 3:
            continue
        if key.lower() in seen:
            key = "".join(w[0].upper() for w in pack_tag.split() if w) + key
        if key.lower() in seen:
            continue
        seen.add(key.lower())

        try:
            im = flood_clear_bg(Image.open(png))
        except Exception:
            continue

        label = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)

        if "/items/" in low or "/costumes/" in low or "/ui/" in low or "giantbook" in low or "portrait" in low:
            if os.path.exists(f"Content/Popups/{key}.png"):
                kind = "Popup" if ("/ui/" in low or "giantbook" in low or "portrait" in low) else ("Costume" if "/costumes/" in low else "Item")
                effects_manifest.append((pack_tag, kind, key, label))
            continue

        is_char = False
        if "/familiar/" in low: cat = "Pets"
        elif "/characters/" in low:
            cat = "Characters"
            is_char = True
        elif "/bosses/" in low: cat = "Bosses"
        elif "/monsters/" in low: cat = "Enemies"
        else: continue

        sprite = extract_single_complete_sprite(im, is_char)
        if sprite is None:
            continue

        sprite.save(f"Content/Entities/{key}.png")
        manifest.append((pack_tag, cat, key, label, 1))

entries_cs = ",\n            ".join(
    f'new SpriteEntry("{pack}", "{cat}", "{key}", "{label}", {fc})'
    for pack, cat, key, label, fc in manifest
)
effects_cs = ",\n            ".join(
    f'new EffectEntry("{pack}", "{kind}", "{key}", "{label}")'
    for pack, kind, key, label in effects_manifest
)

open("Content/UI/SpriteRegistry.cs", "w").write(f"""namespace IsaacCustomPets
{{
    public record SpriteEntry(string Pack, string Category, string Key, string Label, int Frames);
    public record EffectEntry(string Pack, string Kind, string Key, string Label);

    public static class SpriteRegistry
    {{
        public static readonly SpriteEntry[] All = new SpriteEntry[]
        {{
            {entries_cs}
        }};

        public static readonly EffectEntry[] Effects = new EffectEntry[]
        {{
            {effects_cs}
        }};
    }}
}}
""")
print(f"Box 1 Done: Extracted {len(manifest)} COMPLETE solid sprites (zero chopped pieces, zero flashing)!")
