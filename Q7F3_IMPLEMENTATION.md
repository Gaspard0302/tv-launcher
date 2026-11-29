# Q7F3 Quiet Home installation

Updated 2026-10-25. Quiet Home is installed and assigned to Home and startup.
The Home key returns from Samsung settings, native Stremio and Samsung TV Plus
to Quiet Home with Stremio focused. Full restart and standby/wake qualification
are awaiting the owner's physical tests.

## Device and preserved features

- Samsung TQ65Q7F3AUXXC, firmware T-RSLFDEUC-0090-1300.9.
- Tizen 9, ARMv7 / Linux 5.4.261, .NET 6.0.9.
- All 33 current consumer apps are in the library, plus TV settings: 34 entries
  across three pages. Services and factory screens are excluded.
- Native Stremio and Samsung TV Plus remain installed with their data intact.
  The owner previously confirmed playback with sound and TV Plus channel 4002.
  The final build separately passed launch/return-to-Home checks for both apps.
- Native Advanced settings opens through the launcher's D-pad path and receives
  compositor focus. Existing Samsung settings buttons and the browser remain
  enabled. QuickLaunch was built for upstream provenance but is not installed.
- No cleanup group, account reset, firmware change or network change was applied.
  Unrelated host services and network configuration are untouched.
- HDMI video switching remains unqualified because no HDMI video device was
  connected in the inspected source inventory. Native source controls are kept.

## Evidence

The actual XF86Home path, app-return tests, all three library pages and native
settings pass on the TV. The final process remained alive through 22 page changes;
all 41 cached artwork resources stayed Ready without cache growth. RSS changed
from 35,096 to 37,564 KiB during that short test; this is not a long-duration leak test.
Scene-construction time is recorded privately and is not input-to-photon latency.

46 Python tests pass, including actual-shell rollback, drift/refusal, failed
preflight cleanup/retry and safe pre-command connection recovery. C# tests cover
catalog validation/navigation and guarded native-setting reads/value domains.
Matching-reference builds completed with zero warnings/errors.

Two independent Fable reviews and focused follow-ups found and verified fixes
for recovery retries, settings error handling, clock refresh, artwork lifetime,
child-view disposal and value-domain assumptions. See
[review record](reviews/FABLE_INSTALL_REVIEW_2026-10-25.md). The human authorized
source transfer on October 25; this supersedes the earlier pending consent.
Only sanitized source/requirements were sent. No private TV binaries, raw
backups, publisher images, account data or device identifiers were sent.
The reviews do not prove universal absence of bugs or physical power behavior.

The final audit verified all 35 selected records unchanged (33 consumer apps,
TV settings and the Stremio service), original backup integrity, current
assembly and all three Home selectors. Temporary keyboard devices were removed;
13 exact-hash SDK staging copies were removed. On-TV and off-device original
backups remain intact. Every completed root session verified staging cleanup
and unchanged real passwd/SDB-public-key hashes.

## Implementation details

The working copy starts at quiet-tizen upstream commit
`cf518d7a9278dca7990e27756218258e44044a29`; retain original licenses/notices.
Quiet Home replaces the backed-up Bixby Promotion entry/resources and uses its
existing package identity. Samsung's app, media, display and settings framework
continues to run. No always-on root service or Mac-side launcher server is used.

`tools/tv_app_catalog.py` selects visible main web apps and measured native
consumer features, with an explicit hidden-TV-Plus exception for this firmware.
Publisher artwork and the customized catalog remain ignored. Most icons came
from installed public package resources; generic TV Plus/YouTube icons and
missing Prime artwork were replaced from the documented publisher sources.
Native text labels are independent of SVG backgrounds. The catalog is static;
regenerate it after installing/removing consumer apps.

Settings errors are caught, missing native sound APIs become unavailable,
Home/resume refreshes the clock, brand artwork is retained, and page disposal
parks cached images before releasing child views. Binary modes and timer ranges
are checked before writes; numeric readbacks accept equivalent formatting.
Unsupported quick controls direct the owner to native Advanced settings.

The isolated official .NET 6.0.428 ARM64 SDK and four matching private reference
assemblies were used. Retail SDB's Intel binary cannot run on this Mac; the
scoped native Python transport validates transfers and explicit target identity.
The Q7F requires a 400-byte inline-command threshold and staging for longer
commands. A peer reset is retried only before OPEN, never after a command is sent.

Samsung UEP rejects unsigned script-file arguments. The reviewed helpers and
saved inverses use stdin, as supported by the existing access route. No vendor
signature checks, keys or security settings were disabled.

## UI update 2026-11-07

Phase `q7f-dock-20261107-a` was applied the same way on top of
`q7f-dock-20261106-a`. Undo it first with `--arg restore --arg
q7f-dock-20261107-a`, then the 2026-11-06 phase if needed.

| Artifact | SHA-256 |
|---|---|
| Entry | `b3d17d269d8255ed21d02092e1200f98396470b28ba465ab34040a7b77c8c950` |
| Package | `c7259613a59a8f214d24ab07eb8de74134d0f5033053fa00120a95b42e138ce7` |

## UI update 2026-11-06

Phase `q7f-dock-20261106-a` replaced only the entry DLL and `res/quiet-home`
through `recipes/q7f-update-ui.sh`, keeping the previous UI in the new phase
directory. Registry rows and Home/startup were read, not written. Undo it first:

```sh
python3 tools/q7f_access.py --host TV_LAN_IP \
  --script recipes/q7f-update-ui.sh --arg restore --arg q7f-dock-20261106-a
```

| Artifact | SHA-256 |
|---|---|
| Dock entry | `641db5903ff5dfd67768cda7280398315dbe9d0fa48b3f42b4cb4fcbde207ea3` |
| Dock package | `7f0082e24e480c9c37261bfb61d9e98c922393e578460e762507500057f07afb` |

## Current recovery

Current phase: `q7f-final-20261025-a`. Original backups are on the TV under
`/opt/usr/share/quiet-tizen-backups/q7f-final-20261025-a` and privately on this Mac
under `.local/backups/`. Previous immutable phases A/B/C are also retained.
Actual manual install/restore previously round-tripped all 45 original host files,
modes and the selected app flags. For the final installation, Home assignment,
the saved routing inverse, and reassignment were exercised successfully on TV.

Restore routing before restoring host files, using the same private access setup:

```sh
python3 tools/q7f_access.py --host TV_LAN_IP \
  --script recipes/q7f-home-routing.sh --arg restore \
  --arg q7f-final-20261025-a \
  --arg 2b27b21fbf359ed910e5e72d8a9a0c1c54612c6b60b62158ce9f23c992075146
python3 tools/q7f_access.py --host TV_LAN_IP \
  --script recipes/q7f-restore-manual.sh --arg q7f-final-20261025-a
```

The inverse restores the actual recorded main/Home/startup IDs and only the
backed-up host and its three flags. It refuses unknown drift and does not
replace a live registry wholesale. Retain developer access and both backup
copies through power qualification. Do not execute saved scripts as direct file
arguments on this firmware; use the provided reviewed stdin helper.

| Artifact | SHA-256 |
|---|---|
| Original entry | `4ac11223f42bc520c0101a0ab369e3ac4899b48f9af437afce59d713793974b7` |
| Final entry | `4be22b169cfe37271435c113831f2cb1630ec95b6e452348ef4c2d0ef15b6a6f` |
| Final package | `abe087dadb38a0849401cc5f9ab4268ebf4bcb9ff2b3272de306328dc3bee0ce` |
| Final original backup | `14f9ad5163c4776054a7842e43373d4988bdb05cf8705003d3332e34afa31f07` |
| Routing inverse | `2b27b21fbf359ed910e5e72d8a9a0c1c54612c6b60b62158ce9f23c992075146` |

Operational state, full session results, raw inventories, builds and proprietary
references stay ignored under `.local/`. They must not be published.
