import os, re

valid_entities = {os.path.splitext(f)[0] for f in os.listdir("Content/Entities") if f.endswith(".png")}
txt = open("Content/UI/SpriteRegistry.cs").read()

new_lines = []
for line in txt.splitlines():
    if "new SpriteEntry(" in line:
        m = re.search(r'new SpriteEntry\("[^"]+",\s*"[^"]+",\s*"([^"]+)"', line)
        if m and m.group(1) not in valid_entities:
            continue
    new_lines.append(line)

open("Content/UI/SpriteRegistry.cs", "w").write("\n".join(new_lines) + "\n")
print("Updated SpriteRegistry.cs with", len(valid_entities), "clean sprites!")
