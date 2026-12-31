import os, re
from PIL import Image

kept = 0
removed = 0
for fn in sorted(os.listdir("Content/Entities")):
    if not fn.endswith(".png"):
        continue
    path = os.path.join("Content/Entities", fn)
    im = Image.open(path).convert("RGBA")
    bbox = im.getbbox()
    if not bbox:
        os.remove(path); removed += 1; continue
    crop = im.crop(bbox)
    # Remove tiny particle/UI icons (<26px) or solid featureless squares
    opaque = [p for p in crop.getdata() if p[3] > 120]
    unique_cols = len(set((p[0]//16, p[1]//16, p[2]//16) for p in opaque))
    if crop.width < 26 or crop.height < 26 or unique_cols < 4:
        os.remove(path)
        removed += 1
    else:
        crop.save(path)
        kept += 1

print(f"Kept {kept} clean detailed sprites, removed {removed} tiny/square junk icons!")
