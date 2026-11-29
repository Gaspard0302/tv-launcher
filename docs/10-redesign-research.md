# Quiet Home redesign research

Research date: 2026-10-25. This is a local research record, not an installed-state update.

## Requested scope

The owner chose the launcher and favorite-title shortcuts first. A replacement
Stremio client is a later possibility. Desired content is the owner's IMDb
watchlist and top-50 Sci-Fi, Thriller and Comedy collections. Fable is required
for UI work and plan review. No TV deployment was requested in this research
step. Preserve all native apps, settings and the existing recovery boundaries.

The shared watchlist is publicly readable and contains 165 titles as retrieved
on this date. The snapshot and account link are private; keep personal catalogs
under `.local/`. Watchlist membership is not evidence of viewing history or a
rating by the owner.

## Interface references and code reuse

- [Apple tvOS 26 announcement, June 2025](https://www.apple.com/ca/newsroom/2025/06/apple-tv-brings-a-beautiful-redesign-and-enhanced-home-entertainment-experience/):
  cinematic artwork with glass on navigation and controls. A visual reference,
  not a source of redistributable Apple artwork or implementation code.
- [Stremio Modern Glass](https://github.com/Fxy6969/Stremio-Glass-Theme):
  v26.0.1 released February 2026. Desktop Stremio Enhanced theme. No license
  established in its v26 root during inspection: inspiration only.
- [aberhamm/liquid-glass-react](https://github.com/aberhamm/liquid-glass-react):
  MIT, release commit 0.2.1 July 2026. Browser/React material reference; does
  not run inside Tizen NUI. Any adapted code needs attribution and MIT notice.
- [Callstack Liquid Glass](https://github.com/callstack/liquid-glass): MIT,
  v0.8.2 September 2026, Apple-native effects with platform fallback. Not a
  Samsung rendering implementation.
- [NuvioTVSmart](https://github.com/NuvioMedia/NuvioTVSmart): GPL-3.0,
  Samsung Tizen and LG webOS client. [1.2.9](https://github.com/NuvioMedia/NuvioTVSmart/releases/tag/1.2.9)
  released October 20, 2026, improves Home performance, focus and detail layouts.
  Strong TV-navigation and potential separate-client reference. It is not a
  skin for the installed Stremio app. No code has been imported.

Indexed X/Twitter searches did not yield a reliable recent relevant announcement.
Older mirrored glass-library posts do not establish new 2026 capabilities.

Implementation inference: use original NUI translucent gradients, bright rims,
soft shadows and modest focus scale initially. Real-time refraction and blur
need independent performance evidence on the TV. Keep focus clear without
relying on translucency or animation alone.

## Title launch boundary

[Stremio's deep-link specification](https://github.com/Stremio/stremio-addon-sdk/blob/master/docs/deep-links.md)
documents `stremio:///detail/{type}/{id}/{videoId}`, where omitting `videoId`
opens a title/episode list. Cinemeta identifiers are IMDb title IDs; episode
identifiers can be `tt…:season:episode`. The document explicitly warns that
support differs by platform; its `autoPlay` description is Android TV-specific.

Stremio Web has title-detail routes and the Stremio video library includes a
[Tizen playback implementation](https://github.com/Stremio/stremio-video/tree/master/src/TizenVideo).
Neither fact establishes an incoming app-control handler in the installed
Samsung app. Samsung's receiver must accept and handle the control. Passing a
URI or receiving a successful launch return code is not proof the title opened.

Direct title/episode navigation on this TV remains unverified. Do not label a
card “Play” when it only opens Stremio's home screen. Keep content identity and
the platform launch adapter separate. A future requested TV test must use the
fresh explicit-IP inventory, existing backup checks, narrow reversible scope,
and evidence workflow in MAINTENANCE.md.

## IMDb and recommendations

[Stremlist](https://github.com/leo-mathurin/stremlist), ISC, turns public IMDb
watchlists into Stremio catalogs with caching, sorting and filters. It is a
relevant integration/code reference, not a UI skin. Using its hosted service
would share configured list details with that provider; nothing was configured.

[AIOMetadata](https://github.com/cedya77/aiometadata), GPL-3.0, provides richer
catalogs/artwork and tracker integrations; v3.7.0 was released October 21, 2026.
A hosted addon endpoint can be an integration boundary instead of copying its
implementation into this launcher. No addon/account was installed or changed.

IMDb officially supports [list exports](https://help.imdb.com/article/imdb/track-movies-tv/faq-for-the-list-feature/GNQMN47VZSE7KW38)
and [ratings exports](https://help.imdb.com/article/imdb/track-movies-tv/faq-for-imdb-ratings/G67Y87TFYYP6TWAV).
Its [commercial API](https://data.imdb.com/documentation/api-documentation/getting-access/)
is an AWS Data Exchange metadata product. No documented consumer OAuth API for
full personal watchlist/history read-write synchronization was found.

The [IMDb Watched FAQ](https://help.imdb.com/article/imdb/new-features-updates/mark-as-watched-faq/GR2SD7Y4LZVNHUVH)
explains that watch history is private. Public watchlists and ratings do not
supply complete history or episode progress. Stremio's [Trakt integration](https://blog.stremio.com/stremio-tech-update-28-trakt-scrobbling-2-way-sync-more/)
is a possible later history source; it must be validated on this Samsung build.

## Category ranking definition

Proposed initial rule: IMDb feature films in the selected genre, at least
25,000 votes, sorted by displayed IMDb user rating descending; keep the first
50 in IMDb's returned order, including its tie ordering. This is a dated genre
ranking, not IMDb's official Top 250 algorithm and not personalized advice.
Series remain available in the owner's watchlist. A separate series ranking
can be added if requested. Store the query, retrieval date and ranking rule
with the local catalog, and show stale/offline state honestly.

Example source query:
[IMDb Sci-Fi films](https://www.imdb.com/search/title/?genres=sci-fi&num_votes=25000%2C&sort=user_rating%2Cdesc&title_type=feature).

## Status

Research and the private watchlist snapshot are complete. UI code has not been
changed. Fable's plan brief is prepared; the initial external call was blocked
by automatic approval review pending explicit consent to share source and the
nonpublic project brief with the saved Claude/Hubvisory account. The owner was
asked for that specific consent. No TV access, account changes or deployment
occurred.
