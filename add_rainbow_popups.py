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

added = 0
new_effects = []
existing_keys = {os.path.splitext(f)[0].lower() for f in os.listdir("Content/Popups") if f.endswith(".png")}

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
        if not any(k in low for k in ("poop", "rainbow", "giantbook", "portrait", "/ui/", "/items/", "/costumes/")):
            continue

        base = os.path.splitext(os.path.basename(png))[0]
        clean = re.sub(r"^(familiar|costume|character|boss|monster|collectibles|trinkets|portrait|giantbook|grid)_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or len(key) < 3:
            continue
        if key.lower() in existing_keys:
            continue

        try:
            im = flood_clear_bg(Image.open(png))
        except Exception:
            continue

        bbox = im.getbbox()
        if not bbox:
            continue
        crop = im.crop(bbox)
        # If it's a grid sheet like poop_rainbow.png, grab the main top-left sprite cleanly
        if "poop" in low and crop.width >= 64 and crop.height >= 64:
            crop = crop.crop((0, 0, min(64, crop.width), min(64, crop.height)))
            if crop.getbbox():
                crop = crop.crop(crop.getbbox())

        crop.thumbnail((260, 260), Image.NEAREST)
        crop.save(f"Content/Popups/{key}.png")
        existing_keys.add(key.lower())
        label = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
        kind = "Popup" if any(k in low for k in ("poop", "rainbow", "giantbook", "portrait", "/ui/")) else "Item"
        new_effects.append((pack_tag, kind, key, label))
        added += 1

if new_effects:
    txt = open("Content/UI/SpriteRegistry.cs").read()
    insert_str = ",\n            ".join(f'new EffectEntry("{p}", "{k}", "{key}", "{lbl}")' for p, k, key, lbl in new_effects)
    txt = txt.replace("public static readonly EffectEntry[] Effects = new EffectEntry[]\n        {",
                      f"public static readonly EffectEntry[] Effects = new EffectEntry[]\n        {{\n            {insert_str},")
    open("Content/UI/SpriteRegistry.cs", "w").write(txt)

print(f"Added {added} new Rainbow Poop / Giantbook / Item popups!")
