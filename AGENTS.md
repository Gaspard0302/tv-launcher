# Instructions for coding agents

This repository contains **Quiet Home**, a native Tizen .NET 6 / NUI launcher
and guarded deployment toolkit for Samsung Tizen TVs, derived from
`jss8649/quiet-tizen` (`cf518d7a9278dca7990e27756218258e44044a29`) with the Q7F3
dock redesign (rotating wallpapers, customizable dock & app grid, on-TV
Arrange mode, optional Open-Meteo weather, Quick Settings, and pure-Python SDB
transport).

Use this file together with [README.md](README.md).

## Read first

- **Installing on a TV:** [README.md](README.md),
  [docs/01-inventory.md](docs/01-inventory.md),
  [docs/02-access.md](docs/02-access.md),
  [docs/04-launcher.md](docs/04-launcher.md), and
  [docs/09-recovery.md](docs/09-recovery.md).
- **Maintaining the reference Q7F3 installation:**
  [TV_CONTEXT.md](TV_CONTEXT.md), [MAINTENANCE.md](MAINTENANCE.md), and
  [Q7F3_IMPLEMENTATION.md](Q7F3_IMPLEMENTATION.md).
- [docs/03-cleanup.md](docs/03-cleanup.md) describes optional upstream cleanup
  groups that are **not** used by default. Never apply cleanup groups, disable
  the sidebar/browser, or install the settings bridge unless the TV owner
  explicitly asks for them.

## Local toolchain and checks

Local work (reading, editing, testing, building) never contacts or modifies a
TV. There is no deploy-on-save and builds never deploy.

- Python 3.12+ (standard library; optional `Pillow` for raster artwork/wallpapers
  when macOS `sips` is unavailable).
- Isolated Microsoft **.NET 6.0.428 SDK** (`global.json` pins `6.0.428`; NuGet
  sources are disabled in `NuGet.Config` and zero external packages are needed).
- `./dev` uses `.local/toolchain/dotnet6/dotnet` or `$TV_DOTNET`:
  - `./dev check` — prints versions and checks private local prerequisites.
  - `./dev test` — runs the Python unit test suite and C# catalog/navigation/settings tests.
  - `./dev payloads` — compiles the open-source temporary-root access payloads.
  - `./dev build` — compiles `BixbyPromotion.dll`, `QuickLaunch.dll`, `Probe.dll`
    and assembles `.local/package/` (requires the four private Tizen DLLs pulled
    from the target TV into `.local/tv-framework/`).
- In a source-only checkout without `.NET 6.0.428`, run the Python unit tests
  directly with `python3 -m unittest discover -s tests -v`.

## Non-destructive defaults

- Preserve all installed apps, streaming logins, native Samsung Settings
  (`org.tizen.menu`), Samsung TV Plus, and the browser by default.
- Quiet Home reuses the backed-up `com.samsung.tv.bixby-promotion` package
  identity. It must **never** appear on any disable list.
- Never globally disable `org.tizen.menu`. Unsupported quick controls direct the
  user to native Advanced Settings rather than reimplementing them.

## Mandatory order for any TV operation

Opening a repo or starting a chat never triggers TV changes. Only connect to a
TV when the owner asks and supplies their explicit TV IP and on-screen firmware
string. Work in this order and **stop at the first mismatch**:

1. **Fresh read-only inventory** on the owner's explicit TV LAN IP: model code,
   exact firmware string from *Settings → Support → About This TV* (an operator
   declaration — never guess or fake it), Tizen/kernel/.NET runtime version,
   installed app IDs, `com.samsung.tv.bixby-promotion` owner/SMACK/hash, and
   current Home/startup selectors (`Probe.dll` main handler + `vconftool`).
   Never scan the LAN or reuse another TV's profile blindly. If the model or
   firmware differs from the tested profiles under `profiles/`, stop and present
   the compatibility report before creating an adapted profile.
2. **Verified immutable backups** before any write, stored both on the TV under
   `/opt/usr/share/quiet-tizen-backups/<phase>` and locally under
   `.local/backups/`. Never overwrite or delete an original backup to make a
   retry succeed; inspect what happened or create a new phase name.
3. **Scoped plan and inverse first**: record exact file paths, registry rows,
   and flags to touch, and write/verify the field-specific rollback before
   mutating anything. Rollbacks must check for drift and refuse unknown changes;
   never replace a live SQLite registry wholesale with an old database file.
4. **Manual launch before Home/startup**: install and launch Quiet Home manually
   first so the owner can verify rendering, remote navigation, apps, and native
   Settings on screen. Only assign Home/startup (`q7f-home-routing.sh`) after
   owner confirmation.
5. **UI-only updates** on an already-installed launcher use
   `recipes/q7f-update-ui.sh` (replaces only `BixbyPromotion.dll` and
   `res/quiet-home/`, never writes registry rows or Home/startup, and snapshots
   the previous UI for `restore`).

## Hard limits

- Never flash firmware, touch the bootloader or partitions, modify
  `/etc/passwd`, or replace Samsung's SDB verification key.
- Never kill all processes, clear streaming-app data, log users out, remove
  credentials, or disable OS updates as a shortcut.
- Do not assume UID 0 defeats SMACK, signed-executable enforcement, or secure
  boot. Runtime `systemd` masks do not survive restart.
- Run SDB/root sessions sequentially, one at a time. Keep each script well under
  the 30-second budget and let session cleanup checks finish before any restart
  or standby. A failed script may have completed earlier filesystem steps:
  inspect before retrying.
- Q7F3 / native SDB transport: commands over 400 bytes are staged automatically.
  A peer reset (`CNXN`) is retried only before `OPEN`, never after a command is
  sent. Samsung UEP rejects unsigned script-file arguments, so recipes must run
  through stdin (`sh -s`).
- Never claim a build was TV-tested unless it actually ran on the TV. Compiling
  cleanly proves build compatibility, not rendering, playback, or power-cycle
  behavior. Do not promise zero bugs.

## Private data and publication

Everything device-specific is gitignored and must stay local: `.local/`
(toolchain, `tv-framework` DLLs, backups, `deployment-state.json`, session logs,
builds), `launcher/assets/app-icons/`, `launcher/assets/wallpapers/`,
`launcher/assets/logos/`, `launcher/assets/apps.local.json`, and
`launcher/assets/home.local.json`.

The tracked `launcher/assets/apps.json` and `launcher/assets/home.json` are
public examples only. Before any commit, inspect tracked files for IP addresses,
device/account IDs, serial numbers, personal paths, screenshots, logs,
proprietary binaries, and database snapshots. Keep `LICENSE`, `NOTICE.md`,
`licenses/`, and `docs/provenance.md` intact.
