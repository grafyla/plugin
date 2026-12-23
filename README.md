# Grafyla for Claude

Grafyla keeps your memory in your own Notion and gives Claude public rules for acting on it:
danger signs first, the doctor decides about medicines, and Claude asks «Buy?», «Send?» or
«Delete?» before it pays, sends or deletes anything. This repository is the Grafyla plugin
marketplace for Claude. It holds no user's data. License: MIT (`LICENSE`).

**Status: in testing.** On Claude, Grafyla is this plugin and a block of lines at the very top of
Claude's instructions. The steps for people are on the setup page,
[setup.grafyla.com/page](https://setup.grafyla.com/page/) (choose Claude). If Claude was set up earlier the
other way, with the one text through GitHub in the instruction field, take that text out: not both.

## Add it to Claude

In Claude in a browser or the desktop app, on the **Plugins** page (**Customize → Plugins**):
**Add → Add marketplace**, enter `grafyla/plugin`. The repository is public: no GitHub account is
needed. In the same window make sure **Sync automatically** is on, so that a new version reaches
you without a step of yours. Then add the plugin **grafyla** from the list. Skills need **Settings →
Capabilities → Code execution and file creation** turned on. The plugin works on every plan, Free
included: Grafyla was tested on a Free account in November 2026, though Claude's help on plugins
(read 01.12.2026) lists only the paid plans. On Free the message limit is small and may run out
before the setup is done, so the setup page asks for Pro or above.

Then paste the block, from «GRAFYLA START» to «GRAFYLA END», at the very top of **Settings → Your
Claude → Instructions**, above what is already there, and save. The setup page gives it; it is
`files/engine/rules/fields/plugin.md` of the release in `source.json`. The block has Claude open the
skill in every chat, and says what Claude tells the user if the skill does not open. To turn Grafyla
off: remove the plugin first, then delete the block.

In Claude Code:

```
claude plugin install grafyla --marketplace grafyla/plugin
```

## What is inside

`plugins/grafyla/skills/grafyla/` is one skill:

- `SKILL.md` — the Grafyla instruction text for Claude: the field text of the release
  (`files/engine/rules/fields/fixed.md`) with its paragraph TOPIC RULES replaced, so that the rules are read
  from the skill's own files and never from GitHub or the web, two of its sentences replaced (on
  rules that fail and on «later», below), and three paragraphs of the skill's own — COUNTING after it, AN AFFAIR
  before it (`scripts/`, below, both) and THE BLOCK first: right after the map, in the first answer that holds the skill, check
  Settings → Your Claude → Instructions for the block; missing or not whole, one plain line at once,
  once a chat, to paste it again, or to remove the plugin and then what is left of it (nothing in
  Claude Code, Cowork or a scheduled run); its last line, the text's mark, as in the release;
- `rules-index.md` and `files/engine/rules/` — the topic index and the rules files of one release
  of [grafyla/releases](https://github.com/grafyla/releases), byte for byte;
- `scripts/` — the release's scripts, byte for byte. `engine/scripts/affair.py` chooses, when the user asks to keep,
  book, schedule or not forget something, between a record, an event, a reminder and one question, and checks
  afterwards what was left undone; where a calendar is connected and an event of that affair stands in it, it leaves the
  choice to the rule; SKILL.md's paragraph AN AFFAIR says when Claude runs it, and where it does not
  run Claude goes by the rule itself (NOTION-14). The counting scripts, `dates.py`, `money.py` and `record.py`: dates and time zones, exact money, a number read from a paper and a record checked
  before and after it is written. SKILL.md's paragraph COUNTING, written by the build, says when Claude
  runs which and that it answers only from what they print; the rules call them CORE-18's tool. Where a
  script does not run, Claude says that nothing checked the count and shows its steps, as CORE-18 says
  for every AI without the scripts.

`plugins/grafyla/icon.png` is the Grafyla emblem, 512 px, named by `icon` in `plugin.json` for the
plugin's listing; the check holds it to one sha256 (`ICON_SHA256` in `tools/build.py`), so a new
image is a change a person makes on purpose.

`source.json` records which release that is, the commit of its tag, the sha256 of every file
taken and the plugin's version. The replaced paragraph, the two replaced sentences (below) and the
skill's description are in
`tools/build.py`; no file of the skill is edited by hand.

## A new version

```
python3 tools/build.py build --release vX.Y.Z   # after raising "version" in plugins/grafyla/.claude-plugin/plugin.json
python3 tools/build.py check
python3 -m unittest -v tests.test_build
```

`build` reads the release at its tag with no token, checks each file against the release's
manifest and refuses on any mismatch, or when the index names a file the skill would not hold. It
refuses, too, a release whose scripts are not the ones `SCRIPTS` in `tools/build.py` names: the
paragraphs AN AFFAIR and COUNTING name them, so a script more or less is read by a person, who updates both together. It
also stops when a release changes the paragraph of the field text that the skill replaces: a
person reads the new wording and updates `TOPIC_NOW` and `TOPIC_WAS_SHA256` in `tools/build.py`
together. It stops, too, when the release's block (`files/engine/rules/fields/plugin.md`, which the
skill does not hold) is not «GRAFYLA START.», five numbered lines, «GRAFYLA END.», the shape THE
BLOCK describes: then THE BLOCK in `TOPIC_NOW` and `BLOCK_LINES` change together. One sentence more is replaced the same way, from the field text of mark 9 on: when rules
fail the field says to check GitHub, the skill says to update the plugin (`FAIL_WAS`, `FAIL_NOW`). And one from
plugin 0.1.23: where the field says «No «later»: offer an event.», the skill says never to promise a later action
that nothing will carry out, to offer an event where it would, and never one the user did not ask or wish
for, added to an answer from the user's own records, and none at all to a record chosen over an event
(`LATER_WAS`, `LATER_NOW`). The workflow `check` runs the check and its scenarios on every pull request, on each
push to `main` and every night; on a pull request it also fails a change to the plugin whose
version did not go up — Claude gives people a new copy only when the version changes.
