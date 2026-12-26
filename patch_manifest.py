path = "android/app/src/main/AndroidManifest.xml"
with open(path, "r", encoding="utf-8") as f:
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
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"Added {len(missing)} Android permissions")
else:
    print("All Android permissions already present")
