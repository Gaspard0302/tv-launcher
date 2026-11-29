#!/bin/sh
# Install files for manual launch only. Requires verified off-device backup.
set -eu
test "$(id -u)" = 0
for utility in app_launcher cp mv chmod chown chsmack find sqlite3 sha256sum tar cut cat touch vconftool; do
 command -v "$utility" >/dev/null
done
name=${1:?}; package_hash=${2:?}; backup_hash=${3:?}; rollback_hash=${4:?}
case "$name" in ''|*[!A-Za-z0-9_-]*) exit 1;; esac
for hash in "$package_hash" "$backup_hash" "$rollback_hash"; do
 test "${#hash}" = 64
 case "$hash" in *[!a-f0-9]*) exit 1;; esac
done
D=/opt/usr/share/quiet-tizen-backups/$name
A=/opt/usr/apps/com.samsung.tv.bixby-promotion
S=/home/owner/share/tmp/sdk_tools
test "$(cat "$D/state")" = prepared
test -s "$D/restore-manual-v2.sh"
test "$(sha256sum "$D/restore-manual-v2.sh" | cut -d ' ' -f 1)" = "$rollback_hash"
test "$(cut -d ' ' -f 1 "$D/export.sha256")" = "$backup_hash"
test "$(sha256sum "$S/q7f-manual-package.tar.gz" | cut -d ' ' -f 1)" = "$package_hash"
sha256sum -c "$D/original-host.sha256"
test "$(sha256sum "$A/bin/BixbyPromotion.dll" | cut -d ' ' -f 1)" = "$(cut -d ' ' -f 1 "$D/original-host.sha256")"
test "$(vconftool get db/appfw/home_appid)" = "$(cat "$D/home-before.txt")"
test "$(vconftool get db/appfw/startup_appid)" = "$(cat "$D/startup-before.txt")"
test ! -e "$A/res/quiet-home"
test ! -e "$A/res/.q7f-res-$name"
test ! -e "$A/bin/.q7f-new-$name.dll"
test ! -e "$D/unpacked"
on_preflight_exit() {
 code=$?
 trap - EXIT
 # This fresh directory is the only artifact created before the application
 # mutation trap takes over. Keep prepared state and every backup unchanged.
 if [ "$code" != 0 ]; then rm -rf "$D/unpacked"; fi
 exit "$code"
}
trap on_preflight_exit EXIT
mkdir "$D/unpacked"
tar -xzf "$S/q7f-manual-package.tar.gz" -C "$D/unpacked"
test -s "$D/unpacked/BixbyPromotion.dll"
test -s "$D/unpacked/quiet-home/apps.json"
sqlite3 -bail /opt/dbspace/.pkgmgr_parser.db <<SQL
ATTACH '$D/registry-before.db' AS before;
BEGIN IMMEDIATE;
CREATE TEMP TABLE guard(ok INTEGER CHECK(ok=1));
INSERT INTO guard SELECT count(*)=1 FROM package_app_info WHERE app_id='com.samsung.tv.bixby-promotion';
INSERT INTO guard SELECT count(*)=1 FROM package_app_info c JOIN before.package_app_info b ON c.app_id=b.app_id WHERE c.app_id='com.samsung.tv.bixby-promotion' AND c.app_disable IS b.app_disable AND c.app_onboot IS b.app_onboot AND c.app_autorestart IS b.app_autorestart;
ROLLBACK;
SQL
sha256sum "$D/unpacked/BixbyPromotion.dll" | cut -d ' ' -f 1 > "$D/intended-entry.sha256"
on_exit() {
 code=$?
 trap - EXIT
 if [ "$code" != 0 ]; then
  cat "$D/restore-manual-v2.sh" | /bin/sh -s -- "$name" || echo "Automatic rollback needs inspection: $D" >&2
 fi
 exit "$code"
}
trap on_exit EXIT
echo applying > "$D/state"
app_launcher -u 5001 -k com.samsung.tv.bixby-promotion || true
if [ -d "$A/bin/.native_image" ]; then mv "$A/bin/.native_image" "$D/live-native-image"; fi
touch "$D/native-cache-moved"
cp "$D/unpacked/BixbyPromotion.dll" "$A/bin/.q7f-new-$name.dll"
chown 201:0 "$A/bin/.q7f-new-$name.dll"
chmod 644 "$A/bin/.q7f-new-$name.dll"
chsmack -a User::Pkg::com.samsung.tv.bixby-promotion::RO "$A/bin/.q7f-new-$name.dll"
echo "$name" > "$D/unpacked/quiet-home/.q7f-owned"
mkdir "$A/res/.q7f-res-$name"
echo "$name" > "$A/res/.q7f-res-$name/.q7f-owned"
cp -R "$D/unpacked/quiet-home/." "$A/res/.q7f-res-$name/"
find "$A/res/.q7f-res-$name" -type d -exec chmod 755 {} \;
find "$A/res/.q7f-res-$name" -type f -exec chmod 644 {} \;
find "$A/res/.q7f-res-$name" -exec chown 201:0 {} \;
find "$A/res/.q7f-res-$name" -exec chsmack -a User::Pkg::com.samsung.tv.bixby-promotion::RO {} \;
mv "$A/res/.q7f-res-$name" "$A/res/quiet-home"
mv "$A/bin/.q7f-new-$name.dll" "$A/bin/BixbyPromotion.dll"
sqlite3 -bail /opt/dbspace/.pkgmgr_parser.db <<SQL
BEGIN IMMEDIATE;
CREATE TEMP TABLE guard(ok INTEGER CHECK(ok=1));
INSERT INTO guard SELECT count(*)=1 FROM package_app_info WHERE app_id='com.samsung.tv.bixby-promotion';
UPDATE package_app_info SET app_disable='false',app_onboot='false',app_autorestart='false' WHERE app_id='com.samsung.tv.bixby-promotion';
DROP TABLE guard;
COMMIT;
SQL
sqlite3 -readonly /opt/dbspace/.pkgmgr_parser.db "SELECT app_id,app_disable,app_onboot,app_autorestart FROM package_app_info WHERE app_id IN ('HEPsqFNie0.tvplusstandalone','IkWsFHtOY9.Stremio','IkWsFHtOY9.StremioService') ORDER BY app_id;" > "$D/preserved-apps-after.txt"
test "$(cat "$D/preserved-apps-before.txt")" = "$(cat "$D/preserved-apps-after.txt")"
test "$(vconftool get db/appfw/home_appid)" = "$(cat "$D/home-before.txt")"
test "$(vconftool get db/appfw/startup_appid)" = "$(cat "$D/startup-before.txt")"
test "$(sha256sum "$A/bin/BixbyPromotion.dll" | cut -d ' ' -f 1)" = "$(cat "$D/intended-entry.sha256")"
echo installed-manual > "$D/state"
trap - EXIT
echo 'Installed for manual launch. TV Plus/Stremio flags and Home/startup unchanged.'
