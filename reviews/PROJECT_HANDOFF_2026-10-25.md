# Project handoff review — 2026-10-25

Fable (Claude CLI) wrote AGENTS.md, TV_CONTEXT.md and MAINTENANCE.md from
sanitized installation context. The parent checked them against actual source
and recipes, corrected code ownership descriptions, removed invented approval
gates, and clarified that original-host installation recipes are not generic
updaters. No TV/Pi operations were performed for project separation.

All 733 original files/links were copied and SHA-256/mode/symlink verified.
Pre-separation source snapshots, private backups, references, artwork/catalog
and deployment state remain under ignored `.local/`. An isolated copy of the
existing official SDK makes builds independent of temporary files.

Physical full restart and standby/wake remain pending owner observation.
Adding this folder to Codex's Projects sidebar requires the owner: no project
creation API is available and computer control of Codex is disallowed.
