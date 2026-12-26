import os, glob, math, struct, wave
from PIL import Image, ImageDraw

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
    print(f"Added {len(missing)} Android permissions")
else:
    print("All Android permissions already present")

# 2. Register Meezan home-screen widget receiver inside <application>
widget_receiver = """
        <receiver
            android:name=".MeezanWidgetProvider"
            android:exported="true"
            android:label="Meezan Prayer Times">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/meezan_widget_info" />
        </receiver>
    </application>"""

if "MeezanWidgetProvider" not in xml and "</application>" in xml:
    xml = xml.replace("</application>", widget_receiver, 1)
    print("Registered MeezanWidgetProvider in AndroidManifest.xml")

with open(manifest_path, "w", encoding="utf-8") as f:
    f.write(xml)

# 3. Replace default Capacitor icons & splash screens with Meezan icon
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

# 4. Set adaptive icon background to #0F172A
bg_xml = "android/app/src/main/res/values/ic_launcher_background.xml"
os.makedirs(os.path.dirname(bg_xml), exist_ok=True)
with open(bg_xml, "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#0F172A</color>\n</resources>\n')
print("Updated ic_launcher_background.xml")

# 5. Create crisp monochrome white status-bar icon (ic_stat_meezan.png)
drawable_dir = "android/app/src/main/res/drawable"
os.makedirs(drawable_dir, exist_ok=True)
stat_img = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
draw = ImageDraw.Draw(stat_img)
draw.ellipse((14, 14, 82, 82), fill=(255, 255, 255, 255))
draw.ellipse((30, 8, 92, 70), fill=(0, 0, 0, 0))
stat_img.save(os.path.join(drawable_dir, "ic_stat_meezan.png"), "PNG")
print("Created drawable/ic_stat_meezan.png")

# 6. Generate 5 clean offline WAV ringtones in res/raw/
raw_dir = "android/app/src/main/res/raw"
os.makedirs(raw_dir, exist_ok=True)

def write_tone_wav(filename, notes, note_dur=0.55, gap=0.06, harmonic=0.28, sample_rate=22050):
    samples = []
    for freq in notes:
        n_samples = int(sample_rate * note_dur)
        for i in range(n_samples):
            t = i / sample_rate
            attack = min(1.0, t / 0.03)
            decay = math.exp(-3.0 * t / note_dur)
            env = attack * decay
            val = (
                math.sin(2.0 * math.pi * freq * t)
                + harmonic * math.sin(2.0 * math.pi * freq * 2.0 * t)
                + (harmonic * 0.4) * math.sin(2.0 * math.pi * freq * 3.0 * t)
            )
            samples.append(max(-1.0, min(1.0, val * env * 0.55)))
        samples.extend([0.0] * int(sample_rate * gap))
    out_path = os.path.join(raw_dir, filename)
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = b"".join(struct.pack("<h", int(s * 32767)) for s in samples)
        wf.writeframes(frames)

write_tone_wav("meezan_makkah.wav",  [392.00, 493.88, 587.33, 493.88, 392.00], note_dur=0.62, gap=0.08)
write_tone_wav("meezan_madinah.wav", [349.23, 440.00, 523.25, 440.00], note_dur=0.65, gap=0.09)
write_tone_wav("meezan_alaqsa.wav",  [329.63, 392.00, 493.88, 392.00], note_dur=0.70, gap=0.08)
write_tone_wav("meezan_chime.wav",   [523.25, 659.25, 783.99], note_dur=0.52, gap=0.05, harmonic=0.18)
write_tone_wav("meezan_beep.wav",    [660.00, 660.00], note_dur=0.22, gap=0.14, harmonic=0.08)
print("Generated 5 offline WAV ringtones in res/raw/")

# 7. Add native Android Home-Screen Widget (pure Java, zero extra deps)
with open(os.path.join(drawable_dir, "widget_bg.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="#0F172A" />
    <corners android:radius="20dp" />
    <stroke android:width="1dp" android:color="#33FBBF24" />
</shape>
""")

layout_dir = "android/app/src/main/res/layout"
os.makedirs(layout_dir, exist_ok=True)
with open(os.path.join(layout_dir, "meezan_widget.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:id="@+id/meezan_widget_root"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="@drawable/widget_bg"
    android:orientation="vertical"
    android:gravity="center_vertical"
    android:padding="14dp">

    <TextView
        android:id="@+id/widget_title"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:text="MEEZAN"
        android:textColor="#FBBF24"
        android:textSize="11sp"
        android:textStyle="bold"
        android:letterSpacing="0.08" />

    <TextView
        android:id="@+id/widget_time"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="2dp"
        android:text="Prayer &amp; Qibla"
        android:textColor="#FFFFFF"
        android:textSize="17sp"
        android:textStyle="bold" />

    <TextView
        android:id="@+id/widget_sub"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="2dp"
        android:text="Tap to view today's prayers"
        android:textColor="#CBD5E1"
        android:textSize="11sp" />
</LinearLayout>
""")

xml_dir = "android/app/src/main/res/xml"
os.makedirs(xml_dir, exist_ok=True)
with open(os.path.join(xml_dir, "meezan_widget_info.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:minWidth="180dp"
    android:minHeight="60dp"
    android:updatePeriodMillis="1800000"
    android:initialLayout="@layout/meezan_widget"
    android:resizeMode="horizontal|vertical"
    android:widgetCategory="home_screen" />
""")

java_dir = "android/app/src/main/java/com/meezan/app"
os.makedirs(java_dir, exist_ok=True)
with open(os.path.join(java_dir, "MeezanWidgetProvider.java"), "w", encoding="utf-8") as f:
    f.write("""package com.meezan.app;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

public class MeezanWidgetProvider extends AppWidgetProvider {
    @Override
    public void onUpdate(Context context, AppWidgetManager appWidgetManager, int[] appWidgetIds) {
        SimpleDateFormat dateFmt = new SimpleDateFormat("EEE, d MMM", Locale.getDefault());
        String today = dateFmt.format(new Date());

        for (int appWidgetId : appWidgetIds) {
            RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.meezan_widget);
            views.setTextViewText(R.id.widget_title, "MEEZAN  \\u2022  " + today.toUpperCase(Locale.getDefault()));
            views.setTextViewText(R.id.widget_time, "Prayer & Qibla");
            views.setTextViewText(R.id.widget_sub, "Tap to open today's times");

            Intent intent = new Intent(context, MainActivity.class);
            intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            PendingIntent pendingIntent = PendingIntent.getActivity(
                context,
                0,
                intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
            );
            views.setOnClickPendingIntent(R.id.meezan_widget_root, pendingIntent);
            appWidgetManager.updateAppWidget(appWidgetId, views);
        }
    }
}
""")
print("Created native Android home-screen widget (MeezanWidgetProvider.java)")
