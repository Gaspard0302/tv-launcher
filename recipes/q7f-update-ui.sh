#!/bin/sh
# Update the installed Quiet Home UI (entry DLL and res/quiet-home only) and
# undo exactly that. Registry rows, Home/startup and earlier phases are only
# read, never changed. Usage over stdin:
#   apply   <phase> <package sha256> <current entry sha256> <previous phase>
#   restore <phase>
set -eu
test "$(id -u)" = 0
for utility in app_launcher cp mv chmod chown chsmack find sqlite3 sha256sum tar cut cat vconftool; do
 command -v "$utility" >/dev/null
done
mode=${1:?}; name=${2:?}
case "$name" in ''|*[!A-Za-z0-9_-]*) exit 1;; esac
R=${Q7F_TEST_ROOT:-}
B=$R/opt/usr/share/quiet-tizen-backups
D=$B/$name
A=$R/opt/usr/apps/com.samsung.tv.bixby-promotion
S=$R/home/owner/share/tmp/sdk_tools
LABEL=User::Pkg::com.samsung.tv.bixby-promotion::RO
entry() { sha256sum "$A/bin/BixbyPromotion.dll" | cut -d ' ' -f 1; }
flags() {
 sqlite3 -readonly "$R/opt/dbspace/.pkgmgr_parser.db" "SELECT app_id,app_disable,app_onboot,app_autorestart FROM package_app_info WHERE app_id IN ('com.samsung.tv.bixby-promotion','HEPsqFNie0.tvplusstandalone','IkWsFHtOY9.Stremio','IkWsFHtOY9.StremioService') ORDER BY app_id;"
}
own() {
 find "$1" -type d -exec chmod 755 {} \;
 find "$1" -type f -exec chmod 644 {} \;
 find "$1" -exec chown 201:0 {} \;
 find "$1" -exec chsmack -a "$LABEL" {} \;
}
unchanged() {
 test "$(vconftool get db/appfw/home_appid)" = "$(cat "$D/home-before.txt")"
 test "$(vconftool get db/appfw/startup_appid)" = "$(cat "$D/startup-before.txt")"
 test "$(flags)" = "$(cat "$D/flags-before.txt")"
}

restore() {
 test -s "$D/previous-entry.sha256"
 test -s "$D/previous/BixbyPromotion.dll"
 test -s "$D/previous-res.tar.gz"
 old=$(cat "$D/previous-entry.sha256")
 current=$(entry)
 if [ "$current" != "$old" ]; then test "$current" = "$(cat "$D/intended-entry.sha256")"; fi
 previous_owner=$(cat "$D/previous-owner.txt")
 app_launcher -u 5001 -k com.samsung.tv.bixby-promotion || true
 rm -rf "$A/res/.q7f-rest-$name"
 mkdir "$A/res/.q7f-rest-$name"
 tar -xzf "$D/previous-res.tar.gz" -C "$A/res/.q7f-rest-$name"
 test "$(cat "$A/res/.q7f-rest-$name/quiet-home/.q7f-owned")" = "$previous_owner"
 own "$A/res/.q7f-rest-$name/quiet-home"
 if [ -e "$A/res/quiet-home" ]; then
  owner=$(cat "$A/res/quiet-home/.q7f-owned")
  if [ "$owner" != "$previous_owner" ]; then
   test "$owner" = "$name"
   rm -rf "$A/res/.q7f-drop-$name"
   mv "$A/res/quiet-home" "$A/res/.q7f-drop-$name"
  else
   # Already the previous UI (failure before the swap): keep it.
   rm -rf "$A/res/.q7f-rest-$name"
  fi
 fi
 if [ -d "$A/res/.q7f-rest-$name" ]; then mv "$A/res/.q7f-rest-$name/quiet-home" "$A/res/quiet-home"; rmdir "$A/res/.q7f-rest-$name"; fi
 rm -rf "$A/res/.q7f-drop-$name" "$A/res/.q7f-res-$name" "$A/res/.q7f-old-$name"
 rm -f "$A/bin/.q7f-new-$name.dll"
 if [ "$current" != "$old" ]; then
  cp "$D/previous/BixbyPromotion.dll" "$A/bin/.q7f-restore-$name.dll"
  chown 201:0 "$A/bin/.q7f-restore-$name.dll"
  chmod 644 "$A/bin/.q7f-restore-$name.dll"
  chsmack -a "$LABEL" "$A/bin/.q7f-restore-$name.dll"
  mv "$A/bin/.q7f-restore-$name.dll" "$A/bin/BixbyPromotion.dll"
 fi
 # A native image built for the new entry must not serve the old one.
 if [ -d "$D/previous-native-image" ]; then
  if [ -d "$A/bin/.native_image" ]; then rm -rf "$D/new-native-image"; mv "$A/bin/.native_image" "$D/new-native-image"; fi
  mv "$D/previous-native-image" "$A/bin/.native_image"
 elif [ -d "$A/bin/.native_image" ]; then
  rm -rf "$D/new-native-image"; mv "$A/bin/.native_image" "$D/new-native-image"
 fi
 app_launcher -u 5001 -k com.samsung.tv.bixby-promotion || true
 test "$(entry)" = "$old"
 test "$(cat "$A/res/quiet-home/.q7f-owned")" = "$previous_owner"
 unchanged
 echo restored > "$D/state"
 echo 'Previous Quiet Home UI restored; Home/startup and app flags unchanged.'
}

if [ "$mode" = restore ]; then
 test -d "$D"
 restore
 exit 0
fi
test "$mode" = apply
package_hash=${3:?}; current_hash=${4:?}; previous=${5:?}
case "$previous" in ''|*[!A-Za-z0-9_-]*) exit 1;; esac
for hash in "$package_hash" "$current_hash"; do
 test "${#hash}" = 64
 case "$hash" in *[!a-f0-9]*) exit 1;; esac
done
# Preconditions: the earlier phase exists (read only), the live entry is the
# one we expect, the live UI is owned by a Quiet Home phase, staging verified.
test -d "$B/$previous"
test -s "$B/$previous/state"
test ! -e "$D"
test "$(entry)" = "$current_hash"
test -s "$A/res/quiet-home/.q7f-owned"
test "$(sha256sum "$S/$name.tar.gz" | cut -d ' ' -f 1)" = "$package_hash"
for path in "$A/res/.q7f-res-$name" "$A/res/.q7f-old-$name" "$A/bin/.q7f-new-$name.dll"; do test ! -e "$path"; done

mkdir "$D" "$D/previous" "$D/unpacked"
cp -a "$A/bin/BixbyPromotion.dll" "$D/previous/BixbyPromotion.dll"
echo "$current_hash" > "$D/previous-entry.sha256"
cat "$A/res/quiet-home/.q7f-owned" > "$D/previous-owner.txt"
tar -czf "$D/previous-res.tar.gz" -C "$A/res" quiet-home
tar -tzf "$D/previous-res.tar.gz" | grep -qx "quiet-home/.q7f-owned"
vconftool get db/appfw/home_appid > "$D/home-before.txt"
vconftool get db/appfw/startup_appid > "$D/startup-before.txt"
flags > "$D/flags-before.txt"
echo "$previous" > "$D/previous-phase.txt"
tar -xzf "$S/$name.tar.gz" -C "$D/unpacked"
test -s "$D/unpacked/BixbyPromotion.dll"
test -s "$D/unpacked/quiet-home/apps.json"
test -s "$D/unpacked/quiet-home/home.json"
sha256sum "$D/unpacked/BixbyPromotion.dll" | cut -d ' ' -f 1 > "$D/intended-entry.sha256"
echo prepared > "$D/state"

on_exit() {
 code=$?
 trap - EXIT
 if [ "$code" != 0 ]; then
  restore || echo "Automatic rollback needs inspection: $D" >&2
 fi
 exit "$code"
}
trap on_exit EXIT
echo applying > "$D/state"
app_launcher -u 5001 -k com.samsung.tv.bixby-promotion || true
# The ahead-of-time cache belongs to the old entry; keep it for the inverse.
if [ -d "$A/bin/.native_image" ]; then mv "$A/bin/.native_image" "$D/previous-native-image"; fi
cp "$D/unpacked/BixbyPromotion.dll" "$A/bin/.q7f-new-$name.dll"
chown 201:0 "$A/bin/.q7f-new-$name.dll"
chmod 644 "$A/bin/.q7f-new-$name.dll"
chsmack -a "$LABEL" "$A/bin/.q7f-new-$name.dll"
mkdir "$A/res/.q7f-res-$name"
cp -R "$D/unpacked/quiet-home/." "$A/res/.q7f-res-$name/"
echo "$name" > "$A/res/.q7f-res-$name/.q7f-owned"
own "$A/res/.q7f-res-$name"
mv "$A/res/quiet-home" "$A/res/.q7f-old-$name"
mv "$A/res/.q7f-res-$name" "$A/res/quiet-home"
mv "$A/bin/.q7f-new-$name.dll" "$A/bin/BixbyPromotion.dll"
# Home restarts as soon as it dies; restart it again so it maps the new entry.
app_launcher -u 5001 -k com.samsung.tv.bixby-promotion || true
test "$(entry)" = "$(cat "$D/intended-entry.sha256")"
test "$(cat "$A/res/quiet-home/.q7f-owned")" = "$name"
unchanged
rm -rf "$A/res/.q7f-old-$name" "$D/unpacked"
rm -f "$S/$name.tar.gz"
echo applied > "$D/state"
trap - EXIT
echo 'Quiet Home UI updated. Home/startup and app flags unchanged.'
