# Plugin release & local update

How a change in this repo reaches the installed plugin on this machine (WSL + Windows). The installed marketplaces on **both** sides point at GitHub (`IpiggyI/fable-advisor`), not at this working tree — an unpushed commit never reaches the plugin.

## 0. Write the version manual

Write `docs/manuals/<version>.html` before bumping any version field. The version manual is a self-contained Chinese HTML with two parts: a full description of this version's behaviour, and every change since the previous version (what changed, why, ADR and ticket). A release does not proceed without it. From 5.2.0 onward each release has one file in `docs/manuals/`. It is tracked in-repo and does not ship in `plugin/`.

Follow the reader-first, dual-layer specification in [ADR 0049](../adr/0049-user-first-layered-version-manual.md), using `docs/manuals/7.3.0.html` as the template baseline:

- **Dual-layer structure (banning four anti-patterns)**:
  - No *flat, unlayered walls* (没有分层): split every section into a plain-language surface layer ("how a human uses it", self-evident to a non-technical reader) and a collapsible `<details class="tech-drawer">` engineering layer paired with a global expand/collapse toggle (`展开全部细节` / `收起全部细节`).
  - No *jargon bombardment* (术语轰炸): keep raw internal identifiers, hook names, spec keys, and domain jargon out of surface headlines and lead sentences; use plain everyday Chinese roles and actions on the surface, gloss essential terms on first use, and place exact syntax, regexes, keys, and error classes inside the engineering drawers.
  - No *source-code perspective* (源码视角不是人的视角): organize sections by human tasks (roles & overrides, interactive chat walkthrough, scenario lookup, troubleshooting, model/dial helper, budget & periodic review, plain before/after feel, technical delta, upgrade steps), never by source-file or hook/runner module inventory.
  - No *self-explaining filler small print* (多余的自我解释小字): self-evidence means layout, headings, controls, and visual state speak for themselves at a glance; do not add small-print narration explaining how to click the page, summarizing what a section contains, repeating card bodies in footers/subtitles, or appending UI-instruction parentheticals to headings.
- **Visual and interactive baseline (`docs/manuals/7.3.0.html`)**: offline single-file HTML with zero external asset URLs and an inline SVG favicon; warm neutral light/dark palette via `prefers-color-scheme` paired with an explicit `auto`/`light`/`dark` switcher persisted in `localStorage`; consistent semantic colors; sticky sidebar with active scroll-spy and responsive mobile header; single-layer cards; `tabular-nums` on figures and counts; inline SVG icon stroke rules scoped strictly to `svg.ic` so diagram SVGs render untouched; interactive widgets (step-by-step chat theater with live guard lights, scenario simulator, troubleshooting board, routing/dial helper, proportional budget bars, and copyable command cards).
- **Fact fidelity & pre-bump verification**: preserve zero fact loss relative to the release scope; anchor engineering statements inside drawers to source files (`file:line` or repo paths); use only `#anchor` links and `data:` inline resources (never external URLs or broken relative `href` attributes). Before bumping version fields, run:
  1. Python `html.parser` check: valid tag nesting, zero external `http(s)://` URLs in `src`/`href`, zero relative file `href` links, zero duplicate `id` attributes, and exact 1:1 parity between sidebar `#anchor` links and `<section id="...">` elements.
  2. Desktop (`1440×900`) light and dark real-browser verification served over local `127.0.0.1` HTTP using `playwright-cli` in a scratch directory outside the repo: confirm 0 console errors, 0 horizontal overflow, working interactive widgets (theme toggle, global expand/collapse, chat theater, scenario simulator, routing helper, copy buttons), and visual inspection of light and dark screenshots.
  3. `python3 tests/test_doc_hygiene.py`.

## 1. Bump the version — two files, not one

- `plugin/.claude-plugin/plugin.json` → `version`
- `.claude-plugin/marketplace.json` → `plugins[0].version`

Both must move together. The marketplace version drives update discovery; leaving it stale means `claude plugin update` sees nothing new. Major only for a disruptive change, and only after the user confirms it; minor for incompatible runner fields and doctrine changes; patch for text-only fixes (ADR 0030 decision 10).

Only `plugin/` ships: `marketplace.json` sets `"source": "./plugin"`, and Claude Code copies that directory wholesale into the versioned cache (it does not honor `.pluginignore` or `export-ignore`). `source` stays `./plugin`.

## 1b. Sync the Chinese mirror

Every `plugin/**/*.md` touched by the release has a twin at the same relative path under `docs/zh/` (see `AGENTS.md`, "Chinese mirror of runtime docs"). Update the twins in the same commit and run `python3 tests/test_zh_mirror.py` and `python3 tests/test_shipped_wording.py`.

## 2. Commit and push

Stage the release files by name, review the staged diff, then commit and push:

```bash
git add plugin/ docs/zh/ .claude-plugin/marketplace.json <other files of this release>
git diff --cached --stat
git commit && git push origin main
```

Not `git add -A`: `.scratch/` is tracked, so `-A` sweeps in-flight tickets and local artifacts into the release commit.

Commit style: English imperative summary naming the change, the ADR, and the bump — see `git log --oneline` for precedent.

## 3. Update the WSL side

```bash
claude plugin marketplace update fable-advisor
claude plugin update fable-advisor@fable-advisor
```

## 4. Update the Windows side (from WSL)

CMD refuses a WSL UNC path as its working directory — change to a Windows drive first:

```bash
cd /mnt/c && cmd.exe /c "claude plugin marketplace update fable-advisor && claude plugin update fable-advisor@fable-advisor"
```

## 5. Restart and spot-check

Both sides report "Restart to apply changes" — running Claude Code sessions keep the old version until restarted.

Optional spot-check that the new content actually landed — a version directory existing does not prove its content:

```bash
ls ~/.claude/plugins/cache/fable-advisor/fable-advisor/   # new version dir present
grep -c "<a phrase this release added>" ~/.claude/plugins/cache/fable-advisor/fable-advisor/<version>/skills/orchestration/SKILL.md
```
