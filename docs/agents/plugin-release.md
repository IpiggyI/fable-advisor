# Plugin release & local update

How a change in this repo reaches the installed plugin on this machine (WSL + Windows). The installed marketplaces on **both** sides point at GitHub (`IpiggyI/fable-advisor`), not at this working tree — an unpushed commit never reaches the plugin.

## 0. Write the version manual

Write `docs/manuals/<version>.html` before bumping any version field. The version manual is a self-contained Chinese HTML with two parts: a full description of this version's behaviour, and every change since the previous version (what changed, why, ADR and ticket). A release does not proceed without it. From 5.2.0 onward each release has one file in `docs/manuals/`. It is tracked in-repo and does not ship in `plugin/`.

Write it for the person who uses the plugin, by [ADR 0049](../adr/0049-user-first-layered-version-manual.md) as revised by [ADR 0053](../adr/0053-text-self-check-and-manual-visible-tables.md), using `docs/manuals/7.4.1.html` as the template:

- **Content**:
  - Keep the nine sections, organized by what the reader does, never by source file: who works and what to say, a chat walkthrough, scenarios, troubleshooting, models and dials, document sizes and periodic review, how it feels different, why and what changed, how to update.
  - Show what the reader looks up often as visible tables: the role × tier routing table, who reviews whose change, a judgment-card summary (one row per block: what it says, what it means for the user), reminders, error handling, sizes. Never put these behind a dropdown or a fold.
  - Use at most one fold per section, for boundary details the reader rarely needs.
  - Cover every behaviour that affects the user's decisions or actions. For spec keys, receipt keys and the full error-class table, name the source file to read; write no key lists and no line anchors.
  - Use plain everyday Chinese in headings and lead sentences, and gloss an internal term on first use. Prefer a table or a short list to a paragraph of stacked clauses.
  - Add no small print that explains the page, summarizes a section or repeats a card.
- **Visual baseline**: offline single-file HTML with zero external asset URLs and an inline SVG favicon; warm neutral light/dark palette via `prefers-color-scheme` paired with an explicit `auto`/`light`/`dark` switcher persisted in `localStorage`; consistent semantic colors; sticky sidebar with active scroll-spy and responsive mobile header; single-layer cards; `tabular-nums` on figures and counts; icon stroke rules scoped to `svg.ic`; three interactive widgets (chat theater, scenario simulator, copyable command cards).
- **Fact fidelity & pre-bump verification**: check every behavioural statement against the source; use only `#anchor` links and `data:` inline resources (never external URLs or broken relative `href` attributes). Before bumping version fields, run:
  1. Python `html.parser` check: valid tag nesting, zero external `http(s)://` URLs in `src`/`href`, zero relative file `href` links, zero duplicate `id` attributes, and exact 1:1 parity between sidebar `#anchor` links and `<section id="...">` elements.
  2. Desktop (`1440×900`) light and dark real-browser verification served over local `127.0.0.1` HTTP using `playwright-cli` in a scratch directory outside the repo: confirm 0 console errors, 0 horizontal overflow, working interactive widgets (theme toggle, chat theater, scenario simulator, copy buttons), and visual inspection of light and dark screenshots.
  3. `python3 tests/test_doc_hygiene.py`.

## 1. Bump the version — two files, not one

- `plugin/.claude-plugin/plugin.json` → `version`
- `.claude-plugin/marketplace.json` → `plugins[0].version`

Both must move together. The marketplace version drives update discovery; leaving it stale means `claude plugin update` sees nothing new. Major only for a disruptive change, and only after the user confirms it; minor for incompatible runner fields and doctrine changes; patch for text-only fixes (ADR 0030 decision 10).

In `README.md`, add this version to "Upgrading from an earlier version?" and delete the oldest entry, so it holds the latest two (ADR 0053 decision 3).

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
