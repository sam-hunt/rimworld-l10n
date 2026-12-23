# Spanish (Castellano) — RimWorld localization mechanics

Grounded across the mod family: Unique Weapons Unbound's (UWU) and Persona
Weapons Unbound's (PWU) machine-assisted generation passes (2026-07-29, no
native review), Unique Melee Weapons' (UMW) own pass the same day (adds the
`RulePackDef` name-grammar findings), and Better Traders Guild's (BTG)
2026-08-10 pass, which re-verified the shared `LanguageWorker_Spanish`
findings and layered on its own Core+Odyssey vocabulary. As of the latest
pass, no native-speaker review has landed for any of these. RimWorld ships
**two** Spanish languages: `Spanish (Español(Castellano)).tar` and
`SpanishLatin (Español(Latinoamérica)).tar`. The family's target is
Castilian, so the mod folder is `Spanish` — decompile-verified against
`Verse.LoadedLanguage`, `legacyFolderName` cuts the declared name at `(`, so
the nested-paren tar name still resolves to a folder literally named
`Spanish` (same mechanism as `Japanese`/`Korean`). `SpanishLatin` is a
**separate** language with its own tar and its own `WordInfo/Gender` data
(it ships an extra `Other.txt`) — never assume a term or a rule carries
across; it needs its own grounding pass.

## Engine mechanics (LanguageWorker)

**`{0_indefinite}` on a label with no gender entry:** `una ` only for Female,
else `un `, a miss defaulting Male, so a `MechWeightClassDef` label reads `un liviano`,
`un mediano`, `un pesado`, `un ultrapesado` (decompile-verified on 1.7,
`LanguageWorker_Spanish.WithIndefiniteArticle`; the Keyed `IndefiniteForm` with its
`{0_gender ? un : una : unos: unas}` is not read). Joiner: Core `ToCommaListAnd` = `{0} y {1}`.

**`LanguageWorker_Spanish` is decompile-verified and imposes no hidden
authoring requirement** — no `PostProcessed` override (unlike German), no
particle system (unlike Korean). It overrides only `WithIndefiniteArticle`
(un/una/unos/unas), `WithDefiniteArticle` (el/la/los/las), `OrdinalNumber`
(renders `N.º`) and `Pluralize` (a `plural` table lookup, which a mod's own
`WordInfo/plural.txt` feeds too, then full rules); it
returns names unchanged. So unlike German/Korean there is no silent
string-rewrite to trip over — but also no runtime agreement help. The
`Pluralize` rules do pluralize a multi-word label on its last word only, so
`Pluralize(def.label)` or `{X_labelPlural}` turns "sarcófago de criptosueño
antiguo" into "sarcófago de criptosueño antiguos" (decompile-verified
2026-10-18 on 1.7.4981): phrase the string around the singular label
("ningún ejemplar ... de {0}"). The same rule appends to the whole string
with the accent kept (after the lookup: a final vowel takes `s`, `í`/`ú`
take `es`, a final `l r n d j s x` or `ch` takes `es`, `z` becomes `ces`,
anything else `s`), so `kit` → `kits` is safe but `inyección` →
`inyecciónes` and `dosis` → `dosises`: any `-ión` or `-sis` noun a mod
pluralizes needs its own `plural.txt` line even as one word (Medic
Warcasket, 2026-11-05). Spanish's
difficulty is gender, not case, and it shows up in two independent places:

- **Contractions are not automatic and must be hand-written.**
  `WithDefiniteArticle` is plain `"el "`/`"la "` concatenation — it does not
  contract, and does not handle the "el agua" class (feminine nouns that
  take `el`). So `de {0_definite}` renders **"de el ..."** instead of
  **"del"**, and `a {0_definite}` renders **"a el"** instead of **"al"**.
  This must be fixed by hand wherever `de`/`a` sits directly before an
  injected `[X_definite]` symbol — including in a plain `.Translate()` call,
  not just inside a `RulePackDef`. Core es fixes this 89 times with the
  colour code baked into the search pattern:

  ```
  {replace: de [RECIPIENT_definite]; "de &lt;color=#D09B61FF>el "-"&lt;color=#D09B61FF>del "}
  {replace: a [RECIPIENT_definite]; "a &lt;color=#D09B61FF>el "-"&lt;color=#D09B61FF>al "}
  ```

  Feminine (`de la pirata`) and named entities simply don't match and pass
  through untouched, which is correct. **Core es also ships a shorter,
  buggy variant** (`{replace: de [X]; ">el "-">del "}`, 20 uses in
  `RulePacks_CombatRanged`) that leaves the literal `de ` outside the match
  and renders "de del proyectil" — copy the full form only, or restructure
  so no `de`/`a` precedes a `_definite` symbol.

- **Gender agreement on injected nouns is a genuine landmine, and the
  resolver's coverage is worse than it looks.** `GrammarResolverSimple` (the
  path a plain `.Translate(args)` reaches) resolves an injected symbol's
  gender from `WordInfo/Gender/{Male,Female,Neuter}.txt`, and vanilla es
  *does* lean on this freely (20 `{0_gender ? o : a}`, 18 `{0_indefinite}`,
  9 `{0_definite}` in Core+Royalty Keyed; tables are well populated: Female
  2771 / Male 1771 / Neuter 163 lines). But those tables cover **vanilla
  nouns only**, and `ResolveGender`'s `defaultGender` is **Male** on a miss.
  A concrete check across several common injected nouns (`arma`, `calidad`,
  `característica`, `investigación`, `núcleo`, `tecnoplano`, `reliquia`)
  found **none** present in the tables — each would silently resolve
  masculine, which is wrong for every one of them (all grammatically
  feminine). Net rule, same shape as German's case problem with "gender"
  substituted for "case": **restructure so no article or agreeing
  adjective has to agree with an injected/unknown-gender value.** Leading
  with an invariant head noun works (`Personalización de {0}
  interrumpida: ...` — `Personalización` is always feminine regardless of
  what lands in `{0}`), as does dropping the article entirely (`de {0}` /
  `requiere {0}`, the es counterpart of German's `von`-frame), or quoting
  the injected value so no surrounding word needs to inflect against it
  (`requiere calidad "{0}" o mejor`). An inflected article is only safe
  when `{0}` is hard-bound to one specific, known-gender vanilla label
  (e.g. `en la {1}` where `{1}` always resolves to a feminine noun) —
  never generalize that to an unpinned placeholder.

- **`[RECIPIENT_possessive]` resolves to `su` and has NO plural form.** Core
  `Keyed/Grammar.xml` sets `Prohis`/`Proher`/`Proits` all to `su`. Spanish
  `su` agrees in number with the *possessed* noun, so the symbol is only
  safe directly before a **singular** noun (`[RECIPIENT_possessive]
  gavilanes` would ship "su gavilanes" every roll). Use the definite
  article for plurals instead (`los gavilanes`) — which is also the more
  idiomatic Spanish for referring to one's own equipment.

- **RulePackDef name-grammar gender is solved by splitting parallel symbol
  families, not by tagging nouns with inline markers.** Where German uses
  inline `|M|`/`|F|`/`|N|` markers stripped per syntactic slot, Spanish
  `NamerUniqueWeapon`-style rulepacks instead keep two parallel families —
  one masculine, one feminine (e.g. `concept` vs `conceptF`) — and write one
  full rule per gender (`[X] del [concept]` / `[X] de la [conceptF]`).
  Consequences: (1) a `namerLabels`-style symbol referenced by *both*
  genders must be a bare lowercase noun with no article or agreeing
  adjective attached, since its own gender is unknowable at the point it's
  used; and (2) any adjective that postposes onto that noun (`[X]
  [trait_adjective]`) must be **gender-invariant** — either an invariant
  ending (`-e`, `-al`, `-ar`, `-z`, `-ista`, `-ble`, `-il`: torpe, elegante,
  ornamental, ágil, veloz, brillante) or a prepositional phrase (`de oro`,
  `de jade`, `de gran tamaño`). A bare `-o`/`-a` adjective is silently wrong
  half the time. This technique generalizes to any `RulePackDef` that
  generates a name from a noun of unknown gender, not just weapons.

## Style and corpus findings

Counted against the vanilla es data (mandatory rules, confirmed
independently across the family's generation passes):

- **ASCII straight double quotes** for cited def/UI labels — vanilla writes
  `La misión se llama "{0}".` and `el botón "ordenar mods"`. Counts run as
  high as 7689 ASCII `"` against **7** curly `"` and **zero** guillemets
  `«»` in one Core+DLC sweep. Never port ja's 「」, ru's «», or zh's "".
- **Inverted opening marks are required**: `¿…?`, `¡…!` (168 / 433 hits in
  one Core sweep; ~50–60 each in narrower slices). `¿Continuar?` is
  vanilla's own exact phrasing.
- **Zero dashes.** Core+DLC contain no em dashes and no en dashes (as low
  as 2–3 hits across an entire dataset, i.e. effectively unused), so an
  English `—` must be **reflowed** into a colon, comma or new sentence —
  never converted to `–`. This is the opposite of German, which mandates
  `–`. Keep the original dash verbatim inside any `<!-- EN: -->` comment.
- Ellipsis is ASCII `...` (`…` is effectively 0).
- Descriptions/prose end with `.`; labels, buttons, stat fragments and
  section headers take none. Labels and research labels are lowercase
  noun phrases.
- **Informal `tú` with imperatives, decisively**, in settings prose and
  throughout: `Explora` 12 / `Explore` 0, `Asegúrate` 41 / `Asegúrese` 0,
  `tu colonia` 61 / `su colonia` 3, `Puedes` 40 / `Puede usted` 0, `Haz` 22
  / `Haga` 0. Never `usted`.
- **`JobDef.reportString` is a subject-less gerund WITH a terminal
  period** (`construyendo un muñeco de nieve.`, `desarmando TargetA.`;
  180/196 Core entries end in `.`) — matches zh-Hans in taking a period,
  is the opposite of ja/ko, and differs from German's third-person form.
  Verbatim Core examples worth reusing for any NPC-safe job copy:
  `limpiando TargetA.` / `rescatando a TargetA.` / `tratando a TargetA.` /
  `alimentando a TargetB con TargetA.` / `hackeando TargetA.` /
  `abriendo TargetA.` / `entrando en TargetA.` — keep the trailing period,
  and note the personal `a` appears only before *animate* targets.
- **`RecipeDef` fields each have a distinct shape**: `label` is a lowercase
  infinitive with **no article** (`fabricar fusil de asalto`);
  `description` is third-person present **with** article and a period
  (`Fabrica un fusil de asalto.`); `jobString` is a capitalized gerund
  **with** period (`Fabricando fusil de asalto.`). Like German, and unlike
  ja/ko, es job/recipe strings take terminal periods.
- **Units are per-unit, not one blanket rule** (counted over Core+Odyssey
  Keyed): percentages tight (`{0}%`), `x` tight (`{0}x`), but watts spaced
  (`{0} W`) and days/hours spaced (`{0} días`). Copy the convention per
  unit rather than generalizing from one.
- **Quality tiers are gender-inconsistent in vanilla itself** (`bueno` is
  masculine, `legendaria` is feminine) — reproduce them as-shipped; they
  are injected labels and are never expected to agree with anything.
- **Adjectives postpose and agree in gender + number** as the default
  Spanish order (`arma única`, not `única arma`).
- **Castellano spells "cost" as `coste`**, not `costo` (29 vs 1 in one
  Core sweep); pluralize as `costes`.

## Grounded common vocabulary

Core/DLC-grounded terms usable by any mod in the family (verbatim vanilla
strings unless noted):

| English | Use | Never | Why |
|---|---|---|---|
| Cancel / Reset / Confirm / Default / None / Randomize | Cancelar / Restablecer / Confirmar / Por defecto / Ninguno / Aleatorizar | | Core buttons |
| Reset to defaults | Restablecer valores por defecto | | Core collapses harder than German here: plain `Reset` **and** `RestoreToDefaultSettings` are both `Restablecer`, and `ResetBinding` = `Restablecer teclas` is keybinding-specific only — compose the "to defaults" phrase from `Default` = `Por defecto` |
| quality tiers | horrible · mediocre · normal · bueno · excelente · obra maestra · legendaria | pobre, malo | Core `QualityCategory_*` |
| trader / orbital trader | comerciante / comerciante orbital | mercader | Core, Odyssey `AsteroidLetterText` |
| bulk / exotic goods trader | mayorista / comerciante de productos exóticos | | Core orbital `TraderKindDef`s |
| goodwill / caravan / negotiator | reputación / caravana / negociador | buena voluntad | Core `Goodwill`, `Caravan.label`, `Negotiator` |
| silver / market value (running prose) / comms console / packaged survival meal | plata / valor de mercado / consola de comunicaciones / raciones de supervivencia envasadas | | Core narrative/quest text (e.g. `TradeRequest`) |
| market value (the **StatDef label**) | **Precio base** | valor de mercado | Core `StatDef MarketValue` — a real trap: the literal translation is wrong for this specific field. Narrative prose about "market value" as a concept is `valor de mercado` (row above); the StatDef's own displayed label is `Precio base`. Check which field you're filling before picking one |
| raid | asalto | incursión | Core `RaidEnemy.label`, Keyed `Raid` (`incursión` is reserved for `RaidFriendly`) |
| quest | misión | búsqueda | Core `Quest`, MainButton `Quests.label` = `misiones` |
| Quest failed: [resolvedQuestName] | Misión fallida: [resolvedQuestName] | | Core `TradeRequest` — verbatim |
| [faction_name] became hostile to you. | La facción [faction_name] se ha vuelto hostil. | | Core `TradeRequest` — verbatim |
| hostile to {0} | Relaciones hostiles con {0} | | shaped from Core `QuestHostileTo` |
| hostile / enemy / colonist | Hostil / enemigo / colono | | Core `Hostile`, `Enemy`, `Colonist` |
| No capable negotiator | No hay ningún negociador capaz | | shaped from Core `CommandTradeFailNoNegotiator` |
| shuttle | transbordador | lanzadera | Core `Shuttle.label`, Odyssey `AsteroidLetterText` |
| transport/drop pod vs cargo pod | cápsula de transporte / cápsula de desembarco vs cápsula de carga | | Core `TransportPod`, `DropPodIncoming`, `CargoPodCrash` — distinct defs, don't merge |
| orbital platform / settlement platform | plataforma orbital / plataforma de asentamiento | | Odyssey `OrbitalPlatform.label`, `SettlementPlatform.label` |
| orbital settlement / settlement / colony | asentamiento orbital / asentamiento / colonia | | Odyssey `SpaceSettlement.label`; Core `Settlement.label` is `colonia`, but running prose (e.g. `TradeRequest`'s "un asentamiento cercano") uses `asentamiento` for a faction settlement |
| signal jammer / sentry drone / life support unit | inhibidor de señales / dron centinela / unidad de soporte vital | | Odyssey (supersedes Core's older singular "inhibidor de señal") |
| gravship / gravlite panel / pilot console | gravinave / panel de gravilita / consola de piloto | gravnave | Odyssey `TheGravship` |
| mechhive / orbital relay | mecacolmena / repetidor orbital | | Odyssey `TheGravship.description` |
| steel / vacuum / safe / reinforcements / hatch / vault (sealed-valuables sense) | acero / vacío / caja fuerte / refuerzos / escotilla / bóveda | | Core, Odyssey (`AncientHatch`, `AncientSafe`) |
| garrison / outpost | guarnición / puesto de avanzada | | Core `AncientGarrison.label`, `Outpost.description` |
| colour labels (general rule) | lowercase, gender-invariant where possible: dorado, gris, jade | | Core + Odyssey `ColorDef`s |
| **purple (weapon-adjacent colour)** | **púrpura** | morado | Landmine: Core's generic `ColorDef`s say `morado`, but Odyssey's own item-specific colour defs say `púrpura` — match the nearer/more specific file, not the generic one |
| wood / plasteel / uranium / jade / steel / silver / gold | madera / **plastiacero** / uranio / jade / acero / plata / oro | plasacero, plasteel | Core labels + `stuffAdjective` — plasteel is counterintuitive, always check |
| chemfuel | **biocombustible** | químicombustible, combustible químico | Core `Chemfuel` — counterintuitive, like German's `Sprit` |
| components / advanced components | componentes / componentes avanzados | piezas | `ComponentIndustrial`, `ComponentSpacer`. Both labels are plural, and Core's `plural.txt` maps `componentes;componentes`, so a count built from the label prints "1 componentes" (`Pluralize` returns a label unchanged under two); give a counted component its own Keyed frame (tar-checked 2026-11-22) |
| tech levels (enum labels) | neolítico / medieval / industrial / era espacial / ultra / arqueoteca | espacial, ultratech, arquitec- | Core `TechLevel_*` — archotech = `arqueoteca`, ultratech = plain `ultra`, neither transliterates |
| ultratech / archotech (attributive, in prose only) | ultratecnológico / arqueotecnológico | | vanilla prose attests these; the "never ultratech" ban applies to the enum labels only |
| Structure (architect category) | estructuras | estructura | `Structure.label` is plural, exactly as in German |
| relic / ideoligion | reliquia / **ideoligión** | ideología | Ideology `Relic`, `RelicOf`, `IdeoligionOf` — es coins the portmanteau, like Russian, unlike ja/zh/de |
| techprint | tecnoplano | plano técnico, tecnoimpresión | Core `TechprintLabel` |
| research tree | árbol de investigaciones | árbol de investigación | Core `ResearchScreen` — note the plural |
| **disarm** | quitarle el arma a … | **desarmar** | Landmine: in vanilla es `desarmar` means *deconstruct/dismantle* (`Deconstruct.label` = desarmar estructuras). `DisarmedTime` = Desarmado is the only weapon sense; phrase the verb with `quitar` instead |
| haul / hauling | transporte | acarrear, acarreo | Core `Haul.label` |
| forbidden / cannot reach / reserved by | prohibido / no puede alcanzar / reservado para | | Core `ForbiddenLower`, `CannotReach`, `IsReservedBy` |
| reportStrings (clean/rescue/tend/feed/hack/open/board) | limpiando TargetA. / rescatando a TargetA. / tratando a TargetA. / alimentando a TargetB con TargetA. / hackeando TargetA. / abriendo TargetA. / entrando en TargetA. | | Core `JobDef`s — verbatim; keep the trailing period and the personal `a` before animate targets |
| starting people (ScenPart) | personas iniciales | | Core `ConfigPage_ConfigureStartingPawns.label` — identical English source, reuse verbatim |
| fueled / electric smithy vs machining table vs fabrication bench vs generic workbench | forja de leña / forja eléctrica vs mesa de maquinado vs mesa de ensamblaje vs mesa de trabajo | banco de trabajo, estación de trabajo (generic); mesa de fabricación, mesa de mecanizado (specific benches) | Core building labels — each specific bench has its own name; only the *generic* concept is `mesa de trabajo`. `Smithing` the **skill**/WorkType is `Forja` while `Smithing` the **research project** is `herrería` — same defName pattern, two different defs, two different words; check the def type before reusing a lookup |
| advanced fabrication (research) | fabricación avanzada | | Core `AdvancedFabrication.label` — verbatim (verified 2026-08-18) |
| MPa / mm RHA (Combat Extended units) | MPa / mm RHA | megapascal spelled out in a label | CE 16.7.4 es `CE_MPa`/`CE_mmRHA` — verbatim |
| blunt armor / sharp armor | Armadura - Contundente / Armadura - Cortante | | Core `ArmorRating_Blunt.label`/`ArmorRating_Sharp.label` |
| armor penetration | Penetración de armadura | Penetración de blindaje | CE es `CE_DescArmorPenetration` says blindaje; Core's armor stat is Armadura and the family's existing settings strings follow it |
| flak vest / flak jacket / frag grenade | chaleco antibalas / chaqueta antibalas / granadas de fragmentación | | Core labels — verbatim; the grenade label is plural |
| Imperial (adj.) | imperial (lowercase adjective) | | Royalty (`batallón imperial`, `desertor imperial`) |
| respirator | respirador (integrado / propio) | | No vanilla Castilian item; plain word (Shipcracker and Toxin Warcasket) |
| sealed (airtight) | hermético | | Odyssey (`paredes y puertas herméticas`) |
| wearer | portador | | Core `Apparel_ArmorMarineHelmetPrestige.description` |
| Off / Default: on (settings) | Desactivado / Por defecto: activado; the suffix is (por defecto) | Apagado | Core `Off` = `Apagado` is a power state; `Desactivado` mirrors Core `Enabled` = `Activado`, and the value can replace a number (a radius at 0). `Default` = `Por defecto` is the first table row |
| cooldown / cells / tank (settings) | enfriamiento / casillas / depósito | | Core Keyed `CooldownTime` = `Enfriamiento`, `{0} casillas`; `depósito` is plain Castilian for a fuel tank (no vanilla item) |
| Odyssey (DLC name) | Odyssey | | Core `ExpansionDef` `Odyssey.label` keeps DLC names in English |
| Using ability: {0} (VEF `AbilityDef.jobReportString`) | usando habilidad: {0}. | | VEF ships English only; a subject-less gerund with the terminal period, like Core's `JobDef.reportString`s (see the style section) (Shipcracker Warcasket, shipped since 2026-09-26) |
| on cooldown (a reloadable comp's `cooldownGerund`) | en enfriamiento | | Core Keyed `ShieldOnCooldown` = `En enfriamiento`; the field is vanilla's `CompProperties_ApparelReloadable.cooldownGerund`, which a mod's DefInjected carries whenever the probe lists it (Shipcracker Warcasket) |

### Medical, tending and ability vocabulary (Core and Odyssey; Medic Warcasket, 2026-11-05)

| English | Use | Never | Why |
|---|---|---|---|
| medic | médico (`médico de combate`) | sanitario, paramédico (a backstory title only) | Core backstories `CombatMedic82.title`, `MedicSoldier54.title`, `SpaceMarineMedic10` |
| doctor (work type) / Work tab | médico, `trabajar como médico`, `asignado como médico` / la pestaña "Trabajo" | | Core `Doctor.labelShort`, Keyed `NeedDoctorDesc`, `WorkTabChangeAllColonists` |
| work type / caring (work tag) | tipo de trabajo / cuidados | | Core Keyed `WorkTabChangeAllColonists`, `WorkTagCaring` |
| trait (cited in prose) | `el rasgo "X"` | característica | Core Keyed `TraitLabelWithDesc` `rasgo {TRAITLABEL}` |
| casting time / line of sight | Tiempo de lanzamiento / línea de visión (`Línea de visión requerida`) | | Core Keyed `AbilityCastingTime`, `AbilityRequiresLOS`, `AbilityCannotHitTarget` |
| tend / tend quality / tend speed / has nothing to tend | tratar, atender (`Atender {0}`) / calidad del tratamiento / velocidad de tratamiento médico / {0} no necesita atención | curar (for a tend) | Core `TendPatient.reportString`, Keyed `Tend`, `TendQuality`, `MedicalTendSpeed.label`, `TendingNotRequired` |
| medicine labels | hierbas medicinales / medicina / medicina mundobrillante | | Core `MedicineHerbal`, `MedicineIndustrial`, `MedicineUltratech`; the herbal label is plural, so a `{0}` fed a medicine label needs a number-neutral frame (`No hay {0} ...`, `Sin {0}`, `kits de {0}`) |
| medicine kit | kit (m., pl. kits by rule) | | Core `MedicineIndustrial.description` "Un kit de equipo médico" |
| go-juice / wake-up | neurozumo / despertar | | Core `GoJuice.label`, `WakeUp.label` |
| X in the bloodstream (drug hediff description opener) | X en el torrente sanguíneo. | | every Core drug high (`GoJuiceHigh`, `WakeUpHigh`, `Anesthetic`) |
| drug high (hediff noun) / wearing off / woozy | subidón / desvaneciéndose / atontado | | Core `GoJuiceHigh.label`, `FlakeHigh.label`; `Anesthetic.stages.wearing_off.label`, `.woozy.label` |
| heart attack / infection / missing body part | ataque cardíaco / infección / parte del cuerpo faltante | | Core `HeartAttack.label`, `WoundInfection.label`, `MissingBodyPart.label` |
| mechanites | mecanitas | mecanites | Core `FibrousMechanites.label` (mecanitas fibrosos) and its description (mecanitas aumentadoras): vanilla mixes the gender, prose leans feminine |
| severity (in prose) | gravedad | severidad (stat labels only) | Core Keyed `Stat_Thing_Drug_AddictionSeverityPerDose_Desc` vs `AddictionSeverityInitial` |
| pain shock / unconscious / manipulation / sight | en shock por el dolor / inconsciente / manipulación / vista | | Core Keyed `PainShock`, `Unconscious`, `Manipulation.label`, `Sight.label` |
| Mote (an inherited mote label) | Mota | | Core `Mote_*` labels |
| Pink (an option label) | rosa | rosado | No Core `Pink` Keyed; `Hair_Pink.label` pelo rosa (`Structure_Pink` is rosa pastel) |
| gauge | indicador | | Core Keyed `VisibleMoodDesc` "un indicador visual"; Toxin `TXWC_TankCapacityDesc` |
| suppressability (Combat Extended) | supresibilidad | | CE's own es `Suppressability.label` |

### Hemogen, sanguophage and quest vocabulary (Biotech; Hemophage Warcasket, 2026-11-22)

| English | Use | Never | Why |
|---|---|---|---|
| hemogen / hemogenic / sanguophage | hemógeno / hemogénico / sanguífago | | Biotech `Hemogen.label` (GeneCategoryDef), `Hemogenic.label`, `Sanguophage.label` (XenotypeDef, PawnKindDef) |
| hemogen drain / hemogen craving / base hemogen gain | drenado de hemógeno / antojo de hemógeno / Ganancia base del hemógeno | | Biotech `HemogenDrain.label`, `HemogenCraving.label`, Keyed `AbilityHemogenGain` |
| deathrest / bloodfeed / bloodfeeder | mortisueño (hediff `mortisoñando`) / hemoalimentarse (ability), hemoalimentar (prisoner mode) / chupasangre | | Biotech `Deathrest.label`, `Bloodfeed.label` per def type, `Bloodfeeder.label` |
| thrall | esclavo on the pawn kind, sanguiesclavo in the crashed shuttle quest | | Biotech `SanguophageThrall.label` against `Script_SanguophageShip`'s letters and description and `Interactions_Social` (`los sanguiesclavos`); quest-style prose follows the quest, a label slot the pawn kind |
| sanguophage master / crashed shuttle | maestro sanguífago / transbordador estrellado | | Biotech `Script_SanguophageShip`, `sanguophageShuttleCrashedLetterLabel`, Core `ShuttleCrashed.label` |
| pyrophobia / fire terror / panic-fleeing fire | pirofobia (gene) / terror al fuego (mental break) / huyendo por pánico al fuego (mental state) | | Biotech `FireTerror.label` on the GeneDef and the MentalBreakDef, `PanicFleeFire.label` |
| UV sensitivity (mild / intense) | sensibilidad leve a rayos UV / super sensibilidad UV | | Biotech `UVSensitivity_Mild.label`, `UVSensitivity_Intense.label` |
| blood pumping / blood loss / bleeding rate | bombeo de sangre / pérdida de sangre / Hemorragia | | Core `BloodPumping.label` (PawnCapacityDef), `BloodLoss.label`, Keyed `BleedingRate` |
| torn off (injury destroyed label) | Desgarrado(a) | | Core `Scratch.injuryProps.destroyedLabel` |
| mood | humor (the need) / estado de ánimo (Biotech's gene category) | | Core `Mood.label` (NeedDef), Biotech `Mood.label` (GeneCategoryDef) |
| intellectual (work tag) / will kill (cursor) | intelectual / Matará | | Core Keyed `WorkTagIntellectual`, Biotech Keyed `WillKill` |
| a damaged body part in a combat rule | `[recipient_part0_definite]` is safe for vanilla parts | | Core `WordInfo/Gender` lists the limbs and head, sided custom labels included (`pierna izquierda`, `mano derecha` Female; `brazo izquierdo` Male), so the worker's `el`/`la` agrees |

### Workshop page vocabulary (2026-12-15 review of the family's Workshop pages)

| English | Use | Never | Why |
|---|---|---|---|
| marine armor | servoarmadura | armadura de marine | Core `Apparel_PowerArmor.label`, Odyssey `OdysseyTips.Vacsuits` |
| vacsuit | traje de vacío | | Odyssey `Apparel_Vacsuit.label` |
| ally (relation) | aliado (`tus antiguos empleadores como aliados`) | posición aliada | Core Keyed `Ally` |
| paramedic / cleansweeper / agrihand | paramédico / limpiador / mano agrícola | | Biotech `Mech_*.label` |
| Safe to add / not safe to remove (page compatibility lines) | Se puede añadir sin riesgo a partidas guardadas existentes / No se puede quitar sin riesgo | Seguro de añadir, Seguro para añadir | no vanilla key: a full clause, since the bare adjective has no subject |

## Grounded common vocabulary, VFE Pirates warcasket domain (Cito2310 community pack + Core, 2026-10-28)

VFE Pirates ships English only. The terms here are grounded against the
community Castilian-leaning VFE Pirates translation by Cito2310 (GitHub
`Cito2310/translate-project-rimworld`; the Pirates files sit under
`vanilla-factions-expanded/Tribal_Translate/DefInjected/` as `ThingDef/` and
`ResearchProjectDef/Pirates_*.xml`, and despite the folder name they are the
VFE Pirates files), with vanilla Core, Royalty and Odyssey for the rest.
Folder `Spanish`, grounded against the Castilian tars only, never
`SpanishLatin`, whose VFEP lineage uses "sarcotraje". Every warcasket set in
the family (Shipcracker, Toxin, Medic, Overlord) renders these terms alike so
the sets read as one family in-game; a change is made here first and each
set's shipped files follow at its next pass. A set's own name, its Workshop
title and its own coinages stay in that repo's glossary.

| English | Use | Why |
|---|---|---|
| warcasket | ataúd de guerra (pl. ataúdes de guerra) | Community VFEP (`VFEP_Warcasket_Warcasket.label`). Also the Workshop title anchor. Not "sarcotraje", the `SpanishLatin` lineage's word. |
| `<set>` warcasket / shoulders / helmet (label pattern) | ataúd de guerra `<set>` / hombreras `<set>` de ataúd de guerra / casco `<set>` de ataúd de guerra | Community VFEP label pattern (`ataúd de guerra bruto`, `hombreras bruto de ataúd de guerra`, `casco bruto de ataúd de guerra`); the set name stays invariable in apposition. |
| warcasket shell / pauldrons (shoulders) / helmet | armazón / hombreras / casco | Community VFEP (`Un armazón de ataúd de guerra...`, `VFEP.Shoulderpads`, `VFEP.Helmet`). |
| warcasket foundry | forja de ataúd de guerra | Community VFEP `VFEP_WarcasketFoundry.label`. |
| warcasket slugthrower | lanza-postas para ataúd de guerra | Community VFEP `VFEP_WarcasketGun_Slugthrower.label` (Cito2310, fetched 2026-11-07); the hyphen is the pack's. |
| entomb / welded into | sepultar / sepultado en | Community VFEP `VFEPirates.EntombingWarning` ("Sepultar colonos en un ataúd de guerra"). |
| specialised warcaskets (VFEP research label) | ataúdes de guerra especializados | Community VFEP `VFEP_SpecialisedWarcaskets.label`. |
| spacer warcaskets (VFEP research label, cited in prose) | "ataúdes de guerra de la era espacial" (ASCII quotes) | Shipcracker's Workshop FAQ wording, quoted as vanilla quotes research names (`proyectos de investigación: "{RESEARCH}"`). Not the pack's `ataúdes de guerra espacial`, which is ungrammatical. |
| VFEP set names | Siegebreaker, Bruto, Guardián, catafracto (`el diseño Catafracto`), hazard (`la serie Hazard`, `el Hazard`); "series" (serie) for set | Community VFEP (`La serie Bruto`, `ataúd de guerra catafracto`, prose `El Catafracto`, `ataúd de guerra hazard`, prose `La serie Hazard`). The pack leaves Siegebreaker in English and is inconsistent on `guardian`/`guardián`, so the accented form is used; Royalty's `servoarmadura catafracta` agrees with catafracto. Controller, sarcophagus and aerial have no rendering recorded in any family glossary (no shipped string uses them yet). |
| 7th generation / 10th generation (VFEP's two chassis) | de 7.ª generación / de 10.ª generación (`Los ataúdes de guerra de 7.ª generación surgieron tras...`) | The pack's `7ta`/`10ma` are Latin American ordinals; Castilian is `7.ª`/`10.ª`. Shipcracker's own lore prose writes `décima generación`. The 7th-generation paragraph is the pack's shared Aerial/Barrage/Hazard/Shock text, corrected (agreement slips `que entran` and `a hacer más frecuente`, "a separate class of" mistranslated as `separada de`); it keeps the pack's `si bien/aunque ... intercambiables, funcionan mejor en conjunto` and `unidades blindadas móviles`, and VFEP's dashed aside is commas. Shipped in Toxin Warcasket's descriptions. |
| Specialized warcasket shell / pauldrons / helmet with superior protection and worse weight (VFEP's 7th-generation opener) | Un armazón especializado de ataúd de guerra / Unas hombreras especializadas de ataúd de guerra / Un casco especializado de ataúd de guerra, followed by `con una protección superior y un peor peso` | `una protección superior y un peor peso` is the pack's Cataphract formula (`VFEP_Warcasket_Cataphract.description`), verbatim and kept for family consistency; a native reviewer may prefer `un peso mayor`. |
| Specialized spacer-tech warcasket shell / pauldrons / helmet with standard protection (VFEP's 10th-generation opener) | Un armazón especializado de ataúd de guerra de tecnología espacial con una protección estándar (`Un casco ...`, `Unas hombreras especializadas ...`) | The pack's opening phrase (`VFEP_Warcasket_Siegebreaker.shortDescription`, `Un armazón especializado de ataúd de guerra de tecnología espacial`); "spacer-tech" is the pack's `de tecnología espacial`. `de ataúd de guerra` stays on the helmet and shoulders as in the 7th-generation lines and Shipcracker. Shipcracker's variant ends `con dispersión de impacto mejorada` for its "improved impact dispersion" (the pack's Brute wording, verbatim). |
| the 10th-generation paragraph (VFEP's lore paragraph shared by every spacer-tier description) | Los ataúdes de guerra de 10.ª generación se adaptaron en realidad a partir de equipos piratas capturados, ... incluso de otras generaciones. | The pack's shared spacer paragraph (15 VFEP descriptions), corrected: `10ma` is a Latin American ordinal and it has agreement slips (`fueron adaptadas`, `un diseño avanzados`, `mejoro`). Keeps the pack's `verdaderos acorazados de una sola persona` and `servoarmadura` (Core `Apparel_PowerArmor`). The full text is Toxin Warcasket's shipped Keyed `TXWC_SpacerLoreGeneration` in `1.6/Languages/Spanish/`. |
| pilot (the wearer) | piloto | Core (`biofirma del piloto`), Odyssey (`consola de piloto`), community VFEP (`El piloto puede...`). |
| spacer armor and insulation / shield bubble / spacer components (what a spacer-tier set carries) | blindaje y aislamiento de la era espacial / burbuja de escudo / componentes avanzados | "de la era espacial" is Core `TechLevel_Spacer` (see the tech levels row); components per Core `ComponentSpacer.label`; `burbuja de escudo` is coined (no vanilla Castilian noun for the bubble); `blindaje` is Toxin Warcasket's shipped wording (no vanilla grounding recorded). |

Pending native review for the whole family: none of the VFEP rows above is
open in Shipcracker's glossary (they are the community pack's). Toxin's lists
the corrected 7th- and 10th-generation paragraphs (they diverge from the
pack where it is ungrammatical or Latin American), `un peor peso`, and
`burbuja de escudo`. The set-specific coinages each repo lists stay pending
there.

## Pitfalls and lessons

- **Gender resolution is the load-bearing trap, not contraction.** The
  contraction rule (`de el`→`del`, `a el`→`al`) is mechanical and easy to
  apply once known. The harder, easier-to-miss problem is that vanilla's
  gender tables simply don't cover most nouns a mod would inject (`arma`,
  `calidad`, `investigación`, etc. all miss and silently default
  masculine) — always restructure around an unknown-gender injected value
  rather than trusting `{0_gender}`/`{0_definite}` to resolve correctly.
- **Two independent findings agree market value is a trap, but they
  describe two different fields — this was reconciled, not merged
  blindly.** One pass recorded plain narrative "market value" as `valor de
  mercado` (grounded in `TradeRequest`-style prose); another recorded the
  `MarketValue` **StatDef's own label** as `Precio base`, flagging the
  literal translation as wrong. Both are correct for their respective
  field — the vocabulary table above keeps them as two separate rows so
  neither is lost or silently overwritten.
- **`de`/`a` + `[X_definite]` contraction and the `su`-has-no-plural rule
  are corroborated independently by three separate generation passes**
  (UWU/PWU's shared investigation, UMW's own, and BTG's later
  re-verification) — high confidence, safe to treat as settled.
- Spanish needing gender-invariant postposed adjectives for
  `RulePackDef`-generated names (see Engine mechanics) is the same
  underlying constraint German solves with inline `|M|`/`|F|` markers and
  Japanese doesn't need at all — the fix is language-specific even though
  the underlying problem (a noun of unknown grammatical gender) is not.

- **A coined feminine charge noun needs a `WordInfo/Gender/Female.txt`
  line** (2026-10-13, Toxin Warcasket): Core's
  `Stat_Thing_ReloadPerCharge_Desc` writes `{CHARGENOUN_indefinite}`, whose
  article the worker takes from the gender tables, and a miss is masculine
  (`unidad` → `un unidad` without the line). Corrected 2026-11-22 against
  the 1.7.5014 tar: no Castilian Keyed string uses `CHARGENOUN_gender`, and
  `Stat_Thing_ReloadDestroyOnEmpty_Desc` is the genderless "Este objeto
  desaparecerá tras su último uso."; the earlier note credited that string
  with a `{CHARGENOUN_gender ? o : a}` switch.
  `StatsReport_ReloadRemainingChargesMultipler` hard-codes `las
  {CHARGENOUN_plural}`, a vanilla slip for masculine nouns; nothing to do.
- Grounded 2026-10-13: "requires restart" = `requiere un reinicio` (Core
  `ChangedTextureCompressionRestart`); Miscellaneous = `Varios`
  (`MiscRecordsCategory`); deadlife dust = `polvo de la muerte` (Core Keyed
  `DeadlifeDust`; `Strings/Words/book.txt` has `polvo de necrovita`, Keyed
  wins for a player-facing noun); downed = `incapacitado`
  (`DownedCannotCrawl`). Ordinals are Castilian `7.ª`, never the Latin
  American `7ta` a community pack may carry.
- **Range: Core Keyed `Range` is `Rango`** (the ability gizmo tooltip,
  `AbilityOutOfRange` "fuera de rango"), while Toxin's and Shipcracker's
  settings rows ship `Alcance` (Core's weapon-stat wording,
  `Stat_Thing_Weapon_Range_Desc` "El alcance máximo"); Medic follows the
  siblings. A family decision at the next pass that touches a settings
  window settles which the rows use (Medic Warcasket, 2026-11-05).

## Generated-text tells

Catalogued in Medic Warcasket's 2026-11-05 pass from the Core + Odyssey
Castilian tars (comments stripped; "desc" = every DefInjected `.description`
outside `BackstoryDef`, about 348k characters in 2830 entries; "Keyed" about
708k characters, with `{...}` and `[...]` constructs removed before counting
punctuation). Each category of `English.md` § 2, as it shows up in Spanish,
then calque.

1. **The same sentence frame on every setting.** Vanilla tooltip openers
   are noun-led and few: `La cantidad ...` (23), `El valor ...`, `Cuánto
   tiempo ...` (6), `Multiplicador que ...` (5), `La probabilidad ...` (5),
   `El número ...` (4), plus the toggle frames below. A `Tiempo que ...` /
   `Número de ...` / `Distancia ...` opener is native and may repeat; the tell
   is a second identical clause appended to every tooltip (what happens to an
   in-flight value, an `incluso si ...` rider).
2. **"Si ... o no" / "Indica si" openers (Whether).** `Determina si` opens 4
   Keyed strings (`PackAnimalExplanation`, the auto-refuel and autoload
   gizmos) and no description; `Indica si` never appears. A settings
   toggle takes `Si está activado, ... Si está desactivado, ...` or `Cuando
   está activado, ...` (Core Keyed `CommandAutoRearmDesc`, `CommandReleaseAnimalsDesc`,
   `AutoBuildTransportPodDesc`, `AutoHackDesc`), with the consequence in the future tense (`se reemplazará`,
   `construirán`).
3. **Telegraphese.** Castilian vanilla is short but complete: descriptions
   average 10.4 words per sentence (median 9), 0.6% of sentences exceed 30
   words. Verbless noun-phrase openers are native in item descriptions (`Un
   dispositivo de repulsión de proyectiles.`, `Una pata de palo implantada.`)
   and `Puede ...` / `Permite ...` open 129 description sentences. The tell
   is the other way: an English-length sentence carried over whole with two
   relative clauses and a trailing gerund.
4. **Balanced tricolons and aphoristic closers in lore.** `no solo ... sino`
   occurs twice in all descriptions; three-noun lists are common (96) but as
   plain inventories (`fármacos, herramientas y dispositivos`), never as
   three parallel clauses. Lore ends on a fact, never on a pointed line.
5. **Sentence-initial participle clauses.** `Equipado con`, `Diseñado
   para`, `Fabricado con`, `Hecho de` open 7 description sentences, all of
   them the second sentence of a bionic-part or shield-belt entry right after
   a noun-phrase opener (`Un dispositivo de repulsión de proyectiles.
   Diseñado para detener ...`). A participle opening a mod's first sentence,
   or opening a settings tooltip (0 in Keyed), is the tell. Postposed
   participles after the noun (`equipado con ...` after a comma, as the VFEP
   openers have it) are native.
6. **Coinages and `de` chains.** Hyphenated words are rare (10 per 100k in
   descriptions, 2.8 in Keyed), so an English hyphen compound becomes a `de`
   phrase or an adjective. Three stacked `de` phrases run 4.9 per 100k in
   descriptions; a mod's own nouns stack fast (`los efectos del vendaje de
   mecanitas de la armadura`), so keep to two and name the visible item.
7. **Semicolons, colon pivots and parenthetical asides.** In descriptions
   3.2 semicolons, 7.5 colons and 4.0 opening parentheses per 100k (Keyed
   prose 10.4 semicolons, its parentheses are almost all UI units and
   `(anteproyecto)`-style tags). No em or en dash anywhere (0.0 in both
   tars; the checker's `DASH_FREE_LANGUAGES`). A `, lo que ...` pivot is
   native (6.9 per 100k in descriptions: `Las garras se pueden retraer, lo
   que la hace tan útil ...`), once per text, not per sentence.
8. **Signature phrases repeated across surfaces.** Vanilla repeats only
   formulas (`en el torrente sanguíneo`, `Por defecto: {0}.`). A coined
   phrase such as `en el acto` or `un poco más` should appear once across
   descriptions, ability text and the Workshop page.
9. **Over-explanation.** Core tooltips state the mechanic in one sentence
   and stop (`Velocidad a la que el personaje trata heridas y
   enfermedades.`); a second sentence teaching what the row's value already
   shows is the tell.
10. **Modder vocabulary.** `definición` appears in Keyed only in
    `RestartAfterImportingLegacyBackstoryTanslations`, a translator-facing
    notice, and never in descriptions; `def`, an internal
    subsystem's own name, and English loanwords for UI parts (`gauge`,
    `tooltip`) never reach player text. Core says `indicador`, `objeto`,
    `personaje` (for a pawn).

**Calque.** The English skeleton under Castilian words shows as: a trailing
`, + gerund` result clause on most sentences (vanilla has 24.7 per 100k in
descriptions, mostly in narrative prose: `La víctima colapsa, quedando
inconsciente.`; in a tooltip it reads translated); `ser + participle + por`
passives (7.2 per 100k) where vanilla prefers the `se` form (129 per 100k);
explicit subject pronouns (`Él` / `Ella` never open a sentence in either
corpus); stacked `su`/`sus` (Spanish drops the possessive for one's own body
and equipment: `en pie`, `la armadura`, never `sus pies`); English adjective
order (`única arma`); and `tú` drifting to `usted` (vanilla is decisively
`tú`). Rebuild the sentence from the subject the Spanish reader expects:
`Al ver que perdía casi tantos cirujanos ..., el programa creó el Médico`
rather than `El Médico se construyó para ..., después de que el programa
descubriera que ...`.

**What the 2026-12-15 review of the family's Workshop pages found** (see `workshop.md` for the
rules that apply to every language):

- **Idioms word for word:** `habitantes vivos` (living inhabitants: alive;
  `llenos de vida` was meant), `una posición aliada` (allied standing),
  `Seguro de añadir a ...` in five pages, `actúan de verdad` (do real work).
- **A false friend among idioms:** `lanzarse al vacío` for "charge into
  vacuum" is the set phrase for a leap into the void. `cargar hacia el vacío`.
- **Punctuation:** a bullet that lost its closing mark, and an exclamation
  with no opening `¡`.
- **Two nouns for one thing** in adjacent sentences (`inventario comercial`,
  then `existencias comerciales`), and a plural pronoun (`atacarlos`) for the
  singular `gremio`.
- An added fact: `comerciantes orbitales de productos exóticos` where English
  says only exotic goods traders.
