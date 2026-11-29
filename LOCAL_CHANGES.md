# Q7F3 port

Base: jss8649/quiet-tizen commit cf518d7a9278dca7990e27756218258e44044a29.
Original licenses/NOTICE are retained. This working copy is for the owner's
TQ65Q7F3AUXXC, firmware T-RSLFDEUC-0090-1300.9.

Required applications: Samsung TV Plus (including current channel 4002) and
Stremio. Do not apply the TV Plus, voice, advertising, context, smart-extras or
light-shell cleanup groups as part of initial launcher installation.
Preserve all existing apps and settings unless a later change is authorized.

Initial deployment scope: verified backups and manual launcher testing with
Samsung Home/startup unchanged. A TV Plus shortcut must launch the existing
app; resuming channel 4002 is a separate physical acceptance test, not a
guaranteed deep link. No external backend, boot or network changes are needed.

Private runtime assemblies, original app backups, snapshots and logs belong
under ignored .local/. Never publish them. No cleanup or installation is
qualified merely by building successfully.

Host build tooling uses isolated, SHA-512-verified Microsoft .NET 6.0.428 ARM64
under `.local/toolchain/dotnet6`. NuGet sources
are disabled; these projects require no external packages.

The Q7F3 catalog selector uses live public app metadata, filters background and
factory entries, and preserves the explicit hidden-TV-Plus exception. Publisher
icons and the personalized 34-entry catalog remain ignored. Native NUI labels
replace SVG text in the main feature cards. Home/startup routing has a separate
recorded-value inverse and drift checks, with disposable actual-script tests.
See Q7F3_IMPLEMENTATION.md for current physical acceptance evidence.
