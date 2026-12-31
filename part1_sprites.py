import glob, os, re
from PIL import Image

patterns = [
    ("Pets", "/sdcard/Android/media/com.tboi.rebirth/mods/*/resources*/gfx/familiar/*.png"),
    ("Characters", "/sdcard/Android/media/com.tboi.rebirth/mods/*/resources*/gfx/characters/costumes/*.png"),
    ("Bosses", "/sdcard/Android/media/com.tboi.rebirth/mods/*/resources*/gfx/bosses/**/*.png"),
    ("Enemies", "/sdcard/Android/media/com.tboi.rebirth/mods/*/resources*/gfx/monsters/**/*.png"),
]

seen = set()
manifest = []

for cat, pat in patterns:
    for p in sorted(glob.glob(pat, recursive=True)):
        base = os.path.splitext(os.path.basename(p))[0]
        clean = re.sub(r"^(familiar|costume|character|boss|monster)_(shooters|spawners|special|other|orbitals)?_?\d*_", "", base)
        key = "".join(w.capitalize() for w in re.split(r"[^a-zA-Z0-9]+", clean) if w)
        if not key or key[0].isdigit() or key in seen or len(key) < 3:
            continue
        seen.add(key)

        try:
            im = Image.open(p).convert("RGBA")
        except Exception:
            continue

        w, h = im.size
        fw = 64 if (w >= 64 and w % 64 == 0 and h % 64 == 0 and w <= 512) else (32 if w >= 32 else w)
        fh = 64 if (h >= 64 and w % 64 == 0 and h % 64 == 0 and h <= 512) else (32 if h >= 32 else h)

        frames = []
        cols, rows = max(1, w // fw), max(1, h // fh)
        for r in range(rows):
            for c in range(cols):
                if len(frames) >= 8:
                    break
                cell = im.crop((c*fw, r*fh, min((c+1)*fw, w), min((r+1)*fh, h)))
                bbox = cell.getbbox()
                if bbox:
                    cropped = cell.crop(bbox)
                    canvas = Image.new("RGBA", (max(44, cropped.width + 4), max(44, cropped.height + 4)), (0, 0, 0, 0))
                    canvas.paste(cropped, ((canvas.width - cropped.width)//2, (canvas.height - cropped.height)//2))
                    frames.append(canvas)
            if len(frames) >= 8:
                break

        if not frames:
            continue

        for idx, fr in enumerate(frames):
            fr.save(f"Content/Entities/{key}_{idx}.png")

        label = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
        manifest.append((cat, key, label, len(frames)))

icon = Image.new("RGBA", (32, 32), (35, 20, 55, 255))
for x in range(2, 30):
    for y in range(2, 30):
        if x in (2, 29) or y in (2, 29):
            icon.putpixel((x, y), (220, 120, 255, 255))
icon.save("Content/UI/IsaacSpawnerTablet.png")

entries_cs = ",\n            ".join(
    f'new SpriteEntry("{cat}", "{key}", "{label}", {fc})'
    for cat, key, label, fc in manifest
)

open("Content/UI/SpriteRegistry.cs", "w").write(f"""namespace IsaacCustomPets
{{
    public record SpriteEntry(string Category, string Key, string Label, int Frames);

    public static class SpriteRegistry
    {{
        public static readonly SpriteEntry[] All = new SpriteEntry[]
        {{
            {entries_cs}
        }};
    }}
}}
""")
print(f"Box 1 Done: Packed {len(manifest)} multi-frame sprites!")
