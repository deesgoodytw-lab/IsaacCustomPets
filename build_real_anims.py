import os, re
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
    w, h = im.size
    if w < 128 or h < 128:
        return []
    cell = w // 8 if w >= 256 else (w // 4 if w >= 128 else 32)
    if cell < 16 or h < cell * 2:
        return []
    cols = max(1, w // cell)
    rows = max(1, h // cell)

    head_front = im.crop((0, 0, cell, cell))
    head_side  = im.crop((cell * min(2, cols - 1), 0, cell * (min(2, cols - 1) + 1), cell))
    head_shoot = im.crop((cell * min(3, cols - 1), 0, cell * (min(3, cols - 1) + 1), cell))
    if not head_side.getbbox(): head_side = head_front
    if not head_shoot.getbbox(): head_shoot = head_side

    body_row = 3 if rows >= 4 else (2 if rows >= 3 else 1)
    frames = []
    for col in range(min(6, cols)):
        body = im.crop((col * cell, cell * body_row, (col + 1) * cell, cell * (body_row + 1)))
        if not body.getbbox() and body_row > 1:
            body = im.crop((col * cell, cell * (body_row - 1), (col + 1) * cell, cell * body_row))
        if not body.getbbox() and not head_side.getbbox():
            continue
        comp = Image.new("RGBA", (cell, int(cell * 1.45)), (0, 0, 0, 0))
        if body.getbbox():
            comp.paste(body, (0, int(cell * 0.42)), body)
        h_use = head_shoot if col == min(5, cols - 1) else head_side
        if h_use.getbbox():
            bob = -1 if col in (1, 2, 4) else 0
            comp.paste(h_use, (0, bob), h_use)
        if comp.getbbox():
            c = comp.crop(comp.getbbox())
            c.thumbnail((68, 68), Image.NEAREST)
            frames.append(c)
    return frames

def resolve_spritesheet(mod_path, rel_path):
    target = os.path.basename(rel_path.replace("\\", "/")).lower()
    if not target:
        return None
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

def extract_png_sheet_frames(im):
    w, h = im.size
    if w < 24 or h < 24:
        return []
    # Detect standard Isaac sprite cell width (32, 48, 64, 80, 96, 128)
    cw, ch = w, h
    for cand in (32, 48, 64, 80, 96, 128):
        if w % cand == 0 and h % cand == 0 and (w // cand) <= 16 and (h // cand) <= 16:
            cw, ch = cand, cand
            break
    if cw == w and w > 64:
        cw = w // max(1, round(w / 64))
    if ch == h and h > 64:
        ch = h // max(1, round(h / 64))

    cols = max(1, w // cw)
    frames = []
    # Grab up to 4 real sequential animation frames across the main row
    for c in range(min(4, cols)):
        cell = im.crop((c * cw, 0, min(w, (c + 1) * cw), min(h, ch)))
        bbox = cell.getbbox()
        if bbox:
            crop = cell.crop(bbox)
            if crop.width >= 20 and crop.height >= 20:
                if crop.width > 84 or crop.height > 84:
                    crop.thumbnail((84, 84), Image.NEAREST)
                frames.append(crop)
    return frames

seen = set()
manifest = []
effects_manifest = []

if not os.path.exists(mods_root):
    print("WARNING: mods_root not found at", mods_root)
else:
    for mod_folder in sorted(os.listdir(mods_root)):
        mod_path = os.path.join(mods_root, mod_folder)
        if not os.path.isdir(mod_path) or mod_folder in skip_mods:
            continue
        pack_tag = re.sub(r"[^a-zA-Z0-9]+", " ", mod_folder).strip()[:16] or "Pack"

        for root, _, files in os.walk(mod_path):
            low_root = root.replace("\\", "/").lower()
            for fname in sorted(files):
                low_name = fname.lower()
                full_path = os.path.join(root, fname)
                base = os.path.splitext(fname)[0]
                clean = re.sub(r"^(familiar|costume|character|boss|monster|collectibles|trinkets|portrait|giantbook|grid)_(shooters|spawners|special|other|orbitals)?_?\d*_", "", base, flags=re.I)
                key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
                if not key or key[0].isdigit() or len(key) < 3:
                    continue

                # 1. Real .anm2 animations (Pets, Bosses, Enemies, Characters)
                if low_name.endswith(".anm2"):
                    if "familiar" in low_root: cat = "Pets"
                    elif "boss" in low_root: cat = "Bosses"
                    elif "monster" in low_root: cat = "Enemies"
                    elif "character" in low_root and "costume" not in low_root: cat = "Characters"
                    else: continue

                    cand_key = key if key.lower() not in seen else ("".join(w[0].upper() for w in pack_tag.split() if w) + key)
                    if cand_key.lower() in seen: continue
                    frames = render_anm2_frames(full_path, mod_path)
                    if not frames: continue
                    seen.add(cand_key.lower())
                    mw, mh = max(f.width for f in frames), max(f.height for f in frames)
                    for idx, fr in enumerate(frames):
                        pad = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
                        pad.paste(fr, ((mw - fr.width)//2, mh - fr.height), fr)
                        pad.save(f"Content/Entities/{cand_key}_{idx}.png")
                    manifest.append((pack_tag, cat, cand_key, re.sub(r"([a-z])([A-Z])", r"\1 \2", cand_key), len(frames)))

                # 2. PNG sheets (Character sheets + Rainbow Poop / Giantbooks / Items)
                elif low_name.endswith(".png"):
                    if ("character" in low_root or "character_" in low_name) and "costume" not in low_root and "costume" not in low_name:
                        cand_key = key if key.lower() not in seen else ("".join(w[0].upper() for w in pack_tag.split() if w) + key)
                        if cand_key.lower() in seen: continue
                        try: im = flood_clear_bg(Image.open(full_path))
                        except Exception: continue
                        frames = extract_real_character_sheet_frames(im)
                        if not frames: continue
                        seen.add(cand_key.lower())
                        mw, mh = max(f.width for f in frames), max(f.height for f in frames)
                        for idx, fr in enumerate(frames):
                            pad = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
                            pad.paste(fr, ((mw - fr.width)//2, mh - fr.height), fr)
                            pad.save(f"Content/Entities/{cand_key}_{idx}.png")
                        manifest.append((pack_tag, "Characters", cand_key, re.sub(r"([a-z])([A-Z])", r"\1 \2", cand_key), len(frames)))

                    elif any(f in low_root for f in ("familiar", "boss", "monster")) and "portrait" not in low_name:
                        if "familiar" in low_root: cat = "Pets"
                        elif "boss" in low_root: cat = "Bosses"
                        else: cat = "Enemies"
                        cand_key = key if key.lower() not in seen else ("".join(w[0].upper() for w in pack_tag.split() if w) + key)
                        if cand_key.lower() in seen: continue
                        try: im = flood_clear_bg(Image.open(full_path))
                        except Exception: continue
                        frames = extract_png_sheet_frames(im)
                        if not frames: continue
                        seen.add(cand_key.lower())
                        mw, mh = max(f.width for f in frames), max(f.height for f in frames)
                        for idx, fr in enumerate(frames):
                            pad = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
                            pad.paste(fr, ((mw - fr.width)//2, mh - fr.height), fr)
                            pad.save(f"Content/Entities/{cand_key}_{idx}.png")
                        manifest.append((pack_tag, cat, cand_key, re.sub(r"([a-z])([A-Z])", r"\1 \2", cand_key), len(frames)))

                    elif any(k in low_root or k in low_name for k in ("poop", "rainbow", "giantbook", "portrait", "/ui", "/items", "/costumes")):
                        cand_key = key if key.lower() not in seen else ("".join(w[0].upper() for w in pack_tag.split() if w) + key)
                        if cand_key.lower() in seen: continue
                        try: im = flood_clear_bg(Image.open(full_path))
                        except Exception: continue
                        bbox = im.getbbox()
                        if not bbox: continue
                        crop = im.crop(bbox)
                        if "poop" in low_name and crop.width >= 64 and crop.height >= 64:
                            crop = crop.crop((0, 0, min(64, crop.width), min(64, crop.height)))
                            if crop.getbbox(): crop = crop.crop(crop.getbbox())
                        crop.thumbnail((260, 260), Image.NEAREST)
                        crop.save(f"Content/Popups/{cand_key}.png")
                        seen.add(cand_key.lower())
                        kind = "Popup" if any(k in low_root or k in low_name for k in ("poop", "rainbow", "giantbook", "portrait", "/ui")) else ("Costume" if "costume" in low_root else "Item")
                        effects_manifest.append((pack_tag, kind, cand_key, re.sub(r"([a-z])([A-Z])", r"\1 \2", cand_key)))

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
