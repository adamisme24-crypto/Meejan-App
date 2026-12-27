import os, glob
from PIL import Image, ImageDraw, ImageFont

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

# 2b. Lock MainActivity to portrait orientation (no auto-rotate when tilting phone)
import re as _re
if "android:screenOrientation=" in xml:
    xml = _re.sub(r'android:screenOrientation="[^"]*"', 'android:screenOrientation="portrait"', xml)
    print("Updated android:screenOrientation to portrait")
else:
    xml_new, n = _re.subn(
        r'(<activity\b[^>]*MainActivity[^>]*)(>)',
        r'\1 android:screenOrientation="portrait"\2',
        xml,
        count=1
    )
    if n == 0:
        xml_new, n = _re.subn(r'(<activity\b)', r'\1 android:screenOrientation="portrait"', xml, count=1)
    xml = xml_new
    print(f"Locked MainActivity to portrait (count={n})")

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

# Ensure Android package installer & virus scanner never read leftover Capacitor blue-X vector icons
for vec_xml in glob.glob("android/app/src/main/res/drawable*/ic_launcher_foreground.xml"):
    os.remove(vec_xml)
    print(f"Removed default vector: {vec_xml}")

anydpi_dir = "android/app/src/main/res/mipmap-anydpi-v26"
os.makedirs(anydpi_dir, exist_ok=True)
adaptive_xml = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@mipmap/ic_launcher_foreground" />
</adaptive-icon>
'''
for fn in ("ic_launcher.xml", "ic_launcher_round.xml"):
    with open(os.path.join(anydpi_dir, fn), "w", encoding="utf-8") as f:
        f.write(adaptive_xml)
print("Updated mipmap-anydpi-v26 adaptive icon XMLs")

# 5. Create crisp monochrome white status-bar icon (ic_stat_meezan.png)
drawable_dir = "android/app/src/main/res/drawable"
os.makedirs(drawable_dir, exist_ok=True)
stat_img = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
draw = ImageDraw.Draw(stat_img)
draw.ellipse((14, 14, 82, 82), fill=(255, 255, 255, 255))
draw.ellipse((30, 8, 92, 70), fill=(0, 0, 0, 0))
stat_img.save(os.path.join(drawable_dir, "ic_stat_meezan.png"), "PNG")
print("Created drawable/ic_stat_meezan.png")

# 6. Bundled WAV ringtones removed (users now use Android system sound or custom MP3/MP4)

# 7. Native Android Home-Screen Widget with LIVE prayer times & countdown
with open(os.path.join(drawable_dir, "widget_bg.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="#0F172A" />
    <corners android:radius="22dp" />
    <stroke android:width="1dp" android:color="#40FBBF24" />
</shape>
""")

with open(os.path.join(drawable_dir, "widget_pill.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="#26FBBF24" />
    <corners android:radius="12dp" />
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
    android:paddingLeft="14dp"
    android:paddingRight="14dp"
    android:paddingTop="8dp"
    android:paddingBottom="9dp">

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:orientation="horizontal"
        android:gravity="center_vertical">

        <TextView
            android:id="@+id/widget_brand"
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:layout_weight="1"
            android:text="MEEZAN"
            android:textColor="#FBBF24"
            android:textSize="10sp"
            android:textStyle="bold"
            android:letterSpacing="0.1" />

        <TextView
            android:id="@+id/widget_date"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:text="SAT, 26 DEC"
            android:textColor="#94A3B8"
            android:textSize="10sp"
            android:textStyle="bold" />
    </LinearLayout>

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:orientation="horizontal"
        android:gravity="center_vertical"
        android:layout_marginTop="2dp">

        <TextView
            android:id="@+id/widget_next_name"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:text="Isha"
            android:textColor="#FFFFFF"
            android:textSize="17sp"
            android:textStyle="bold" />

        <TextView
            android:id="@+id/widget_next_time"
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:layout_weight="1"
            android:layout_marginLeft="8dp"
            android:text="6:39 PM"
            android:textColor="#FBBF24"
            android:textSize="17sp"
            android:textStyle="bold" />

        <TextView
            android:id="@+id/widget_countdown"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:background="@drawable/widget_pill"
            android:paddingLeft="8dp"
            android:paddingRight="8dp"
            android:paddingTop="3dp"
            android:paddingBottom="3dp"
            android:text="in 1h 12m"
            android:textColor="#FCD34D"
            android:textSize="10sp"
            android:textStyle="bold" />
    </LinearLayout>

    <TextView
        android:id="@+id/widget_strip"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="4dp"
        android:includeFontPadding="false"
        android:text="F 5:17  •  D 12:00  •  A 3:42  •  M 5:20  •  I 6:39"
        android:textColor="#CBD5E1"
        android:textSize="9.5sp"
        android:singleLine="true"
        android:ellipsize="end" />
</LinearLayout>
""")

xml_dir = "android/app/src/main/res/xml"
os.makedirs(xml_dir, exist_ok=True)
# Generate crisp widget picker preview image (drawable/widget_preview.png)
pw, ph = 720, 236
pimg = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
pd = ImageDraw.Draw(pimg)
pd.rounded_rectangle((4, 4, pw - 5, ph - 5), radius=44, fill=(15, 23, 42, 255), outline=(251, 191, 36, 95), width=3)

def load_font(sz, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, sz)
    return ImageFont.load_default()

f_small = load_font(24, True)
f_hero = load_font(46, True)
f_pill = load_font(24, True)
f_strip = load_font(23, False)

pd.text((38, 28), "MEEZAN", fill=(251, 191, 36, 255), font=f_small)
pd.text((pw - 210, 28), "SAT, 26 DEC", fill=(148, 163, 184, 255), font=f_small)
pd.text((38, 82), "Fajr", fill=(255, 255, 255, 255), font=f_hero)
pd.text((150, 82), "5:18 AM", fill=(251, 191, 36, 255), font=f_hero)
pd.rounded_rectangle((pw - 208, 88, pw - 38, 140), radius=26, fill=(251, 191, 36, 48))
pd.text((pw - 186, 100), "in 9h 14m", fill=(252, 211, 77, 255), font=f_pill)
pd.text((38, 174), "F 5:18  •  D 11:59  •  A 3:43  •  M 5:19  •  I 6:39", fill=(203, 213, 225, 255), font=f_strip)
pimg.save(os.path.join(drawable_dir, "widget_preview.png"), "PNG")
print("Created drawable/widget_preview.png")

with open(os.path.join(xml_dir, "meezan_widget_info.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:minWidth="240dp"
    android:minHeight="84dp"
    android:updatePeriodMillis="1800000"
    android:initialLayout="@layout/meezan_widget"
    android:previewLayout="@layout/meezan_widget"
    android:previewImage="@drawable/widget_preview"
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
import java.util.Calendar;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;

public class MeezanWidgetProvider extends AppWidgetProvider {

    private static double toRad(double d) { return d * Math.PI / 180.0; }
    private static double toDeg(double r) { return r * 180.0 / Math.PI; }

    private static double fixAngle(double a) {
        a = a - 360.0 * Math.floor(a / 360.0);
        return a < 0 ? a + 360.0 : a;
    }

    private static double fixHour(double h) {
        h = h - 24.0 * Math.floor(h / 24.0);
        return h < 0 ? h + 24.0 : h;
    }

    // Computes Karachi/Hanafi solar prayer times (hours in local time)
    private static double[] computeTimes(int year, int month, int day, double lat, double lon, double tz) {
        if (month <= 2) { year -= 1; month += 12; }
        double A = Math.floor(year / 100.0);
        double B = 2.0 - A + Math.floor(A / 4.0);
        double jd = Math.floor(365.25 * (year + 4716)) + Math.floor(30.6001 * (month + 1)) + day + B - 1524.5;
        double d = jd - 2451545.0;

        double g = fixAngle(357.529 + 0.98560028 * d);
        double q = fixAngle(280.459 + 0.98564736 * d);
        double L = fixAngle(q + 1.915 * Math.sin(toRad(g)) + 0.020 * Math.sin(toRad(2.0 * g)));
        double e = 23.439 - 0.00000036 * d;
        double ra = toDeg(Math.atan2(Math.cos(toRad(e)) * Math.sin(toRad(L)), Math.cos(toRad(L)))) / 15.0;
        ra = fixHour(ra);
        double decl = toDeg(Math.asin(Math.sin(toRad(e)) * Math.sin(toRad(L))));
        double eqt = q / 15.0 - ra;

        double noon = fixHour(12.0 + tz - lon / 15.0 - eqt);

        double fajr = sunAngleTime(noon, lat, decl, 18.0, true);
        double sunset = sunAngleTime(noon, lat, decl, 0.833, false);
        double asr = asrTime(noon, lat, decl, 2.0); // Hanafi shadow factor = 2
        double isha = sunAngleTime(noon, lat, decl, 18.0, false);

        return new double[] { fajr, noon, asr, sunset, isha };
    }

    private static double sunAngleTime(double noon, double lat, double decl, double angle, boolean ccw) {
        double num = -Math.sin(toRad(angle)) - Math.sin(toRad(lat)) * Math.sin(toRad(decl));
        double den = Math.cos(toRad(lat)) * Math.cos(toRad(decl));
        double cosH = Math.max(-1.0, Math.min(1.0, num / den));
        double t = toDeg(Math.acos(cosH)) / 15.0;
        return noon + (ccw ? -t : t);
    }

    private static double asrTime(double noon, double lat, double decl, double factor) {
        double angle = -toDeg(Math.atan(1.0 / (factor + Math.tan(toRad(Math.abs(lat - decl))))));
        return sunAngleTime(noon, lat, decl, angle, false);
    }

    private static int toMins(double hours) {
        int m = (int) Math.round(fixHour(hours) * 60.0);
        return m % 1440;
    }

    private static String fmt12(int totalMins, boolean withSuffix) {
        int h24 = (totalMins / 60) % 24;
        int m = totalMins % 60;
        String suffix = h24 >= 12 ? " PM" : " AM";
        int h12 = h24 % 12;
        if (h12 == 0) h12 = 12;
        return h12 + ":" + (m < 10 ? "0" + m : m) + (withSuffix ? suffix : "");
    }

    @Override
    public void onUpdate(Context context, AppWidgetManager appWidgetManager, int[] appWidgetIds) {
        Calendar cal = Calendar.getInstance();
        double tz = cal.getTimeZone().getOffset(cal.getTimeInMillis()) / 3600000.0;
        // Default Dhaka coordinates (matches Meezan default)
        double lat = 23.8103;
        double lon = 90.4125;

        double[] raw = computeTimes(
            cal.get(Calendar.YEAR),
            cal.get(Calendar.MONTH) + 1,
            cal.get(Calendar.DAY_OF_MONTH),
            lat, lon, tz
        );
        String[] names = { "Fajr", "Dhuhr", "Asr", "Maghrib", "Isha" };
        int[] mins = new int[5];
        for (int i = 0; i < 5; i++) mins[i] = toMins(raw[i]);

        int nowMins = cal.get(Calendar.HOUR_OF_DAY) * 60 + cal.get(Calendar.MINUTE);
        int nextIdx = 0;
        int diffMins = 0;
        boolean found = false;
        for (int i = 0; i < 5; i++) {
            if (mins[i] > nowMins) {
                nextIdx = i;
                diffMins = mins[i] - nowMins;
                found = true;
                break;
            }
        }
        if (!found) {
            nextIdx = 0;
            diffMins = (1440 - nowMins) + mins[0];
        }

        int dH = diffMins / 60;
        int dM = diffMins % 60;
        String countdown = dH > 0 ? ("in " + dH + "h " + dM + "m") : ("in " + dM + "m");

        SimpleDateFormat dateFmt = new SimpleDateFormat("EEE, d MMM", Locale.getDefault());
        String today = dateFmt.format(new Date()).toUpperCase(Locale.getDefault());

        String strip = "F " + fmt12(mins[0], false)
            + "  \\u2022  D " + fmt12(mins[1], false)
            + "  \\u2022  A " + fmt12(mins[2], false)
            + "  \\u2022  M " + fmt12(mins[3], false)
            + "  \\u2022  I " + fmt12(mins[4], false);

        for (int appWidgetId : appWidgetIds) {
            RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.meezan_widget);
            views.setTextViewText(R.id.widget_date, today);
            views.setTextViewText(R.id.widget_next_name, names[nextIdx]);
            views.setTextViewText(R.id.widget_next_time, fmt12(mins[nextIdx], true));
            views.setTextViewText(R.id.widget_countdown, countdown);
            views.setTextViewText(R.id.widget_strip, strip);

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
print("Created live-calculating Android home-screen widget (MeezanWidgetProvider.java)")
