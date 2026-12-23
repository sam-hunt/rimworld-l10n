# German — RimWorld localization mechanics

Grounded across the mod family: Persona Weapons Unbound's (PWU) 2026-07-28
de generation (no preseed — the first pass), extended by Unique Weapons
Unbound's (UWU) same-day pass (re-ran every preseeded row against the
Core/Royalty/Ideology/Odyssey/Anomaly/Biotech de tars and confirmed them),
Unique Melee Weapons' (UMW) 2026-07-28 pass (resolved the two questions PWU
had left open — both weapon/RulePackDef-specific and not carried here), and
consolidated with Better Traders Guild's (BTG) 2026-08-10 generation pass
(Core + Odyssey vanilla data), which re-verified the engine mechanics
against the 1.6 assembly and corrected an earlier family claim (see
Pitfalls below). No language in this family has had a native review yet;
the one native reaction on record is the 2026-12-15 Workshop comment under
Generated-text tells.
RimWorld's language folder is `German` (tar: `German (Deutsch).tar`).

## Engine mechanics (LanguageWorker)

**`{0_indefinite}` on a label with no gender entry** (decompile-verified on 1.7:
`LanguageWorker_German.WithIndefiniteArticle`, `LoadedLanguage.ResolveGender`).
The German worker never reads the Keyed `IndefiniteForm`. A word absent from
`Male/Female/Neuter.txt` resolves **Male**, so it gets `ein ` prepended and no
inflection: a `MechWeightClassDef` label gives `ein leicht`, `ein mittel`,
`ein schwer`, `ein ultraschwer`, none of them in the gender tables. A
**Neuter** word returns the bare string with no article at all (the `_ => str`
arm), so a neuter noun in `{0_indefinite}` loses its `ein`. For an accusative
or dative slot, wrap it: `{replace: {0_indefinite}; "ein leicht"-"einen leichten"; ...}`.
`replace` is a function span, its nested `{0_indefinite}` is resolved first
into the argument buffer, args split on `;` and are space-trimmed, and
`ResolveReplace` returns on the **first** `old` the text contains (so order
overlapping prefixes longest first), the text unchanged if none matches.
Core ships the same shape (`PsychicDrone.description`:
`{replace: {0_plural}; "männlichs"-"Männer"; "weiblichs"-"Frauen"}`). It covers
only the labels you list, so a modded weight class passes through as `ein <label>`.
Core's German weight class labels are `leicht`, `mittel`, `schwer`,
`ultraschwer`. Joiner: Core `ToCommaListAnd` = `{0} und {1}`.

**Case is the German landmine, not gender** (decompile-verified:
`Verse.GrammarResolverSimple`, `LanguageWorker_German`, `LanguageWordInfo`).
`"key".Translate(args)` — i.e. any ordinary Keyed string — reaches
`GrammarResolverSimple`, not the full rulepack `GrammarResolver`. A plain
`string` arg becomes a `NamedArgument` with a null label and lands in that
class's `obj is string` branch, which supports `{0_gender ? m : f : n}`,
`{0_definite}`, `{0_indefinite}`, `{0_plural}` on a plain string, resolving
gender **from the word itself** via `LoadedLanguage.ResolveGender` →
`WordInfo/Gender/{Male,Female,Neuter}.txt` (`LanguageWordInfo.LoadFrom` reads only those three; Core's `Other.txt` and `new_words.txt` are never loaded, decompile-verified on 1.7 by Medic Warcasket, 2026-11-05) (~2450 nouns in Core), with
no arg metadata required. `WithDefiniteArticle`/`WithIndefiniteArticle`
return **nominative only** (der/die/das, ein/eine).

**Correction (2026-08-10, re-verified against the 1.6 assembly): `lookup`
IS available in a plain Keyed string, superseding an earlier family claim
that `GrammarResolverSimple` implements no `lookup` function.** A
`{name: args}` span parses as a *function* call and reaches
`LanguageWorker.ResolveFunction`, which handles `lookup` and `replace`, so
`{lookup: {0}; decline; N}` and the 2457-row `decline.txt` case forms are
available in a plain Keyed string after all (the same mechanism Russian
uses against `Case.txt`). The confirmed tables: both `WordInfo/decline.txt`
(singular) and `WordInfo/plural_decline.txt` (plural) exist in Core *and*
Odyssey, sharing the header
`NOM;1_GEN;2_DAT;3_ACC;4_NOM_DEF;5_GEN_DEF;6_DAT_DEF;7_ACC_DEF` — so index
**3** is bare accusative and **7** is accusative-with-definite-article.
Vanilla's own two uses are worth copying verbatim: every site approach
string is `Greife {lookup: {0}; decline; 3} an` /
`Greift {lookup: {0}; decline; 3} an.`, and every
`messageDefendersAttacking` is
`{0} der Fraktion '{1}' greifen deine {lookup: {2}; plural_decline; 7} an.`

**A German lookup miss is genuinely harmless, unlike Russian's**
(decompile-verified): `LanguageWorker_German` does **not** override
`TryLookUp`, so the base implementation runs, and its miss branch returns
`keyName` — the *original*, not the lowercased probe key it built. A
mod-coined label therefore passes through with its capitalization intact
and simply stays in its base (nominative) form. (`LanguageWorker_Russian`
*does* override `TryLookUp` and lowercases the key first — the two
languages genuinely differ here; don't generalize either way.) So the
vanilla `lookup`/`decline` construct is safe to reuse even for a coined
label, and for a neuter noun a miss is additionally indistinguishable from
a hit, since German neuter accusative equals nominative.

What remains true is that de's article helpers are nominative-only and a
`decline` miss falls back to the key unchanged, so restructuring an oblique
slot is still the safer default when the injected label is mod-coined and
absent from the table. This is load-bearing, not theoretical: a symbol that
resolves through `WithDefiniteArticle` prepends a bare nominative
`der`/`die`/`das`, so an English source built on "… on \<the definite
noun\>" cannot be translated literally once that noun needs an oblique
case (e.g. "auf" needs no case change but a dative/accusative-governing
preposition does) — the sentence has to be rebuilt so the injected symbol
lands in a nominative slot instead. A gender lookup that misses **defaults
to masculine** (`ResolveGender`'s `defaultGender`) — safe only for vanilla
nouns in nominative slots, never for a mod-coined label absent from the
Gender tables.

**Inside a RulePackDef the full resolver runs, so `lookup` was never in
question there** — the opposite constraint (`GrammarResolverSimple`, not
`GrammarResolver`) applies only to `.Translate()`. Vanilla de rulepacks use
`{lookup: [SOME_label]; decline; 2}` freely; it resolves a noun label but
not a proper name, so prefer restructuring over relying on it for a proper
noun. (From RulePackDef naming-grammar work in the weapon-mod siblings;
generalizes to any RulePackDef, not just their own def types.)

`PostProcessed` also rewrites a trailing English `'s` to `s` (or a bare `'`
after s/ß/z/x/ce) — a closing ASCII single quote immediately followed by
lowercase `s` is silently mangled, so never write `'{0}'s` in German prose.

`LanguageWorker_German.PostProcessThingLabelForRelic` truncates a label to
its bare head noun (via `EndsWith`) whenever the underlying item becomes an
Ideology relic, matching against a hardcoded 26-noun list: Horn, Lanze,
Pulser, Werfer, Axt, Flinte, Bogen, Revolver, Gewehr, Stoßzahn, Stab,
Hammer, Schwert, Pistole, Dolch, Büchse, Kanone, Granaten, Granate, Keule,
Säbel, Messer, Rapier, Klinge, Sense, Speer; on no match it falls back to
the substring after the last space or hyphen. This is a generic vanilla
mechanic (not tied to any mod's own defs) — relevant whenever a mod's
`ThingDef` label might surface as a relic name. Note **Waffe is not on the
list**; Schwert, Hammer, Klinge, Messer, Speer, Keule, Axt and Stab are.
**`Pluralize` is the English worker's, with the `plural` lookup first**
(decompile-verified 2026-10-11): `LanguageWorker_German.Pluralize` delegates
to `LanguageWorker_English.Pluralize`, which tries `TryLookupPluralForm`
against the active language's `plural` table (Core's `WordInfo/plural.txt`,
auto-generated from Core labels and thin: no `Sprung`, no `Einheit`, not
even `Bauteil`, so a counted `ComponentIndustrial` prints "5 Bauteils"
unless the mod ships `Bauteil;Bauteile`; tar-checked 2026-11-22) and
otherwise appends `s`. A coined compound in a `{X_plural}` slot therefore
ships as `…s` unless the mod supplies the line itself in
`Languages/German/WordInfo/plural.txt` (`Treibstoffeinheit;Treibstoffeinheiten`);
the table is assembled from every mod's language folder, lowercase file
name (see `lessons.md`). The same goes for any multi-word `def.label` a mod
hands to `Pluralize` or `{X_labelPlural}`: "antike Kryptoschlafkapsels"
(decompile-verified 2026-10-18 on 1.7.4981, Core's `plural.txt` lacks the
label), so phrase the string around the singular label rather than a
pluralized one. The `plural_decline` lookup that
`CommandReload_NoCharges` applies to that plural misses harmlessly, as
above, so the dative plural reads as the nominative plural, identical for
an `-en` plural.

## Style and corpus findings

Style rules from the vanilla de data (mandatory, apply to any Keyed string
regardless of mod domain):

- **ASCII single quotes** for cited def labels and UI labels — vanilla
  writes `Forschungsprojekt '{0}'` and `Die Quest '{0}' erfordert …`.
  Core+Royalty Keyed ship 140 single-quoted placeholders and **zero**
  German `„…"`. Never use `„ "`, `» «`, or curly quotes. Pawn names are not
  quoted.
- **If a dash is genuinely unavoidable it is an en dash `–`, never an em
  dash `—`** (20 vs 0 in Core Keyed). German joins main clauses quite
  happily with `:` and `,` instead, unlike English, so reflow into one of
  those rather than introducing a dash the English source doesn't have.
- Ellipsis is ASCII `...` (74 in Core Keyed, `…` zero).
- Descriptions end with `.`; labels and buttons take none. Player-facing
  prose is informal **du** with imperatives, never Sie — **except scenario
  prose, where Odyssey de addresses the crew as ihr/euch**
  (`TheGravship.description` and its GameStartDialog). Both registers are
  vanilla-attested; pick per context, not uniformly.
- **`reportString`s keep the trailing period and are third-person present
  verbs** — e.g. `entfernt TargetA.`, `füttert TargetB mit TargetA.` This
  is the opposite of Russian and Korean, which both drop the period on
  this string type; don't carry that habit over into German.
- `RecipeDef.label` is `X herstellen` with **no article** (Core
  `Make_ComponentSpacer` = Hightech-Bauteil herstellen); `jobString` is
  third-person `Stellt X her.` **with** a period, matching the
  `reportString` register above.
- Research labels are lowercase noun phrases (Hightech-Fabrikation, lange
  Klingen, mehrläufige Waffen, Maschinenbau, Schmieden) or verb-final
  phrases (Bier brauen, Maschinenpersona überreden).
- Units: vanilla de writes percentages **tight** (`{0}%`) and hours tight
  (`{0}h`), but watts **spaced** (`{0} W`, 6 occurrences). Copy per unit
  rather than applying one rule across the board.

**Stuff-naming inverts in German** — a generic Core mechanic, not tied to
any mod's own defs. `ThingMadeOfStuffLabel` is `{1} aus {0}` where English
is `{0} {1}` ("wooden longsword" → "Langschwert aus Holz", not "hölzernes
Langschwert"). Correspondingly de Core defines `stuffProps.stuffAdjective`
for only 9 defs, because the prepositional frame replaces the adjective,
and **every value is a bare noun built for that dative frame**: `Holz`,
`Gold`, `Granit`, `Marmor`, `Kalkstein`, `Schiefer`, `Sandstein`,
`Vakuumstein`, and decisively `Leather_Heavy` = **`dickem Fell`**, already
dative-inflected. Where `stuffAdjective` is absent, the fallback is the
stuff's plain `label`, which in German is likewise always a noun (`Stahl`,
`Plastahl`, `Uran`, `Jade`, `Silber`). Any mod defining a custom
`stuffAdjective` (or relying on the label fallback) should build on the
`aus [noun]` frame rather than trying to prepend an inflected adjective.

**Material colour labels split by kind:** vanilla capitalizes material
colours as nouns (Gold, Jade, Silber) but keeps purely descriptive colours
as lowercase adjectives (grau, schwarz).

**A pre-inflected vanilla string can be untemplatable.** Core's
`NormalQualityOrBetter` renders as "normale Qualität oder besser" — already
inflected for its one fixed use, and quality tiers are adjectives that
would otherwise need gender/case agreement with whatever noun follows. A
template built on the same pattern (e.g. "{0} quality or better") is safer
reshaped as `Qualität {0} oder besser`, putting the injected label after
the noun so no agreement is required.

## Grounded common vocabulary

Core/DLC-grounded terms usable by any mod in the family (verbatim vanilla
strings unless noted):

| English | Use | Never | Why |
|---|---|---|---|
| Cancel / Reset / Confirm / Randomize | Abbrechen / Zurücksetzen / Bestätigen / Zufällig | | Core buttons |
| Reset to defaults / default | Auf Standard zurücksetzen / Standard | Standardwerte wiederherstellen | Core `ResetBinding`, `Default` — de's settings-page verb for "reset" collides with plain `Reset`, so the keybinding-specific phrasing is the one that disambiguates |
| None | Nichts | Keine, Kein | Core `None` |
| quality / tiers | Qualität / übel·schlecht·normal·gut·exzellent·meisterlich·legendär | | Core `Quality`, `QualityCategory_*` |
| trader / orbital trader | Händler / Orbitalhändler | | Core `Silver`-era vocabulary; Odyssey `TradersGuild.description` |
| bulk / exotic goods trader | Großhändler / Händler exotischer Güter | | Core orbital `TraderKindDef`s |
| Traders will pay more/less for it. | Händler werden mehr dafür bezahlen. / … weniger dafür bezahlen. | | Odyssey WeaponTraitDef descriptions — verbatim |
| goodwill / caravan / negotiator | Ruf / Karawane / Unterhändler | Wohlwollen | Core `Goodwill`, `Caravan.label`, `Negotiator` |
| silver / market value / comms console / packaged survival meal | Silber / Marktwert / Funkanlage / Überlebensration | | Core |
| steel / vacuum / safe / power output | Stahl / Vakuum / Tresor / Leistungsabgabe | | Core |
| orbital platform / settlement platform | Orbitalplattform / Siedlungsplattform | | Odyssey `OrbitalPlatform.label`, `SettlementPlatform.label` |
| orbital settlement / settlement | orbitale Siedlung / Siedlung | | Odyssey `SpaceSettlement.label`, Core `Settlement.label` |
| shuttle | Raumfähre | Shuttle | Core `Shuttle.label`, Odyssey `Shuttles.label` (shuttle engine = Fährentriebwerk) |
| drop pod vs cargo pod | Landekapsel vs Vorratskapsel | | Core `DropPodIncoming` / `CargoPodCrash` — distinct, don't merge |
| signal jammer / sentry drone / life support unit | Signalstörer / Wächterdrohne / Lebenserhaltungseinheit | | Odyssey |
| gravship / gravlite panel / pilot console | Gravschiff / Gravlitplatte / Pilotenkonsole | | Odyssey |
| mechhive / orbital relay | Mechnest / Orbitalrelais | Mechbau | Odyssey `Mechhive.label`, `TheGravship.description` |
| hostile to {0} | Feindliche Beziehungen zur Fraktion '{0}' | | shaped from Core `QuestHostileTo` |
| {0} from {1} are attacking your {2}. | {0} der Fraktion '{1}' greifen deine {lookup: {2}; plural_decline; 7} an. | | every vanilla de `FactionDef` — verbatim; demonstrates the `lookup`/`decline` mechanism above |
| Attack {0} / Attacking {0}. | Greife {lookup: {0}; decline; 3} an / Greift {lookup: {0}; decline; 3} an. | | Core site approach strings — verbatim |
| Quest failed: [resolvedQuestName] | Quest gescheitert: [resolvedQuestName] | | Core `TradeRequest` — verbatim |
| [faction_name] became hostile to you. | Die Fraktion [faction_name] wurde dir gegenüber feindselig. | | Core `TradeRequest` — verbatim |
| starting people (ScenPart) | Anzahl Startcharaktere | | Core `ConfigPage_ConfigureStartingPawns.label` — identical English source, reuse verbatim |
| reportStrings (clean/rescue/tend/feed/hack/open/board) | entfernt TargetA. / rettet TargetA. / behandelt TargetA. / füttert TargetB mit TargetA. / hackt TargetA. / öffnet TargetA. / betritt TargetA. | | Core `JobDef`s — verbatim; an NPC-safe copy of these JobDefs can reuse them 1:1, trailing period and all |
| quest | Quest | Auftrag (that's de's word for bills/recipes) | Core `Quest`, MainButton `Quests.label` |
| relic | Reliquie | Relikt | Ideology `Relic`, `RelicOf` (reliquary = Reliquienschrein) |
| ideoligion / reform | Ideologie / Ideologie reformieren | Ideoligion | Ideology `IdeoligionOf`, `ReformIdeoligion` — de uses the plain word, no portmanteau |
| tech levels | neolithisch / mittelalterlich / industriell / Raumfahrt / Ultra / Archotech | Weltraum, Ultratech | Core `TechLevel_*`; "tech level" itself is Techstufe |
| wood / plasteel / uranium / jade / steel / silver / gold | Holz / Plastahl / Uran / Jade / Stahl / Silber / Gold | Plasteel, Plastik | Core labels — Plastahl is translated, unlike some other family languages |
| advanced fabrication (research) | Hightech-Fabrikation | | Core `AdvancedFabrication.label` — verbatim (verified 2026-08-18) |
| MPa / mm RHA (Combat Extended units) | MPa / mm RHA | Megapascal spelled out in a label | CE 16.7.4 ships no German (its `Languages/German/Keyed/Text.xml` is a stray Achtung! file), so CE's own info card shows the English `CE_MPa`/`CE_mmRHA`; DIN 1301 symbols are the same |
| blunt armor / sharp armor | Rüstung - Wucht / Rüstung - Schnitt | stumpf, scharf | Core `ArmorRating_Blunt.label`/`ArmorRating_Sharp.label`; Wucht/Schnitt are the damage classes in prose too |
| flak vest / flak jacket / frag grenade | Schutzweste / Schutzjacke / Splitterhandgranaten | Flakweste | Core labels — verbatim; the grenade label is plural in de |
| spacer-tech (attributive) | aus der Raumfahrttechnik | | Core `Plasteel.description` / `Synthread.description` render "spacer-tech" exactly so |
| Imperial (adj.) | imperial (imperiale, imperialen ...) | | Royalty `PawnKinds_Empire` (imperialer Grenadier), `Apparel_ArmorRecon.description` (imperialen Spähtrupps) |
| respirator / breathing | Atemgerät / Atmen, Atemleistung | | Odyssey research story "Atemgeräten"; Core `Breathing` = Atmen |
| sealed (airtight) | luftdicht versiegelt | | Odyssey `GravshipHull.description` "luftdichte Wand" |
| chemfuel | Sprit | | Core `Chemfuel.label` |
| mod (noun) | die Mod, feminine throughout: `Diese Mod`, `der Mod` (genitive and dative), `einer anderen Mod`, pronoun `sie`, Workshop heading `Über die Mod` | Dieser Mod, den Mod, eines anderen Mods, er, dessen | Core Keyed `ModMustLoadBefore` "Diese Mod muss ...", `ModIncompatibleWithTip`, `Stat_Source_ModReport` "aus der Mod": nine `Diese Mod`, no masculine form. Several of the family's German Workshop pages shipped the masculine until 2026-12-15 |
| Off / On / When enabled / When disabled (settings) | Aus / an / Wenn aktiviert / Wenn deaktiviert | | Core Keyed `Off`, `On`, `CommandAllowCutDesc` |
| cooldown / cells | Abklingzeit / Zellen | | Core Keyed `CooldownTime`, `MapSizeDesc` |
| Odyssey (DLC name) | Odyssey | | Core `ExpansionDef` `Odyssey.label` keeps the English name |
| Using ability: {0} (VEF `AbilityDef.jobReportString`) | setzt Fähigkeit '{0}' ein. | | VEF ships English only; third-person present like Core's `JobDef.reportString`s, trailing period kept (Shipcracker Warcasket, shipped since 2026-09-26) |
| on cooldown (a reloadable comp's `cooldownGerund`) | klingt gerade ab | | Vanilla's default for `CompProperties_ApparelReloadable.cooldownGerund`, which a mod's DefInjected carries whenever the probe lists it (Shipcracker Warcasket) |
| save / saves | Speicherstand / Speicherstände | Spielstand | Core Keyed `SaveGameDataFolder` "Ordner mit Speicherständen", `AutosavesCount`; `Spielstand` has no hit in any de tar, and ten of the family's eleven Workshop pages had it (2026-12-15) |
| mod settings | Mod-Einstellungen | | Core Keyed `ModSettings` (the main-menu button `ModOptions` is `Mod-Optionen`) |
| hero art (a Workshop credit line) | Titelbild (`Titelbild von ...`, `Titelbild und Texturen von ...`) | Heldengrafik | Not a game term: "hero art" is the page's key image, and the word-for-word `Heldengrafik` reads as pictures of heroes. Two of the family's German pages carried it until 2026-12-21 |
| right-click X (an instruction) | rechtsklicke auf X | rechtsklicke X (transitive) | Core Keyed and tips: `rechtsklicke auf die Styling-Station`, `Rechtsklicke auf bestimmte Schaltflächen`; always with `auf`. `selektiere einen Kolonisten` beside it is vanilla's own wording |
| ally / allied (faction relation) | Verbündet / verbündet (`mit ... verbündet`) | "verbündeter Ruf" | Core Keyed `Ally`, `AllyLower`. Ruf is the goodwill number, so "allied standing" is rebuilt around the relation (`seid mit euren ehemaligen Arbeitgebern verbündet`) |
| DLC / expansion | vanilla prose says Erweiterung; Workshop pages keep the players' word as a neuter compound, `das Odyssey-DLC` | die DLC | Core `Stat_Source_OfficialExpansionReport` "aus der offiziellen Erweiterung", `Anomaly.description` |
| starting colonists | Startcharaktere | Startkolonisten | Core `ConfigurePawnsMutants.label` (Anzahl Startcharaktere) |
| inspect pane | Infobereich | Infoleiste | Core `StorageTab.helpText` "oberhalb des Infobereichs unten links" |
| stat (generic noun) | Statistikwert | | Core Keyed `ScenPart_StatFactor`, `StatFactor.label` (Statistikwert-Faktor) |
| trade request (the quest, in prose) | Handelsangebot | | Core Keyed `CommandFulfillTradeOffer` (Handelsangebot erfüllen), the `TradeRequest` description "ein spezielles Handelsangebot" |
| paramedic / cleansweeper / agrihand (worker mechs) | Notfallsanitäter / Putzhelfer / Agrarhelfer | | Biotech `Mech_Paramedic.label`, `Mech_Cleansweeper.label`, `Mech_Agrihand.label`; "worker mechs" is Arbeitsmechs |
| backstory / downed | Vorgeschichte / liegt am Boden | | Core Keyed `Backstory`, `DownedLower` |
| neural heat limit and recovery rate | Limit und Rückgangsrate der Neuralhitze | Erholung | Royalty `RoyaltyTips.EltexGear` |
| map generation / world map / greenhouse | Kartengenerierung / Weltkarte / Gewächshaus | | Core and Odyssey prose (3, 44 and 2 hits) |

### Medical, tending and ability vocabulary (Core and Odyssey; Medic Warcasket, 2026-11-05)

| English | Use | Never | Why |
|---|---|---|---|
| line of sight | freie Sicht (`Freie Sicht erforderlich`, `Keine freie Sicht auf das Ziel.`) | Sichtlinie | Core Keyed `AbilityRequiresLOS`, `AbilityCannotHitTarget`, `Apparel_PsychicShockLance.description` "erfordert aber freie Sicht auf das Ziel". Shipcracker's `SCWC_VacuumBurnDesc` ships `in Sichtlinie`; switch it at its next pass. |
| casting time | Wirkzeit | | Core Keyed `AbilityCastingTime` |
| medic | Sanitäter / Sanitäterin | Medic, Mediziner | Core backstories `Paramedic45.titleShort`, `SpaceMarineMedic10.title` (Space-Marine-Sanitäter) |
| work type / assigned | Arbeitstyp (`den Arbeitstyp 'Arzt'`) / zugeteilt | Arbeitsart | Core Keyed `NeedDoctorDesc` and its siblings |
| trait (cited in prose) | Merkmal (`Merkmal: {TRAITLABEL}`) | Eigenschaft | Core Keyed `Traits` Merkmale, `TraitLabelWithDesc` |
| caring (work tag) | Fürsorge | | Core Keyed `WorkTagCaring` |
| mechanites / tend / tend quality / tend speed | Mechaniten / behandeln / Behandlungsqualität / Behandlungsgeschwindigkeit | | Core `FibrousMechanites.label` (Fasermechaniten), `TendPatient.reportString` `behandelt TargetA.`, Keyed `TendQuality`, `MedicalTendSpeed.label` |
| medicine labels (herbal / industrial / glitterworld) | Kräutermedizin / Medizin / Glitzerweltmedizin | | Core `MedicineHerbal`, `MedicineIndustrial`, `MedicineUltratech`; all feminine |
| go-juice / wake-up / heart attack / wound infection / missing body part | Go-Juice / Muntermacher / Herzinfarkt / Wundinfektion / fehlender Körperteil | | Core labels |
| doctor (work type) / manipulation / sight / pain shock | Arzt / Arbeiten / Sehen / Schmerzschock | | Core `Doctor.labelShort`, `Manipulation.label`, `Sight.label`, Keyed `PainShock` |
| wearing off (hediff stage) / dull | klingt ab / benommen | | Core `Anesthetic.stages.wearing_off.label`, `.woozy.label` |
| X in the bloodstream (drug hediff description opener) | X im Blutkreislauf. | | every Core drug high (`GoJuiceHigh`, `WakeUpHigh`, `AlcoholHigh`) |
| skill named in prose | `{Skill}-Fertigkeit` (Medizin-Fertigkeit) | Fertigkeit 'Medizin' | Core Keyed `SkillRequiredToBuild` `{0}-Fertigkeit benötigt`, `SocialSkillIs` |
| Mote (an inherited mote label) | Mote | Partikel | Core `Mote_*` labels are untranslated in de |
| Blue / Green / Pink | Blau / Grün / Rosa | | Core Keyed `Blue` blau, `Green` grün (capitalised as option labels like `Aus`); Core has no `Pink`, rosa from its descriptions (`Flamingo`) |
| trait description pawn tokens | `{PAWN_objective}` is the accusative (ihn / sie), `{PAWN_pronoun}` the nominative | | Core `Abrasive`, `BodyPurist` descriptions |

### Hemogen, sanguophage and quest vocabulary (Biotech; Hemophage Warcasket, 2026-11-22)

| English | Use | Never | Why |
|---|---|---|---|
| hemogen / hemogenic / sanguophage | Hämogen / hämogenisch / Sanguophage (pl. Sanguophagen) | | Biotech `Hemogen.label` (GeneCategoryDef), `Hemogenic.label`, `Sanguophage.label` (XenotypeDef, PawnKindDef), `Sanguophage.description` |
| drain (hemogen) | Entzug / entziehen | | Biotech `HemogenDrain.label` `Entzug von Hämogen`, Keyed `DrainRate` `Entzugsrate`, `CommandAutoRepairDesc` `entzieht ihm Energie` |
| hemogen craving / base hemogen gain | Hämogen-Verlangen / Basis-Hämogengewinn | | Biotech `HemogenCraving.label`, Keyed `AbilityHemogenGain` |
| deathrest / bloodfeeder / bloodfeed | Todesschlaf / Blutsauger / Blut saugen (ability), Blutmahlzeit (prisoner mode) | | Biotech `Deathrest.label` (every def type), `Bloodfeeder.label`, `Bloodfeed.label` per def type |
| sanguophage master / thrall | Sanguophagenmeister / Sanguophagenmeisterin; Diener | | Biotech `Script_SanguophageShip` letters and description (switched on `sanguophage_gender`), `SanguophageThrall.label` |
| crashed shuttle | abgestürzte Raumfähre; letter label `Raumfähre abgestürzt` | Shuttle | Core `ShuttleCrashed.label`, Biotech `sanguophageShuttleCrashedLetterLabel` |
| pyrophobia / fire terror / panic-fleeing fire | Pyrophobie (gene) / Feuerterror (mental break) / panische Flucht vor Feuer (mental state) | | Biotech `FireTerror.label` on the GeneDef and on the MentalBreakDef, `PanicFleeFire.label` |
| UV sensitivity (mild / intense) | leichte UV-Anfälligkeit / hohe UV-Anfälligkeit | | Biotech `UVSensitivity_Mild.label`, `UVSensitivity_Intense.label` |
| blood pumping / blood loss / bleeding rate | Blutproduktion / Blutverlust / Blutung | | Core `BloodPumping.label` (PawnCapacityDef, vanilla's own reading), `BloodLoss.label`, Keyed `BleedingRate` |
| torn off (injury destroyed label) | Abgerissen | | Core `Scratch.injuryProps.destroyedLabel` (`destroyedOutLabel` Herausgerissen, `Cut` Abgeschnitten, `Bite` Abgebissen) |
| intellectual (work tag) / will kill (cursor) | Intellekt / Wird töten | | Core Keyed `WorkTagIntellectual`, Biotech Keyed `WillKill` |
| "will kill {PAWN_objective}" | no vanilla pronoun to copy: Biotech's `WarningPawnWillDieFromBloodfeeding` is `Blutsaugen wird {PAWN_nameDef} töten.`; a key whose English has `{PAWN_objective}` uses the accusative row above (`wird das {PAWN_objective} töten`) | | see `lessons.md` on placeholder parity |

## Grounded common vocabulary, VFE Pirates warcasket domain (coined in Shipcracker Warcasket's 2026-09-26 pass, extended by Toxin Warcasket's 2026-10-13 and 2026-10-22 passes; 2026-10-28)

VFE Pirates ships English only, and every VFEP term here is a family coinage
pending native review. Every warcasket set in the family (Shipcracker, Toxin,
Medic, Overlord, Hemophage) renders these terms alike so the sets read as one
family in-game; a change is made here first and each set's shipped files
follow at its next pass. A set's own name, its Workshop title and its own
coinages stay in that repo's glossary.

**One community German pack exists and the family has not adopted it**
(read 2026-12-21 from a local subscription during Unique Melee Weapons'
Workshop page review): "Vanilla Factions Expanded - Pirates - Deutsch" by
Erdnussbrot, Workshop id 3295203638, `supportedVersions` 1.3 to 1.5 with no
1.6 load folder; whether it loads on 1.6 or 1.7 is unverified. It is
Workshop-only, so read it from
`steamapps/workshop/content/294100/3295203638/1.5/Languages/German/` after
subscribing. This supersedes the earlier note about a pack with id
2810180496, whose files were never available. The pack's renderings:

- warcasket = **Kriegsläufer** (m.), used for every label, the trait, the
  research projects and the prose; no coffin word anywhere.
- label pattern `<Set>-Kriegsläufer`, `<Set>-Kriegsläufer-Schultern`,
  `Kriegsläufer-<Set>-Helm`; foundry `Kriegsläuferplattform`; research
  `Spacer-Kriegsläufer`, `Spezialisierte Kriegsläufer`, `Kriegsläuferwaffen`.
- weapons `Kriegsläufer-Breitschwert`, `Kriegsläufer-Schwerkrafthammer`,
  `Kriegsläufer-Pumpgun` (slugthrower), `Kriegsläufer-Ladungslanze` (vanilla's
  charge lance is `Impulslanze`).
- set names: `Belagerungsbrecher`, `Wächter` and `Sarkophag` agree with the
  family's; Aerial, Barrage, Hazard, Brute and Controller stay English.
- its own slips, not to be copied: `Kataphrag` (Royalty has `Kataphrakt`),
  the siegebreaker shoulders labelled as the Barrage set, a stray genitive in
  `Kriegsläufer-Controller-Helms`, three untranslated `Warcaskets` in
  descriptions and one short description left wholly in English.

Why Kriegsläufer was not taken over (the reviewer's assessment, 2026-12-21):
Core's `AncientWarwalker*` ruins are **Kampfläufer** in vanilla de
(`antiker Kampfläufer-Torso`), so Kriegsläufer sits one prefix from a vanilla
term that English keeps distinct from a warcasket, and it drops the sealed-in
sense (the pack's own trait text reads "ist in einem Kriegsläufer begraben").
Sam's decision the same day: keep the family's `Kriegssarg` rows for now so
this mod stays consistent with the shipped sets. Still open for a native
ruling: Kriegssarg, the pack's Kriegsläufer, or the untranslated `Warcasket`
that the French native review chose because VFEP's own labels are English.

| English | Use | Why |
|---|---|---|
| warcasket | Kriegssarg (m.), pl. Kriegssärge | Literal war + coffin, mirroring the English compound and vanilla's war- → Kriegs- pattern (`MeleeWeapon_Zeushammer` = Kriegshammer). Does not collide with Core's coffin furniture, whose label is `Sarcophagus` = Sarkophag ("Sarg" appears only inside that def's description, never as a label in Core, Royalty or Odyssey). Masculine, like every label head in the sets, so the Gender-table miss default (masculine) is correct. Rejected: Kriegssarkophag (collides with Sarkophag and doubles up in VFEP's Sarkophag set), Kriegskapsel (vanilla casket = Kapsel, but loses the coffin sense and reads as a drop pod), Panzersarg (invites a tank reading and clashes with Schulterpanzer), Kampfsarg (Kriegs- mirrors the English war- and vanilla's Kriegshammer), Kriegsrüstung / Kriegshülle (lose the sealed-coffin sense; Rüstung is vanilla's generic armor), the English loan (vanilla de translates its coined nouns: Plastahl, Sprit). |
| compound rule for Kriegssarg | always hyphenated to a set name or part: `<Set>`-Kriegssarg, Kriegssarg-Helm, Kriegssarg-Hülle, Kriegssarg-Schulterpanzer, Kriegssarg-Gießerei | Durchkopplung once a set prefix is present; kept uniform in descriptions too so labels and prose match. |
| `<set>` warcasket / shoulders / helmet (label pattern) | `<Set>`-Kriegssarg / `<Set>`-Kriegssarg-Schulterpanzer / `<Set>`-Kriegssarg-Helm | VFEP's `<set> warcasket <part>` label pattern. |
| pauldrons / shoulders / shoulder pads | Schulterpanzer | Ordinary German armor term for VFEP's "warcasket shoulders" and the Workshop "shoulder pads". Rejected: Schultern (reads as the body part), Schulterstücke (reads as uniform epaulettes). |
| warcasket shell | Kriegssarg-Hülle | Per the compound rule. |
| warcasket foundry | Kriegssarg-Gießerei | foundry = Gießerei per Core `FoundryApprentice76.title` = Gießereilehrling. Rejected: Kriegssargschmiede (Schmiede is vanilla's smithy), Kriegssarggießerei unhyphenated (hard to read). |
| warcasket slugthrower | Kriegssarg-Schrotflinte (f.) | **Coined** (Medic Warcasket, 2026-11-07): the Kriegssarg- compound rule plus Core `Gun_PumpShotgun` = Schrotflinte (VFEP describes it as an upscaled pump shotgun). Pending native review. |
| entomb | einsargen | Real German verb (to put into a coffin), derived directly from Kriegssarg. The Workshop page's "weld" stays einschweißen, as in English. Rejected: einschließen (too weak), einmauern (walling in, wrong image), bestatten (burial). |
| spacer warcaskets / specialised warcaskets (VFEP research labels, cited in prose) | 'Raumfahrt-Kriegssärge' / 'spezialisierte Kriegssärge' | Core `TechLevel_Spacer` = Raumfahrt; single-quoted as a cited label per this file, lowercase adjective start per its research-label rule. |
| VFEP set names | Belagerungsbrecher (siegebreaker), Rohling (brute), Wächter (guardian), Kontrolleur (controller), Sarkophag (sarcophagus), Luft-Kriegssarg (aerial), Kataphrakt (cataphract; Kataphrakt-Entwurf, Kataphrakt-Chassis), Gefahrenschutz (hazard; Gefahrenschutz-Kriegssarg, das Gefahrenschutz-Set) | Plain coinages hyphenated to Kriegssarg per the compound rule, all pending native review except Sarkophag (Core `Sarcophagus` label) and Kataphrakt (Royalty `Empire_Fighter_Cataphract.label` = Kataphrakt, `Apparel_ArmorCataphract.label` = Kataphraktrüstung). Gefahrenschutz renders the hazmat set as "hazard protection". |
| 7th generation / 10th generation (VFEP's two chassis) | die Kriegssärge der 7. Generation / das Raumfahrt-Chassis der 10. Generation | Shipcracker's and Toxin's prose; VFEP's dashed aside on the 7th generation is reflowed as "die zwar untereinander austauschbar sind, im Set aber besser funktionieren". |
| Specialized warcasket shell / pauldrons / helmet with superior protection and worse weight (VFEP's 7th-generation opener) | Eine spezialisierte Kriegssarg-Hülle / Spezialisierte Kriegssarg-Schulterpanzer / Ein spezialisierter Kriegssarg-Helm mit überlegenem Schutz und höherem Gewicht | Toxin Warcasket's shipped `shortDescription`s; plain description wording. |
| Specialized spacer-tech warcasket shell / pauldrons / helmet with standard protection (VFEP's 10th-generation opener) | Eine spezialisierte Kriegssarg-Hülle / Spezialisierte Kriegssarg-Schulterpanzer / Ein spezialisierter Kriegssarg-Helm aus der Raumfahrttechnik mit Standardschutz | "aus der Raumfahrttechnik" is Core's "spacer-tech" (main table); Shipcracker's variant ends "mit verbesserter Stoßverteilung" for its "improved impact dispersion"; "standard" as in Shipcracker's Standardschild. |
| the 10th-generation paragraph (VFEP's lore paragraph shared by every spacer-tier description) | Die Kriegssärge der 10. Generation gingen eigentlich aus erbeuteten Piratenmodellen hervor, ... selbst über Generationen hinweg. | Translated, no pack; the full text is Toxin Warcasket's shipped Keyed `TXWC_SpacerLoreGeneration` in `1.6/Languages/German/`. power armour = Powerrüstungen (Core `Fabrication.description`); dreadnoughts = wandelnde Schlachtschiffe; "armour series" = Baureihen. |
| pilot (the wearer) | Pilot | Core/Odyssey (Pilotenkonsole, Pilotenassistent); Shipcracker's prose. |
| spacer armor and insulation / shield bubble / spacer components (what a spacer-tier set carries) | Raumfahrt-Panzerung und -Isolierung / Schutzschild / Hightech-Bauteile | Core `Insulation_Cold.label` (Isolierung), `Make_ComponentSpacer.label` (Hightech-Bauteil); Schutzschild per Core `Apparel_ShieldBelt.description` "persönlichen Schutzschild". |

Pending native review for the whole family: Kriegssarg, Kriegssarg-Gießerei,
einsargen, Schulterpanzer, the coined set names and the two research labels
(the community pack above differs on every one except three set names). The
set-specific coinages each repo lists stay pending there.

## Pitfalls and lessons

- **Resolved conflict (lookup availability):** an earlier family note
  (from UWU's and PWU's 2026-07-28 passes) claimed
  `GrammarResolverSimple`/`LanguageWorker_German` "implements no `lookup`
  function," making case declension unreachable outside a RulePackDef.
  BTG's 2026-08-10 pass, re-verified against the 1.6 assembly, corrects
  this: `lookup` **is** available in a plain Keyed string via
  `LanguageWorker.ResolveFunction`, with `decline.txt`/`plural_decline.txt`
  as the backing tables (see Engine mechanics above). The corrected finding
  wins; do not restructure around the old "no lookup" premise.
- **RulePackDef namer lists must tag each entry with its grammatical
  gender.** Vanilla de namer grammar marks every noun with an `|M|`/`|F|`/
  `|N|` prefix and strips it later with `{replace:}` to emit the right
  article/adjective ending; an unmarked entry leaves nothing for the
  `{replace:}` slot to match and produces a broken name. (From weapon-mod
  namer work; generalizes to any RulePackDef namer list that needs gender
  agreement, not just weapon names.)
- **Attributive adjectives fed into RulePackDef concatenation must be bare,
  uninflected stems** — the resolver appends `-er`/`-e`/`-es` (strong
  declension) or `-e`/`-en` after a definite article (weak declension), so
  a stem already ending in `-e`/`-er`, containing a space, or actually a
  noun breaks the concatenation. This differs from a bare Keyed adjective
  used standalone (e.g. a gizmo label), which vanilla writes uninflected
  with no markers at all — check which context a given field feeds before
  choosing a form.
- Never write `'{0}'s` — see `PostProcessed`'s `'s`-rewrite above; the
  checker cannot see this, it's a runtime string mangling.
- A gender/case miss on a mod-coined label is forgiving in German (masks
  as masculine nominative, or passes through unchanged on a `lookup` miss)
  but never assume the same shape holds in another family language —
  Russian's `TryLookUp` override lowercases the key on a miss, which German
  does not do.

- **A coined charge noun that is not masculine needs a `WordInfo/Gender`
  line** (2026-10-13, Toxin Warcasket): `Stat_Thing_ReloadPerCharge_Desc`
  and `Stat_Thing_ReloadDestroyOnEmpty_Desc` switch on `{CHARGENOUN_gender}`
  and a table miss is masculine, so `Spriteinheit` prints "einen
  Spriteinheit" until `WordInfo/Gender/Female.txt` lists `spriteinheit`
  (lowercase, no comment lines). A neuter noun goes in `Neuter.txt` the same
  way: the loader maps it to `Gender.None`, which `ResolveGenderSymbol` sends
  to the third option, so `{CHARGENOUN_gender ? einen : eine : ein}` prints
  `ein Medizinkit` (Medic Warcasket, 2026-11-05). Core's own `Giftladung` is in the table;
  see `lessons.md` for the mechanism.
- **Unresolved: `{0_gender ? m : f : n}` on a plain string** (Medic
  Warcasket, 2026-11-05). The engine paragraph above says a string arg
  resolves its gender from the word; `lessons.md` says the construct resolves
  only for a Def, Pawn or Gender arg and logs "Could not resolve symbol" on a
  positional string. The 1.7 `GrammarResolverSimple` has a `case "gender"`
  in its `obj is string` branch, which supports this file, so the lessons
  claim may concern how a positional `{0}` is named rather than the string
  branch. One in-game check settles it; until then no family string relies
  on the construct.

## Generated-text tells

Catalogued in Medic Warcasket's 2026-11-05 pass from the Core + Odyssey de
tars (comments stripped; "desc" = every DefInjected `.description` outside
`BackstoryDef`, about 335k characters; "Keyed" about 236k characters with
`{...}` grammar constructs removed before counting punctuation). Each
category of `English.md` § 2, as it shows up in German, then calque.

1. **The same sentence frame on every setting.** Vanilla's tooltip openers
   do vary, but within a small set of plain frames: `Passe die ...` (17),
   `Die Menge ...` (12), `Ein Multiplikator ...` (11), `Wenn aktiviert,` (10),
   `Wie viel ...` (8), `Die Anzahl ...`, `Wie oft ...`, `Wie lange ...`,
   `Wie stark ...`. A `Wie ...` / `Die ...` opener is native; the tell is a
   second identical clause appended to every tooltip (what happens to an
   in-flight value, a "selbst wenn" rider).
2. **"Ob ..." openers (Whether).** 1.1 per 100k in Keyed, 0.3 in
   descriptions; `Ob dieses ...` opens only four yes/no info-card
   explanations (`Stat_Thing_Fence_Desc`, `PackAnimalExplanation`). A
   settings toggle takes `Wenn aktiviert, ... Wenn deaktiviert, ...` (ten
   vanilla Keyed tooltips).
3. **Telegraphese.** German vanilla is itself terse: descriptions average
   9.6 words per sentence, under 1% of sentences exceed 25 words, and
   subjectless verb-first fragments are native (`Kann ...` opens 116
   description sentences, `Benötigt ...`, `Ermöglicht ...`, `Erzeugt ...`).
   So a clipped verb-first sentence is not a tell here. The tell is the
   opposite: long English-length sentences carried over whole, with two
   relative clauses and a `denn` / `daher` / `dank` pivot (see calque).
4. **Balanced tricolons and aphoristic closers in lore.** Vanilla lore ends
   on a fact (`Diese Art von Rüstung wird häufig von ... getragen.`), never a
   pointed closing line. `nicht nur ..., sondern auch ...` occurs twice in
   all Core DefInjected, both in backstories.
5. **Sentence-initial participle clauses.** `Ausgestattet mit ...`,
   `Entwickelt für ...`, `Gebaut, um ...` and their kin open no vanilla
   sentence at all (0 in descriptions, 1 in Keyed). Vanilla starts with the
   noun: `Eine Powerrüstung mit mehrlagigen Plastahlplatten, die ...`; 39% of
   descriptions open with `Ein` / `Eine`.
6. **Hyphenated coinages and genitive chains.** Hyphenated compounds run 39
   per 100k in descriptions (82 in Keyed, mostly `{0}-Fertigkeit`-style UI
   compounds); a warcasket set's label pattern alone pushes a mod's text to
   several times that, so every prose compound beyond the labels should be a
   closed compound (`Trägermechaniten`, like Core's `Fasermechaniten`) or
   phrased out (`System für Mechanitenverbände`). Stacked genitives
   (`die Farbe der Effekte des Verbands der Rüstung`) run 3.3 per 100k in
   descriptions; keep to one genitive per noun phrase.
7. **Semicolons, colon pivots and parenthetical asides.** In descriptions
   2.1 semicolons, 9.9 colons and 6.3 opening parentheses per 100k. Keyed
   uses colons and parentheses freely in UI frames (`Krankheit: {0}`,
   `(noch {TIME})`) but almost never a semicolon in prose (28.8 per 100k,
   nearly all in list-like dev strings). En dashes are rare (16.6 per 100k
   in descriptions, em dashes 0). Join clauses with a comma and `und`.
8. **Signature phrases repeated across surfaces.** The connective pivots are
   the German instance: in the vanilla descriptions `dank` runs 1.8 per
   100k, `daher` 4.5, `denn` 2.1, `sobald` 1.2, `sowie` 1.2, `jedoch` 6.5,
   `sorgt für` 3.5, `ermöglicht` 4.1; this pass's first draft ran `dank`,
   `daher` and `denn` at about 20 to 27 per 100k. One pivot per text block,
   and `deshalb` or a new sentence over a chain of them.
9. **Over-explanation.** Vanilla tooltips state the stat and stop; the
   `Hinweis:` rider exists (`Difficulty_RaidLootPointsFactor_Info`,
   `BillRequiresMayVary`) but only where a rule would truly surprise.
10. **Modder vocabulary.** Vanilla names the player's concepts: `Arbeitstyp`
    (Keyed `NeedDoctorDesc`: `Weise einem Kolonisten den Arbeitstyp 'Arzt'
    zu.`), `Merkmal` for a trait (`TraitLabelWithDesc`), `zugeteilt` for a
    work assignment. `Definition`, `Def`, `Comp` never appear in player text.

**Calque** (English clause order under German words). The signs in this
language: a relative clause hung on every noun where vanilla starts a new
sentence (vanilla `der/die/das` relatives 245 per 100k, `welche` only 1.2:
`welche` as a relative pronoun is itself a translation tell); the English
"after X found that Y" order kept as `..., nachdem ... festgestellt hatte,
dass ...` instead of German's cause-first order (`Das Programm verlor ...
Deshalb wurde ...`); `um ... zu` purpose clauses used less than vanilla
(61 per 100k) because the English "to" was rendered with a relative clause;
English possessives rendered with `von` (`die Wunden von TargetA`, 18.5 per
100k in vanilla, mostly with proper names) where a possessive pronoun or a
genitive reads natively; formal `Sie` (zero in the whole tar; player prose is
`du`, 43 per 100k in descriptions, 194 in Keyed).

**What a native reader flagged** (BetterTradersGuild's Workshop page drew a
"most of the text doesn't make sense" comment from a German speaker on
2026-12-15; the page was grammatical and its game terms matched vanilla, so
these are what made correct German read as nonsense, found again across the
ten sibling pages the same day):

- **A collocation carried over word for word.** `verbündetem Ruf` (allied
  standing: Ruf is a number, a faction is verbündet), `lebendige Bewohner`
  (living inhabitants: says they are alive), `Möglich!` (Possibly!),
  `bestellen das Gewächshaus` (a field is bestellt, a greenhouse is
  bewirtschaftet), `leisten echte Arbeit` (do real work), `geborenes
  Mitglied` (born member). Each word is right and the pair is not German.
- **A phrase attached to the wrong noun.** `verschicken Lieferaufträge per
  Raumfähre mit Ruf und Silber als Belohnung` reads as jobs sent out by a
  shuttle that carries the reward; `kostet Chips von den Mech-Bossen` reads
  as a price paid to the bosses. Give the reward or the source its own verb
  (`... und belohnen dich mit Ruf und Silber`, `Chips, die Mech-Bosse fallen
  lassen`).
- **English "it" and "them" with no German antecedent.** `Wie bekomme ich
  es?` under a masculine set name, `um sie anzugreifen` opening an FAQ entry,
  `dessen Vakuumregeln` pointing back at a mod. Name the thing: `das Set`,
  `die Händlergilde`, `die Vakuumregeln der Mod`.
- **The mod's English initialism.** `die BTG-eigene Kartengenerierung` on a
  page titled `Bessere Händlergilde`: the German title never introduces the
  letters. Write `diese Mod`. Other mods' names stay as they are.
- **A stacked compound where German would use a phrase.**
  `Siedlungsinnenräume`, `Orbitalhandelsanfragen`,
  `Einzelmerkmal-Beschränkungen`, `Kartengenerierungsbeute`: write
  `Innenräume in ihren Siedlungen`, `Merkmale, die nicht allein stehen
  dürfen`. `konfigurierbar` is correct and stiff beside `einstellbar`, which
  also echoes `Mod-Einstellungen`.
- **An English " - " clause break rendered as a semicolon.** The page then
  breaks the no-new-semicolons rule the source never tested. End the
  sentence or join with `und`.
- **A reviewer's trap, not a tell:** `von vorderster Front aus führen` is the
  frame `von ... aus` (from the front line), not the verb `ausführen`, and
  vanilla's capacity names are nominalised verbs (`Sehen`, `Atmen`,
  `Arbeiten`), so `das Sehen des Piloten` is the game's own word. Do not
  "repair" either.
