# Steam Workshop localization conventions

Family-wide conventions for the `.steamworkshop/` folder each mod repo carries.
Nothing in that folder ships with a mod (the StageMod manifest never matches it)
or is loaded by RimWorld — it is publishing metadata for the mod's Workshop page.
An `Images/` folder beside it holds the page's gallery images, uploaded by hand.

## Description/ layout

One file per language, named after the RimWorld language folders in
`<version>/Languages/` (`English.txt`, `French.txt`, `ChineseSimplified.txt`, ...).
English is the source of truth; the others are machine-assisted first passes
pending native review. Format:

- Line 1: the Workshop title for that language
- Line 2: blank
- Rest: the BBCode description

Every language present in `<version>/Languages/` should have a description file;
check for gaps whenever a language lands. German is the exception: it ships
in game only, its players get the English page, and the checker warns about a
`German.txt`.

## Size limit: 8000 UTF-8 bytes, not characters

Steam's description save limit is **8000 UTF-8 bytes with CRLF newlines**
(what a browser textarea submits). The Workshop edit UI only counts
*characters* client-side, so an oversized paste passes the visible check and
then silently fails to save. CJK text (3 bytes/char) and Cyrillic
(2 bytes/char) hit the limit long before Latin scripts do — observed 2026-08
across the family: PWU Japanese/Korean/Russian and UWU/UMW Russian all failed
to save while every Latin-script sibling (largest: PWU French at 7988 CRLF
bytes) saved fine.

Practical budget: keep each body (everything after the title + blank line) at
or below 7700 CRLF bytes. For Russian that means roughly 2800 Cyrillic chars
of prose alongside typical BBCode/URL overhead — translations must be
noticeably terser than the English, not sentence-for-sentence. **The checker
enforces this** (error over 8000 bytes, warning within 200 bytes of it).

## Title conventions

- **Lean on vanilla vocabulary.** Each mod's English title deliberately reuses
  a vanilla term players search for (BTG: "Traders Guild"; UWU: Odyssey's
  "Unique Weapon"); every localized title must contain that language's
  vanilla-localized form of the same term. The specific anchor term is
  mod-specific — each repo's `.steamworkshop/README.md` names its own.
- **Fully localized, no English brand appended.** Workshop search is
  language-agnostic (any language's title matches regardless of UI language,
  verified 2026-08-12) and the preview thumbnail already carries the English
  name.
- **Title–settings coupling.** Each language's localized Workshop title must
  equal that language's localized mod-name Keyed value (the settings-window
  header: `BTG_Settings_ModName`, `UWU_SettingsCategory`, or the repo's
  equivalent — named in the repo's CLAUDE.md localization note). Always change
  the two together; the English pair keeps the English mod name in both.
  **The checker enforces this** (each shim names its key via
  `WORKSHOP_TITLE_KEY`), along with the file format above (both errors) and
  per-shipped-language description coverage (a warning, since Steam pastes
  are manual and CI's non-strict release gate must not fail on backlog).
  Staleness of the translated descriptions is the one part no check covers —
  the release skill's diff of `English.txt` against the last release tag
  remains the guard there.

## Publishing workflow

Steam has no API for per-language Workshop text, so updated files are pasted
manually into the Workshop page's per-language edit UI. Note Steam's own
language names differ from RimWorld's folder names: `schinese`, `koreana`,
`brazilian`, `latam`, ...

Each repo's `release` skill diffs `English.txt` against the last release tag
and refreshes the translations whenever it changed; after a release, list the
affected languages so each updated title and description gets pasted into the
Workshop edit UI.

## Description content

Translated descriptions follow the same grounding discipline as in-game
strings: vanilla-grounded terminology (see `languages/<Language>.md` and the
repo's own glossary), no new dashes the English source does not have, and
machine-assisted passes are labelled as pending native review in the repo's
`.steamworkshop/README.md`.

A Workshop page is the first text a player reads in their language and the
only text they read before subscribing, so it gets the register read of
`process.md` like any other free prose. The rules below come from the
2026-12-15 review of all eleven shipped pages in nine languages, prompted by a
native German speaker's comment that one page "doesn't make sense":

- **Name things as the game shows them.** A def label, setting name or quest
  name cited on the page is copied from the mod's own target-language files,
  and a vanilla thing from the vanilla tar. The pages had drifted from both:
  a quest called by a different word than the settings slider that tunes it,
  a scenario part under another name than its in-game label, `ファクション`
  where every vanilla ja string says `派閥`. Use one word per concept within
  a page.
- **Never use the mod's own English initialism** (`BTG`, `UWU`) in a
  translated page. The localized title does not introduce the letters, so
  they read as an unknown product. Write "this mod". Other mods' names and
  the initialisms English uses for them stay.
- **Idioms are translated by meaning.** The same handful of English phrases
  came out word for word in every language: "living inhabitants" (alive, in
  seven of the nine languages), "allied standing", "not for the faint of heart", "Safe to add /
  Not safe to remove" as a bare adjective fragment, "charging into vacuum"
  (Spanish `lanzarse al vacío` is the idiom for a leap into the void). Each
  `languages/<Language>.md` lists its own instances under Generated-text
  tells.
- **Name the antecedent.** English "it" and "them" at the start of a bullet
  or an FAQ question ("How do I get it?", "to attack them") have nothing to
  agree with in a gendered language. Repeat the noun.
- **Do not overclaim.** "Cripple" is not "annihilate" and "not safe to
  remove" is not "cannot be removed". Compatibility lines are promises.
- **Keep the line structure of `English.txt`**: the same number of lines and
  the same BBCode tags and URLs on each line. This makes a lost line visible
  in a diff. Two pages had silently dropped a compatibility bullet and a
  requirement sentence that English still carried, and the release skill's
  diff of `English.txt` did not catch them because English had not changed
  since. A sentence missing inside a line still needs the read.
- **No FAQ entry about LLM or AI assistance.** Removed family-wide in
  2026-12: it is no longer asked, and it spends bytes under the size limit.
- **Inherited terms keep their source.** Where a mod's domain already has a
  community language pack (the Vanilla Expanded packs in `lessons.md`), its
  terms are reused on the page as in-game, and the row that records the term
  names the pack. A reviewer who finds a domain term absent from the vanilla
  tar checks the glossary and the language file for that row before touching
  it, and flags an unsourced term instead of replacing it.

## When a player says a translated page reads wrong

1. **Compare the live page with the repo first.** Descriptions are pasted by
   hand, so the live text can be several revisions behind
   (`steamcommunity.com/sharedfiles/filedetails/?id=<id>&l=<steam language>`
   returns the localized page; the German page that drew the complaint still
   carried text removed from the repo a month earlier).
2. **Read the target text alone and back-translate it** before opening
   `English.txt`, or hand that read to a fresh subagent that sees only the
   target file. A reader holding the English fills the gaps the player fell
   into.
3. **Ground every game term** against the vanilla tar and the mod's own
   target-language strings, then fix the page and record what generalises in
   `languages/<Language>.md`.
4. **Check the same defects in the sibling pages and the other languages.**
   They come from the same passes, so a defect found once is usually there
   nine more times.

Two things a rewrite cannot fix, worth saying in the reply: Steam serves the
localized title and description to any client set to that language, which
surprises players because few mods localize their page, and a player who
runs the game in English does not know the official localized terms
(`Raumfähre`, `Signalstörer`), however correct they are.
