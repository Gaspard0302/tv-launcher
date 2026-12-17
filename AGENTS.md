# Quiet Home

Tizen .NET launcher and guarded deployment tools for Samsung TVs. `./dev test` needs the pinned .NET SDK; without it run `python3 -m unittest discover -s tests`. Neither contacts a TV.

## Before anything touches a TV

Only when the owner asks, and gives the TV's IP and the firmware string shown on its screen. Never scan the network or guess the firmware. Stop at the first mismatch.

1. Take a fresh read-only inventory. If the model or firmware differs from `profiles/`, report it and stop.
2. Make verified backups on the TV and in `.local/backups/`. Never overwrite one to make a retry pass; use a new phase name.
3. Write and check the rollback before the change. It must refuse unknown drift. Never put a whole old registry database back.
4. Install, launch by hand, and let the owner look at the screen. Only then assign Home or startup (`recipes/q7f-home-routing.sh`).
5. For a UI-only update use `recipes/q7f-update-ui.sh`.

Run one root session at a time. A failed script may have finished its first steps: inspect before retrying. Never flash firmware, replace Samsung's SDB key, log anyone out or turn off updates. Do not apply `docs/03-cleanup.md` or the settings bridge unless the owner asks for them.

Say "tested on the TV" only if it ran there. The reference TV is described in `TV_CONTEXT.md` and `MAINTENANCE.md`.
