#!/bin/sh
# Assign or restore only the three recorded Home selectors after UI acceptance.
# Restore this routing before restoring the manual host files.
set -eu
test "$(id -u)" = 0
action=${1:?}; name=${2:?}; script_hash=${3:?}
case "$name" in ''|*[!A-Za-z0-9_-]*) exit 1;; esac
case "$action" in apply|restore) ;; *) exit 1;; esac
test "${#script_hash}" = 64
case "$script_hash" in *[!a-f0-9]*) exit 1;; esac
D=/opt/usr/share/quiet-tizen-backups/$name
target=com.samsung.tv.bixby-promotion
old_main=$(sed -n 's/^home_result=0 home=//p' "$D/operation-and-sources-before.txt")
old_home=$(sed -n 's/^db\/appfw\/home_appid, value = \(.*\) (String)$/\1/p' "$D/home-before.txt")
old_startup=$(sed -n 's/^db\/appfw\/startup_appid, value = \(.*\) (String)$/\1/p' "$D/startup-before.txt")
for value in "$old_main" "$old_home" "$old_startup"; do
 case "$value" in ''|*[!A-Za-z0-9_.-]*) exit 1;; esac
 test "$value" != "$target"
done
read_main() {
 /usr/bin/dotnet "$D/Probe.dll" | sed -n 's/^home_result=0 home=//p'
}
read_pref() {
 vconftool get "$1" | sed -n 's/^.*value = \(.*\) (String)$/\1/p'
}
main=$(read_main)
home=$(read_pref db/appfw/home_appid)
startup=$(read_pref db/appfw/startup_appid)
restore() {
 # Allow a partially applied assignment, but refuse unrelated vendor drift.
 test "$main" = "$old_main" || test "$main" = "$target"
 test "$home" = "$old_home" || test "$home" = "$target"
 test "$startup" = "$old_startup" || test "$startup" = "$target"
 if [ "$main" = "$target" ]; then /usr/bin/dotnet "$D/Probe.dll" set-home "$old_main"; fi
 if [ "$home" = "$target" ]; then vconftool set -f -t string db/appfw/home_appid "$old_home"; fi
 if [ "$startup" = "$target" ]; then vconftool set -f -t string db/appfw/startup_appid "$old_startup"; fi
 test "$(read_main)" = "$old_main"
 test "$(read_pref db/appfw/home_appid)" = "$old_home"
 test "$(read_pref db/appfw/startup_appid)" = "$old_startup"
 echo restored > "$D/home-routing-state"
 echo 'Recorded Samsung Home selectors restored.'
}
if [ "$action" = restore ]; then restore; exit 0; fi
test "$(cat "$D/state")" = installed-manual
test "$(sha256sum /opt/usr/apps/$target/bin/BixbyPromotion.dll | cut -d ' ' -f 1)" = "$(cat "$D/intended-entry.sha256")"
test "$(cat /opt/usr/apps/$target/res/quiet-home/.q7f-owned)" = "$name"
test "$main" = "$old_main"
test "$home" = "$old_home"
test "$startup" = "$old_startup"
S=/home/owner/share/tmp/sdk_tools/q7f-home-routing.sh
test "$(sha256sum "$S" | cut -d ' ' -f 1)" = "$script_hash"
if [ -e "$D/restore-home-routing.sh" ] || [ -L "$D/restore-home-routing.sh" ]; then
 # Keep the first inverse immutable. A verified rollback may be retried with
 # the identical recipe once all three selectors again match the originals.
 test ! -L "$D/restore-home-routing.sh"
 test -f "$D/restore-home-routing.sh"
else
 cp "$S" "$D/restore-home-routing.sh"
 chmod 700 "$D/restore-home-routing.sh"
fi
test "$(sha256sum "$D/restore-home-routing.sh" | cut -d ' ' -f 1)" = "$script_hash"
on_exit() {
 code=$?
 trap - EXIT
 if [ "$code" != 0 ]; then
  cat "$D/restore-home-routing.sh" | /bin/sh -s -- restore "$name" "$script_hash" || echo 'Routing rollback needs inspection.' >&2
 fi
 exit "$code"
}
trap on_exit EXIT
/usr/bin/dotnet "$D/Probe.dll" set-home "$target"
vconftool set -f -t string db/appfw/home_appid "$target"
vconftool set -f -t string db/appfw/startup_appid "$target"
test "$(read_main)" = "$target"
test "$(read_pref db/appfw/home_appid)" = "$target"
test "$(read_pref db/appfw/startup_appid)" = "$target"
echo assigned > "$D/home-routing-state"
trap - EXIT
echo 'Home and startup assigned to Quiet Home; restart and standby tests remain.'
