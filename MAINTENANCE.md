# Maintenance guide

How to change the launcher safely. Follow the owner's requested scope and
existing authorization. Opening this project alone never deploys anything.

## Local toolchain

The official .NET 6.0.428 ARM64 SDK lives in the ignored
`.local/toolchain/dotnet6`; private Samsung reference assemblies live in the
ignored `.local/tv-framework`. Neither is in the repository. The `./dev`
wrapper at the project root uses them:

```sh
./dev check   # prints tool versions and which private prerequisites exist
./dev test    # 46 Python tests + C# catalog/navigation/guarded-settings tests
./dev build   # compiles the launcher into local output; never deploys
```

If `./dev` or the toolchain is missing, the parent integration has not finished.
Say so rather than installing a different SDK. NuGet sources are disabled and
no external packages are required. A build with warnings is a regression; the
installed build had zero warnings and errors.

## Workflow for a bug fix or UI change

1. Reproduce from the owner's description. Map it to Home.cs, AppLibrary.cs or
   SettingValues.cs using the code map in TV_CONTEXT.md.
2. Add a meaningful regression check when needed for behavior changes in
   catalog, navigation, value domains, routing or transport. Simple cosmetic
   changes can use a clean build and visual inspection.
3. Change the code. Keep the guardrails: settings errors are caught, missing
   native sound APIs become "unavailable", binary modes and timer ranges are
   checked before writes, page disposal parks cached images before releasing
   child views, Home/resume refreshes the clock.
4. `./dev test` then `./dev build`. Report actual output; do not summarize a
   failure as a pass.
5. Hand the built package to the owner-requested deployment step below. Until it
   runs on the TV, describe the change as "built, not TV-tested".

## Regenerating the static catalog

The library is a static catalog, not a live query. After the owner installs or
removes a consumer app, the launcher shows stale entries until regenerated:

1. Owner-requested fresh inventory of installed app IDs from the TV.
2. Use the functions in tools/tv_app_catalog.py against that inventory (it is
   an importable selector module, not a standalone CLI). It selects visible main
   web apps and measured native consumer features, drops services and factory
   screens, and keeps the explicit hidden-TV-Plus exception for this firmware.
3. Output goes to the ignored apps.local.json; the tracked apps.json stays a
   public example and must not receive the owner's inventory.
4. Fetch missing publisher artwork with tools/fetch_artwork.py into the ignored
   launcher/assets/app-icons/ using launcher/artwork-sources.json. Native text
   labels are independent of SVG backgrounds, so a missing icon is cosmetic.
5. `./dev test` validates the catalog; then build and deploy as below. Update
   the entry and page counts in TV_CONTEXT.md.

## Editing Home shortcuts

`launcher/assets/home.local.json` (ignored) defines the shortcut cards and the
default order; `home.json` is the tracked public example. Each shortcut has an
`Id`, `Name`, `Kind` (`web`, `stremio` or `app`), optional `Url`, `Caption`,
`Asset` (card image in launcher/assets/), `Logo` (drawn bottom-left instead of
the name, or centred on the card with `CenterLogo`), `Background` and
`HideName`. An `app` shortcut needs `AppId` and opens that app under its own
card name. For Samsung TV Plus, `Channel` tunes a channel number (TV Plus reads
`major`/`minor` launch data; BFM TV is 4002, Sky News International 4571 on
TV Plus France). A `web` shortcut opens `Url` in the Samsung browser; an empty
`Url` shows a "set the website" notice. A `stremio` shortcut opens Stremio at
its home: Stremio's TV app does not read incoming links (checked in its
1.14.1 code), so cards cannot open a specific show. `Weather` (`Name`,
`Latitude`, `Longitude`) adds a weather line from Open-Meteo under the clock,
refreshed every 30 minutes and hidden until the first answer. `DefaultOrder`
lists item keys (`shortcut:<Id>` or `app:<app id>`); the first five are the
Home dock. An order saved with Arrange on the TV takes precedence; new items
are appended. Run `./dev test` (validates the config) and `./dev build`, then
deploy as below.

App names come from the catalog; `tools/tv_app_catalog.py` drops store
taglines after " - " or " : " (for example "Spotify - Music and Podcasts").

Artwork: `python3 tools/fetch_home_art.py --wallpapers --logos` fetches the Commons images listed in
`launcher/home-art-sources.json` into the ignored `wallpapers/` and `logos/`;
author and license go to `.local/home-art-receipts.json`. Existing files are
kept; delete one to fetch it again. The launcher rotates every
`wallpapers/*.jpg` (1920x1080) every 90 seconds with a slow crossfade.

## Deploying a change to the TV (owner-requested only)

Prerequisites, all mandatory, in this order:

1. Fresh inventory on the owner's explicit IP (recipes/status.sh via
   tools/q7f_access.py). Model and firmware must match TV_CONTEXT.md.
2. Confirm the original backups exist and are untouched, on the TV and in
   `.local/backups/`. Never modify or overwrite them. Preserve a fresh snapshot of the currently installed state for the change.
   Inspect recipe preconditions first: q7f-prepare.sh requires the original
   Samsung host and will refuse the installed launcher. The initial-install
   recipes are not a generic updater; do not restore or re-install just to
   customize the UI. Prepare/review a scoped update and inverse as needed.
3. Define scope: which files, which registry rows, which flags. Generate the
   field-specific inverse before mutation and save it under `.local/`.
4. Apply the reviewed scope through the stdin helper, using
   recipes/q7f-apply-manual.sh only when its exact preconditions match.
   For a UI-only update of the installed launcher, upload the package to
   `/home/owner/share/tmp/sdk_tools/<phase>.tar.gz` and run
   `recipes/q7f-update-ui.sh apply <phase> <package sha256> <live entry sha256>
   <previous phase>`; undo with `restore <phase>`. It never writes the registry
   or Home/startup. One session
   at a time, under 30 seconds, cleanup checks complete before any power action.
5. Verify with recipes/q7f-ui-check.sh and recipes/q7f-home-qualify.sh: UI,
   remote, all pages, native settings, app launch and return, Home selectors.
6. Record the result in `.local/deployment-state.json` and the sanitized
   summary in Q7F3_IMPLEMENTATION.md. Update TV_CONTEXT.md if state changed.

Transport facts for this firmware: inline commands above 400 bytes must be
staged; a CNXN peer reset is retried only before OPEN; scripts are piped as
`sh -s` on stdin because UEP rejects unsigned script-file arguments. Never
change `/etc/passwd`, the SDB key or firmware to make a step easier.

## Rollback

Routing first, then host files, both from the current phase, as documented in
Q7F3_IMPLEMENTATION.md. The inverse restores the recorded main/Home/startup IDs
and only the backed-up host plus its three flags, and refuses on drift. If a
later phase was created, roll back to that phase's snapshot first, then to the
original only if the owner asks. Do not reboot inside the root session.

## Things not to do without a new owner decision

- Install the settings bridge, disable the sidebar or browser, or apply any
  cleanup group. The owner declined these.
- Touch unrelated host services or network configuration.
- Change Home/startup away from the verified launcher configuration as an
  unrelated part of a cosmetic update.
- Publish anything from `.local/`, app-icons/ or apps.local.json.
