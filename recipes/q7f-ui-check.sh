#!/bin/sh
# Temporary keyboard smoke checks using the TV's documented diagnostic CLI.
# Never send Power/reboot keys inside a transient-root session.
set -eu
test "$(id -u)" = 0
mode=${1:?settings, library, stress, returns or home}
case "$mode" in settings|library|stress|returns|home) ;; *) exit 1;; esac
cleanup() { enlightenment_info -deinit_device >/dev/null 2>&1 || true; }
trap cleanup EXIT
enlightenment_info -init_device --type=keyboard --name=QuietHomeVerification
key() { enlightenment_info -keygen --name="$1"; sleep 0.3; }
home_key() {
 before=$(head -1 /tmp/quiet-home-state.txt)
 key XF86Home
 sleep 2
 test "$(head -1 /tmp/quiet-home-state.txt)" != "$before"
 grep -q '^page=0$' /tmp/quiet-home-state.txt
 grep -q '^selected_name=Stremio$' /tmp/quiet-home-state.txt
}
if [ "$mode" = returns ]; then
 for app in IkWsFHtOY9.Stremio HEPsqFNie0.tvplusstandalone; do
  app_launcher -u 5001 -s "$app"
  sleep 3
  app_launcher -u 5001 -r "$app"
  home_key
  echo "home_return=$app passed"
 done
elif [ "$mode" = home ]; then
 home_key
else
 app_launcher -u 5001 -s com.samsung.tv.bixby-promotion
 sleep 2
 key Up
 key Right
 if [ "$mode" = stress ]; then
  pid=$(sed -n 's/^process_id=//p' /tmp/quiet-home-state.txt)
  case "$pid" in ''|*[!0-9]*) exit 1;; esac
  printf 'rss_before_kb='
  awk '/^VmRSS:/{print $2}' "/proc/$pid/status"
  for iteration in 1 2 3 4 5 6 7 8 9 10; do key Left; key Right; done
  key Left
  key Down
  test "$(sed -n 's/^process_id=//p' /tmp/quiet-home-state.txt)" = "$pid"
  printf 'rss_after_kb='
  awk '/^VmRSS:/{print $2}' "/proc/$pid/status"
  grep -q '^artwork_cached=41$' /tmp/quiet-home-state.txt
  grep -q '^artwork_pending=$' /tmp/quiet-home-state.txt
 elif [ "$mode" = settings ]; then
  key Right
  key Down
  key Down
  key Right
  key Right
  key Right
  grep -q '^selected_name=Advanced$' /tmp/quiet-home-state.txt
  key Return
  sleep 2
 else
  key Down
  grep -q '^page=1$' /tmp/quiet-home-state.txt
  for page in 0 1; do
   key Down
   key Down
   key Down
  done
  grep -q '^library_page=2$' /tmp/quiet-home-state.txt
 fi
fi
cat /tmp/quiet-home-state.txt
enlightenment_info -topvwins | head -36
if [ "$mode" = settings ]; then app_launcher -u 5001 -r org.tizen.menu; fi
