import glob, os, re
import xml.etree.ElementTree as ET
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

def extract_real_character_sheet_frames(im):
    # Standard Isaac player.anm2 sprite sheet layout (e.g. 512x512 -> 64x64 cells, 256x256 -> 32x32 cells):
    # Row 0: Heads (Col 0=Down, Col 1=DownShoot, Col 2=Right, Col 3=RightShoot, Col 4=Up)
    # Row 2: WalkDown bodies (Cols 0..7)
    # Row 3: WalkRight bodies (Cols 0..7)
    w, h = im.size
    if w < 128 or h < 128 or w != h:
        return []
    cell = w // 8
    head_side = im.crop((cell * 2, 0, cell * 3, cell))
    head_shoot = im.crop((cell * 3, 0, cell * 4, cell))
    head_front = im.crop((0, 0, cell, cell))
    if not head_side.getbbox(): head_side = head_front
    if not head_shoot.getbbox(): head_shoot = head_side

    frames = []
    # Grab 6 real side-walk body frames from Row 3 (Cols 0..5) + real Head!
    for col in range(6):
        body = im.crop((col * cell, cell * 3, (col + 1) * cell, cell * 4))
        if not body.getbbox():
            body = im.crop((col * cell, cell * 2, (col + 1) * cell, cell * 3))
        if not body.getbbox() and not head_side.getbbox():
            continue
        comp = Image.new("RGBA", (cell, int(cell * 1.45)), (0, 0, 0, 0))
        if body.getbbox():
            comp.paste(body, (0, int(cell * 0.42)), body)
        h_use = head_shoot if col == 5 else head_side
        if h_use.getbbox():
            # Subtle 1px head bob on walk frames 1, 2, 4
            bob = -1 if col in (1, 2, 4) else 0
            comp.paste(h_use, (0, bob), h_use)
        if comp.getbbox():
            c = comp.crop(comp.getbbox())
            c.thumbnail((68, 68), Image.NEAREST)
            frames.append(c)
    return frames

def resolve_spritesheet(mod_path, rel_path):
    rel_clean = rel_path.replace("\\", "/").lstrip("./")
    for sub in ("resources", "resources-dlc3", ""):
        c = os.path.join(mod_path, sub, rel_clean) if sub else os.path.join(mod_path, rel_clean)
        if os.path.exists(c):
            return c
    target = os.path.basename(rel_clean).lower()
    for root, _, files in os.walk(mod_path):
        for f in files:
            if f.lower() == target:
                return os.path.join(root, f)
    return None

def render_anm2_frames(anm2_path, mod_path):
    try:
        root = ET.parse(anm2_path).getroot()
    except Exception:
        return []
    sheets = {}
    for ss in root.findall(".//Spritesheet"):
        sid = ss.attrib.get("Id", "0")
        resolved = resolve_spritesheet(mod_path, ss.attrib.get("Path", ""))
        if resolved:
            try: sheets[sid] = flood_clear_bg(Image.open(resolved))
            except Exception: pass
    if not sheets:
        return []
    layer_to_sheet = {lyr.attrib.get("Id", "0"): sheets[lyr.attrib.get("SpritesheetId", "0")] for lyr in root.findall(".//Layer") if lyr.attrib.get("SpritesheetId", "0") in sheets}
    anims = root.findall(".//Animation")
    if not anims:
        return []
    preferred = ["WalkRight", "WalkDown", "Float", "Idle", "WalkLeft", "Attack"]
    chosen = next((a for p in preferred for a in anims if p.lower() in a.attrib.get("Name", "").lower()), anims[0])
    layer_anims = chosen.findall(".//LayerAnimation")
    max_len = max(1, int(chosen.attrib.get("FrameNum", "1")))
    ticks = sorted(set([0, max_len // 4, max_len // 2, (max_len * 3) // 4]))
    frames_out = []
    for tick in ticks:
        canvas = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        cx, cy = 100, 120
        drew = False
        for la in layer_anims:
            lid = la.attrib.get("LayerId", "0")
            if lid not in layer_to_sheet or la.attrib.get("Visible", "true").lower() == "false": continue
            sheet = layer_to_sheet[lid]
            kfs = la.findall("Frame")
            if not kfs: continue
            cur_t, kf_idx = 0, 0
            for ik, kf in enumerate(kfs):
                dur = max(1, int(kf.attrib.get("Delay", "1")))
                if cur_t <= tick < cur_t + dur: kf_idx = ik; break
                cur_t += dur; kf_idx = ik
            kf = kfs[kf_idx]
            if kf.attrib.get("Visible", "true").lower() == "false": continue
            w, h = int(float(kf.attrib.get("Width", "0"))), int(float(kf.attrib.get("Height", "0")))
            if w <= 0 or h <= 0: continue
            xc, yc = int(float(kf.attrib.get("XCrop", "0"))), int(float(kf.attrib.get("YCrop", "0")))
            xp, yp = float(kf.attrib.get("XPosition", "0")), float(kf.attrib.get("YPosition", "0"))
            xs, ys = float(kf.attrib.get("XScale", "100")) / 100.0, float(kf.attrib.get("YScale", "100")) / 100.0
            xpiv, ypiv = float(kf.attrib.get("XPivot", "0")), float(kf.attrib.get("YPivot", "0"))
            part = sheet.crop((xc, yc, min(sheet.width, xc + w), min(sheet.height, yc + h)))
            nw, nh = max(1, int(abs(w * xs))), max(1, int(abs(h * ys)))
            if xs < 0: part = part.transpose(Image.FLIP_LEFT_RIGHT)
            if ys < 0: part = part.transpose(Image.FLIP_TOP_BOTTOM)
            part = part.resize((nw, nh), Image.NEAREST)
            canvas.paste(part, (int(cx + xp - xpiv * abs(xs)), int(cy + yp - ypiv * abs(ys))), part)
            drew = True
        if drew and canvas.getbbox():
            crop = canvas.crop(canvas.getbbox())
            if crop.width >= 22 and crop.height >= 22:
                if crop.width > 88 or crop.height > 88: crop.thumbnail((88, 88), Image.NEAREST)
                frames_out.append(crop)
    return frames_out
seen = set()
manifest = []
effects_manifest = []

for mod_path in sorted(glob.glob(f"{mods_root}/*")):
    if not os.path.isdir(mod_path): continue
    mod_folder = os.path.basename(mod_path)
    if mod_folder in skip_mods: continue
    pack_tag = re.sub(r"[^a-zA-Z0-9]+", " ", mod_folder).strip()[:16] or "Pack"

    # 1. Characters (real player.anm2 WalkRight row 3 + Head row 0 frames)
    for png in sorted(glob.glob(f"{mod_path}/**/characters/*.png", recursive=True)):
        low = png.lower()
        if "/gfx/" not in low or "/costumes/" in low: continue
        base = os.path.splitext(os.path.basename(png))[0]
        clean = re.sub(r"^(character)_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or len(key) < 3: continue
        if key.lower() in seen: key = "".join(w[0].upper() for w in pack_tag.split() if w) + key
        if key.lower() in seen: continue
        try: im = flood_clear_bg(Image.open(png))
        except Exception: continue
        frames = extract_real_character_sheet_frames(im)
        if not frames: continue
        seen.add(key.lower())
        mw, mh = max(f.width for f in frames), max(f.height for f in frames)
        for idx, fr in enumerate(frames):
            pad = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
            pad.paste(fr, ((mw - fr.width)//2, mh - fr.height), fr)
            pad.save(f"Content/Entities/{key}_{idx}.png")
        manifest.append((pack_tag, "Characters", key, re.sub(r"([a-z])([A-Z])", r"\1 \2", key), len(frames)))

    # 2. Real .anm2 files for Pets, Bosses, Enemies
    for anm2 in sorted(glob.glob(f"{mod_path}/**/*.anm2", recursive=True)):
        low = anm2.lower()
        if "/gfx/" not in low: continue
        if "/familiar/" in low: cat = "Pets"
        elif "/bosses/" in low: cat = "Bosses"
        elif "/monsters/" in low: cat = "Enemies"
        else: continue
        base = os.path.splitext(os.path.basename(anm2))[0]
        clean = re.sub(r"^(familiar|boss|monster)_(shooters|spawners|special|other|orbitals)?_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or len(key) < 3: continue
        if key.lower() in seen: key = "".join(w[0].upper() for w in pack_tag.split() if w) + key
        if key.lower() in seen: continue
        frames = render_anm2_frames(anm2, mod_path)
        if not frames: continue
        seen.add(key.lower())
        mw, mh = max(f.width for f in frames), max(f.height for f in frames)
        for idx, fr in enumerate(frames):
            pad = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
            pad.paste(fr, ((mw - fr.width)//2, mh - fr.height), fr)
            pad.save(f"Content/Entities/{key}_{idx}.png")
        manifest.append((pack_tag, cat, key, re.sub(r"([a-z])([A-Z])", r"\1 \2", key), len(frames)))

    # 3. Rainbow Poop, Giantbooks, Items & Costumes
    for png in sorted(glob.glob(f"{mod_path}/**/*.png", recursive=True)):
        low = png.lower()
        if "/gfx/" not in low: continue
        if not any(k in low for k in ("poop", "rainbow", "giantbook", "portrait", "/ui/", "/items/", "/costumes/")): continue
        base = os.path.splitext(os.path.basename(png))[0]
        clean = re.sub(r"^(familiar|costume|character|boss|monster|collectibles|trinkets|portrait|giantbook|grid)_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or len(key) < 3 or key.lower() in seen: continue
        try: im = flood_clear_bg(Image.open(png))
        except Exception: continue
        bbox = im.getbbox()
        if not bbox: continue
        crop = im.crop(bbox)
        if "poop" in low and crop.width >= 64 and crop.height >= 64:
            crop = crop.crop((0, 0, min(64, crop.width), min(64, crop.height)))
            if crop.getbbox(): crop = crop.crop(crop.getbbox())
        crop.thumbnail((260, 260), Image.NEAREST)
        crop.save(f"Content/Popups/{key}.png")
        seen.add(key.lower())
        kind = "Popup" if any(k in low for k in ("poop", "rainbow", "giantbook", "portrait", "/ui/")) else ("Costume" if "/costumes/" in low else "Item")
        effects_manifest.append((pack_tag, kind, key, re.sub(r"([a-z])([A-Z])", r"\1 \2", key)))

entries_cs = ",\n            ".join(f'new SpriteEntry("{p}", "{c}", "{k}", "{l}", {fc})' for p, c, k, l, fc in manifest)
effects_cs = ",\n            ".join(f'new EffectEntry("{p}", "{k}", "{key}", "{l}")' for p, k, key, l in effects_manifest)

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
print(f"Box 2 Done: {len(manifest)} REAL animated units + {len(effects_manifest)} Rainbow Poop/Item popups!")
