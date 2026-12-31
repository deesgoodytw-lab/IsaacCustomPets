import glob, os, re, math
from collections import deque
from PIL import Image, ImageDraw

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

def get_views(im, is_char):
    w, h = im.size
    if is_char and w >= 128 and h >= 128 and w == h:
        cell = w // 8
        views = []
        atk_col = 3
        for cand_c in (3, 4, 5):
            if im.crop((cand_c * cell, 0, (cand_c + 1) * cell, cell)).getbbox():
                atk_col = cand_c
                break
        for idx, col in enumerate((1, 0, 2, atk_col)):
            head = im.crop((col * cell, 0, (col + 1) * cell, cell))
            if not head.getbbox():
                head = im.crop((0, 0, cell, cell))
            body_col = 1 if idx == 3 else 0
            body = im.crop((body_col * cell, cell * 2, (body_col + 1) * cell, cell * 3))
            if not body.getbbox():
                body = im.crop((0, cell * 2, cell, cell * 3))
            hb, bb = head.getbbox(), body.getbbox()
            h_im = head.crop(hb) if hb else Image.new("RGBA", (24, 24), (0,0,0,0))
            b_im = body.crop(bb) if bb else Image.new("RGBA", (20, 16), (0,0,0,0))
            views.append((h_im, b_im))
        return views

    fw, fh = w, h
    for cand in (32, 48, 64, 80, 96, 128):
        if w % cand == 0 and h % cand == 0 and (w // cand) <= 12 and (h // cand) <= 12:
            fw, fh = cand, cand
            break
    if fw == w and w > 96: fw = w // max(1, round(w / 64))
    if fh == h and h > 96: fh = h // max(1, round(h / 64))

    cols = max(1, w // fw)
    tiles = []
    for c in range(min(5, cols)):
        t = im.crop((c*fw, 0, min((c+1)*fw, w), min(fh, h)))
        if t.getbbox():
            tiles.append(t.crop(t.getbbox()))
    if not tiles:
        return None

    side_t  = tiles[1] if len(tiles) > 1 else tiles[0]
    front_t = tiles[0]
    back_t  = tiles[2] if len(tiles) > 2 else front_t
    atk_t   = tiles[3] if len(tiles) > 3 else (tiles[1] if len(tiles) > 1 else front_t)

    views = []
    for t in (side_t, front_t, back_t, atk_t):
        split_y = max(1, int(t.height * 0.58))
        views.append((t.crop((0, 0, t.width, split_y)), t.crop((0, split_y, t.width, t.height))))
    return views
def get_dominant_color(im):
    px = [p for p in im.getdata() if p[3] > 180 and not (p[0] > 235 and p[1] > 235 and p[2] > 235)]
    if not px:
        return (180, 140, 130, 255)
    px.sort(key=lambda c: c[0] + c[1] + c[2])
    return px[len(px) // 2]

def build_64frame_sheet(views):
    FW, FH = 40, 56
    sheet = Image.new("RGBA", (FW, FH * 64), (0, 0, 0, 0))
    for v_idx, (head, body) in enumerate(views):
        is_attack = (v_idx == 3)
        h_scaled = head.copy()
        h_scaled.thumbnail((28, 28), Image.NEAREST)
        b_scaled = body.copy()
        if b_scaled.width > 0 and b_scaled.height > 0:
            b_scaled.thumbnail((22, 18), Image.NEAREST)

        limb_col = get_dominant_color(body if body.getbbox() else head)
        dark_col = (max(0, limb_col[0]-35), max(0, limb_col[1]-35), max(0, limb_col[2]-35), 255)
        is_side = (v_idx in (0, 3))

        for f in range(16):
            frame = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
            draw = ImageDraw.Draw(frame)
            if f == 0: phase, bob, jump = 0.0, 0, False
            elif f == 1: phase, bob, jump = 0.8, -3, True
            else:
                phase = ((f - 2) / 14.0) * math.pi * 2.0
                bob = -1 if int(abs(math.sin(phase)) * 2) > 0 else 0
                jump = False

            stride = int(round(math.sin(phase) * 5))
            cx = FW // 2
            torso_y = 26 + bob
            hip_y = 40 + bob

            if is_side:
                arm_reach = 11 if is_attack else (stride * 2)
                draw.line([(cx + stride, torso_y + 2), (cx + arm_reach, torso_y + (5 if is_attack else 11))], fill=dark_col, width=3)
                if jump:
                    draw.line([(cx - 3, hip_y), (cx - 6, hip_y + 8)], fill=dark_col, width=4)
                    draw.line([(cx + 3, hip_y), (cx + 7, hip_y + 7)], fill=limb_col, width=4)
                else:
                    draw.line([(cx - 2, hip_y), (cx - 2 - stride, FH - 2)], fill=dark_col, width=4)
                    draw.line([(cx + 2, hip_y), (cx + 2 + stride, FH - 2)], fill=limb_col, width=4)
            else:
                step_l = max(0, stride // 2)
                step_r = max(0, -stride // 2)
                draw.line([(cx - 8, torso_y + 2), (cx - 10, torso_y + 11 - step_r)], fill=limb_col, width=3)
                draw.line([(cx + 8, torso_y + 2), (cx + 10, torso_y + 11 - step_l)], fill=limb_col, width=3)
                draw.line([(cx - 4, hip_y), (cx - 4, FH - 2 - step_l)], fill=limb_col, width=4)
                draw.line([(cx + 4, hip_y), (cx + 4, FH - 2 - step_r)], fill=dark_col, width=4)

            if b_scaled.width > 2 and b_scaled.height > 2:
                frame.paste(b_scaled, (cx - b_scaled.width // 2, torso_y), b_scaled)
            else:
                draw.rectangle([cx - 6, torso_y, cx + 6, hip_y + 1], fill=limb_col)

            head_y = max(1, torso_y - h_scaled.height + 4)
            frame.paste(h_scaled, (cx - h_scaled.width // 2, head_y), h_scaled)

            if is_side:
                front_reach = 12 if is_attack else (-stride * 2)
                draw.line([(cx - stride, torso_y + 2), (cx + front_reach, torso_y + (6 if is_attack else 11))], fill=limb_col, width=3)

            sheet.paste(frame, (0, (v_idx * 16 + f) * FH))
    return sheet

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
            bbox = im.getbbox()
            if not bbox:
                continue
            crop = im.crop(bbox)
            if "/items/" in low or "/costumes/" in low:
                fw = 32 if crop.width >= 32 else crop.width
                fh = 32 if crop.height >= 32 else crop.height
                crop = crop.crop((0, 0, fw, fh))
                crop.thumbnail((36, 36), Image.NEAREST)
                kind = "Costume" if "/costumes/" in low else "Item"
            else:
                crop.thumbnail((280, 280), Image.NEAREST)
                kind = "Popup"
            crop.save(f"Content/Popups/{key}.png")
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

        views = get_views(im, is_char)
        if not views:
            continue

        sheet = build_64frame_sheet(views)
        sheet.save(f"Content/Entities/{key}.png")
        manifest.append((pack_tag, cat, key, label, 5))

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
print(f"Box 1B Done: Rigged {len(manifest)} characters/pets + {len(effects_manifest)} items/costumes/screen popups!")
