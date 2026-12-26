import os, glob
from PIL import Image

# 1. Add required Android permissions to AndroidManifest.xml
manifest_path = "android/app/src/main/AndroidManifest.xml"
with open(manifest_path, "r", encoding="utf-8") as f:
    xml = f.read()

perms = [
    '<uses-permission android:name="android.permission.INTERNET" />',
    '<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />',
    '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />',
    '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />',
    '<uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" />',
    '<uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />',
    '<uses-permission android:name="android.permission.VIBRATE" />',
    '<uses-permission android:name="android.permission.WAKE_LOCK" />',
]

missing = [p for p in perms if p.split('"')[1] not in xml]
if missing:
    block = "\n    ".join(missing) + "\n\n    <application"
    xml = xml.replace("<application", block, 1)
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"Added {len(missing)} Android permissions")
else:
    print("All Android permissions already present")

# 2. Replace default Capacitor icons & splash screens with Meezan icon
src_icon = "www/icon-512.png"
if not os.path.exists(src_icon):
    raise FileNotFoundError(f"Missing {src_icon}")

icon = Image.open(src_icon).convert("RGBA")
bg_color = (15, 23, 42, 255)  # #0F172A Meezan midnight slate

icon_count = 0
for p in sorted(glob.glob("android/app/src/main/res/mipmap-*/ic_launcher*.png")):
    with Image.open(p) as cur:
        size = cur.size
    if "foreground" in os.path.basename(p):
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        inner = max(1, int(size[0] * 0.62))
        resized = icon.resize((inner, inner), Image.LANCZOS)
        canvas.paste(resized, ((size[0] - inner) // 2, (size[1] - inner) // 2), resized)
        canvas.save(p, "PNG")
    else:
        icon.resize(size, Image.LANCZOS).save(p, "PNG")
    icon_count += 1
print(f"Updated {icon_count} launcher icons")

splash_count = 0
for p in sorted(glob.glob("android/app/src/main/res/drawable*/splash.png")):
    with Image.open(p) as cur:
        w, h = cur.size
    canvas = Image.new("RGBA", (w, h), bg_color)
    logo_size = max(1, int(min(w, h) * 0.34))
    resized = icon.resize((logo_size, logo_size), Image.LANCZOS)
    canvas.paste(resized, ((w - logo_size) // 2, (h - logo_size) // 2), resized)
    canvas.convert("RGB").save(p, "PNG")
    splash_count += 1
print(f"Updated {splash_count} splash screens")

# 3. Set adaptive icon background to #0F172A
bg_xml = "android/app/src/main/res/values/ic_launcher_background.xml"
if os.path.exists(bg_xml):
    with open(bg_xml, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#0F172A</color>\n</resources>\n')
    print("Updated ic_launcher_background.xml")
