#!/usr/bin/env python3
# Tests for the checker engine's world model: LoadFolders parsing, per-world
# sidecar views, and main() over fixture repos built in temp dirs. Run from
# the repo root:
#   python3 -m unittest discover -s . -p 'test_*.py'
# Nothing here launches the game; the pin check is skipped via
# L10N_SKIP_PIN_CHECK.

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_translations as engine  # noqa: E402

VGE = "vanillaexpanded.gravship"
BASE_MODS = ["brrainz.harmony", "ludeon.rimworld", "shunter.fixture",
             "shunter.l10nprobe"]
VGE_MODS = ["brrainz.harmony", "ludeon.rimworld", VGE, "shunter.fixture",
            "shunter.l10nprobe"]

DEFS = """<?xml version="1.0" encoding="utf-8"?>
<Defs>
  <ThingDef>
    <defName>FX_Helmet</defName>
    <label>helmet</label>
    <description>A helmet.</description>
  </ThingDef>
</Defs>
"""

CHARGE = "FX_Helmet.comps.0.chargeNoun"


def language_file(entries):
    # entries: [(key, english, translation)] -> a DefInjected file body.
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<LanguageData>"]
    for key, en, text in entries:
        lines += [f"  <!-- EN: {en} -->", f"  <{key}>{text}</{key}>"]
    return "\n".join(lines + ["</LanguageData>", ""])


def load_folders_xml(extra=""):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<loadFolders>\n'
            "  <v1.6>\n    <li>/</li>\n    <li>1.6</li>\n"
            f"{extra}  </v1.6>\n</loadFolders>\n")


def two_world_sidecar(entries):
    return {
        "meta": {"gameBuild": "1.6.test", "activeDlcs": ["Core"],
                 "modPackageId": "shunter.fixture", "modName": "Fixture",
                 "activeMods": BASE_MODS,
                 "worlds": {"base": {"activeMods": BASE_MODS,
                                     "activeDlcs": ["Core"]},
                            "vge": {"activeMods": VGE_MODS,
                                    "activeDlcs": ["Core"]}}},
        "defInjections": {"ThingDef": entries},
    }


BASE_ENTRIES = {
    "FX_Helmet.description": {"english": "A helmet.", "required": True},
    "FX_Helmet.label": {"english": "helmet", "required": True},
}
MAIN_FRENCH = [("FX_Helmet.label", "helmet", "casque"),
               ("FX_Helmet.description", "A helmet.", "Un casque.")]


class Fixture:
    # A throwaway consumer repo. files: {relative path: text}.
    def __init__(self, files):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        for rel, text in files.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text if isinstance(text, str) else
                            json.dumps(text, indent=2), encoding="utf-8")

    def run(self, strict=False):
        engine.REPO_ROOT = self.root
        engine.REQUIRED_DLCS = set()
        engine.PARITY_EXEMPT_FIELDS = set()
        engine.DEF_TYPE_ALIASES = {}
        engine.ALLOW_NO_KEYED_SURFACE = True
        engine.WORKSHOP_TITLE_KEY = None
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["check"] + (["--strict"] if strict else [])), \
                mock.patch.dict(os.environ, {"L10N_SKIP_PIN_CHECK": "1"}), \
                contextlib.redirect_stdout(out):
            code = engine.main()
        return code, out.getvalue()

    def close(self):
        self.tmp.cleanup()


class LoadFoldersTest(unittest.TestCase):
    def test_attributes_and_activity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "LoadFolders.xml").write_text(
                load_folders_xml(
                    '    <li IfModActive="A.One, b_steam">1.6/Mods/Any</li>\n'
                    '    <li IfModActiveAll="a.one,c">1.6/Mods/All</li>\n'
                    '    <li IfModNotActive="d">1.6/Mods/Not</li>\n')
                .replace("</loadFolders>",
                         "  <v1.5>\n    <li>1.5</li>\n  </v1.5>\n</loadFolders>"),
                encoding="utf-8")
            folders = engine.load_folders(root)
            self.assertEqual(set(folders), {
                root, root / "1.6", root / "1.5", root / "1.6/Mods/Any",
                root / "1.6/Mods/All", root / "1.6/Mods/Not"})
            any_ = folders[root / "1.6/Mods/Any"][0]
            self.assertEqual(any_["any"], {"a.one", "b"})
            self.assertEqual(engine.describe_gate(folders[root / "1.6/Mods/Any"]),
                             "a.one, b_steam")
            self.assertIn('IfModNotActive="d"',
                          engine.describe_gate(folders[root / "1.6/Mods/Not"]))
            self.assertIsNone(engine.describe_gate(folders[root / "1.6"]))

            def active(rel, pkgs):
                return any(engine.condition_holds(c, set(pkgs))
                           for c in folders[root / rel])
            self.assertTrue(active("1.6", []))
            self.assertTrue(active("1.6/Mods/Any", ["b"]))
            self.assertFalse(active("1.6/Mods/Any", ["c"]))
            self.assertTrue(active("1.6/Mods/All", ["a.one", "c", "x"]))
            self.assertFalse(active("1.6/Mods/All", ["a.one"]))
            self.assertTrue(active("1.6/Mods/Not", ["a.one"]))
            self.assertFalse(active("1.6/Mods/Not", ["d"]))

    def test_no_load_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(engine.load_folders(Path(tmp)))
            self.assertEqual(engine.resolve_load_folders(Path(tmp), (1, 7)),
                             (None, None))


SPLIT_LOAD_FOLDERS = ('<?xml version="1.0" encoding="utf-8"?>\n<loadFolders>\n'
                      "  <!-- frozen -->\n"
                      "  <v1.6>\n    <li>/</li>\n    <li>1.6</li>\n  </v1.6>\n"
                      "  <v1.7>\n    <li>/</li>\n    <li>1.7</li>\n  </v1.7>\n"
                      "</loadFolders>\n")


class ResolveLoadFoldersTest(unittest.TestCase):
    # The game's own rule (Verse.ModContentPack.InitLoadFolders): the
    # highest version node at or below the running version, else <default>,
    # else the bare root and <version>/ folders.

    def test_sidecar_game_version(self):
        self.assertEqual(engine.sidecar_game_version({"gameBuild": "1.7.4976 rev1043"}), (1, 7))
        self.assertEqual(engine.sidecar_game_version({"gameBuild": "1.6.test"}), (1, 6))
        self.assertIsNone(engine.sidecar_game_version({"gameBuild": "unknown"}))
        self.assertIsNone(engine.sidecar_game_version({}))

    def test_exact_node_wins_and_older_nodes_are_not_live(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "LoadFolders.xml").write_text(SPLIT_LOAD_FOLDERS, encoding="utf-8")
            live, note = engine.resolve_load_folders(root, (1, 7))
            self.assertIsNone(note)
            self.assertEqual(set(live), {root, root / "1.7"})
            live, note = engine.resolve_load_folders(root, (1, 6))
            self.assertIsNone(note)
            self.assertEqual(set(live), {root, root / "1.6"})
            # Every node stays listed for the "stray root" check.
            self.assertEqual(set(engine.load_folders(root)),
                             {root, root / "1.6", root / "1.7"})

    def test_fallback_to_the_highest_lower_node_is_noted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "LoadFolders.xml").write_text(SPLIT_LOAD_FOLDERS, encoding="utf-8")
            live, note = engine.resolve_load_folders(root, (1, 8))
            self.assertEqual(set(live), {root, root / "1.7"})
            self.assertIn("no <v1.8> node", note)
            self.assertIn("falls back to <v1.7>", note)
            self.assertIn("add an explicit <v1.8> node", note)

    def test_default_node_then_bare_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "LoadFolders.xml").write_text(
                SPLIT_LOAD_FOLDERS.replace("</loadFolders>",
                                           "  <default>\n    <li>Common</li>\n"
                                           "  </default>\n</loadFolders>"),
                encoding="utf-8")
            live, note = engine.resolve_load_folders(root, (1, 5))
            self.assertEqual(set(live), {root / "Common"})
            self.assertIn("falls back to <default>", note)
            (root / "LoadFolders.xml").write_text(SPLIT_LOAD_FOLDERS, encoding="utf-8")
            (root / "1.5").mkdir()
            live, note = engine.resolve_load_folders(root, (1, 5))
            self.assertEqual(set(live), {root, root / "1.5"})
            self.assertIn("loads only the mod root and 1.5/", note)


class SidecarViewTest(unittest.TestCase):
    def test_single_world_view_is_the_sidecar(self):
        data = {"meta": {"activeDlcs": ["Core", "Odyssey"],
                         "activeMods": BASE_MODS},
                "defInjections": {"ThingDef": dict(BASE_ENTRIES)}}
        sidecar = engine.Sidecar(data)
        self.assertEqual(list(sidecar.worlds), ["canonical"])
        view = sidecar.view("canonical")
        self.assertEqual(view.entries, sidecar.entries)
        self.assertEqual(view.active_packages, sidecar.active_packages)
        self.assertIn("ludeon.rimworld.odyssey", view.active_packages)
        self.assertFalse(sidecar.conditional("ThingDef", "FX_Helmet.label"))

    def test_world_view_filters_and_applies_variants(self):
        entries = dict(BASE_ENTRIES)
        entries[CHARGE] = {"english": "charge", "required": True,
                           "worlds": ["vge"]}
        entries["FX_Helmet.description"] = {
            "english": "A helmet.", "required": True,
            "variants": {"vge": {"english": "A sealed helmet."}}}
        sidecar = engine.Sidecar(two_world_sidecar(entries))
        base, vge = sidecar.view("base"), sidecar.view("vge")
        self.assertNotIn(CHARGE, base.entries["ThingDef"])
        self.assertIn(CHARGE, vge.required("ThingDef"))
        self.assertEqual(base.entries["ThingDef"]["FX_Helmet.description"]
                         ["english"], "A helmet.")
        self.assertEqual(vge.entries["ThingDef"]["FX_Helmet.description"]
                         ["english"], "A sealed helmet.")
        self.assertIn(VGE, vge.active_packages)
        self.assertNotIn(VGE, base.active_packages)
        self.assertTrue(vge.conditional("ThingDef", CHARGE))
        self.assertEqual(base.worlds_of("ThingDef", CHARGE), ["vge"])


class MainTest(unittest.TestCase):
    def check(self, files):
        fx = Fixture(files)
        self.addCleanup(fx.close)
        return fx.root, *fx.run()

    def single_world_files(self, french):
        return {
            "LoadFolders.xml": load_folders_xml(),
            "1.6/Defs/Things.xml": DEFS,
            "1.6/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(french),
            "Scripts/expected-injections.json": {
                "meta": {"gameBuild": "1.6.test", "activeDlcs": ["Core"],
                         "activeMods": BASE_MODS},
                "defInjections": {"ThingDef": dict(BASE_ENTRIES)}},
        }

    def test_single_world_passes(self):
        _, code, out = self.check(self.single_world_files(MAIN_FRENCH))
        self.assertEqual(code, 0, out)
        self.assertIn("0 error(s), 0 warning(s)", out)
        self.assertNotIn("[worlds:", out)

    def test_single_world_missing_has_no_world_suffix(self):
        _, code, out = self.check(self.single_world_files(MAIN_FRENCH[:1]))
        self.assertEqual(code, 1)
        self.assertIn("ERROR   [French/DefInjected/ThingDef]: missing "
                      "<FX_Helmet.description> (EN: 'A helmet.')\n", out)

    def conditional_files(self, french_files, vge_root=True):
        entries = dict(BASE_ENTRIES)
        entries[CHARGE] = {"english": "charge", "required": True,
                           "worlds": ["vge"]}
        extra = f'    <li IfModActive="{VGE}">1.6/Mods/VGE</li>\n' \
            if vge_root else ""
        files = {"LoadFolders.xml": load_folders_xml(extra),
                 "1.6/Defs/Things.xml": DEFS,
                 "1.6/Mods/VGE/Patches/HelmetOxygen.xml": "<Patch/>\n",
                 "Scripts/expected-injections.json": two_world_sidecar(entries)}
        files.update(french_files)
        return files

    def test_conditional_key_in_gated_root_passes(self):
        _, code, out = self.check(self.conditional_files({
            "1.6/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(MAIN_FRENCH),
            "1.6/Mods/VGE/Languages/French/DefInjected/ThingDef/Things_VGE.xml":
                language_file([(CHARGE, "charge", "charge")]),
        }))
        self.assertEqual(code, 0, out)

    def test_conditional_key_in_main_tree_is_illegal_without_the_gate(self):
        _, code, out = self.check(self.conditional_files({
            "1.6/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(MAIN_FRENCH + [(CHARGE, "charge", "charge")]),
        }))
        self.assertEqual(code, 1)
        lines = [l for l in out.splitlines() if l.startswith("ERROR")]
        self.assertEqual(len(lines), 1, out)
        self.assertIn(f"<{CHARGE}>: not an injection point in this "
                      f"configuration", lines[0])
        self.assertIn("exists only in worlds vge", lines[0])
        self.assertIn("1.6/Mods/VGE/Languages/French", lines[0])
        self.assertTrue(lines[0].endswith("[worlds: base]"), lines[0])

    def test_conditional_key_missing_names_the_gated_root(self):
        root, code, out = self.check(self.conditional_files({
            "1.6/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(MAIN_FRENCH),
        }))
        self.assertEqual(code, 1)
        self.assertIn(f"ERROR   [French/DefInjected/ThingDef]: missing <{CHARGE}> "
                      f"(EN: 'charge') — belongs under "
                      f"{root / '1.6/Mods/VGE/Languages/French'} "
                      f"[worlds: vge]\n", out)

    def test_conditional_key_missing_without_a_root_names_the_gate(self):
        _, code, out = self.check(self.conditional_files({
            "1.6/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(MAIN_FRENCH),
        }, vge_root=False))
        self.assertEqual(code, 1)
        self.assertIn(f"no load root is active in exactly worlds vge; it "
                      f"belongs in a compat root gated "
                      f'IfModActive="{VGE}"', out)

    def variant_files(self, main_copy):
        entries = dict(BASE_ENTRIES)
        entries["FX_Helmet.description"] = {
            "english": "A helmet.", "required": True,
            "variants": {"vge": {"english": "A sealed helmet."}}}
        main = MAIN_FRENCH[:1] + (MAIN_FRENCH[1:] if main_copy else [])
        return {
            "LoadFolders.xml": load_folders_xml(
                f'    <li IfModActive="{VGE}">1.6/Mods/VGE</li>\n'
                f'    <li IfModNotActive="{VGE}">1.6/Mods/NoVGE</li>\n'),
            "1.6/Defs/Things.xml": DEFS,
            "1.6/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(main),
            "1.6/Mods/NoVGE/Languages/French/DefInjected/ThingDef/Things_NoVGE.xml":
                language_file([("FX_Helmet.description", "A helmet.",
                                "Un casque.")]),
            "1.6/Mods/VGE/Languages/French/DefInjected/ThingDef/Things_VGE.xml":
                language_file([("FX_Helmet.description", "A sealed helmet.",
                                "Un casque étanche.")]),
            "Scripts/expected-injections.json": two_world_sidecar(entries),
        }

    def test_variant_pair_passes(self):
        _, code, out = self.check(self.variant_files(main_copy=False))
        self.assertEqual(code, 0, out)

    def test_variant_pair_with_main_tree_copy_errors(self):
        _, code, out = self.check(self.variant_files(main_copy=True))
        self.assertEqual(code, 1)
        dupes = [l for l in out.splitlines() if "duplicate key" in l]
        self.assertEqual(len(dupes), 2, out)
        self.assertTrue(any(l.endswith("[worlds: base]") for l in dupes))
        self.assertTrue(any(l.endswith("[worlds: vge]") for l in dupes))

    def test_unlisted_root_is_reported(self):
        files = self.single_world_files(MAIN_FRENCH)
        files["1.6/Mods/Stray/Languages/French/DefInjected/ThingDef/X.xml"] = \
            language_file([("FX_Helmet.label", "helmet", "casque")])
        root, code, out = self.check(files)
        self.assertEqual(code, 1)
        self.assertIn(f"ERROR   [LoadFolders.xml]: {root / '1.6/Mods/Stray'} "
                      f"holds Languages/ but is listed in no <li>", out)
        self.assertNotIn("duplicate key", out)

    def test_gate_no_world_activates_is_checked_and_named(self):
        files = self.single_world_files(MAIN_FRENCH)
        files["LoadFolders.xml"] = load_folders_xml(
            f'    <li IfModActive="{VGE}">1.6/Mods/VGE</li>\n')
        files["1.6/Mods/VGE/Defs/Extra.xml"] = DEFS.replace("FX_Helmet", "FX_Extra")
        _, code, out = self.check(files)
        self.assertEqual(code, 1)
        self.assertIn(f"gated on {VGE}, which was not active during the probe "
                      f"boot — add the gate to CANONICAL_ACTIVE_MODS", out)


class SplitVersionsTest(unittest.TestCase):
    # A repo with a frozen 1.6/ tree beside its live 1.7/ one: the sidecar's
    # game version decides which tree the checker reads, as the game does.

    def files(self, game_build, load_folders=SPLIT_LOAD_FOLDERS):
        stale = [("FX_Helmet.label", "helmet", "casque"),
                 ("FX_Helmet.description", "An old helmet.", "Un casque.")]
        return {
            "LoadFolders.xml": load_folders,
            "1.6/Defs/Things.xml": DEFS,
            "1.6/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(stale),
            "1.7/Defs/Things.xml": DEFS,
            "1.7/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(MAIN_FRENCH),
            "Scripts/expected-injections.json": {
                "meta": {"gameBuild": game_build, "activeDlcs": ["Core"],
                         "activeMods": BASE_MODS},
                "defInjections": {"ThingDef": dict(BASE_ENTRIES)}},
        }

    def check(self, files, strict=False):
        fx = Fixture(files)
        self.addCleanup(fx.close)
        return fx.root, *fx.run(strict)

    def test_a_1_7_sidecar_checks_the_1_7_tree_only(self):
        root, code, out = self.check(self.files("1.7.4976 rev1043"))
        self.assertEqual(code, 0, out)
        self.assertIn(f"note: {root / '1.6'} is listed only for game versions "
                      f"other than the sidecar's 1.7; not checked.", out)
        self.assertNotIn("stale", out)
        self.assertNotIn("WARNING", out)

    def test_a_1_6_sidecar_checks_the_frozen_tree(self):
        root, code, out = self.check(self.files("1.6.4871 rev591"))
        self.assertEqual(code, 1)
        self.assertIn(f"ERROR   {root / '1.6/Languages/French/DefInjected/ThingDef/Things.xml'}: "
                      f"<FX_Helmet.description> is STALE", out)
        self.assertIn(f"note: {root / '1.7'} is listed only", out)

    def test_missing_version_node_warns_and_checks_the_fallback(self):
        only_1_6 = SPLIT_LOAD_FOLDERS.replace(
            "  <v1.7>\n    <li>/</li>\n    <li>1.7</li>\n  </v1.7>\n", "")
        files = self.files("1.7.4976 rev1043", only_1_6)
        del files["1.7/Defs/Things.xml"]
        del files["1.7/Languages/French/DefInjected/ThingDef/Things.xml"]
        files["1.6/Languages/French/DefInjected/ThingDef/Things.xml"] = \
            language_file(MAIN_FRENCH)
        _, code, out = self.check(files)
        self.assertEqual(code, 0, out)
        self.assertIn("WARNING [LoadFolders.xml]: no <v1.7> node for the sidecar's "
                      "game version 1.7; the game falls back to <v1.6>", out)
        _, code, out = self.check(files, strict=True)
        self.assertEqual(code, 1)

    def test_unparsable_game_build_treats_every_node_as_live(self):
        root, code, out = self.check(self.files("unknown"))
        self.assertEqual(code, 1)
        self.assertIn("note: the sidecar's meta.gameBuild names no X.Y game "
                      "version; every LoadFolders.xml version node is treated "
                      "as live.", out)
        # Both trees read as one mod, as before this rule existed: the
        # frozen copy's staleness and its collisions with the live tree.
        self.assertIn("<FX_Helmet.description> is STALE", out)
        self.assertIn("duplicate key <FX_Helmet.label>", out)


NESTED_DEFS = """<?xml version="1.0" encoding="utf-8"?>
<Defs>
  <ThingDef>
    <defName>FX_Helmet</defName>
    <label>helmet</label>
    <description>A helmet.</description>
    <comps>
      <li MayRequire="fx.absent">
        <chargeNoun>gated charge</chargeNoun>
      </li>
      <li>
        <chargeNoun>charge</chargeNoun>
      </li>
    </comps>
    <rules>
      <rulesStrings>
        <li>a->one</li>
        <li MayRequireAnyOf="fx.absent,fx.other">b->gated</li>
        <li>c->two</li>
      </rulesStrings>
    </rules>
  </ThingDef>
  <ThingDef ParentName="FX_Base">
    <defName>FX_Child</defName>
    <label>child</label>
    <comps>
      <li>
        <chargeNoun>kid charge</chargeNoun>
      </li>
    </comps>
    <tags>
      <li>own tag</li>
    </tags>
    <verb>
      <label>poke</label>
    </verb>
  </ThingDef>
</Defs>
"""

RULES = "FX_Helmet.rules.rulesStrings"


def nested_entries(**overrides):
    entries = dict(BASE_ENTRIES)
    entries.update({
        CHARGE: {"english": "charge"},
        RULES: {"english": ["a->one", "c->two"], "isCollection": True},
        "FX_Child.label": {"english": "child", "required": True},
        # Inheritance prepends the parent's list items, so these indexed
        # and list entries differ from the child's own XML legitimately.
        "FX_Child.comps.1.chargeNoun": {"english": "kid charge"},
        "FX_Child.tags": {"english": ["parent tag", "own tag"],
                          "isCollection": True},
        "FX_Child.verb.label": {"english": "poke"},
    })
    entries.update(overrides)
    return entries


class NestedFreshnessTest(unittest.TestCase):
    # check_sidecar_freshness over nested sidecar entries: the def XML's own
    # English, where its path resolves, must match the sidecar's.

    def run_entries(self, entries, active_mods=BASE_MODS):
        fx = Fixture({
            "LoadFolders.xml": load_folders_xml(),
            "1.6/Defs/Things.xml": NESTED_DEFS,
            "Scripts/expected-injections.json": {
                "meta": {"gameBuild": "1.6.test", "activeDlcs": ["Core"],
                         "activeMods": active_mods},
                "defInjections": {"ThingDef": entries}},
        })
        self.addCleanup(fx.close)
        code, out = fx.run()
        return code, [l for l in out.splitlines() if l.startswith("ERROR")]

    @staticmethod
    def drift(path):
        return (f"ERROR   [Scripts/expected-injections.json]: ThingDef {path} "
                f"English differs between def XML and sidecar; expectations "
                f"stale — rerun Scripts/refresh-translation-expectations.py")

    def test_fresh_nested_entries_pass(self):
        # Also proves the gated <li> items are not counted: index 0 and the
        # two-element list match only once fx.absent's items are dropped.
        code, errors = self.run_entries(nested_entries())
        self.assertEqual((code, errors), (0, []))

    def test_nested_scalar_drift(self):
        code, errors = self.run_entries(nested_entries(
            **{CHARGE: {"english": "old charge"}}))
        self.assertEqual(code, 1)
        self.assertEqual(errors, [self.drift(CHARGE)])

    def test_collection_text_and_count_drift(self):
        for english in (["a->one", "c->old"], ["a->one"],
                        ["a->one", "c->two", "d->three"]):
            with self.subTest(english=english):
                _, errors = self.run_entries(nested_entries(
                    **{RULES: {"english": english, "isCollection": True}}))
                self.assertEqual(errors, [self.drift(RULES)])

    def test_gated_items_count_when_their_package_is_active(self):
        _, errors = self.run_entries(nested_entries(),
                                     BASE_MODS + ["fx.absent"])
        self.assertEqual(errors, [self.drift(CHARGE), self.drift(RULES)])

    def test_parent_name_def_skips_indexed_paths_and_lists(self):
        _, errors = self.run_entries(nested_entries(**{
            "FX_Child.comps.0.chargeNoun": {"english": "parent charge"},
            "FX_Child.verb.label": {"english": "jab"}}))
        self.assertEqual(errors, [self.drift("FX_Child.verb.label")])

    def test_unresolvable_paths_are_skipped(self):
        code, errors = self.run_entries(nested_entries(**{
            "FX_Helmet.comps.1.chargeNoun": {"english": "from a Patch"},
            "FX_Helmet.comps.0.cooldownGerund": {"english": "a C# default"},
            "FX_Helmet.tools.0.label": {"english": "inherited"},
            "FX_Helmet.rules": {"english": ["markup, not text"],
                                "isCollection": True}}))
        self.assertEqual((code, errors), (0, []))

    def test_handle_form_key_resolves_through_normalized(self):
        handle = "FX_Helmet.comps.Charger.chargeNoun"
        entries = nested_entries(**{handle: {
            "english": "old charge", "normalized": CHARGE}})
        del entries[CHARGE]
        _, errors = self.run_entries(entries)
        self.assertEqual(errors, [self.drift(handle)])

    def test_label_drift_reports_once(self):
        _, errors = self.run_entries(nested_entries(**{
            "FX_Helmet.label": {"english": "hat", "required": True}}))
        self.assertEqual(errors, [self.drift("FX_Helmet.label")])

    def test_variant_rewritten_world_is_skipped(self):
        entries = nested_entries(**{CHARGE: {
            "english": "charge",
            "variants": {"vge": {"english": "sealed charge"}}}})
        fx = Fixture({
            "LoadFolders.xml": load_folders_xml(),
            "1.6/Defs/Things.xml": NESTED_DEFS,
            "Scripts/expected-injections.json": two_world_sidecar(entries)})
        self.addCleanup(fx.close)
        code, out = fx.run()
        self.assertEqual(code, 0, out)
        entries[CHARGE]["english"] = "old charge"
        (fx.root / "Scripts/expected-injections.json").write_text(
            json.dumps(two_world_sidecar(entries)), encoding="utf-8")
        _, out = fx.run()
        errors = [l for l in out.splitlines() if l.startswith("ERROR")]
        self.assertEqual(errors, [self.drift(CHARGE) + " [worlds: base]"])


class MergeWorldsTest(unittest.TestCase):
    def test_merge_marks_partial_lines(self):
        a, b, into = engine.Report(), engine.Report(), engine.Report()
        a.error("p", "both")
        a.error("p", "only a")
        b.error("p", "both")
        b.warn("p", "only b")
        into.merge_worlds([("a", a), ("b", b)])
        self.assertEqual(into.errors, ["p: both", "p: only a [worlds: a]"])
        self.assertEqual(into.warnings, ["p: only b [worlds: b]"])

    def test_single_world_merge_keeps_duplicates_and_order(self):
        a, into = engine.Report(), engine.Report()
        for msg in ("x", "y", "x"):
            a.error("p", msg)
        into.merge_worlds([("canonical", a)])
        self.assertEqual(into.errors, ["p: x", "p: y", "p: x"])


if __name__ == "__main__":
    unittest.main()


KEYED_PATH = "1.6/Languages/English/Keyed/Fixture.xml"


def keyed_file(entries):
    # entries: [(key, text)] -> an English Keyed file body.
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<LanguageData>"]
    lines += [f"  <{key}>{text}</{key}>" for key, text in entries]
    return "\n".join(lines + ["</LanguageData>", ""])


class PlaceholderTest(unittest.TestCase):
    # The contract is the argument, not the sub-symbol: a language may drop
    # {PAWN_possessive} while {PAWN_nameDef} remains, never invent one.
    ENGLISH = "{PAWN_nameDef} lost {PAWN_possessive} hat on day {0}."

    def errors(self, french):
        files = {
            "LoadFolders.xml": load_folders_xml(),
            "1.6/Defs/Things.xml": DEFS,
            KEYED_PATH: keyed_file([("FX_Hat", self.ENGLISH)]),
            "Scripts/expected-injections.json": {
                "meta": {"gameBuild": "1.6.test", "activeDlcs": ["Core"],
                         "activeMods": BASE_MODS},
                "defInjections": {"ThingDef": BASE_ENTRIES}},
            "1.6/Languages/French/Keyed/Fixture.xml":
                "\n".join(['<?xml version="1.0" encoding="utf-8"?>',
                           "<LanguageData>", f"  <!-- EN: {self.ENGLISH} -->",
                           f"  <FX_Hat>{french}</FX_Hat>",
                           "</LanguageData>", ""]),
            "1.6/Languages/French/DefInjected/ThingDef/Things.xml":
                language_file(MAIN_FRENCH),
        }
        fx = Fixture(files)
        self.addCleanup(fx.close)
        code, out = fx.run()
        return code, [l for l in out.splitlines() if "placeholders" in l]

    def test_exact_match_passes(self):
        code, lines = self.errors(
            "{PAWN_nameDef} a perdu {PAWN_possessive} chapeau le jour {0}.")
        self.assertEqual((code, lines), (0, []))

    def test_dropping_a_sub_symbol_of_a_kept_argument_passes(self):
        code, lines = self.errors(
            "{PAWN_nameDef} a perdu son chapeau le jour {0}.")
        self.assertEqual((code, lines), (0, []))

    def test_dropping_a_whole_argument_fails(self):
        for french in ("{PAWN_nameDef} a perdu {PAWN_possessive} chapeau.",
                       "Chapeau perdu le jour {0}."):
            code, lines = self.errors(french)
            self.assertEqual(code, 1, french)
            self.assertEqual(len(lines), 1, lines)
            self.assertIn("<FX_Hat> placeholders", lines[0])

    def test_inventing_a_sub_symbol_fails(self):
        code, lines = self.errors(
            "{PAWN_nameDef} a perdu le chapeau de {PAWN_objective} le jour {0}.")
        self.assertEqual(code, 1)
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("'{PAWN_objective}'", lines[0])


class PlayerTextTest(unittest.TestCase):
    # The mechanical tells of languages/English.md § 2, as warnings only:
    # CI's non-strict run stays green, the release skill's --strict run fails.

    def check(self, files, strict=False):
        fx = Fixture(files)
        self.addCleanup(fx.close)
        code, out = fx.run(strict=strict)
        return code, [l for l in out.splitlines() if "[player text]" in l]

    def files(self, keyed=(), english="A helmet.", about=None, extra=None):
        files = {
            "LoadFolders.xml": load_folders_xml(),
            "1.6/Defs/Things.xml": DEFS.replace("A helmet.", english),
            KEYED_PATH: keyed_file(keyed),
            "Scripts/expected-injections.json": {
                "meta": {"gameBuild": "1.6.test", "activeDlcs": ["Core"],
                         "activeMods": BASE_MODS},
                "defInjections": {"ThingDef": {
                    "FX_Helmet.description": {"english": english,
                                              "required": True},
                    "FX_Helmet.label": {"english": "helmet",
                                        "required": True}}}},
        }
        if about is not None:
            files["About/About.xml"] = ("<ModMetaData><name>Fixture</name>"
                                        f"<description>{about}</description>"
                                        "</ModMetaData>\n")
        files.update(extra or {})
        return files

    def test_clean_text_is_silent(self):
        code, lines = self.check(self.files(keyed=[
            ("FX_Pause", "Pause on load"),
            ("FX_PauseDesc", "When enabled, the game will pause after "
                             "loading. When disabled, it will keep running. "
                             "Default: {0}."),
            ("FX_RequiresRestart", "(requires restart)"),       # a suffix label
            ("FX_HeldBy", "{0} (held by {3})"),                  # not prose
            ("FX_Version", "Version 1.5 (the stable one). Nice."),  # 3 words, prose: flagged
        ]))
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("<FX_Version> parenthetical aside (the stable one)", lines[0])

    def test_each_english_tell_warns_once(self):
        code, lines = self.check(self.files(
            keyed=[("FX_Dash", "Fast — and loud."),
                   ("FX_Semi", "Walls stop it; floors do not."),
                   ("FX_Whether", "Whether raiders bring medics."),
                   ("FX_Lookup", "{lookup: {0}; Case; 1} stays.")],  # semicolons inside a placeholder are grammar, not prose
            english="A helmet (the heavy kind, with a visor). It protects.",
            about="A mod – with a dash."))
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 5, lines)
        self.assertTrue(any("<FX_Dash> contains an em/en dash" in l for l in lines))
        self.assertTrue(any("<FX_Semi> contains a semicolon" in l for l in lines))
        self.assertTrue(any('<FX_Whether> opens with "Whether"' in l for l in lines))
        self.assertTrue(any("[English/DefInjected/ThingDef]: [player text] "
                            "<FX_Helmet.description> parenthetical aside "
                            "(the heavy kind, with a visor)" in l for l in lines))
        self.assertTrue(any("About.xml: [player text] <description> contains "
                            "an em/en dash" in l for l in lines))
        self.assertFalse(any("FX_Lookup" in l for l in lines))

    def test_single_line_break_between_sentences_warns_once(self):
        code, lines = self.check(self.files(
            keyed=[("FX_Break", "It is fast.\\nIt is loud.\\nIt is red."),
                   ("FX_Blank", "It is fast.\\n\\nNote: it is loud."),
                   ("FX_List", "1) Open Steam\\n2) Go to the page.\\n3) Done"),
                   ("FX_Dashes", "- one.\\n- two."),
                   ("FX_Lower", "It is fast.\\nand loud."),
                   ("FX_Label", "Version {0}\\nWe are running.")],
            english="It is fast.\nIt is loud.",
            about="Line one.\nLine two."))
        self.assertEqual(code, 0)
        msg = "single line break between sentences; join them into one " \
              "paragraph, or use a blank line to set off a note"
        self.assertEqual(len(lines), 2, lines)
        self.assertTrue(any("<FX_Break> " + msg in l for l in lines))
        self.assertTrue(any("[English/DefInjected/ThingDef]" in l
                            and "<FX_Helmet.description> " + msg in l
                            for l in lines))   # a real newline in the sidecar
        self.assertFalse(any("About.xml" in l for l in lines))

    def test_strict_fails_on_a_tell(self):
        code, lines = self.check(self.files(keyed=[("FX_Dash", "Fast — loud.")]),
                                 strict=True)
        self.assertEqual(code, 1)
        self.assertEqual(len(lines), 1)

    def test_translation_dash_only_in_dash_free_languages(self):
        def lang_files(lang, text):
            return {
                f"1.6/Languages/{lang}/Keyed/Fixture.xml":
                    "\n".join(['<?xml version="1.0" encoding="utf-8"?>',
                               "<LanguageData>", "  <!-- EN: Fast and loud. -->",
                               f"  <FX_Plain>{text}</FX_Plain>",
                               "</LanguageData>", ""]),
                f"1.6/Languages/{lang}/DefInjected/ThingDef/Things.xml":
                    language_file([("FX_Helmet.label", "helmet", "x"),
                                   ("FX_Helmet.description", "A helmet.",
                                    f"Un casco {text}")]),
            }
        keyed = [("FX_Plain", "Fast and loud.")]
        code, lines = self.check(self.files(
            keyed=keyed, extra=lang_files("Spanish", "Rápido — y ruidoso.")))
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 2, lines)   # Keyed and DefInjected, once each
        self.assertTrue(all("the English does not; vanilla Spanish uses none"
                            in l for l in lines))
        code, lines = self.check(self.files(
            keyed=keyed, extra=lang_files("Russian", "Быстро — и громко.")))
        self.assertEqual(code, 0)
        self.assertEqual(lines, [])

    def test_translation_dash_mirroring_the_english_is_fine(self):
        files = self.files(keyed=[("FX_Dash", "Fast — loud.")], extra={
            "1.6/Languages/Spanish/Keyed/Fixture.xml":
                "\n".join(['<?xml version="1.0" encoding="utf-8"?>',
                           "<LanguageData>", "  <!-- EN: Fast — loud. -->",
                           "  <FX_Dash>Rápido — ruidoso.</FX_Dash>",
                           "</LanguageData>", ""]),
            "1.6/Languages/Spanish/DefInjected/ThingDef/Things.xml":
                language_file([("FX_Helmet.label", "helmet", "casco"),
                               ("FX_Helmet.description", "A helmet.",
                                "Un casco.")])})
        code, lines = self.check(files)
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 1, lines)   # the English dash itself, nothing Spanish
        self.assertIn("Keyed/Fixture.xml: [player text] <FX_Dash>", lines[0])
        self.assertIn("English/Keyed", lines[0])

    def test_workshop_page_dashes(self):
        page = "Fixture\n\nA mod — with a dash.\n"
        files = self.files(keyed=[("FX_Plain", "Plain.")], extra={
            ".steamworkshop/Description/English.txt": page,
            ".steamworkshop/Description/Russian.txt": page,
            ".steamworkshop/Description/Korean.txt": page})
        code, lines = self.check(files)
        self.assertEqual(code, 0)
        hit = sorted(l.split("Description/")[1].split(":")[0] for l in lines)
        self.assertEqual(hit, ["English.txt", "Korean.txt"])

    def test_workshop_pageless_language(self):
        # German ships in game and has no Workshop page: no coverage warning
        # for the missing file, and a warning for one that turns up.
        def lang_files(lang):
            return {
                f"1.6/Languages/{lang}/Keyed/Fixture.xml":
                    "\n".join(['<?xml version="1.0" encoding="utf-8"?>',
                               "<LanguageData>", "  <!-- EN: Plain. -->",
                               "  <FX_Plain>x</FX_Plain>",
                               "</LanguageData>", ""]),
                f"1.6/Languages/{lang}/DefInjected/ThingDef/Things.xml":
                    language_file([("FX_Helmet.label", "helmet", "x"),
                                   ("FX_Helmet.description", "A helmet.",
                                    "y.")]),
            }
        page = "Fixture\n\nA mod.\n"
        shipped = {**lang_files("German"), **lang_files("French"),
                   ".steamworkshop/Description/English.txt": page}
        def workshop_lines(extra):
            fx = Fixture(self.files(keyed=[("FX_Plain", "Plain.")], extra=extra))
            self.addCleanup(fx.close)
            code, out = fx.run()
            self.assertEqual(code, 0)
            return [l for l in out.splitlines() if "steamworkshop" in l]
        lines = workshop_lines(shipped)
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("shipped language French has no French.txt", lines[0])
        lines = workshop_lines({**shipped,
                                ".steamworkshop/Description/French.txt": page,
                                ".steamworkshop/Description/German.txt": page})
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("German.txt: German gets no Workshop page", lines[0])
