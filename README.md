# Grafyla for Claude

Grafyla keeps your memory in your own Notion and gives Claude public rules for acting on it:
danger signs first, the doctor decides about medicines, and Claude asks «Buy?», «Send?» or
«Delete?» before it pays, sends or deletes anything. This repository is the Grafyla plugin
marketplace for Claude. No personal data. License: MIT (`LICENSE`).

## Add it to Claude

In Claude (web or app): **Customize → Plugins → Add → Add marketplace**, enter `grafyla/plugin`,
turn on **Sync automatically**, then add the plugin **grafyla**. The repository is public, so no
GitHub account is needed. Then connect Notion and send «Start the setup» in a new chat. The full
steps, with pictures, are on [grafyla.com](https://grafyla.com).

In Claude Code:

```
/plugin install grafyla --marketplace grafyla/plugin
```

## What is inside

`plugins/grafyla/skills/grafyla/` is one skill:

- `SKILL.md` — the Grafyla instruction text for Claude: the field text of the release
  (`files/engine/rules/fields/fixed.md`) with one paragraph replaced, so that the rules are read
  from the skill's own files and never from GitHub or the web, and its mark naming the plugin's
  version;
- `rules-index.md` and `files/engine/rules/` — the topic index and the rules files of one release
  of [grafyla/releases](https://github.com/grafyla/releases), byte for byte.

`source.json` records which release that is, the commit of its tag and the sha256 of every file
taken. Nothing in the skill is written by hand.

## A new version

```
python3 tools/build.py build --release vX.Y.Z   # after raising "version" in plugins/grafyla/.claude-plugin/plugin.json
python3 tools/build.py check
python3 -m unittest -v tests.test_build
```

`build` reads the release at its tag with no token, checks each file against the release's
manifest and refuses on any mismatch. It also stops when a release changes the paragraph of the
field text that the skill replaces: a person reads the new wording and updates `TOPIC_NOW` and
`TOPIC_WAS_SHA256` in `tools/build.py` together. The workflow `check` runs the same check on every
pull request, on `main` and every night, and refuses a change to the plugin that keeps the old
version — Claude gives people a new copy only when the version changes.
