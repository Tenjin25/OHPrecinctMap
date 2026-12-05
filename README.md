# Ohio Election Atlas

An interactive Ohio election atlas for exploring county, congressional, state house, and state senate results across multiple cycles.

The project is built to answer a few practical questions quickly:

- Where is each party actually strong, and how strong is that strength?
- Which places are stable anchors versus recurring battlegrounds?
- How do statewide races look when they are re-aggregated into current or alternate district lines?
- Where do downballot and top-of-ticket patterns split apart?

## What You'll Find

The atlas is designed for people who want more than a red-blue snapshot.

- County-level election history for statewide and federal races.
- District-level re-aggregations for congressional, state house, and state senate maps.
- Alternate line years, with congressional views using 2022 or 2026 lines and legislative views exposing 2022 or 2024 line vintages as appropriate.
- Contest-by-contest comparisons that make it easier to spot ticket-splitting, regional drift, and structural partisan advantages.
- Hover and detail views that surface vote totals, margin, winner, and trend context.
- County detail views now include Ohio-specific Census population context based on cleaned county estimate data.

In practice, most visitors will probably use it to look for:

- The suburban rings around Columbus, Cincinnati, Cleveland, Dayton, Akron, and Toledo.
- Appalachian and river counties that behave differently from the metros.
- Lake Erie shoreline counties that can swing harder than the rest of northern Ohio.
- Places where statewide Democrats remain competitive even when district lines are structurally Republican.
- Legislative districts that look safer or shakier than their statewide reputation suggests.

## Margin Categories

The atlas uses named margin bands rather than only raw percentages. These are based on the absolute Democratic-Republican margin.

| Category | Margin |
| --- | --- |
| `Tossup` | under `0.50%` |
| `Tilt` | `0.50%` to `0.99%` |
| `Lean` | `1.00%` to `5.49%` |
| `Likely` | `5.50%` to `9.99%` |
| `Safe` | `10.00%` to `19.99%` |
| `Stronghold` | `20.00%` to `29.99%` |
| `Dominant` | `30.00%` to `39.99%` |
| `Annihilation` | `40.00%` and up |

The party label is attached to the category name, but the current tooltip keeps that presentation cleaner: it shows a compact winner line, raw vote totals, and candidate rows instead of spelling out long-form labels like `Safe Republican` or `Lean Democratic` inside the card.

## How To Read The Map

The colors are meant to do two things at once:

- Hue shows which party is ahead.
- Intensity shows how large that lead is. The deeper the color, the higher the margin of victory.

That means a pale district is not just "close" in a general sense. It is close within a specific competitiveness bucket. Darker shades indicate bigger cushions; lighter shades indicate more fragile control.

This matters because Ohio has a lot of places that are not tossups, but are still politically meaningful:

- `Tilt` and `Lean` areas are the first places to flip when the environment changes.
- `Likely` and `Safe` areas often decide whether a good year becomes a wave.
- `Stronghold`, `Dominant`, and `Annihilation` zones show where each party is banking raw margin.

## What The Atlas Is Good For

- Comparing the same contest across different map types.
- Understanding whether a district is naturally competitive or only appears that way because of line-drawing.
- Finding the counties and districts that consistently overperform or underperform a party's statewide baseline.
- Identifying where Ohio's political geography has hardened and where it still moves.
- Seeing how presidential, senate, gubernatorial, and judicial races diverge from one another.

## Notes

- District results are aggregated from precinct-level inputs wherever available.
- Precinct overlays now have their own prebuilt precinct-contest JSON payloads under `data/precinct_contests`, so county-view precinct coloring can load actual precinct election results directly.
- The 2022 state house and state senate carryover files are now rebuilt against the 2022 Census legislative geometries, rather than the older 2020 legislative shapes.
- Older statewide contests on congressional, state house, and state senate views now use historical `vtd10` geometry-based carryover crosswalks where available, which sharply reduces dropped precincts in 2010-2020 district reaggregations.
- Some views compare older elections against newer line vintages so users can inspect how the same electorate would map onto different districts.
- `Major Metros` quick jumps are meant for city-centered commuter and media-market regions, while `Broad Regions` are meant for larger macro-regions such as `Northwest Ohio`, `Appalachia`, or `South Central Ohio` that capture shared political geography beyond a single metro.
- County population context is sourced from the cleaned Census-style county estimate file at `data/CO-EST2025-POP-39-clean.csv`, generated from the raw workbook with `scripts/clean_county_population_estimates.py`.
- Ohio population-context buckets now call out Lake Erie growth counties, Appalachian and river slow-growth counties, and the broader Central Ohio / outer-suburban growth corridor that includes places like `Delaware`, `Union`, `Fairfield`, `Licking`, `Pickaway`, `Madison`, `Morrow`, and `Knox`.
- The atlas intentionally emphasizes margin structure and geography, not just who won.

## Update Log

### 2026-12-05

- Imported Ohio's November 3, 2026 official precinct canvass for eight statewide races, including the special U.S. Senate election. County results now sum the certified precinct votes, replacing election night figures.
- Added official precinct overlays and statewide-race district aggregations on every supported line vintage: 2022 congressional and legislative, 2024 congressional and legislative, and 2026 congressional. District-level U.S. House, Ohio House, and Ohio Senate results on their election-era lines now sum the official precinct canvass directly.
- The source workbook omits precinct-level write-ins. District-wide statewide-race totals use weighted precinct crosswalks, with changed precinct codes assigned from 2026 district ballots or district relationships. The older-line assignments use overlap estimates where direct crosswalks are absent, so these district aggregations are estimates. See `data/2026/official_import_report.json` for coverage counts by line vintage.
- The existing precinct geometry matches 8,640 of the 8,834 official precinct codes. The remaining 194 precincts are included in county and district totals but need updated boundaries before they can be drawn individually on the precinct map.
- Reimport with `python scripts/import_2026_official_precincts.py path/to/2026statewide-races-by-precinct.xlsx`. The normalized precinct CSV and an import report are under `data/2026`.

### 2026-11-07

- Clarified that the 2026 U.S. Senate race is the special election for the remainder of JD Vance's term, ending January 3, 2029, and paired its shift and trend comparisons with the same seat's 2022 result.
- Added clearly labeled unofficial 2026 county results for governor, U.S. Senate, attorney general, auditor, secretary of state, treasurer, and both Ohio Supreme Court races from the Ohio Secretary of State election-night reporting feed.
- Added unofficial 2026 district totals for U.S. House on the 2026 congressional plan and for Ohio House and Ohio Senate on the 2024 legislative plans.
- Precinct-level 2026 results and statewide-race reaggregations into districts remain unavailable until Ohio publishes the official canvass files; 2026 entries are labeled `Unofficial` in the atlas until then.

### 2026-07-02

- Refreshed the fly-to example banner, chips, and desktop search placeholder so the atlas now spotlights `Miami` in the Miami Valley, `HD 44` in Northwest Ohio, and `SD 33` in the Mahoning Valley.
- Replaced the older `Franklin`, `HD 3`, and `SD 15` example prompts in both the mobile and desktop fly-to UI with the newer regional examples.
- Bumped the static asset/data cachebuster again so GitHub Pages and browser caches pick up the refreshed fly-to examples immediately.

### 2026-07-01

- Hooked the atlas to cleaned Ohio county population estimates and added Ohio-specific county Census context in the county detail UI.
- Replaced leftover non-Ohio population narratives with Ohio regional buckets, including Lake Erie growth, Appalachian and river slow-growth counties, and a broader Central Ohio growth corridor.
- Expanded the growth-corridor treatment to include additional fast-growing counties such as `Pickaway`, `Madison`, `Morrow`, and `Knox`.
- Added a fresh static asset/data cachebuster so GitHub Pages and browser caches pick up the latest atlas build immediately.
- Fixed an async contest-selector rebuild race that could append duplicate contest options after fast search/filter or view refreshes.
- Added broad macro-region quick jumps for `Northwest Ohio`, `Northeast Ohio`, `North Central Ohio`, `Central Ohio`, `Southwest Ohio`, and `South Central Ohio`.
- Renamed the `Youngstown` quick jump to `Mahoning Valley`.
- Expanded `Greater Toledo` to include `Henry County`; `Fulton County` was already part of the region.
- Replaced technical CSA-style display names with friendlier public-facing labels such as `Greater Cincinnati`, `Greater Cleveland`, and `Tuscarawas Valley`.
- Split desktop quick jumps into labeled groups: `Major Metros`, `Broad Regions`, and `Small Metros & Micros`.
- Hid district-line toggles in county mode so the county view only shows controls that affect the active map.
- Limited congressional district-line toggles to the supported `2022` and `2026` options while keeping `2024` available for state house and state senate views.
- Fixed the Senate trend timeline so it only shows contests from the active same-seat sequence instead of mixing both Ohio Senate classes together.

### 2026-06-30

- Added a smaller-city quick-jump tier for `Lima`, `Findlay`, `Mansfield`, `Athens`, `Marietta`, `Portsmouth`, `New Philly`, and `Steubenville`.
- Converted the major metro quick jumps to broader Ohio CSA-style county footprints, then refined the visible labels so they read naturally for users.
- Tightened several regional quick jumps, including `Appalachia`, `Southeast`, `Lake Erie`, `Miami Valley`, and `Upper Ohio Valley`, to better match Ohio political geography.
- Replaced a duplicate Mahoning/Youngstown jump with a dedicated eastern-river region focused on the Steubenville side of the state.
- Updated statewide legislative labels so state house and state senate views show the correct post-election caucus leaders for the relevant cycle.
- Filtered legislative contest dropdowns so 2022 state house/state senate elections do not appear on 2024 legislative lines, and 2024 chamber elections do not appear on 2022 lines.
- Added a dedicated precinct-contest build flow so precinct overlays can load real precinct election data directly from prebuilt JSON payloads instead of depending only on county aggregates.
- Fixed precinct overlay contest loading so county-view precinct shading can pull from the new precinct contest payloads.
- Rebuilt older congressional and legislative carryover aggregations using historical `vtd10` geometry-based crosswalks, improving district reaggregation for older statewide contests and reducing dropped precincts.

## CVAP data attribution

Citizen Voting Age Population (CVAP) totals use the U.S. Census Bureau's 2020-2024 American Community Survey five-year CVAP Special Tabulation. Precinct and legacy-boundary aggregates use the Redistricting Data Hub's **2024 CVAP Data Disaggregated to 2020 Census Blocks**.

- Census source: https://www.census.gov/programs-surveys/decennial-census/about/voting-rights/cvap/2020-2024-CVAP.html
- Block-level source and processing: https://redistrictingdatahub.org/

Credit: **U.S. Census Bureau; Redistricting Data Hub.**

## Legend layout (September 2026)

The map key now uses the same expandable, scrollable category-row layout as Margin Categories for Winners, Flips, Shift, and Demographics. Each row pairs a named category with its map color and a short range or interpretation. Population Change uses the same layout where that mode is available.

Shift retains its 15-step diverging spectrum and separates Democratic and Republican movement at 0.5, 1, 5, 10, 15, 20, and 25 percentage points. Movement below 0.5 points is near-white; the 25-point-and-higher category is named **Extreme**. The blue/orange colorblind palette follows the same directional bins.

## Change history

See [CHANGELOG.md](CHANGELOG.md) for dated interface and data updates.
