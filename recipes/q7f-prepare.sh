#!/bin/sh
# Prepare verified backups only; never change Home, startup, apps or playback.
set -eu
test "$(id -u)" = 0
name=${1:?Unique backup name required}
case "$name" in ''|*[!A-Za-z0-9_-]*) exit 1;; esac
D=/opt/usr/share/quiet-tizen-backups/$name
A=/opt/usr/apps/com.samsung.tv.bixby-promotion
S=/home/owner/share/tmp/sdk_tools
original=4ac11223f42bc520c0101a0ab369e3ac4899b48f9af437afce59d713793974b7
test ! -e "$D"
test ! -L "$A/bin/BixbyPromotion.dll"
test "$(sha256sum "$A/bin/BixbyPromotion.dll" | cut -d ' ' -f 1)" = "$original"
test "$(stat -c %u:%g "$A/bin/BixbyPromotion.dll")" = 201:0
test ! -e "$A/res/quiet-home"
test -s "$S/q7f-Probe.dll"
test -s "$S/q7f-restore-manual.sh"
for app in com.samsung.tv.bixby-promotion HEPsqFNie0.tvplusstandalone IkWsFHtOY9.Stremio IkWsFHtOY9.StremioService; do
 test "$(sqlite3 -readonly /opt/dbspace/.pkgmgr_parser.db "SELECT count(*) FROM package_app_info WHERE app_id='$app';")" = 1
done
available=$(df -Pk "$A" | tail -1 | awk '{print $4}')
required=$(du -sk "$A" | awk '{print $1}')
test "$available" -gt "$((required * 2 + 32768))"
umask 077
mkdir -p "$D"
echo preparing > "$D/state"
sqlite3 -readonly /opt/dbspace/.pkgmgr_parser.db ".backup '$D/registry-before.db'"
test "$(sqlite3 -readonly "$D/registry-before.db" 'PRAGMA quick_check;')" = ok
cp -a "$A" "$D/original-host"
sha256sum "$D/original-host/bin/BixbyPromotion.dll" > "$D/original-host.sha256"
cp "$S/q7f-Probe.dll" "$D/Probe.dll"
cp "$S/q7f-Probe.runtimeconfig.json" "$D/Probe.runtimeconfig.json"
cp "$S/q7f-restore-manual.sh" "$D/restore-manual.sh"
cp "$S/q7f-restore-manual.sh" "$D/restore-manual-v2.sh"
/usr/bin/dotnet "$D/Probe.dll" > "$D/operation-and-sources-before.txt" 2>&1
grep -q '^home_result=0 home=' "$D/operation-and-sources-before.txt"
vconftool get db/appfw/home_appid > "$D/home-before.txt"
vconftool get db/appfw/startup_appid > "$D/startup-before.txt"
sqlite3 -readonly /opt/dbspace/.pkgmgr_parser.db "SELECT app_id,app_disable,app_onboot,app_autorestart FROM package_app_info WHERE app_id IN ('HEPsqFNie0.tvplusstandalone','IkWsFHtOY9.Stremio','IkWsFHtOY9.StremioService') ORDER BY app_id;" > "$D/preserved-apps-before.txt"
echo prepared > "$D/state"
export_file=$S/q7f-original-$name.tar.gz
test ! -e "$export_file"
tar -czf "$export_file" -C "$D" .
chmod 644 "$export_file"
sha256sum "$export_file" > "$D/export.sha256"
echo "Prepared backup: $D"
cat "$D/export.sha256"
