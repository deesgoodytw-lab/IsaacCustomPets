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
    candidates = [
        os.path.join(mod_path, "resources", rel_clean),
        os.path.join(mod_path, "resources-dlc3", rel_clean),
        os.path.join(mod_path, rel_clean),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    # Case-insensitive fallback inside mod_path
    target_name = os.path.basename(rel_clean).lower()
    for root, _, files in os.walk(mod_path):
        for f in files:
            if f.lower() == target_name:
                return os.path.join(root, f)
    return None

def render_anm2_frames(anm2_path, mod_path):
    try:
        tree = ET.parse(anm2_path)
        root = tree.getroot()
    except Exception:
        return []

    sheets = {}
    for ss in root.findall(".//Spritesheet"):
        sid = ss.attrib.get("Id", "0")
        spath = ss.attrib.get("Path", "")
        resolved = resolve_spritesheet(mod_path, spath)
        if resolved:
            try:
                sheets[sid] = flood_clear_bg(Image.open(resolved))
            except Exception:
                pass
    if not sheets:
        return []

    layer_to_sheet = {}
    for lyr in root.findall(".//Layer"):
        lid = lyr.attrib.get("Id", "0")
        sid = lyr.attrib.get("SpritesheetId", "0")
        if sid in sheets:
            layer_to_sheet[lid] = sheets[sid]

    anims = root.findall(".//Animation")
    if not anims:
        return []

    # Prefer side-walk / float / idle animations first, then attack animations
    preferred = ["WalkRight", "WalkLeft", "Float", "Idle", "WalkDown", "Appear", "Attack", "Shoot"]
    chosen_anims = []
    for p in preferred:
        for a in anims:
            if p.lower() in a.attrib.get("Name", "").lower() and a not in chosen_anims:
                chosen_anims.append(a)
                break
        if len(chosen_anims) >= 2:
            break
    if not chosen_anims:
        chosen_anims = [anims[0]]

    rendered_frames = []
    for anim in chosen_anims:
        layer_anims = anim.findall(".//LayerAnimation")
        if not layer_anims:
            continue
        max_len = int(anim.attrib.get("FrameNum", "1"))
        step = max(1, max_len // 4)
        sample_ticks = [0, step, step * 2, step * 3]

        for tick in sample_ticks:
            if len(rendered_frames) >= 6:
                break
            canvas = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
            cx, cy = 90, 110
            drew_any = False

            for la in layer_anims:
                lid = la.attrib.get("LayerId", "0")
                if lid not in layer_to_sheet or la.attrib.get("Visible", "true").lower() == "false":
                    continue
                sheet = layer_to_sheet[lid]

                # Walk frames to find active keyframe at `tick`
                cur_t = 0
                active_kf = None
                for kf in la.findall("Frame"):
                    dur = int(kf.attrib.get("Delay", "1"))
                    if cur_t <= tick < cur_t + dur:
                        active_kf = kf
                        break
                    cur_t += dur
                    active_kf = kf
                if active_kf is None or active_kf.attrib.get("Visible", "true").lower() == "false":
                    continue

                w = int(float(active_kf.attrib.get("Width", "0")))
                h = int(float(active_kf.attrib.get("Height", "0")))
                if w <= 0 or h <= 0:
                    continue
                xc = int(float(active_kf.attrib.get("XCrop", "0")))
                yc = int(float(active_kf.attrib.get("YCrop", "0")))
                xp = float(active_kf.attrib.get("XPosition", "0"))
                yp = float(active_kf.attrib.get("YPosition", "0"))
                xpiv = float(active_kf.attrib.get("XPivot", "0"))
                ypiv = float(active_kf.attrib.get("YPivot", "0"))
                xs = float(active_kf.attrib.get("XScale", "100")) / 100.0
                ys = float(active_kf.attrib.get("YScale", "100")) / 100.0
                rot = -float(active_kf.attrib.get("Rotation", "0"))

                part = sheet.crop((xc, yc, min(sheet.width, xc + w), min(sheet.height, yc + h)))
                nw, nh = max(1, int(abs(w * xs))), max(1, int(abs(h * ys)))
                if xs < 0: part = part.transpose(Image.FLIP_LEFT_RIGHT)
                if ys < 0: part = part.transpose(Image.FLIP_TOP_BOTTOM)
                part = part.resize((nw, nh), Image.NEAREST)
                if abs(rot) > 0.5:
                    part = part.rotate(rot, resample=Image.NEAREST, expand=True)

                px_pos = int(cx + xp - xpiv * abs(xs))
                py_pos = int(cy + yp - ypiv * abs(ys))
                canvas.paste(part, (px_pos, py_pos), part)
                drew_any = True

            if drew_any and canvas.getbbox():
                cropped = canvas.crop(canvas.getbbox())
                if cropped.width >= 20 and cropped.height >= 20:
                    if cropped.width > 88 or cropped.height > 88:
                        cropped.thumbnail((88, 88), Image.NEAREST)
                    rendered_frames.append(cropped)

    return rendered_frames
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

    # 1. Parse real .anm2 animations for characters, familiars, enemies, bosses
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
        # Normalize frame canvas sizes so all frames share the same center anchor
        mw = max(f.width for f in frames)
        mh = max(f.height for f in frames)
        for idx, fr in enumerate(frames):
            pad = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
            pad.paste(fr, ((mw - fr.width)//2, mh - fr.height), fr)
            pad.save(f"Content/Entities/{key}_{idx}.png")

        label = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
        manifest.append((pack_tag, cat, key, label, len(frames)))

    # 2. Keep existing items / costumes / popups for the Effects tab
    for png in sorted(glob.glob(f"{mod_path}/**/*.png", recursive=True)):
        low = png.lower()
        if not ("/items/" in low or "/costumes/" in low or "/ui/" in low or "giantbook" in low or "portrait" in low):
            continue
        base = os.path.splitext(os.path.basename(png))[0]
        clean = re.sub(r"^(familiar|costume|character|boss|monster|collectibles|trinkets|portrait|giantbook)_(shooters|spawners|special|other|orbitals)?_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if os.path.exists(f"Content/Popups/{key}.png") and key.lower() not in seen:
            seen.add(key.lower())
            kind = "Popup" if ("/ui/" in low or "giantbook" in low or "portrait" in low) else ("Costume" if "/costumes/" in low else "Item")
            label = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
            effects_manifest.append((pack_tag, kind, key, label))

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
print(f"Box 2 Done: Compiled {len(manifest)} REAL .anm2 animated characters/pets/bosses!")
