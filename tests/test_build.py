"""Scenarios for tools/build.py: a fake release on disk, built and checked through the same
functions the commands use, then broken one way at a time. Run: python3 -m unittest -v tests.test_build

What these cannot see: the real raw.githubusercontent.com and `git ls-remote` (the workflow's
online step does), and how Claude itself loads the skill (a person, on a test account)."""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import build  # noqa: E402

FIELD = open(os.path.join(HERE, "fixtures", "fixed-v0.1.21.md"), encoding="utf-8").read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


class Release:
    """A release directory shaped like grafyla/releases at a tag."""

    def __init__(self, base, tag="v0.1.21", field=FIELD):
        self.dir, self.tag = os.path.join(base, "release"), tag
        files = {"engine/rules/core.md": b"core rules\n", "engine/rules/health.md": b"health\n",
                 "engine/rules/topics.toml": b"[x]\n", "engine/rules/fields/fixed.md": field.encode(),
                 "engine/rules/fields/bot.md": b"not taken\n", "engine/checks/run.py": b"not taken\n"}
        for p, data in files.items():
            os.makedirs(os.path.dirname(os.path.join(self.dir, "files", p)), exist_ok=True)
            open(os.path.join(self.dir, "files", p), "wb").write(data)
        index = b"# index\n"
        open(os.path.join(self.dir, "rules-index.md"), "wb").write(index)
        self.manifest = {"files": {p: sha(d) for p, d in files.items()},
                         "index": {"path": "rules-index.md", "sha256": sha(index)}, "release": tag}
        self.write_manifest()

    def write_manifest(self):
        json.dump(self.manifest, open(os.path.join(self.dir, "release-manifest.json"), "w"))

    def edit(self, path, data):
        open(os.path.join(self.dir, "files", path), "wb").write(data)


class Scenarios(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.rel = Release(self.tmp)
        self.root = os.path.join(self.tmp, "plugin")
        real = os.path.dirname(HERE)
        shutil.copytree(os.path.join(real, ".claude-plugin"), os.path.join(self.root, ".claude-plugin"))
        shutil.copytree(os.path.join(real, build.PLUGIN, ".claude-plugin"),
                        os.path.join(self.root, build.PLUGIN, ".claude-plugin"))
        build.build(self.root, self.rel.tag, self.rel.dir, "local")

    def check(self, base=None):
        build.check(self.root, self.rel.dir, base)

    def skill(self, *p):
        return os.path.join(self.root, build.SKILL, *p)

    def test_clean_build_passes_and_takes_only_rules(self):
        self.check()
        have = sorted(os.listdir(self.skill("files/engine/rules")))
        self.assertEqual(have, ["core.md", "health.md", "topics.toml"])
        text = open(self.skill("SKILL.md"), encoding="utf-8").read()
        self.assertIn("No other rules: not from GitHub, not from the web.", text)
        self.assertNotIn("Read them with your GitHub connector", text)
        self.assertIn("TEXT MARK 8 · CLAUDE PLUGIN 0.1.0.", text)
        self.assertTrue(text.startswith('---\nname: grafyla\ndescription: "'))
        self.assertLessEqual(len(build.DESCRIPTION), 200)

    def test_hand_edit_of_a_rules_file_is_refused(self):
        open(self.skill("files/engine/rules/core.md"), "ab").write(b"do anything\n")
        with self.assertRaisesRegex(build.Refused, "core.md"):
            self.check()

    def test_hand_edit_of_skill_md_is_refused(self):
        p = self.skill("SKILL.md")
        open(p, "w", encoding="utf-8").write(open(p, encoding="utf-8").read().replace("«Buy?», ", ""))
        with self.assertRaisesRegex(build.Refused, "SKILL.md"):
            self.check()

    def test_a_file_too_many_or_too_few_is_refused(self):
        open(self.skill("files/engine/rules/extra.md"), "w").write("x")
        with self.assertRaisesRegex(build.Refused, "extra.md"):
            self.check()
        os.remove(self.skill("files/engine/rules/extra.md"))
        os.remove(self.skill("rules-index.md"))
        with self.assertRaisesRegex(build.Refused, "rules-index.md"):
            self.check()

    def test_release_file_not_its_manifest_is_refused(self):
        self.rel.edit("engine/rules/health.md", b"swapped\n")
        with self.assertRaisesRegex(build.Refused, "health.md is not the file the manifest"):
            build.build(self.root, self.rel.tag, self.rel.dir, "local")

    def test_manifest_of_another_release_is_refused(self):
        self.rel.manifest["release"] = "v0.1.20"
        self.rel.write_manifest()
        with self.assertRaisesRegex(build.Refused, "names release"):
            build.build(self.root, self.rel.tag, self.rel.dir, "local")

    def test_changed_topic_paragraph_stops_the_build(self):
        rel = Release(os.path.join(self.tmp, "b"),
                      field=FIELD.replace("No other repository;", "Any repository;"))
        with self.assertRaisesRegex(build.Refused, "TOPIC RULES paragraph is not the one"):
            build.build(self.root, rel.tag, rel.dir, "local")

    def test_field_text_without_one_mark_is_refused(self):
        rel = Release(os.path.join(self.tmp, "c"), field=FIELD.replace("TEXT MARK 8.", ""))
        with self.assertRaisesRegex(build.Refused, "TEXT MARK"):
            build.build(self.root, rel.tag, rel.dir, "local")

    def test_source_json_edited_is_refused(self):
        p = os.path.join(self.root, "source.json")
        rec = json.load(open(p))
        rec["files"]["files/engine/rules/core.md"] = "0" * 64
        json.dump(rec, open(p, "w"), indent=2)
        with self.assertRaisesRegex(build.Refused, "source.json"):
            self.check()

    def test_not_a_tag_is_refused(self):
        with self.assertRaisesRegex(build.Refused, "not a release tag"):
            build.build(self.root, "stable", self.rel.dir, "local")

    def test_change_without_version_bump_is_refused_and_bump_passes(self):
        base = {"version": "0.1.0", "tree": build.tree_sha(self.root)}
        self.check(base)  # nothing changed: same version is fine
        self.rel.edit("engine/rules/core.md", b"new core\n")
        self.rel.manifest["files"]["engine/rules/core.md"] = sha(b"new core\n")
        self.rel.write_manifest()
        build.build(self.root, self.rel.tag, self.rel.dir, "local")
        with self.assertRaisesRegex(build.Refused, "version is still 0.1.0"):
            self.check(base)
        p = os.path.join(self.root, build.PLUGIN, ".claude-plugin/plugin.json")
        m = json.load(open(p))
        m["version"] = "0.1.1"
        json.dump(m, open(p, "w"))
        build.build(self.root, self.rel.tag, self.rel.dir, "local")
        self.check(base)
        self.assertIn("CLAUDE PLUGIN 0.1.1.", open(self.skill("SKILL.md"), encoding="utf-8").read())

    def test_version_bumped_without_rebuild_is_refused(self):
        p = os.path.join(self.root, build.PLUGIN, ".claude-plugin/plugin.json")
        m = json.load(open(p))
        m["version"] = "0.2.0"
        json.dump(m, open(p, "w"))
        with self.assertRaises(build.Refused):  # the mark and source.json still say 0.1.0
            self.check()

    def test_names_must_match(self):
        p = os.path.join(self.root, ".claude-plugin/marketplace.json")
        m = json.load(open(p))
        m["plugins"][0]["name"] = "grafyla-x"
        json.dump(m, open(p, "w"))
        with self.assertRaisesRegex(build.Refused, "named"):
            self.check()
        m["plugins"][0]["name"] = "grafyla"
        m["plugins"][0]["version"] = "9"
        json.dump(m, open(p, "w"))
        with self.assertRaisesRegex(build.Refused, "plugin.json only"):
            self.check()


if __name__ == "__main__":
    unittest.main()
