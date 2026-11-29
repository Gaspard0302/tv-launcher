"""Create a local catalog from the Q7F's measured public package metadata.

The registry also lists factory screens and background services as UI apps.
Include visible web packages and explicitly selected native consumer features.
TV Plus is an intentional exception to nodisplay on this firmware.
Publisher icons and the resulting personal catalog must remain ignored.
"""
import hashlib
from pathlib import PurePosixPath
import re

STREMIO = 'IkWsFHtOY9.Stremio'
TV_PLUS = 'HEPsqFNie0.tvplusstandalone'
NATIVE_APPS = {
    'org.tizen.netflix-app', 'org.tizen.primevideo',
    'com.samsung.tv.aria-video', 'org.tizen.browser',
    'com.samsung.tv.SmartThingsApp', 'com.samsung.tv.gaminghub',
    'com.microsoft.copilot', 'com.samsung.tv.SecurityCenter',
    'com.samsung.tv.store', 'com.samsung.tv.GenerativeWallpaper',
    'org.tizen.ScreenMirroring-app-tv', 'org.tizen.remotepc',
}


def select_apps(rows):
    result = []
    seen = set()
    for row in rows:
        app_id = row['id']
        if (row['component'] != 'uiapp' or row['disabled'] != 'false'
                or (row['nodisplay'] != 'false' and app_id != TV_PLUS)):
            continue
        if not ((row['type'] == 'wgt' and row['main'] == 'true')
                or app_id in NATIVE_APPS):
            continue
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', app_id) or app_id in seen:
            raise ValueError('Invalid or duplicate app ID')
        seen.add(app_id)
        if not row['label'].strip():
            raise ValueError('Missing app label')
        root, icon = PurePosixPath(row['root']), PurePosixPath(row['icon'])
        if row['icon'] and (not icon.is_absolute() or '..' in icon.parts
                           or root not in icon.parents
                           or not str(root).startswith(('/usr/apps/', '/opt/usr/apps/'))):
            raise ValueError('Icon outside the owning app package')
        result.append(dict(row))
    required = {STREMIO, TV_PLUS}
    if not required.issubset(seen):
        raise ValueError('Required streaming app missing')
    return sorted(result, key=lambda r: (0 if r['id'] == STREMIO else
                                       1 if r['id'] == TV_PLUS else 2,
                                       r['label'].casefold()))


def icon_name(row):
    suffix = PurePosixPath(row['icon']).suffix.lower()
    if suffix not in ('.png', '.jpg', '.jpeg', '.svg', '.webp'):
        raise ValueError('Unsupported app icon format')
    return hashlib.sha256(row['id'].encode()).hexdigest()[:20] + suffix


def short_name(label):
    """Store titles append a tagline ("Spotify - Music and Podcasts"); keep the brand."""
    return re.split(r'\s+[-:|]\s+', label, maxsplit=1)[0].strip() or label


def catalog_entry(row, asset):
    return dict(Name=short_name(row['label']), Id=row['id'], Asset=asset,
                Description='Live channels' if row['id'] == TV_PLUS else 'Open app',
                Fit='contain', Background='#FFFFFF', Width=320, Height=180)
