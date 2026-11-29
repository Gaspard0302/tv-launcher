#!/bin/sh
# Restore only this manual prototype. Home/startup were never reassigned.
set -eu
test "$(id -u)" = 0
name=${1:?}
case "$name" in ''|*[!A-Za-z0-9_-]*) exit 1;; esac
D=/opt/usr/share/quiet-tizen-backups/$name
A=/opt/usr/apps/com.samsung.tv.bixby-promotion
test -s "$D/original-host.sha256"
test -s "$D/registry-before.db"
sha256sum -c "$D/original-host.sha256"
old=$(cut -d ' ' -f 1 "$D/original-host.sha256")
current=$(sha256sum "$A/bin/BixbyPromotion.dll" | cut -d ' ' -f 1)
intended=$(cat "$D/intended-entry.sha256" 2>/dev/null || true)
if [ "$current" != "$old" ]; then
 test -n "$intended"
 test "$current" = "$intended"
fi
if [ "$(cat "$D/state")" = restored ]; then
 test "$current" = "$old"
 exit 0
fi
# Refuse vendor drift before changing files. Only this host's three fields.
sqlite3 -bail /opt/dbspace/.pkgmgr_parser.db <<SQL
ATTACH '$D/registry-before.db' AS before;
BEGIN IMMEDIATE;
CREATE TEMP TABLE guard(ok INTEGER CHECK(ok=1));
INSERT INTO guard SELECT count(*)=1 FROM before.package_app_info WHERE app_id='com.samsung.tv.bixby-promotion';
INSERT INTO guard SELECT count(*)=1 FROM package_app_info WHERE app_id='com.samsung.tv.bixby-promotion';
INSERT INTO guard SELECT count(*)=1 FROM package_app_info c JOIN before.package_app_info b ON c.app_id=b.app_id WHERE c.app_id='com.samsung.tv.bixby-promotion' AND ((c.app_disable IS b.app_disable AND c.app_onboot IS b.app_onboot AND c.app_autorestart IS b.app_autorestart) OR (c.app_disable='false' AND c.app_onboot='false' AND c.app_autorestart='false'));
ROLLBACK;
SQL
app_launcher -u 5001 -k com.samsung.tv.bixby-promotion || true
cp -a "$D/original-host/bin/BixbyPromotion.dll" "$A/bin/.q7f-restore-$name.dll"
chsmack -a User::Pkg::com.samsung.tv.bixby-promotion::RO "$A/bin/.q7f-restore-$name.dll"
mv "$A/bin/.q7f-restore-$name.dll" "$A/bin/BixbyPromotion.dll"
rm -f "$A/bin/.q7f-new-$name.dll"
if [ -e "$A/res/quiet-home" ]; then
 test "$(cat "$A/res/quiet-home/.q7f-owned")" = "$name"
 rm -rf "$A/res/quiet-home"
fi
if [ -d "$A/res/.q7f-res-$name" ]; then
 if [ -f "$A/res/.q7f-res-$name/.q7f-owned" ]; then
  test "$(cat "$A/res/.q7f-res-$name/.q7f-owned")" = "$name"
  rm -rf "$A/res/.q7f-res-$name"
 else
  rmdir "$A/res/.q7f-res-$name"
 fi
fi
if [ -d "$A/bin/.native_image" ] && [ -e "$D/native-cache-moved" ]; then
 test ! -e "$D/new-native-image"
 mv "$A/bin/.native_image" "$D/new-native-image"
fi
if [ -d "$D/original-host/bin/.native_image" ] && [ ! -e "$A/bin/.native_image" ]; then
 cp -a "$D/original-host/bin/.native_image" "$A/bin/.native_image"
fi
sqlite3 -bail /opt/dbspace/.pkgmgr_parser.db <<SQL
ATTACH '$D/registry-before.db' AS before;
BEGIN IMMEDIATE;
CREATE TEMP TABLE guard(ok INTEGER CHECK(ok=1));
INSERT INTO guard SELECT count(*)=1 FROM before.package_app_info WHERE app_id='com.samsung.tv.bixby-promotion';
INSERT INTO guard SELECT count(*)=1 FROM package_app_info WHERE app_id='com.samsung.tv.bixby-promotion';
UPDATE package_app_info SET app_disable=(SELECT app_disable FROM before.package_app_info WHERE app_id='com.samsung.tv.bixby-promotion'),app_onboot=(SELECT app_onboot FROM before.package_app_info WHERE app_id='com.samsung.tv.bixby-promotion'),app_autorestart=(SELECT app_autorestart FROM before.package_app_info WHERE app_id='com.samsung.tv.bixby-promotion') WHERE app_id='com.samsung.tv.bixby-promotion';
DROP TABLE guard;
COMMIT;
SQL
test "$(sha256sum "$A/bin/BixbyPromotion.dll" | cut -d ' ' -f 1)" = "$old"
test "$(vconftool get db/appfw/home_appid)" = "$(cat "$D/home-before.txt")"
test "$(vconftool get db/appfw/startup_appid)" = "$(cat "$D/startup-before.txt")"
echo restored > "$D/state"
echo 'Original host restored; Samsung Home/startup retained.'
