# TV context

Snapshot of the installed state as of 2026-10-25. The authoritative record is
the ignored `.local/deployment-state.json`; if it disagrees with this file,
trust it and update this file.

## Device

| Item | Value |
|---|---|
| Model | Samsung TQ65Q7F3AUXXC |
| Firmware | T-RSLFDEUC-0090-1300.9 |
| Platform | Tizen 9, ARMv7, Linux 5.4.261, .NET 6.0.9 on the TV |
| Profile | profiles/tq65q7f3auxxc-1300.9.json |
| Current phase | `q7f-final-20261025-a` |

The other profile in profiles/ belongs to a different model and is reference
only. Any model or firmware difference means stop and investigate; do not adapt
scripts on the fly.

## What is installed

- Quiet Home replaces the backed-up Bixby Promotion entry and resources and
  uses that package identity. It is assigned as default Home and startup app.
- Samsung's app, media, display and settings framework keeps running. No
  always-on root service, Mac-side server, settings bridge or cleanup group.
- Library: 33 consumer apps plus a TV settings entry, 34 entries over three
  pages. Services and factory screens are excluded. 41 artwork resources.
- Native Stremio and Samsung TV Plus remain installed with data intact.
- QuickLaunch was built for provenance only and is not installed.
- Samsung settings buttons, the sidebar and the browser remain enabled.

## Verified on the TV

- Default Home and startup assignment, and the saved routing inverse plus
  reassignment, exercised successfully.
- Actual XF86Home key returns from Samsung settings, Stremio and TV Plus to
  Quiet Home with Stremio focused.
- All three library pages, native Advanced settings via the D-pad path with
  compositor focus, launch and return-to-Home for Stremio and TV Plus.
- Owner previously confirmed native playback with sound and TV Plus channel 4002.
- Final process stayed alive through 22 page changes; all 41 cached artwork
  resources stayed Ready without cache growth. This is a short test, not a
  long-duration leak test.
- Final audit: 35 selected records unchanged, original backup integrity, and
  all three Home selectors confirmed. Real passwd and SDB-key hashes unchanged
  after every root session.

## Still pending (owner's physical tests)

- Full restart qualification.
- Standby and wake qualification.
- After both: re-check app-preload values, service conditions and the three
  Home selectors. A process surviving once is not proof of persistence.
- HDMI video switching is unqualified: no HDMI video device was connected.

Keep developer access and both backup copies until these pass. No review or
test run proves the absence of bugs; treat future reports as expected.

## Dock redesign (installed 2026-11-06, updated 2026-11-07 as `q7f-dock-20261107-a`)

The "dock" redesign over rotating nature wallpapers is installed. Home is the
top row of one grid of all apps and shortcuts; Down scrolls into the full list;
Up from the dock reaches Arrange and Settings pills. Arrange saves the order to
`order.txt` in the launcher's own app data directory (delete it to return to
the default order).

Verified on this TV: the new entry runs, the 42 cards and 12 wallpapers load
without config, library or order errors, arrow navigation follows the
configured order, the Arrange/Settings bar is reachable, and the Home key returns
from Stremio to the first card. Home/startup and app flags are unchanged.
The 2026-11-07 update adds a Paris weather line (Open-Meteo works from the
launcher even though its package lacks the internet privilege), TV Plus channel
cards (Sky News International 4571 in the dock, BFM TV 4002) and short app
names, and drops the Stremio show cards: Stremio's TV app ignores incoming
links. Selecting Sky News and Football hands over to TV Plus and the browser and
Home returns. Not yet verified: that the right channel and page actually
appear, saving an arranged order, animation smoothness, cold restart and
standby/wake.

The update used `recipes/q7f-update-ui.sh`, which replaces only the entry DLL
and `res/quiet-home`, snapshots the previous UI into the new phase directory,
and is undone with its `restore` mode. Roll back this phase before older ones.

## Recovery pointers

Originals are on the TV under
`/opt/usr/share/quiet-tizen-backups/q7f-final-20261025-a` and locally under
`.local/backups/`. Earlier phases A/B/C are retained and immutable. The restore
order is routing first, then host files, using `tools/q7f_access.py` with
recipes/q7f-home-routing.sh and recipes/q7f-restore-manual.sh. Exact commands
and artifact SHA-256 values are in Q7F3_IMPLEMENTATION.md; do not copy the
hashes elsewhere.

## Code map

| Area | Files | Notes |
|---|---|---|
| Launcher UI | launcher/src/Home.cs | One persistent NUI grid (row 0 = Home dock, rows below = full list), Arrange mode, Quick Settings overlay, app/browser/Stremio launches, Home handling, clock |
| Home items | launcher/src/HomeItems.cs, launcher/src/Weather.cs, launcher/assets/home.json (public example), home.local.json (ignored, installed) | Shortcut config (Football website, Continue watching, TV Plus channels, weather place), order merge, grid navigation |
| App library | launcher/src/AppLibrary.cs | Catalog models and validation |
| Settings | launcher/src/SettingValues.cs | Safe read fallback and pure setting value/domain/range helpers; native API calls live in Home.cs |
| Not installed | launcher/src/QuickLaunch.cs, launcher/probe/ | Provenance and diagnostics only |
| Catalog assets | launcher/assets/apps.json (public example), apps.local.json (ignored, installed), launcher/assets/app-icons/ (ignored), launcher/artwork-sources.json | Static catalog; regenerate after app changes |
| Static art | launcher/assets/*.svg, *.png, placeholders/, fonts/ | Tracked, licensed under licenses/ |
| Catalog tools | tools/tv_app_catalog.py, tools/fetch_artwork.py | Selector keeps the hidden-TV-Plus exception |
| Build | tools/build.py, launcher/src/Home.csproj, NuGet.Config | No external packages; NuGet sources disabled |
| TV access | tools/q7f_access.py, tools/native_sdb.py, tools/tv.py, vendor/samsung_tv_root/ | Python transport; retail Intel SDB does not run on this Mac |
| Recipes | recipes/q7f-*.sh, recipes/snapshot.sh, recipes/status.sh, recipes/stop-marker.sh | Run via stdin helper only |
| Unused recipes | recipes/install-settings-bridge.sh, recipes/restore-settings-bridge.sh, tools/plan_cleanup.py | Upstream features the owner declined |
| Tests | tests/*.py (46 test cases), tests/CatalogTests.cs | Python: transport, routing, registry, preflight; C#: catalog, navigation, settings |
| Evidence | Q7F3_IMPLEMENTATION.md, reviews/, evidence/observations.json | Sanitized only |
