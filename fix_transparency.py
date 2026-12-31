import os
from PIL import Image

fixed = 0
for fn in os.listdir("Content/Entities"):
    if not fn.endswith(".png"):
        continue
    path = os.path.join("Content/Entities", fn)
    im = Image.open(path).convert("RGBA")
    pixels = im.load()
    w, h = im.size
    opaque = 0
    white = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a > 200:
                opaque += 1
                if r > 240 and g > 240 and b > 240:
                    white += 1
    if opaque > 0 and (white / opaque) > 0.20:
        for y in range(h):
            for x in range(w):
                r, g, b, a = pixels[x, y]
                if r > 240 and g > 240 and b > 240:
                    pixels[x, y] = (0, 0, 0, 0)
        im.save(path)
        fixed += 1

print(f"Removed white backgrounds from {fixed} sprites!")
