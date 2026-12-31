import struct, zlib, hashlib

mods_dir = "/sdcard/tML Pocket Launcher/userdata/Mods"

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

cm_ver, _, _, cm_files = read_tmod(f"{mods_dir}/CrewMaster.tmod")
cm_info = next(data for fn, data in cm_files if fn == "Info")
patched_info = cm_info.replace(b"Crew Master", b"Isaac Custom Pets").replace(b"CrewMaster", b"IsaacCustomPets")

_, mname, mver, icp_files = read_tmod("/sdcard/E/IsaacCustomPets.tmod")
seen = set()
clean_files = []
for fn, data in icp_files:
    if fn in seen:
        continue
    seen.add(fn)
    clean_files.append((fn, patched_info if fn == "Info" else data))

def wstr(buf, s):
    b = s.encode("utf-8"); n = len(b)
    while True:
        byte = n & 0x7f; n >>= 7
        buf.append(byte | 0x80 if n else byte)
        if not n: break
    buf.extend(b)

body = bytearray()
wstr(body, mname); wstr(body, mver)
body.extend(struct.pack("<i", len(clean_files)))
blobs = []
for fn, data in clean_files:
    comp = zlib.compress(data, 6)[2:-4]
    if len(comp) >= len(data): comp = data
    wstr(body, fn)
    body.extend(struct.pack("<ii", len(data), len(comp)))
    blobs.append(comp)
for b in blobs: body.extend(b)

sha1 = hashlib.sha1(body).digest()
hdr = bytearray(b"TMOD")
vb = cm_ver.encode("utf-8")
hdr.append(len(vb)); hdr.extend(vb); hdr.extend(sha1); hdr.extend(b"\x00" * 256); hdr.extend(struct.pack("<I", len(body)))

out_path = f"{mods_dir}/IsaacCustomPets.tmod"
with open(out_path, "wb") as out:
    out.write(hdr); out.write(body)
print("Restored & Fixed! Total files:", len(clean_files))
