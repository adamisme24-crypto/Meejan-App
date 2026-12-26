```python
import os, glob, subprocess, sys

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

# 2. Ensure Pillow is installed (handles Ubuntu 24.04 PEP 668 externally-managed-environment)
try:
    from PIL import Image
except ImportError:
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--break-system-packages", "-q", "Pillow"])
    except subprocess.CalledProcessError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "Pillow"])
    from PIL import Image

# 3. Replace default Capacitor icons & blank splash screens with Meezan logo
src_icon = "www/icon-512.png"
if os.path.exists(src_icon):
    icon = Image.open(src_icon).convert("RGBA")
    bg_color = (15, 23, 42, 255)  # #0f172a Meezan midnight slate

    count_icons = 0
    for p in glob.glob("android/app/src/main/res/mipmap-*/ic_launcher*.png"):
        size = Image.open(p).size
        if "foreground" in os.path.basename(p):
            canvas = Image.new("RGBA", size, (0, 0, 0, 0))
            inner = max(1, int(size[0] * 0.62))
            resized = icon.resize((inner, inner), Image.LANCZOS)
            canvas.paste(resized, ((size[0] - inner) // 2, (size[1] - inner) // 2), resized)
            canvas.save(p, "PNG")
        else:
            icon.resize(size, Image.LANCZOS).save(p, "PNG")
        count_icons += 1
    print(f"Replaced {count_icons} launcher icons with Meezan icon")

    count_splash = 0
    for p in glob.glob("android/app/src/main/res/drawable*/splash.png"):
        w, h = Image.open(p).size
        canvas = Image.new("RGBA", (w, h), bg_color)
        logo_size = max(1, int(min(w, h) * 0.34))
        resized = icon.resize((logo_size, logo_size), Image.LANCZOS)
        canvas.paste(resized, ((w - logo_size) // 2, (h - logo_size) // 2), resized)
        canvas.convert("RGB").save(p, "PNG")
        count_splash += 1
    print(f"Replaced {count_splash} splash screens with Meezan logo")

    bg_xml = "android/app/src/main/res/values/ic_launcher_background.xml"
    if os.path.exists(bg_xml):
        with open(bg_xml, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#0F172A</color>\n</resources>\n')
        print("Updated ic_launcher_background.xml to #0F172A")
else:
    print("WARNING: www/icon-512.png not found")
```
