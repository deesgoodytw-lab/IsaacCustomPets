import os, struct, zlib, hashlib
from PIL import Image

mod_name = "IsaacCustomPets"
mod_ver = "1.0"
tml_ver = "2026.10.3.1"

files = []

# 1. Add compiled DLL
dll_path = "bin/Release/net8.0/IsaacCustomPets.dll"
with open(dll_path, "rb") as f:
    files.append(("IsaacCustomPets.dll", f.read()))

# 2. Add Info metadata (tModLoader binary format)
def wstr(buf, s):
    b = s.encode("utf-8")
    n = len(b)
    while True:
        byte = n & 0x7f
        n >>= 7
        if n:
            buf.append(byte | 0x80)
        else:
            buf.append(byte)
            break
    buf.extend(b)

info = bytearray()
info.append(1); wstr(info, "author"); wstr(info, "DeesGoody")
info.append(1); wstr(info, "version"); wstr(info, mod_ver)
info.append(1); wstr(info, "displayName"); wstr(info, "Isaac Custom Pets Pack")
info.append(1); wstr(info, "description"); wstr(info, "Isaac Spawner Menu with Search, Named Loadouts, Pose Picker, and No-Touch Pet Spacing")
info.append(0)
files.append(("Info", bytes(info)))

# 3. Convert all Content/**/*.png into tModLoader .rawimg format
for root, _, fnames in os.walk("Content"):
    for fn in sorted(fnames):
        if fn.endswith(".png"):
            full = os.path.join(root, fn)
            rel = full[:-4] + ".rawimg"
            im = Image.open(full).convert("RGBA")
            w, h = im.size
            raw_img = struct.pack("<iii", 1, w, h) + im.tobytes()
            files.append((rel, raw_img))

# 4. Pack binary .tmod archive
body = bytearray()
wstr(body, mod_name)
wstr(body, mod_ver)
body.extend(struct.pack("<i", len(files)))

compressed_blobs = []
for rel, data in files:
    comp = zlib.compress(data, 6)[2:-4] # raw deflate
    if len(comp) >= len(data):
        comp = data
    wstr(body, rel)
    body.extend(struct.pack("<ii", len(data), len(comp)))
    compressed_blobs.append(comp)

for comp in compressed_blobs:
    body.extend(comp)

sha1 = hashlib.sha1(body).digest()
sig = b"\x00" * 256

header = bytearray(b"TMOD")
ver_b = tml_ver.encode("utf-8")
header.append(len(ver_b))
header.extend(ver_b)
header.extend(sha1)
header.extend(sig)
header.extend(struct.pack("<I", len(body)))

with open("IsaacCustomPets.tmod", "wb") as out:
    out.write(header)
    out.write(body)

print(f"Packed IsaacCustomPets.tmod cleanly ({len(files)} files, {os.path.getsize('IsaacCustomPets.tmod')} bytes)!")
