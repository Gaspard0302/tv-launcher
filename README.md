# Quiet Home — Native Samsung Tizen TV Launcher

A fast, ad-free, native **.NET 6 / NUI** home launcher for Samsung Tizen 9 TVs,
with a customizable 5-card dock, rotating 1080p nature wallpapers, full app grid,
on-TV card reordering, optional weather, and a Quick Settings overlay.

Quiet Home runs inside the backed-up `com.samsung.tv.bixby-promotion` package
slot on top of Samsung's existing OS, media, and settings framework. **All
installed apps, streaming logins, Samsung TV Plus, native Settings, and the
browser stay intact.** No always-on root daemon or external server is required
after installation, and every step has a drift-checked rollback.

> [!IMPORTANT]
> **Compatibility & safety first.** This is a working, audited toolkit — **not**
> a blind one-click installer for arbitrary firmware. It has been tested on
> **Samsung TQ65Q7F3AUXXC** (`T-RSLFDEUC-0090-1300.9`) and derived from
> [jss8649/quiet-tizen](https://github.com/jss8649/quiet-tizen) tested on
> **Samsung UN75U8000FFXZA** (`T-KSU2EFAKUC-0090-1300.9`), both running Tizen
> 9.0 / Linux 5.4.261 / ARMv7 / .NET 6.0.9. If your TV has a different model or
> firmware, start with the read-only inventory step and adapt a profile before
> making any write.

---

## Install with your coding agent (recommended)

Point any coding agent (Claude Code, Codex, T3 Code, Cursor, Antigravity, etc.)
at this repository and paste this prompt:

```text
Clone https://github.com/Gaspard0302/tv-launcher and read README.md and AGENTS.md before touching my TV.

Help me install Quiet Home on my Samsung TV:
1. Ask me for my TV's LAN IP, exact model code, and firmware version from Settings → Support → About This TV, and walk me through enabling Developer Mode if needed.
2. Check local prerequisites (Python 3.12+ and an isolated .NET 6.0.428 SDK), run the offline unit tests, and build the temporary-root access payloads.
3. Run a read-only inventory on my TV and compare its model, firmware, .NET runtime, Bixby Promotion package owner/SMACK/hash, and Home/startup selectors against the profiles in profiles/. Stop and show me any differences before making any changes.
4. Pull the four matching Tizen framework DLLs from my TV into .local/tv-framework/, generate my local app catalog (launcher/assets/apps.local.json), ask me which 5 apps/shortcuts I want on my Home dock and my weather city to create launcher/assets/home.local.json, and optionally fetch wallpapers and artwork locally.
5. Take verified on-TV and local (.local/backups/) immutable backups and confirm the rollback path before any write.
6. Install Quiet Home for manual launch first so I can test it on screen. Only assign it to Home and startup after I confirm everything works.
7. Keep all existing apps and native Samsung Settings intact. Do not apply cleanup groups, disable the browser/sidebar, clear app data, or alter /etc/passwd or SDB keys.
```

---

## Features

- **Home Dock + Full App Grid (`launcher/src/Home.cs`)**: Row 0 is a 5-card Home
  dock; press **Down** to dim the backdrop and browse all installed apps; press
  **Up** from the dock to reach **Arrange** and **Settings**.
- **On-TV Reordering**: Select **Arrange** to reorder any dock or grid card with
  the TV remote. Saved to `order.txt` in the launcher's own data directory.
- **Rotating Wallpapers**: Crossfades every `launcher/assets/wallpapers/*.jpg`
  (1920×1080) every 90 seconds. Includes a curated Wikimedia Commons manifest
  (`launcher/home-art-sources.json`) fetched locally at build time — nothing is
  downloaded at TV startup.
- **Clock & Optional Weather (`launcher/src/Weather.cs`)**: Large 24-hour clock,
  date, and optional Open-Meteo weather line (no account or API key required).
- **Custom Shortcuts (`launcher/assets/home.local.json`)**: Add cards for
  websites (opens Samsung Browser), direct Samsung TV Plus channel numbers
  (`major`/`minor` launch data), Stremio, or any installed app with custom
  artwork/logos.
- **Quick Settings Overlay**: Volume, Mute, Brightness, Game Mode, Sleep Timer,
  Bluetooth Controller Pairing (e.g. DualSense), Network, and Samsung's native
  Advanced Settings (`org.tizen.menu`).
- **Pure-Python SDB Transport (`tools/native_sdb.py`)**: Works on Apple Silicon,
  Linux ARM64, and x86_64 without needing Samsung's Intel-only retail SDB binary.
- **Guarded Rollback**: Every phase takes verified backups and uses
  field-specific SQL/file inverses that refuse unknown vendor drift.

---

## Prerequisites

1. **A computer on the same LAN as the TV** (macOS, Linux, or Windows; disable
   guest-network isolation or VPN split-tunneling that blocks TV → computer
   callbacks).
2. **Python 3.12+** (standard library only; install `pillow` if you want to
   download/resize wallpapers or raster logos on Linux/Windows where macOS `sips`
   is unavailable).
3. **Microsoft .NET 6.0.428 SDK** (isolated, matching the TV's .NET 6.0.9
   runtime; `global.json` pins `6.0.428` and `NuGet.Config` disables NuGet
   sources — zero external NuGet packages are needed).
   - Install cleanly into the gitignored `.local/toolchain/dotnet6`:
     ```sh
     curl -fsSL https://dot.net/v1/dotnet-install.sh -o /tmp/dotnet-install.sh
     bash /tmp/dotnet-install.sh --version 6.0.428 --install-dir .local/toolchain/dotnet6
     rm -f /tmp/dotnet-install.sh
     ```
     Or set `export TV_DOTNET=/path/to/dotnet` (version `6.0.428`).
4. **Samsung TV in Developer Mode** (see [docs/02-access.md](docs/02-access.md)):
   - Note your TV's **LAN IP** (Settings → Connection → Network → Network
     Status) and exact **Model Code** + **Software Version** (Settings → Support
     → About This TV).
   - Open **Smart Hub → Apps**, enter **`12345`** on the remote, turn
     **Developer Mode** ON, enter your **computer's LAN IP** as Host PC IP, and
     **reboot the TV** (hold Power until it restarts).

---

## Step-by-step installation guide

Everything device-specific (`.local/`, `apps.local.json`, `home.local.json`,
`app-icons/`, `wallpapers/`, `logos/`) is gitignored and stays on your computer.

### 1. Clone, run offline tests, and build access payloads

```sh
git clone https://github.com/Gaspard0302/tv-launcher.git
cd tv-launcher

# Offline tests (55 Python tests + C# catalog/home/navigation/settings tests)
./dev test

# Build the open-source temporary-root access payloads (.local/build/payloads/)
./dev payloads
```

*(Without `.NET 6.0.428` installed yet, run `python3 -m unittest discover -s tests -v`.)*

### 2. Read-only inventory on your TV

On a **TQ65Q7F3AUXXC (`T-RSLFDEUC-0090-1300.9`)**, `tools/q7f_access.py` uses
the pure-Python SDB transport (`tools/native_sdb.py`) and enforces exact model
and firmware matching:

```sh
export TV_IP=192.0.2.50   # Replace with your TV's actual LAN IP

python3 tools/q7f_access.py --host "$TV_IP" --script recipes/status.sh
```

> **Using another Samsung Tizen 9 TV?**
> - For the upstream **UN75U8000FFXZA (`T-KSU2EFAKUC-0090-1300.9`)**, see
>   [docs/01-inventory.md](docs/01-inventory.md) and
>   [docs/02-access.md](docs/02-access.md) (`tools/tv.py` + Samsung SDB).
> - For **any other model or firmware**, inspect your TV read-only first (model,
>   `/etc/prd_info.ini`, `/usr/share/dotnet.tizen/netcoreapp`,
>   `/opt/usr/apps/com.samsung.tv.bixby-promotion` owner/SMACK/SHA-256,
>   `package_app_info` schema, and `vconftool` Home/startup keys) and create a
>   matching profile under `profiles/` before running any write recipe.
> - **Transport rules on Q7F3 firmware:** inline commands over 400 bytes are
>   staged automatically; Samsung UEP rejects unsigned script-file arguments so
>   recipes are piped via `sh -s` over stdin; run one session at a time under
>   the 30-second budget and let cleanup checks finish before restarting the TV.

### 3. Pull the four matching Tizen framework DLLs

Proprietary Samsung/Tizen assemblies are never redistributed in this repo. Pull
the four runtime assemblies directly from your TV into `.local/tv-framework/`:

1. Locate them on the TV:
   ```sh
   python3 tools/q7f_access.py --host "$TV_IP" --command \
     'find /usr/share/dotnet.tizen -name Tizen.NUI.dll -o -name Tizen.Applications.Common.dll -o -name Tizen.System.dll -o -name Tizen.dll'
   ```
2. Pull each of the four matching DLLs into `.local/tv-framework/`:
   - `.local/tv-framework/Tizen.NUI.dll`
   - `.local/tv-framework/Tizen.Applications.Common.dll`
   - `.local/tv-framework/Tizen.System.dll`
   - `.local/tv-framework/Tizen.dll`

   (Using `tools/native_sdb.py`'s `pull` helper or `tools/tv.py pull`.)

### 4. Configure your apps, Home dock, weather, and artwork

1. **App catalog (`launcher/assets/apps.local.json`)**:
   - Inspect your installed apps on the TV (`package_app_info`) and generate
     `launcher/assets/apps.local.json` with `tools/tv_app_catalog.py` (keeps
     consumer apps + TV settings, drops background services/factory screens,
     shortens store taglines), or start by copying
     [launcher/assets/apps.json](launcher/assets/apps.json).
2. **Home dock, shortcuts & weather (`launcher/assets/home.local.json`)**:
   - Copy [launcher/assets/home.json](launcher/assets/home.json) to
     `launcher/assets/home.local.json` and edit:
     - `Shortcuts`: `web` (URL in Samsung Browser), `app` (installed `AppId`
       with optional TV Plus `Channel` number), or `stremio`.
     - `Weather`: `{"Name": "Your City", "Latitude": 48.8566, "Longitude": 2.3522}`
       (or omit `Weather` to hide it).
     - `DefaultOrder`: list of `shortcut:<Id>` or `app:<AppId>` keys. **The
       first 5 entries form the Home dock.**
3. **Optional wallpapers & artwork (downloaded locally, never on the TV)**:
   ```sh
   # 12 curated 1080p Wikimedia Commons nature wallpapers + sample logos
   python3 tools/fetch_home_art.py --wallpapers --logos

   # Optional publisher app icons (from launcher/artwork-sources.json)
   python3 tools/fetch_artwork.py --all
   ```
   You can also drop any custom 1920×1080 `.jpg` files directly into
   `launcher/assets/wallpapers/`.

### 5. Test and build locally

```sh
./dev test
./dev build
```

`./dev build` compiles with zero warnings/errors and writes deployable files to
`.local/package/` (`BixbyPromotion.dll`, `Probe.dll`, `QuickLaunch.dll`, and
`quiet-home/`). It never contacts the TV.

Package it for staging:

```sh
tar -czf .local/q7f-manual-package.tar.gz -C .local/package .
shasum -a 256 .local/q7f-manual-package.tar.gz
```

### 6. Back up first (on-TV + off-device)

Before modifying any file on the TV:

1. Stage `.local/build/Probe/Probe.dll`, `.local/build/Probe/Probe.runtimeconfig.json`,
   `recipes/q7f-restore-manual.sh`, and `.local/q7f-manual-package.tar.gz` into
   `/home/owner/share/tmp/sdk_tools/` (with `q7f-` prefixes expected by
   `recipes/q7f-prepare.sh`).
2. Run `recipes/q7f-prepare.sh <phase-name>` (for example `q7f-init-01`):
   ```sh
   python3 tools/q7f_access.py --host "$TV_IP" \
     --script recipes/q7f-prepare.sh --arg q7f-init-01
   ```
   *(Note: `recipes/q7f-prepare.sh` verifies the exact original
   `BixbyPromotion.dll` SHA-256 on Q7F3 firmware `1300.9`. On another TV or
   firmware, update the expected hash only after verifying the live file.)*
3. Pull `/home/owner/share/tmp/sdk_tools/q7f-original-<phase>.tar.gz` to
   `.local/backups/<phase>.tar.gz` and verify its SHA-256 matches the printed
   export hash. **Keep this backup immutable.**

### 7. Install for manual launch and verify on screen

Install Quiet Home **without** changing Home or startup yet:

```sh
python3 tools/q7f_access.py --host "$TV_IP" \
  --script recipes/q7f-apply-manual.sh \
  --arg q7f-init-01 \
  --arg "$PACKAGE_SHA256" \
  --arg "$BACKUP_SHA256" \
  --arg "$ROLLBACK_SCRIPT_SHA256"
```

Launch Quiet Home manually on the TV (see `recipes/q7f-ui-check.sh`) and verify:
- Dock, wallpapers, clock/weather, and full app grid render cleanly.
- D-pad navigation, Arrange mode, and Quick Settings work.
- Your streaming apps, Samsung TV Plus, and native Advanced Settings launch and
  return cleanly.

### 8. Assign to Home and startup (only after Step 7 passes)

Stage `recipes/q7f-home-routing.sh` to `/home/owner/share/tmp/sdk_tools/q7f-home-routing.sh`,
compute its SHA-256, and apply:

```sh
python3 tools/q7f_access.py --host "$TV_IP" \
  --script recipes/q7f-home-routing.sh \
  --arg apply --arg q7f-init-01 --arg "$ROUTING_SCRIPT_SHA256"
```

Verify the physical **Home** button, returning from apps, a full power-off
restart, and standby/wake. Keep Developer Mode enabled until all power-cycle
checks pass.

---

## Updating the UI later

Once Quiet Home is installed, customize `Home.cs`, `home.local.json`,
`apps.local.json`, or `wallpapers/`, run `./dev test && ./dev build`, pack
`.local/package/` to `/home/owner/share/tmp/sdk_tools/<new-phase>.tar.gz`, and
use the scoped UI updater (never touches the registry or Home/startup):

```sh
python3 tools/q7f_access.py --host "$TV_IP" \
  --script recipes/q7f-update-ui.sh \
  --arg apply --arg "$NEW_PHASE" --arg "$NEW_PKG_SHA256" \
  --arg "$LIVE_ENTRY_SHA256" --arg "$PREVIOUS_PHASE"
```

Undo a UI update in one command:

```sh
python3 tools/q7f_access.py --host "$TV_IP" \
  --script recipes/q7f-update-ui.sh --arg restore --arg "$NEW_PHASE"
```

---

## Full rollback (restore stock Samsung Home)

Always restore in reverse order: **UI update phases → Home routing → original
host files**:

```sh
# 1. Undo any q7f-update-ui phases (newest first)
python3 tools/q7f_access.py --host "$TV_IP" \
  --script recipes/q7f-update-ui.sh --arg restore --arg "$LATEST_UI_PHASE"

# 2. Restore original Samsung Home/startup selectors
python3 tools/q7f_access.py --host "$TV_IP" \
  --script recipes/q7f-home-routing.sh \
  --arg restore --arg "$INIT_PHASE" --arg "$ROUTING_SCRIPT_SHA256"

# 3. Restore original Bixby Promotion host files and flags
python3 tools/q7f_access.py --host "$TV_IP" \
  --script recipes/q7f-restore-manual.sh --arg "$INIT_PHASE"
```

See [docs/09-recovery.md](docs/09-recovery.md) and
[Q7F3_IMPLEMENTATION.md](Q7F3_IMPLEMENTATION.md) for full recovery details.

---

## Repository map

| Path | Purpose |
|---|---|
| [launcher/src/Home.cs](launcher/src/Home.cs) | Native .NET 6 / NUI launcher (dock, full grid, wallpapers, Arrange mode, Quick Settings, clock/weather) |
| [launcher/src/HomeItems.cs](launcher/src/HomeItems.cs) | Shortcut config loader, order merge, and grid navigation |
| [launcher/src/AppLibrary.cs](launcher/src/AppLibrary.cs) | Static app catalog model and validation |
| [launcher/src/Weather.cs](launcher/src/Weather.cs) | Optional Open-Meteo weather client and WMO icon mapping |
| [launcher/src/SettingValues.cs](launcher/src/SettingValues.cs) | Guarded native setting reads and value-domain checks |
| [launcher/assets/home.json](launcher/assets/home.json) | Public example dock/shortcut/weather config (copy to `home.local.json`) |
| [launcher/assets/apps.json](launcher/assets/apps.json) | Public example app catalog (generate `apps.local.json` from your TV) |
| [tools/q7f_access.py](tools/q7f_access.py) | Exact-model Q7F3 access wrapper using pure-Python SDB |
| [tools/native_sdb.py](tools/native_sdb.py) | Pure-Python SDB protocol client (no Intel SDB binary needed) |
| [tools/tv.py](tools/tv.py) | Upstream SDB access helper (for U8000F / retail SDB) |
| [tools/build.py](tools/build.py) | Deterministic local builder for payloads and launcher |
| [tools/tv_app_catalog.py](tools/tv_app_catalog.py) | App catalog selector from TV `package_app_info` inventory |
| [tools/fetch_home_art.py](tools/fetch_home_art.py) | Local Wikimedia Commons wallpaper & logo downloader (`sips` or Pillow) |
| [tools/fetch_artwork.py](tools/fetch_artwork.py) | Optional local publisher icon fetcher |
| [recipes/](recipes) | Guarded shell recipes (`q7f-prepare.sh`, `q7f-apply-manual.sh`, `q7f-home-routing.sh`, `q7f-update-ui.sh`, `q7f-restore-manual.sh`, etc.) |
| [profiles/](profiles) | Tested TV model/firmware profiles (Q7F3 and upstream U8000F) |
| [docs/](docs) | Deep-dive walkthroughs (`01-inventory.md` through `10-redesign-research.md`, `provenance.md`) |
| [TV_CONTEXT.md](TV_CONTEXT.md) & [Q7F3_IMPLEMENTATION.md](Q7F3_IMPLEMENTATION.md) | Reference Q7F3 installation state, verification evidence, and hashes |
| [MAINTENANCE.md](MAINTENANCE.md) | Workflow for UI edits, catalog regeneration, and safe updates |
| [AGENTS.md](AGENTS.md) | Safety rules and execution contract for coding agents |

---

## Credits and licenses

- Derived from [jss8649/quiet-tizen](https://github.com/jss8649/quiet-tizen) at
  commit `cf518d7a9278dca7990e27756218258e44044a29` (see
  [README_UPSTREAM.md](README_UPSTREAM.md)).
- Visual foundation adapted from
  [simbasjungles/free-my-tv](https://github.com/simbasjungles/free-my-tv) (MIT).
- Temporary archive-launcher access route vendored from
  [chris-ritsen/samsung-tv-root](https://github.com/chris-ritsen/samsung-tv-root)
  (Unlicense).
- Original code in this repository is MIT-licensed ([LICENSE](LICENSE)). Fonts,
  Material Symbols, and vendored access code retain their own licenses in
  [NOTICE.md](NOTICE.md), [licenses/](licenses), and
  [docs/provenance.md](docs/provenance.md). No Samsung firmware, SDB executable,
  SDK assembly, stock binary, private backup, or publisher artwork is included.
