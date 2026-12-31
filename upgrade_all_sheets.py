txt = open("build_real_anims.py").read()

helper_code = """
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
"""

txt = txt.replace("seen = set()", helper_code + "\nseen = set()")

old_png_block = """                    elif any(k in low_root or k in low_name for k in ("poop", "rainbow", "giantbook", "portrait", "/ui", "/items", "/costumes")):"""

new_png_block = """                    elif any(f in low_root for f in ("familiar", "boss", "monster")) and "portrait" not in low_name:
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
                        manifest.append((pack_tag, cat, cand_key, re.sub(r"([a-z])([A-Z])", r"\\1 \\2", cand_key), len(frames)))

                    elif any(k in low_root or k in low_name for k in ("poop", "rainbow", "giantbook", "portrait", "/ui", "/items", "/costumes")):"""

assert old_png_block in txt, "Pattern not found"
open("build_real_anims.py", "w").write(txt.replace(old_png_block, new_png_block))
print("Upgraded build_real_anims.py to include ALL texture pack PNG sheets + .anm2 animations!")
