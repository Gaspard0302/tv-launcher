# Fable review of final Q7F3 installation

The owner authorized Claude CLI/Fable on 2026-10-25. Two separate read-only
reviews ran with `claude-fable-5-1`, restricted file tools and empty MCP config,
using sanitized source bundles. Original TV binaries, raw backups, account
data, identifiers and publisher images were excluded. Results exited normally
with success and is_error=false; full private reports remain under `.local/`
references to the temporary review directory.

Deployment review found retry guards that retained a stale inverse/unpack
directory after rollback or a failed preflight. Actual-shell regression tests
failed before the fixes and pass after them. Fable's follow-up confirmed both
fixes and coverage; a second clarification corrected its initial oversight of
the newly supplied preflight-cleanup test. Original backups are not overwritten.

UI review found an unsafe settings exception path, stale clock on resume,
uncached feature artwork, missing edit reset and assumed setting value domains.
These were corrected. Fable confirmed no remaining code blocker or introduced
functional error in the supplied final source. Parent verification: 46 Python
tests, C# catalog/navigation/native-failure/domain checks, and matching-reference
launcher build with zero warnings/errors.

Remaining acceptance is on the actual TV: final-build navigation and artwork,
native settings/controls, Home from native apps, full restart and standby/wake.
The reviews do not establish physical rendering, media or power behavior. No
claim of universal absence of bugs is made. Every current consumer app and the
native browser/settings routing are preserved; no cleanup group is applied.
