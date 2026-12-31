import struct, zlib, hashlib, json

mods_dir = "/sdcard/tML Pocket Launcher/userdata/Mods"

def wstr(buf, s):
    b = s.encode("utf-8")
    n = len(b)
    while True:
        byte = n & 0x7f
        n >>= 7
        buf.append(byte | 0x80 if n else byte)
        if not n: break
    buf.extend(b)

def read_tmod(path):
    with open(path, "rb") as f:
        f.read(4)
        vlen = struct.unpack("<B", f.read(1))[0]
        tml_ver = f.read(vlen).decode("utf-8", errors="ignore")
        f.read(20 + 256 + 4)
        def rstr():
            n = 0; s = 0
            while True:
                b = f.read(1)[0]
                n |= (b & 0x7f) << s
                if not (b & 0x80): break
                s += 7
            return f.read(n).decode("utf-8", errors="ignore")
        mname, mver = rstr(), rstr()
        cnt = struct.unpack("<i", f.read(4))[0]
        meta = [(rstr(), *struct.unpack("<ii", f.read(8))) for _ in range(cnt)]
        files = []
        for fn, ul, cl in meta:
            raw = f.read(cl)
            if ul != cl: raw = zlib.decompress(raw, -15)
            files.append((fn, raw))
        return tml_ver, mname, mver, files

tml_ver, mname, mver, files = read_tmod(f"{mods_dir}/IsaacCustomPets.tmod")

tablet_data = next(data for fn, data in files if fn == "Content/UI/IsaacSpawnerTablet.rawimg")
if not any(fn == "IsaacSpawnerTablet.rawimg" for fn, _ in files):
    files.append(("IsaacSpawnerTablet.rawimg", tablet_data))

body = bytearray()
wstr(body, mname); wstr(body, mver)
body.extend(struct.pack("<i", len(files)))
blobs = []
for fn, data in files:
    comp = zlib.compress(data, 6)[2:-4]
    if len(comp) >= len(data): comp = data
    wstr(body, fn)
    body.extend(struct.pack("<ii", len(data), len(comp)))
    blobs.append(comp)
for b in blobs: body.extend(b)

sha1 = hashlib.sha1(body).digest()
hdr = bytearray(b"TMOD")
vb = tml_ver.encode("utf-8")
hdr.append(len(vb)); hdr.extend(vb); hdr.extend(sha1); hdr.extend(b"\x00" * 256); hdr.extend(struct.pack("<I", len(body)))

with open(f"{mods_dir}/IsaacCustomPets.tmod", "wb") as out:
    out.write(hdr); out.write(body)

# Re-enable IsaacCustomPets in enabled.json
en_path = f"{mods_dir}/enabled.json"
enabled = json.load(open(en_path))
if "IsaacCustomPets" not in enabled:
    enabled.append("IsaacCustomPets")
json.dump(enabled, open(en_path, "w"), indent=2)
print("Added root IsaacSpawnerTablet.rawimg & re-enabled IsaacCustomPets!")
