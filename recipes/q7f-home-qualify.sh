#!/bin/sh
# Exercise the saved inverse on the TV, then leave the verified Home assigned.
set -eu
test "$(id -u)" = 0
name=${1:?}; script_hash=${2:?}
case "$name" in ''|*[!A-Za-z0-9_-]*) exit 1;; esac
test "${#script_hash}" = 64
case "$script_hash" in *[!a-f0-9]*) exit 1;; esac
D=/opt/usr/share/quiet-tizen-backups/$name
S=/home/owner/share/tmp/sdk_tools/q7f-home-routing.sh
test "$(sha256sum "$S" | cut -d ' ' -f 1)" = "$script_hash"
# This firmware accepts reviewed script input, but rejects unsigned script-file
# arguments. Keep the same stdin execution route used by q7f_access.
cat "$S" | /bin/sh -s -- apply "$name" "$script_hash"
test "$(cat "$D/home-routing-state")" = assigned
cat "$D/restore-home-routing.sh" | /bin/sh -s -- restore "$name" "$script_hash"
test "$(cat "$D/home-routing-state")" = restored
echo routing_round_trip=passed
cat "$S" | /bin/sh -s -- apply "$name" "$script_hash"
test "$(cat "$D/home-routing-state")" = assigned
echo routing_final_assignment=passed
