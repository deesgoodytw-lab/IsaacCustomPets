import glob, os, re
from collections import deque
from PIL import Image

mods_root = "/sdcard/Android/media/com.tboi.rebirth/mods"
skip_mods = {"everything", "PetsAndRunes", "GodBuffsMod"}

def flood_clear_bg(im):
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    # Check if corners have solid non-transparent background (e.g. white #FFFFFF or magenta)
    visited = set()
    q = deque()
    for sx, sy in [(0,0), (w-1,0), (0,h-1), (w-1,h-1)]:
        r, g, b, a = px[sx, sy]
        if a > 200 and (r > 235 and g > 235 and b > 235):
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

def extract_frames(im, is_char):
    w, h = im.size
    # Standard Isaac character sheet (512x512 or 256x256): top half = heads, bottom half = bodies!
    if is_char and w >= 128 and h >= 128 and w == h:
        cell = w // 8
        frames = []
        for col in range(min(4, w // cell)):
            head = im.crop((col * cell, 0, (col + 1) * cell, cell))
            body = im.crop((col * cell, cell * 2, (col + 1) * cell, cell * 3))
            if not head.getbbox() and not body.getbbox():
                continue
            comp = Image.new("RGBA", (cell, int(cell * 1.45)), (0, 0, 0, 0))
            if body.getbbox():
                comp.paste(body, (0, int(cell * 0.42)), body)
            if head.getbbox():
                comp.paste(head, (0, 0), head)
            bbox = comp.getbbox()
            if bbox:
                c = comp.crop(bbox)
                canvas = Image.new("RGBA", (max(48, c.width + 6), max(48, c.height + 6)), (0, 0, 0, 0))
                canvas.paste(c, ((canvas.width - c.width)//2, (canvas.height - c.height)//2))
                frames.append(canvas)
        if frames:
            return frames

    # General sprite sheet: detect cell size cleanly (32, 48, 64, 80, 96, 128)
    fw, fh = w, h
    for cand in (32, 48, 64, 80, 96, 128):
        if w % cand == 0 and h % cand == 0 and (w // cand) <= 12 and (h // cand) <= 12:
            fw, fh = cand, cand
            break
    if fw == w and w > 96:
        fw = w // max(1, round(w / 64))
    if fh == h and h > 96:
        fh = h // max(1, round(h / 64))

    frames = []
    cols, rows = max(1, w // fw), max(1, h // fh)
    for r in range(rows):
        for c in range(cols):
            if len(frames) >= 6:
                break
            cell = im.crop((c*fw, r*fh, min((c+1)*fw, w), min((r+1)*fh, h)))
            bbox = cell.getbbox()
            if bbox:
                cropped = cell.crop(bbox)
                # Scale down oversized sprites cleanly so they fit Terraria character proportions
                if cropped.width > 96 or cropped.height > 96:
                    cropped.thumbnail((84, 84), Image.NEAREST)
                canvas = Image.new("RGBA", (max(48, cropped.width + 6), max(48, cropped.height + 6)), (0, 0, 0, 0))
                canvas.paste(cropped, ((canvas.width - cropped.width)//2, (canvas.height - cropped.height)//2))
                frames.append(canvas)
        if len(frames) >= 6:
            break
    return frames

seen = set()
manifest = []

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
        is_char = False
        if "/familiar/" in low:
            cat = "Pets"
        elif "/characters/" in low and "/costumes/" not in low:
            cat = "Characters"
            is_char = True
        elif "/bosses/" in low:
            cat = "Bosses"
        elif "/monsters/" in low:
            cat = "Enemies"
        else:
            continue

        base = os.path.splitext(os.path.basename(png))[0]
        clean = re.sub(r"^(familiar|costume|character|boss|monster)_(shooters|spawners|special|other|orbitals)?_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or len(key) < 3:
            continue
        if key in seen:
            key = "".join(w[0].upper() for w in pack_tag.split() if w) + key
        if key.lower() in seen:
            continue
        seen.add(key)
        seen.add(key.lower())

        try:
            im = flood_clear_bg(Image.open(png))
        except Exception:
            continue

        frames = extract_frames(im, is_char)
        if not frames:
            continue

        for idx, fr in enumerate(frames):
            fr.save(f"Content/Entities/{key}_{idx}.png")

        label = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
        manifest.append((pack_tag, cat, key, label, len(frames)))

entries_cs = ",\n            ".join(
    f'new SpriteEntry("{pack}", "{cat}", "{key}", "{label}", {fc})'
    for pack, cat, key, label, fc in manifest
)

open("Content/UI/SpriteRegistry.cs", "w").write(f"""namespace IsaacCustomPets
{{
    public record SpriteEntry(string Pack, string Category, string Key, string Label, int Frames);

    public static class SpriteRegistry
    {{
        public static readonly SpriteEntry[] All = new SpriteEntry[]
        {{
            {entries_cs}
        }};
    }}
}}
""")
print(f"Box 1 Done: Built {len(manifest)} full-body transparent animated characters/pets/bosses!")
