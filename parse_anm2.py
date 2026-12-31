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
            try:
                sheets[sid] = flood_clear_bg(Image.open(resolved))
            except Exception:
                pass
    if not sheets:
        return []

    layer_to_sheet = {
        lyr.attrib.get("Id", "0"): sheets[lyr.attrib.get("SpritesheetId", "0")]
        for lyr in root.findall(".//Layer")
        if lyr.attrib.get("SpritesheetId", "0") in sheets
    }

    anims = root.findall(".//Animation")
    if not anims:
        return []

    preferred = ["WalkRight", "WalkDown", "Float", "Idle", "WalkLeft", "Attack", "Shoot"]
    chosen = []
    for p in preferred:
        for a in anims:
            if p.lower() in a.attrib.get("Name", "").lower() and a not in chosen:
                chosen.append(a)
                break
        if len(chosen) >= 2:
            break
    if not chosen:
        chosen = [anims[0]]

    frames_out = []
    for anim in chosen:
        layer_anims = anim.findall(".//LayerAnimation")
        if not layer_anims:
            continue
        max_len = max(1, int(anim.attrib.get("FrameNum", "1")))
        ticks = sorted(set([0, max_len // 4, max_len // 2, (max_len * 3) // 4]))

        for tick in ticks:
            if len(frames_out) >= 6:
                break
            canvas = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
            cx, cy = 100, 120
            drew = False

            for la in layer_anims:
                lid = la.attrib.get("LayerId", "0")
                if lid not in layer_to_sheet or la.attrib.get("Visible", "true").lower() == "false":
                    continue
                sheet = layer_to_sheet[lid]
                kfs = la.findall("Frame")
                if not kfs:
                    continue

                cur_t = 0
                kf_idx = 0
                for idx_k, kf in enumerate(kfs):
                    dur = max(1, int(kf.attrib.get("Delay", "1")))
                    if cur_t <= tick < cur_t + dur:
                        kf_idx = idx_k
                        break
                    cur_t += dur
                    kf_idx = idx_k

                kf = kfs[kf_idx]
                if kf.attrib.get("Visible", "true").lower() == "false":
                    continue

                w = int(float(kf.attrib.get("Width", "0")))
                h = int(float(kf.attrib.get("Height", "0")))
                if w <= 0 or h <= 0:
                    continue
                xc = int(float(kf.attrib.get("XCrop", "0")))
                yc = int(float(kf.attrib.get("YCrop", "0")))

                # Interpolate position/scale if Interpolated="true"
                xp = float(kf.attrib.get("XPosition", "0"))
                yp = float(kf.attrib.get("YPosition", "0"))
                xs = float(kf.attrib.get("XScale", "100")) / 100.0
                ys = float(kf.attrib.get("YScale", "100")) / 100.0
                if kf.attrib.get("Interpolated", "false").lower() == "true" and kf_idx + 1 < len(kfs):
                    nkf = kfs[kf_idx + 1]
                    dur = max(1, int(kf.attrib.get("Delay", "1")))
                    t_frac = max(0.0, min(1.0, (tick - cur_t) / float(dur)))
                    xp += (float(nkf.attrib.get("XPosition", xp)) - xp) * t_frac
                    yp += (float(nkf.attrib.get("YPosition", yp)) - yp) * t_frac
                    xs += ((float(nkf.attrib.get("XScale", xs * 100)) / 100.0) - xs) * t_frac
                    ys += ((float(nkf.attrib.get("YScale", ys * 100)) / 100.0) - ys) * t_frac

                xpiv = float(kf.attrib.get("XPivot", "0"))
                ypiv = float(kf.attrib.get("YPivot", "0"))
                rot = -float(kf.attrib.get("Rotation", "0"))

                part = sheet.crop((xc, yc, min(sheet.width, xc + w), min(sheet.height, yc + h)))
                nw, nh = max(1, int(abs(w * xs))), max(1, int(abs(h * ys)))
                if xs < 0: part = part.transpose(Image.FLIP_LEFT_RIGHT)
                if ys < 0: part = part.transpose(Image.FLIP_TOP_BOTTOM)
                part = part.resize((nw, nh), Image.NEAREST)
                if abs(rot) > 0.5:
                    part = part.rotate(rot, resample=Image.NEAREST, expand=True)

                canvas.paste(part, (int(cx + xp - xpiv * abs(xs)), int(cy + yp - ypiv * abs(ys))), part)
                drew = True

            if drew and canvas.getbbox():
                crop = canvas.crop(canvas.getbbox())
                if crop.width >= 22 and crop.height >= 22:
                    if crop.width > 88 or crop.height > 88:
                        crop.thumbnail((88, 88), Image.NEAREST)
                    frames_out.append(crop)

    return frames_out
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

    for anm2 in sorted(glob.glob(f"{mod_path}/**/*.anm2", recursive=True)):
        low = anm2.lower()
        if "/gfx/" not in low:
            continue
        if "/familiar/" in low: cat = "Pets"
        elif "/characters/" in low: cat = "Characters"
        elif "/bosses/" in low: cat = "Bosses"
        elif "/monsters/" in low: cat = "Enemies"
        else: continue

        base = os.path.splitext(os.path.basename(anm2))[0]
        clean = re.sub(r"^(familiar|costume|character|boss|monster)_(shooters|spawners|special|other|orbitals)?_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or len(key) < 3:
            continue
        if key.lower() in seen:
            key = "".join(w[0].upper() for w in pack_tag.split() if w) + key
        if key.lower() in seen:
            continue

        frames = render_anm2_frames(anm2, mod_path)
        if not frames:
            continue

        seen.add(key.lower())
        mw = max(f.width for f in frames)
        mh = max(f.height for f in frames)
        for idx, fr in enumerate(frames):
            pad = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
            pad.paste(fr, ((mw - fr.width)//2, mh - fr.height), fr)
            pad.save(f"Content/Entities/{key}_{idx}.png")

        label = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
        manifest.append((pack_tag, cat, key, label, len(frames)))

    for png in sorted(glob.glob(f"{mod_path}/**/*.png", recursive=True)):
        low = png.lower()
        if "/gfx/" not in low:
            continue
        if not any(k in low for k in ("poop", "rainbow", "giantbook", "portrait", "/ui/", "/items/", "/costumes/")):
            continue

        base = os.path.splitext(os.path.basename(png))[0]
        clean = re.sub(r"^(familiar|costume|character|boss|monster|collectibles|trinkets|portrait|giantbook|grid)_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or len(key) < 3 or key.lower() in seen:
            continue

        try:
            im = flood_clear_bg(Image.open(png))
        except Exception:
            continue
        bbox = im.getbbox()
        if not bbox:
            continue
        crop = im.crop(bbox)
        if "poop" in low and crop.width >= 64 and crop.height >= 64:
            crop = crop.crop((0, 0, min(64, crop.width), min(64, crop.height)))
            if crop.getbbox(): crop = crop.crop(crop.getbbox())

        crop.thumbnail((260, 260), Image.NEAREST)
        crop.save(f"Content/Popups/{key}.png")
        seen.add(key.lower())
        kind = "Popup" if any(k in low for k in ("poop", "rainbow", "giantbook", "portrait", "/ui/")) else ("Costume" if "/costumes/" in low else "Item")
        label = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
        effects_manifest.append((pack_tag, kind, key, label))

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
print(f"Box 2 Done: Compiled {len(manifest)} REAL .anm2 animated units + {len(effects_manifest)} Rainbow Poop/Item popups!")
