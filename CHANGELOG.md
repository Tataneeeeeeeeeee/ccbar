# Changelog

All notable changes to ccbar. Versions follow [semantic versioning](https://semver.org); each one is a
[GitHub release](https://github.com/Tataneeeeeeeeeee/ccbar/releases) and a git tag (`v1.1.0`).

## [Unreleased]

## [2.9.0] - 2026-12-17

What Claude is doing shows in the status line: its task list, the tool it is running, its subagents and the
compactions, read from the session's transcript a few lines at a time; and so do the CI checks of the pull request,
the battery, the processor and the memory. A `cmd` element can keep its output instead of running at each refresh,
and the `py` element shows an element of yours written in Python. Outside Claude Code, `ccbar render --format` puts
the status line in tmux, waybar or polybar, `ccbar watch` is a live dashboard for a second screen, and
`ccbar export FILE.svg` makes a picture of it. Nothing to migrate, and nothing shows without being asked: the new
elements are added like any other, the new options are off, and `ccbar render` without arguments is unchanged.

### Added
- **What Claude is doing**, from the session's transcript (`transcript_path`): four elements, in a new category of
  the add dialog, **Claude at work**. **Tasks** (`tasks`): Claude's task list, `✓ 3/7 Running the tests` (TodoWrite's
  or the task tools'), hidden once all are done unless `done`; a bar with a width. **Activity** (`activity`): the
  tool Claude is running, `▸ Edit render.py`, with what it works on (`target`) and how many tools it called
  (`calls`); nothing between two turns. **Subagents** (`subagents`): `◇ 2 agents` at work, those in the background
  too until their notice, or what each does (`descriptions`). **Compactions** (`compacts`): `⟲ 1 compaction`, and
  how long ago (`since`). The transcript is read a few new lines at a time: ccbar keeps how far it read each one in
  `~/.config/ccbar/transcripts.json`, so a render reads only what was written since the last one (0.1 ms, where
  reading a 70 MB transcript whole takes most of a second).
- **The CI checks of a pull request**: the PR element's new option **CI checks** (`checks`) adds `CI ✓`,
  `CI ● 3` (running) or `CI ✗ 2` (failed), from `gh pr view` run in the background (`ccbar check-pr`), never by a
  render: every 20 s while checks run, 90 s once over, 10 minutes when gh cannot answer
  (`~/.config/ccbar/pr-checks.json`). GitHub only; needs gh, logged in.
- **The machine**: **Battery** (`battery`, `bat 76%`, `↑` while charging, `unplugged` to show it on battery only,
  red under 15% and yellow under 30%), **Processor** (`cpu`, the load average out of the processors; on Windows the
  share of time busy since the last refresh) and **Memory** (`memory`), in a new category, **This machine**. Read
  without a command on Linux and Windows; on macOS from `pmset` and `vm_stat`, kept a minute. The processor and
  the memory are values for **Show from** and the yellow and red thresholds.
- **A delay for the `cmd` element**: **Run again after** (`every`, in seconds) keeps what the command printed that
  long, per folder (`~/.config/ccbar/commands.json`), instead of running it at each refresh. `ccbar doctor`
  suggests it for a slow command.
- **Elements of your own in Python**: the **Python** element (`py`) runs `render(session, options)` of
  `~/.config/ccbar/elements/NAME.py` (its **Plugin** option names the file, **Argument** gives it a text) and shows
  the text or the colored parts it returns. It runs in ccbar's process, without a shell; a layout you did not
  write never runs it, as it never runs a command (`‹py›`, `ccbar trust`); `ccbar doctor` says why one shows
  nothing, and `ccbar modules` lists your files.
- **`ccbar render --format tmux|waybar|polybar|plain`**: the status line in another bar, from the last input Claude
  Code sent, in the bar's markup (waybar: JSON with a tooltip, a `class` of `ok`, `warn` or `crit` and a
  `percentage`). A line's zones one after the other, `--line N`, `--preset NAME`, `--width N`, `--join TEXT`, `-s`.
  It never reads the standard input.
- **`ccbar watch`**: a dashboard that fills the terminal: your status line, the quotas, the context and the spend
  limit with long bars and forecasts, what you spent, what Claude is doing, the machine, the sessions active in the
  last 10 minutes and the last 7 days' costs; drawn again every 5 seconds (`--interval`) and when Claude Code sends
  something. `--once` and `-s` too.
- **`ccbar export FILE.svg`**: a picture of the status line, or of a preset (`ccbar export line.svg framed --theme
  nord`), as a terminal draws it, on a light background for a light theme. The sample data by default, with your
  commands and Python elements shown as `‹cmd›` and `‹py›`; `--live` for your last session's.

## [2.8.0] - 2026-12-14

`ccbar theme import` makes a theme of your terminal's color scheme (Alacritty, Kitty, iTerm2, base16, Windows
Terminal, Xresources, Ghostty), from the command line or with `i` in the editor's Themes view; the desktop alerts can
say when a 5-hour or weekly quota is available again; `ccbar stats` shows the last days at a glance; more of what
Claude Code sends is shown (added folders, cache misses, the spend limit in dollars, the folder from the project, the
linked git worktree); and the status line starts faster, with `ccbar doctor --time` to see what a render's time is
made of. Nothing to migrate: configs, presets, themes and the usage history are read as before. Two things show
without being asked: the worktree element now also names the linked git worktree a folder is in (its **Any git
worktree** option, `linked`, on by default), and once a quota reached 90% with the desktop alerts on, an alert says
when it is available again (**Back after** in the settings, `alert_reset`; 0 turns it off).

### Added
- **`ccbar theme import FILE`: your terminal's colors as a theme.** It reads a color scheme of Alacritty (TOML, or
  the older YAML), Kitty, iTerm2 (`.itermcolors`), base16 / base24, Windows Terminal (a scheme, or `settings.json`
  with `--scheme NAME`), Xresources or Ghostty, by its extension or its content (`--format` forces it; `-` reads
  the standard input), and writes a theme of yours with its 19 colors from the scheme's background, foreground and
  16 ANSI colors (the mapping is in [Colors and themes](docs/themes.md#your-terminals-colors)). Each color is
  checked against the background (WCAG contrast: 4.5 for the text, 3 for the colors), and one too faint is made
  just readable enough, its hue kept, and listed; `--exact` keeps them as they are. Light schemes get the `light`
  base and a light `black`. It shows the theme on your layout with the sample data; `--use` uses it, `--name`
  names it (else the scheme's or the file's name), and it replaces a theme of yours only with `--force`. Standard
  library only: on Python 3.8 to 3.10, which have no `tomllib`, a small reader of its own reads Alacritty's TOML.
  In the editor's Themes view, `i` does the same: it asks for the file, then a name.
- **An alert when a quota is available again.** Once the 5-hour or weekly quota reached a level (**Back after** in
  Settings › Alerts, `alert_reset`: 90% by default, 0 = off), the desktop alerts say so as its window resets:
  `5h quota available again: it reset at 15:00`. The status line that sees the quota at that level starts one ccbar
  that waits for the reset in the background (`ccbar reset-wait`, on Linux, macOS and Windows), and the first status
  line drawn after the reset sends it if that ccbar could not (a restart): once per window, whatever the number of
  sessions, and never more than 15 minutes late. Only when the desktop alerts are on.
- **`ccbar stats`: the last days at a glance.** A report in 80 columns: a bar of what each day cost, the highest
  5-hour and weekly quota of each day, how long sessions were active, then the total and averages, the quota peaks
  and how many times the 5-hour limit was reached, the number of sessions and the 24 hours of the day in one shaded
  row. `--days N` (up to 90), `--json` for scripts, `--no-color`; the ASCII mode and the language apply. The costs
  come from the usage history as before; the rest is noted from now on, by the renders that note the costs, in the
  same file (`history.json`, its `stats` part: a few hundred bytes a day, 90 days kept, no extra write at render
  time). Days before show their cost only. It is not part of `ccbar backup --history`.
- **More of what Claude Code sends, shown.** A new element, **Added folders** (`added_dirs`): the folders added
  with `/add-dir` or `--add-dir`, counted (`+2 folders`) or named (`+shared-lib +docs`, option `names`), hidden
  when there are none. The folder element can show its path from the project folder Claude Code started in
  (`my-app/src/api`, option `from_project`). The worktree element also shows the git worktree the folder is in,
  outside a worktree session (option `linked`, on). The prompt cache can show how many requests missed it
  (`2 misses`, option `misses`), and the spend limit its dollars (`$60/$500`, option `amount`). The repository
  element links to the repository's page. New options are off but `linked`; existing layouts render as before
  but in a linked git worktree. The Claude Code check prints the keys of the JSON it gets (not their values), from
  a linked worktree with an added folder.
- **`ccbar doctor --time`: what a render's time is made of.** After the usual checks, the command Claude Code
  runs (the median of 5 runs), split into Python's start, loading ccbar and the render, then each element of your
  layout as a new process renders it, slowest first. The checks now name an element that takes more than 100 ms
  (300 ms before) with what to do about it: a `cmd` element runs its command at each refresh, and `git status` in
  a very large repository is sped up by `core.untrackedCache` and `core.fsmonitor`. See
  [A slow status line](docs/troubleshooting.md#a-slow-status-line).

### Changed
- **A faster status line.** Claude Code starts the status line at each refresh, so each render is a new process;
  it now takes 4 to 8 ms less with the built-in presets (25 ms instead of 33 on a laptop with Python 3.14, 21
  instead of 27 with Python 3.8), and up to 12 ms less in a git repository, with the same output. A render no
  longer loads the standard modules only commands and the editor use (`subprocess`, `shutil`, `copy`…); the git
  status element runs one `git status` instead of two (git 2.35 or later counts the stash in it); the branch element
  alone keeps the branch git gave until the repository's `HEAD` changes, in `~/.config/ccbar/git-branches.json`,
  instead of starting git at each refresh; and outside a git repository neither element starts git. CI checks the
  time of a render against Python's own start on every system, and the modules it loads.

## [2.7.0] - 2026-12-12

The quota forecasts and the alerts that warn ahead can follow your recent pace, so a sudden burst shows early;
`ccbar demo --mine` and `--only-mine` add your own presets and themes to the tour; on a narrow terminal, elements
take short forms that still read before anything is cut with `…`; and the site's gallery shows every preset in every
theme, live. Nothing to migrate: configs, presets, themes and the usage history are read as before. The status
line's forecasts keep the window's pace unless you set a quota's **Pace** (`pace`); the alerts that warn ahead now
use the sooner of the two paces by default (**Pace** in the settings, `alert_pace`).

### Added
- **A recent pace for the quota forecasts.** The 5-hour and weekly forecasts used the pace since the window
  started, so after a quiet start a sudden burst showed late. The quotas' new **Pace** option (`pace`) chooses:
  `window` (the default, unchanged), `recent` (the slope of the last 30 minutes for the 5-hour quota, the last 3
  hours for the weekly one, from the minute points the usage history already keeps for the session; it needs 10
  minutes or an hour of them) or `sooner` (whichever is full first). The alerts that warn ahead get the same choice
  in the settings, **Pace** (`alert_pace`), `sooner` by default: a burst now warns early, as
  `5h quota full in ~40 min at the pace of the last 30 min (52% now)`. One function makes both, so under the same
  pace the status line and the alert agree. Nothing new is stored: the history files stay as they are.
- **`ccbar demo --mine`: your own presets and themes in the tour.** `--mine` adds your saved presets (not
  `autosave`, the layout ccbar keeps on a load) and your themes after the built-in and gallery ones, labelled
  "your preset" and "your theme"; `--only-mine` shows only yours and downloads nothing. Always with the sample
  data, and a `cmd` element of yours shows as `‹cmd›`, never run. A file that cannot be read, or a theme with a
  mistake, is left out with a short note; with none of yours, the demo says so and goes on.
- **A richer gallery on the site.** The gallery page shows every preset and theme ccbar offers, the built-in ones
  too, each with its command (`ccbar load NAME` or `gallery/NAME`, `ccbar theme use NAME` or `theme add
  gallery/NAME`). Each preset can be shown in any theme, live: its status line is ccbar's own output as text, not
  a picture, recolored in the browser, one preset at a time or all of them at once, and each theme's card shows its
  shades and has a "try it on the presets" button. Filters show the presets or the themes, the built-in ones or
  the gallery's, or those whose name or description has the words typed. Without JavaScript every card shows, each
  preset in its own colors. The page is lighter too: about 9 KB compressed, where its screenshots weighed 580 KB.

### Changed
- **Readable short forms on a narrow terminal.** Before cutting anything with `…`, a row too narrow now gives its
  elements compact forms that still read: the model `Opus 5.5` becomes `Op5.5`, `O5.5`, then `O5` (for every
  family: `S4.6`, `H4.5`…), the effort `high` becomes `hi` (`élev`, `alto`, `hoch` in French, Spanish and
  German), `25m20s` becomes `25m`, `in 152.3k out 9.9k` becomes `in 152k out 10k`, `PR #42` becomes `#42`, a branch
  `feat/x` becomes `x`, and so on, each element's in the [element reference](docs/elements.md#narrow-terminals).
  What is still cut is cut better: a folder or a branch in its middle (`narr…orms`), a long prefix before its value
  (`ses… $1.84`), and numbers only after names, since `5h 6…` reads as another value. So `sections` at 25 columns
  shows `O5` where it showed `O…`.

## [2.6.2] - 2026-12-12

A security patch: a preview no longer runs the shell commands of a layout whose lines are in the old format.
Update if you preview layouts from the web or browse the gallery in the editor. Nothing to migrate.

### Security
- **A preview no longer runs the commands of a line in the old format.** A preview shows the `cmd` elements of a
  layout you have not loaded as `‹cmd›` instead of running them, but it missed those of a line written as a plain
  list (the format before zones, which ccbar still reads): `ccbar preview URL` (and its `--watch`), `ccbar demo`
  and the editor's previews of a gallery preset (in Presets and on the first launch) ran them. They show as
  `‹cmd›` now, as in a line with zones. Loading a layout (`ccbar load URL`, `ccbar restore`) and a project's
  `.ccbar.json` were not affected: they listed these commands and asked first. Since 1.4.0; a test now checks
  each way a layout comes in, with both formats of a line.

## [2.6.1] - 2026-12-11

A patch: a status line in a narrow pane no longer goes past the edge, so a frame stays closed, in every language.
The rest is the website and the docs: they are in French too, and the site gained search, copy buttons, a demo
readable on a phone, previews for links and search engines, and pages that use the whole screen. Nothing to
migrate.

### Added
- **Copy buttons on the site.** Every command of the gallery (`ccbar load gallery/…`, `ccbar theme add
  gallery/…`, `ccbar share`) and every code block of the docs and the changelog has a copy button, as the install
  command of the home page had: it copies the command without its `$ ` prompt, or the block as shown, comments
  included. It says "copied", to a screen reader too, works with the keyboard and on a touch screen, and is not
  shown without JavaScript or where the browser cannot copy.
- **The docs and the site in French.** `README.fr.md` and `docs/fr/` translate the README and every page of the
  docs but the one for contributors, in the words the French UI uses, and the site has them in `fr/`
  (https://ethanvertforest.fr/ccbar/fr/): home page, docs, gallery, changelog and 404 page, a switch `en` / `fr`
  on every page, the demo played in French, its own search, `hreflang` and `og:locale` for search engines. The
  element reference in French comes from the code, like the English one. Each French page records the version of
  the English page it translates, and a test fails when the English page changes until the translation follows
  (`python3 tools/docs.py --translated`).
- **The site is ready for search engines and link previews.** Each page has its own description, a canonical
  URL, Open Graph and Twitter card tags with a preview picture (the framed status line under the title, made from
  the repository like the screenshots), and a theme color. The site has a `sitemap.xml`, a `robots.txt` naming it,
  and a 404 page in its style, which the server shows for any missing page of `ccbar/` (an `.htaccess` for that
  folder only).
- **The home page plays `ccbar demo`.** Its terminal goes through every built-in preset and theme, with the
  sample data and the name of each, as the command does: real status lines rendered by ccbar when the site is
  generated, as text animated in CSS, lighter than the screenshot it replaces and sharp at any size. It pauses
  under the mouse or with its pause button, and stays on the first frame for those who prefer less motion.
- **Search the docs on the site.** A box in the header (`/` to reach it) finds the sections of the docs that
  have the words you type, marks them, and opens the one you pick with the arrows and Enter. It runs in the page
  from an index the site generates: no service, nothing sent anywhere. Without JavaScript the box is not shown.

### Changed
- **The demo on the home page is readable on a phone.** Where its 92 columns would make the text smaller than
  11px, the terminal plays `ccbar demo` as it shows in a terminal 44 columns wide instead (ccbar's own output at
  that width, still generated with the site): 11px or more on a 360px screen, where it was about 6px. A wider
  screen shows the same demo as before.
- **The site is uploaded by FTP, as the rest of the web site is.** The site workflow now uses the same action
  (FTP-Deploy-Action, pinned to its commit) and the same four secrets as the rest of the web site: `FTP_SERVER`,
  `FTP_USERNAME`, `FTP_PASSWORD` and `FTP_SERVER_DIR`, the site's root, with the same values. It uploads into that
  root's `ccbar/` folder only, and deletes there only what it uploaded before and the site no longer has. The SFTP
  script and its secrets are gone; CI runs the upload against an FTP server, next to a Portfolio it leaves alone.
- **The site takes the full width of the screen.** No more centered column: every page, header and footer
  included, spans the window with side padding that grows with it. The gallery gets more columns as the screen
  widens, the home page puts its demo beside the text on a wide screen, and the docs article fills the space
  between the nav and "on this page", its tables, code and screenshots up to that full width while its paragraphs
  keep a readable line length. The changelog's list of versions is on the left, as the docs nav. Phones and
  tablets are as before.
- **The site's text lines up with the blocks around it.** In the docs and the changelog, paragraphs, lists and
  headings now span the article as its code, tables and screenshots do, every block with the same edges, where the
  text stopped at 50rem beside wider blocks. On a wide screen the article grows up to about 120 characters a line,
  its text a little larger (17px at 1920px, 18px from 2240px), and stays centered between the nav and "on this
  page", in the same place on every page. On the home page the title, the lede and the install command take the
  width of their column, and the gallery's intro the width of the page. Phones and tablets are as before.
- **The workflows run on Node.js 24.** The GitHub Actions they use move to their releases on Node.js 24
  (checkout v7, setup-python v7, setup-node v7, upload-artifact v7, download-artifact v8, FTP-Deploy-Action
  v4.4.0, still pinned to its commit), so their runs no longer warn that Node.js 20 is deprecated.
- **CI checks its workflows with actionlint.** A new job runs actionlint, with shellcheck on every `run:`
  script, both pinned and checked against their SHA-256. The scripts it flagged in `ci.yml` are fixed, checking
  the same: no more `… | grep -q` that can fail on a broken pipe, a glob instead of `ls | grep`, `cp -R`.

### Fixed
- **A row no longer goes past the width, and a frame stays closed.** When a row was still too wide with its
  bars at their narrowest and nothing left to hide, ccbar gave it as it was: `framed` in French at 44 columns (the
  site's demo on a phone) pushed its right border out on the weekly quota (`↻ dim. 01h (dans 3j11h)`), and the 5h
  row of `default` was 44 columns wide when asked for 36 to 43. Now elements then take shorter forms, one at a
  time from the right: a quota drops its time left (its reset time says it too), then its forecast, its reset time
  and its bar, the context its forecast, its tokens and its bar; bars get back the room that frees. As a last
  resort, elements are cut with `…`, the widest first (separators, rules and ornaments never). The built-in
  presets fit from 25 columns in every language, and a test renders each of them in every language at every width
  from 25 to 140. A centered zone also moves over rather than push the right zone past the edge, and `framed` no
  longer shows a separator after its corner (`╭─ · Opus`) once its ornament is hidden.

## [2.6.0] - 2026-12-09

The desktop alerts now warn before a quota or the context runs out at your pace, `ccbar restore` shows what it
changes part by part and `ccbar restore --undo` takes a restore back, `ccbar demo` tours the presets and themes in
the terminal, and the docs, the gallery and the changelog are now a website. Nothing to migrate: configs, presets,
themes and backups are read as before, and the forecast alerts warn 30 minutes ahead unless you change Warn ahead
(`alert_ahead`). One change: `ccbar restore --yes` no longer covers layouts that run shell commands; it asks about
them in a terminal and needs `--allow-commands` elsewhere.

### Added
- **Forecast alerts: a warning before a quota or the context runs out.** With the desktop alerts on, ccbar now also
  warns when the 5-hour quota, the weekly quota or the context window will be full within so many minutes at the
  current pace: `5h quota full in ~25 min at this pace (78% now)`. **Warn ahead** in the settings (`g`, Alerts;
  `alert_ahead` in the config) sets how many minutes ahead, 30 by default, 0 for none. The pace is the forecasts'
  (since the start of the window for the quotas, the last 30 minutes since the last compaction for the context), and
  it fires once per quota window, or once per session and compaction for the context. It stays quiet while the pace
  is unknown (the start of a window, nothing used yet, under 3 minutes of context history), when the quota lasts
  until its reset, and once the quota reaches the alert level, whose own alert says more.
- **Move your whole setup to another machine, and take a restore back.** `ccbar backup` already wrote one file with
  your config, presets and themes; `ccbar restore` now shows what it changes part by part: the layout, the
  settings, the budgets and the alerts apart, each setting that changes from your value to the file's as the
  Settings view shows it (`Day: $5 → $20`), then each preset and theme (new, replaces yours; those already the same
  on one row). A setting the file lacks (from an older ccbar) stays yours. Before it writes, each restore keeps
  how things were in `~/.config/ccbar/backups/` (the 10 latest), with what it adds: `ccbar restore --undo` puts it
  back, after showing what it changes, and removes what the restore added (presets, themes, the config you did not
  have, the days of usage it merged), unless you changed it since; run it again to redo. `docs/commands.md` says
  what a backup holds and what stays out.
- **`ccbar backup` lists the shell commands the file holds**, so you can check that none has a password, a token or
  a path of this machine before you send it, and leaves out a preset or theme broken by hand (with a word), which
  made the whole backup impossible to restore.
- **`ccbar demo`: a tour of the presets and themes in the terminal.** It shows every built-in preset, then the
  gallery's, then every theme, built-in and the gallery's (on the default layout), each with its name, where it
  comes from, its description and the status line it gives with the sample data, never your sessions; it changes
  nothing. In a terminal a step takes the screen every 4 seconds (`--delay SECONDS`, `--loop` to start over), and
  the screen and cursor come back at the end or on Ctrl-C; piped, every step is printed once, without waiting.
  `--presets` or `--themes` shows only those, `--no-gallery` stays offline; without network it shows the built-in
  ones and says so. Commands of a gallery preset are never run. It follows the terminal's width, `NO_COLOR` and
  the ASCII mode, and the built-in themes now have a description. Help, Tab completion, docs, and tests with the
  time and the network mocked.
- **A documentation site**, for https://ethanvertforest.fr/ccbar/: a home page, the docs with a nav and "on this
  page", the gallery of presets and themes with their screenshots and the command to load each, and the changelog.
  `tools/site.py` writes it from the README, `docs/`, the gallery's index files and `CHANGELOG.md` (standard library
  only, with GitHub's anchors so links to a section keep working), into `site/`; a test and CI fail when it is out
  of date, or a page shows a missing image or links nowhere. It works on a phone and without JavaScript, from a
  sub-folder or from disk, and loads nothing from another site (its two fonts, under the SIL Open Font License, are
  served with it). A workflow uploads it by SFTP on each release and by hand, only ever into the site's `ccbar`
  folder; [Development](docs/development.md#the-site) lists the secrets it needs.

### Changed
- **`--yes` is no longer consent to run commands in a terminal.** As for a downloaded layout, `ccbar restore --yes`
  of a file whose layouts run shell commands asks about them, unless `--allow-commands`; commands your own layouts
  already run need no consent again.

## [2.5.2] - 2026-12-08

A patch that finishes the translations of 2.5.1: a color or the theme `none` can be typed as ccbar shows it in your
language, and the commands' output leaves no English word of ccbar's own in French, Spanish and German. Nothing to
migrate: what ccbar writes stays English, as before.

### Added
- **Type a color or the theme `none` as ccbar shows it in your language.** Since 2.5.1 the editor shows `rouge`,
  `rojo` or `rot`, but its color prompt took only `red`. It now takes the shown name too, in any case, with or
  without accents or spaces (`Défaut`, `defaut`, `gris fonce`), and opens on the current color's shown name. So do
  `ccbar theme use`, `ccbar theme new NAME BASE` and `--theme`, with `aucun`, `ninguno` or `keins` for `none` (a
  theme of yours by that name comes first). English names still work in every language, and what ccbar writes
  stays English. A test types every shown color and style name in each language and checks the English value it
  gives, and lists the shown names that would read as another value's English name (none: English would win).
- **A test for English left in the commands' output.** `tests/test_cli_languages.py` runs 76 commands and
  errors (the doctor, the lists, save and load, themes, the gallery, usage, project and trust, backup and restore,
  update, share, install and uninstall, completion, bad arguments) in English and in each language, in isolated
  folders with sample data and no network, and fails on a word of ccbar's own both show. It shares its word list
  and allowlist with the status line's check in `tests/test_languages.py`.

### Fixed
- **No more English in the commands' output in French, Spanish and German.** `ccbar restore` named what it restores
  `config`, `preset`, `theme`, `history` (now `thème`/`usage`, `tema`/`uso`, `Theme`/`Verbrauch`…), an unknown
  command said `unknown command`, and `ccbar themes`, `ccbar theme use` and the list of themes in an error showed
  `none` where the editor says `aucun`, `ninguno`, `keins` (the doctor's advice to use theme none too). The doctor
  also says `1 ligne`, not `1 lignes`, and the Output style element's description uses the element's French and
  Spanish name. The usage text (`ccbar --help`) stays English, as do commands, options, ids, file names, JSON keys
  and the bases a theme file takes.

## [2.5.1] - 2026-12-08

A patch for the translations: the French, Spanish and German status line and editor no longer show English words
of ccbar's own, and a wrapped text no longer leaves a short word alone on its last line. Nothing to migrate:
configs, presets and themes keep their English values and ids, and ccbar reads them as before.

### Fixed
- **No more English words in the French, Spanish and German status line and editor.** The Tokens element says
  `ent. 152.3k sort. 9.9k` in French (`ent./sal.` in Spanish, `ein/aus` in German), the Effort element shows
  Claude Code's level in the language (`élevé`, `alto`, `hoch`; `bas`, `moyen`, `élevé+`…), and Thinking, Fast mode
  and a draft PR have their words too (German keeps `thinking` and `fast`, as it names these elements). The editor
  shows the colors (`jaune` for yellow, in the options, the swatches, the theme editor and the palettes), the
  styles (`atténué`, `gras`) and the theme `none` (`aucun`, `ninguno`, `keins`) in the language, and the daily
  budget's help names the Spent element by its translated name, not its id. Only what is shown changes: configs,
  presets and themes keep `yellow`, `dim`, `none`, `high` and the element ids, and ccbar reads them as before. The
  language tests now render every built-in preset and every element in each language and fail on an English word
  of ccbar's own, and they check the short values (a color, a style, an effort level) on every editor screen.
- **A short word no longer ends a wrapped text alone on its line.** The welcome screen's notes wrapped greedily, so
  German and Spanish left `i.` or `con i.` on a last line of their own. The editor's wrapper, which the welcome now
  uses too, keeps a short abbreviation (`i.`, `z. B.`, `p. ej.`) and French `:` or `?` with the word before it, does
  not break at a no-break space, and when the last line is only a short word or two (6 columns or fewer) it takes
  the last word of the line before. The Presets and Themes views, What's new and the options' and settings' help
  get it as well. A test checks every wrapped paragraph of the welcome screen, in every language and at every size.

## [2.5.0] - 2026-12-08

Every element's name now shows in your language, a folder gets its own layout straight from the editor's Settings
(This folder), and the gallery has six new presets and six new themes. A row with a Spent element no longer goes
past the edge of a narrow terminal, and the docs show ccbar in French, Spanish and German. Nothing to migrate: the
ids in configs and presets do not change, and a folder's `.ccbar.json` works as before.

### Added
- **A layout for one folder, from the editor.** Settings (`g`) has a **This folder** group: which layout Claude
  Code shows in the folder the editor runs in, the global one or the folder's own (its `.ccbar.json`, here or in a
  parent, as `ccbar project` finds it), with its path. `f` (or `⏎` on it) gives the folder the layout you are
  editing, as `ccbar project init` does, and the editor goes on with that file; on a folder that has its own, `f`
  takes it away after asking, back to the global layout. With the mouse, a click on the action does it.
- **The gallery has 6 new presets and 6 new themes.** Presets: `focus` (one line, only what runs out), `workbench`
  (two lines for coding: folder, branch, worktree, git status, PR), `ledger` (the money: session cost and rate,
  spending against your budgets), `stage` (for demos and screen sharing: no costs or limits), `blueprint` (double
  rules and frames) and `pulse` (sparklines of the session). Themes: `colorsafe` (colorblind-friendly: blue,
  yellow, vermilion, no red-green pair), `contrast` (high contrast), `pastel`, `paper` (for light terminals),
  `amber` (monochrome, like an old terminal) and `lagoon` (teal and sea blues). `ccbar gallery` lists them,
  `ccbar load gallery/NAME` and `ccbar theme add gallery/NAME` install one. The gallery tests now run every entry
  through the checks of a submission, and a theme made for a light terminal gets its screenshot in a light one.
- **Screenshots in every language.** A new docs page, [Languages](docs/languages.md), shows the status line, the
  editor, the Settings view and the first launch in French, Spanish and German, with how to pick the language
  (`CCBAR_LANG`, the Language setting under Look, or the locale); the README shows the editor in each, under "In
  your language". `tools/screenshots.py` makes them from sample data like the English ones, into
  `docs/screenshots/<lang>/` (`fr/editor`, or `--lang fr` for all the French ones), and `--check` covers them.

### Changed
- **Plain `ccbar` in a folder that has its own layout edits that layout,** as `ccbar edit` does: the canvas shows
  what Claude Code shows there, the header says `◆ folder my-app`, and `s` saves to the folder's `.ccbar.json`.
  It used to open your global layout without a word. When the folder's file has commands you have not trusted, or
  an error, the editor opens your global layout, with `◆ global` in the header and a message that says why.
- **Saving a folder's layout keeps your own settings in your config:** the budgets, alerts, ASCII only and
  language, which are not part of a layout, were dropped when changed while editing a `.ccbar.json`; they now go
  to your config.
- **Every element's name is translated in the editor.** Thinking, Fast mode, Agent, Version, Prompt cache,
  Worktree and PR showed in English in every language, in the add dialog, the inspector, the messages and
  `ccbar doctor`; they now come from each table, like the other names (Réflexion, Mode rapide, Cache de prompt in
  French; Pensamiento, Modo rápido, Agente, Versión, Caché de prompt in Spanish; Fast Mode, Prompt-Cache in
  German). Names that are product terms stay as they are where the table already keeps them so (Worktree, PR,
  Thinking in German). The ids in configs and presets do not change. In the status line, the prompt cache's
  `cache` prefix follows its warm / cold, which were already translated (`caché caliente`, `Cache warm`); the
  other elements print what they always did, in every language.

### Fixed
- **A narrow terminal no longer pushes a row past the edge because of a bar that is not drawn.** A Spent element
  only draws its bar against a budget (and the budgets are for all sessions, so not with the project or model
  scope), yet the layout counted that bar as room it could free by narrowing it. A row with such elements could
  then shrink bars that were not there instead of hiding its lower-priority elements, and go past the width (64
  columns at 60). Only the bars an element really draws count now, and only they set the width of the bars that
  stay lined up across rows.

## [2.4.0] - 2026-12-07

ccbar speaks Spanish and German, next to English and French, and the language is now a setting. Under the hood,
each language is one table in `src/ccbar/locales/`, so another one can be added as a file, and `src/ccbar/` is a
working package that the tests run on directly. Nothing to migrate: `auto`, the default, follows your locale as
before.

### Added
- **Spanish and German.** Every text of ccbar, the editor, the commands and the status line, in Spanish (Español,
  `src/ccbar/locales/es.py`) and in German (Deutsch, `src/ccbar/locales/de.py`, with the informal "du"), each with
  its own day and month names (mié., diciembre; Mi., Dezember) and ordinals (1.º; 1.). A Spanish or German
  locale picks it (`es_ES.UTF-8`, `es_MX`, `de_DE.UTF-8`…), as do `CCBAR_LANG=es` or `de` and the Language
  setting. The questions take the yes key they name: `s` (sí) in Spanish, `j` (ja) in German, in the editor and in
  the `[y/N]` prompts of `ccbar restore` and `ccbar load`. In German, lists of options keep the capital of nouns
  (Farbe, Präfix).
- **A Language setting** (`g`, under Look; `"language"` in the config): `auto`, the default, follows your locale as
  before, or pick English, Deutsch, Español or Français whatever the locale. `CCBAR_LANG` still comes first. It
  applies the next time ccbar starts: the status line at its next refresh, the editor when you open it again. A
  language ccbar does not have (`CCBAR_LANG=ja`) gives English.

### Changed
- **The strings live in one table per language,** so that a language can be added as a file. The code holds the
  English text only, `_("you have no theme named '{name}'", name=name)`, and `src/ccbar/locales/` one table per
  other language (`de.py`, `es.py`, `fr.py`); only the table of the language in use is built, so `ccbar render` is
  as fast as before. Tests check every table against the code (nothing missing, nothing stale, the same
  placeholders) and run every editor screen in each language at 110×32, 80×24 and 60×16 (nothing cut, glued, past
  the edge or left in English); `tools/i18n.py` lists what a language is missing and writes a stub to translate.
  Nothing changes on screen in English or in French, but for the Style option's name, now translated too.
- **`src/ccbar/` is now a working package, tested directly; nothing changes for users.** It imports and runs on
  its own (`python3 -m ccbar` with `src/` on the path, or `python3 src/ccbar`), its modules no longer import each
  other in cycles, and the whole test suite runs on it as well as on `ccbar.py` (`CCBAR_TEST_TARGET=src`), in CI
  too. `ccbar.py` is still generated from it and is still what installs.

### Fixed
- Settings: a click on `w what's new` in the About block shows what's new, as `w` does; only the keyboard did.
  (The rest of About is not an action: `ccbar doctor` is a command to run in a terminal.)
- The share dialog never shows a link cut with `…`. When even the link without the layout does not fit in the
  window (a long description at 60×16), the whole link goes to `share-NAME.url`, next to `share-NAME.json`, and the
  dialog shows that file's path.
- A desktop browser opened by the share dialog (Firefox or Chrome through xdg-open) could print to the terminal
  after the editor was back, and the text stayed on its screen. The browser now gets the null device as its
  output (file descriptors 1 and 2, put back right after; a browser in the terminal, such as lynx or w3m, keeps
  the terminal), and the editor draws its whole screen again after it.
- The line panel of the editor leaves room for the longest zone name of the language ("izquierda" in Spanish).

## [2.3.0] - 2026-12-06

Share a preset, your layout or a theme to the gallery from the editor (`P` in Presets and Themes), and see what is
new after an update: the editor opens on a short "What's new" screen once per version, which `w` in Settings and in
the key list shows again. In PowerShell, `ccbar completion powershell --install` turns Tab completion on in one
command. Under the hood, `ccbar.py` is now generated from modules in `src/ccbar/`; it is still one file to install.
Nothing to migrate; the new keys are `P` in Presets and Themes, and `w` in Settings and the key list.

### Added
- **`P` in the Presets and Themes views shares to the gallery**, as `ccbar share` does: one of your presets, your
  layout as it is now (the row under yours) or one of your themes. A dialog under the canvas, which keeps showing
  what you share, asks for the name (yours, editable) and a one-line description, lists with ✗ what stops it (a
  `cmd` element, an unknown option…), and checks the gallery's names in the background, so the editor does not
  wait; offline, it says it could not check them and goes on. `⏎` opens the prefilled GitHub issue in your
  browser and shows its link, to copy when no browser opens (over SSH); nothing is public until you submit it.
  A link too long (or too long to copy from the screen) leaves the layout in `share-NAME.json`, and the dialog
  says where. Built-in and gallery presets and themes are refused with a hint (keep a copy first). Works with the
  mouse, `NO_COLOR`, ASCII mode and down to 60×16.
- **What's new after an update**: when ccbar is newer than the last version you saw, the editor opens on a "What's
  new in ccbar X" screen, a few lines on each version since then, the newest first (`↑` `↓` scroll it, any other
  key closes it). Not on the first launch (the welcome shows), nor without a terminal; if you used ccbar before 2.3,
  you see 2.3's lines only. `w` in Settings (About) and in the key list (`?`) shows it again. The lines are in the
  code (`src/ccbar/whats_new.py`, English and French), since only `ccbar.py` is installed; the last version seen is
  kept in `~/.config/ccbar/state.json`, apart from your config. `ccbar update` prints the new version's lines (it
  asks the file it installed, with a command that is not listed) and says to run `ccbar` to see them.
- **`ccbar completion powershell --install`** turns on Tab completion in PowerShell in one command (`pwsh` works
  too). It asks each PowerShell where its profile is (on Windows, PowerShell 7 and Windows PowerShell 5.1 each have
  their own, both get it, wherever OneDrive moved Documents), creates it if needed and adds a marked block
  (`# >>> ccbar completion >>>`), keeping the rest of the file and its encoding. Running it again changes nothing;
  it says when the execution policy would keep the profile from running. `--uninstall` takes the block out, and so
  does `ccbar uninstall`. Tab offers both options after `ccbar completion powershell`.

### Changed
- The code is now split into modules under `src/ccbar/`; the single `ccbar.py` is generated from them
  (`python3 tools/bundle.py`). Nothing changes for users: `ccbar.py` is still one complete file, installed and
  updated as before.
- `ccbar share` and the editor's share dialog use the same checks and links; the command does not change.
- **The key list (`?`)** lists `P`, and `w` there shows what's new; its last line says what is new in 2.3.

### Fixed
- Settings on a narrow terminal: the About row left out `ccbar doctor` after "not showing?".

## [2.2.0] - 2026-12-06

Your themes can be edited in the editor: `e` in the Themes view opens a theme's colors under the canvas, which shows
it as you change it. Tab completion comes to PowerShell, and the key list and the editor's docs catch up with what
2.1 added. Nothing to migrate; the new key is `e` in Themes.

### Added
- **`e` in the Themes view edits a theme's colors**, in place under the canvas, which shows the theme live: the 19
  colors in three groups (Base, Colors, Accents), each with a swatch, its hex code and `from <base>` while it is the
  base's. `↑` `↓` pick one, `tab` the next group, `←` `→` make it darker or lighter (keeping its hue), `⏎` types a
  hex code (`#rgb` or `#rrggbb`; anything else is refused), `r` takes the base's back, `s` saves, and `esc` asks
  before leaving unsaved colors (save, discard, keep editing). Saving keeps the file's format with only the colors
  that differ from the base; when the theme is the one you use, your status line follows. On a built-in or gallery
  theme, `e` makes a copy of yours first. Works with the mouse, `NO_COLOR`, ASCII mode and down to 60×16.
- **Tab completion in PowerShell**: `ccbar completion powershell` (or `pwsh`) prints a script for Windows
  PowerShell 5.1 and PowerShell 7, on any system, that completes like the bash, zsh and fish ones: commands,
  options, preset and theme names, `gallery/` (with no space after it) and file and folder names where a command
  takes a file, quoted when they contain a space. It works whether `ccbar` is the `ccbar.exe` that pip and pipx
  make on Windows or a script. One line in `$PROFILE` turns it on (docs/commands.md). A test runs it in the real
  shells through `TabExpansion2` when they are installed: `pwsh`, and `powershell` on Windows.
- Home and End go to the first and last element in the add dialog, and to the top and bottom of the key list (`?`),
  as they already did in the views and the options.

### Changed
- **The key list (`?`)** lists Home / End and `e`, and its last line says what is new in 2.2 instead of 2.0. Its
  Lines group moves to the middle column, so that no column gets taller.
- After `n` in the Themes view, the message says that `e` edits the new theme's colors, instead of naming its file.
- **The editor's docs** catch up with 2.1 and 2.2: docs/editor.md has a table of the keys the views share (Themes,
  Presets, Usage, Settings), Home and End in the lists, the options and Settings, `R`, `x` and the quit prompt in
  the Layout keys, and how the key list scrolls; docs/themes.md explains the color editor, and the Themes and
  Presets pages list Page Up / Down, Home and End.

## [2.1.0] - 2026-12-06

Themes, Usage and Settings become full views, like Presets: each one gets the whole screen (Themes and Settings
keep the canvas above, to show what they change). The editor is checked screen by screen in French, at three
sizes, which fixed what was cut or ran past the edge, and in ASCII mode `⏎` reads `Enter`. Nothing to migrate;
the new keys are `n` (a theme of yours from the highlighted one) and `d` (delete one of yours) in Themes, and `g`
(the budgets) in Usage.

### Added
- **`n` in the Themes view makes a theme of yours** from the highlighted one: it asks for a name, then writes every
  color as `ccbar theme new NAME BASE` does, for you to edit; `d` deletes one of yours (it asks first).
- **The theme gallery in the editor**: the Themes view downloads it on demand, previews its themes on your layout
  without installing them, and `⏎` installs one, then applies it.
- **`g` in the Usage view opens the settings on the budgets.** The key list (`?`) has the keys of the views.
- A test runs every editor screen in French (`tests/test_french.py`), at 110×32, 80×24 and 60×16: main, options,
  add (with and without a search), Presets with the gallery, Themes with a palette and the gallery, Usage on each
  tab, Settings, the key list, the three welcome steps and the quit prompt. It fails when a row goes past the
  edge, a French text is cut without `…` or runs into the next one, the footer loses `⏎` or esc (or an answer of a
  question), or an English string shows. The same screens are checked in ASCII mode.

### Changed
- **Themes is a full view**, like Presets: the built-in themes, yours and the gallery's, each with its colors and
  `current` on yours, the canvas showing the highlighted one ("Previewing dracula on your layout — nothing changes
  until you apply it") and a pane with its palette (eight colors with their hex codes) and the actions. `/`
  searches, `⏎` applies (one step to undo), and the mouse previews (click) and applies (double-click).
- **Usage is a screen of its own**: Today, This week and This month in cards, with a gauge against each budget;
  the last 28 days with a bar each and a dotted line at the daily budget (or the projects, or the models, `←` `→`),
  their total and the average of a working day; `↑` `↓` pick a row, and a pane gives the picked day's split by
  project and by model, or the picked project's or model's periods and days. On a narrow terminal the details go
  to the message line.
- **Settings is a full view that works like the options in place**, instead of a box over the editor: the canvas
  shows each change as you make it, the settings are in groups (Look, Thresholds, Size, Budgets, Alerts) with short
  labels and a sentence on the focused one, and an About block gives the version, whether Claude Code shows ccbar,
  the config file and `ccbar doctor`. In Settings `tab` goes to the next group, as in the options; `esc` goes back.
- **Footers keep what a screen is for**: each has an order of what stays when the keys do not all fit (60 columns,
  or French). `tab views` and `? all keys` go first (the header shows the views, and `?` works without its hint);
  `⏎` and esc stay last.

### Fixed
- ASCII mode: `⏎` showed as `<`, easy to read as half of `<>` (`←→`). Where it names the key (the footer, the key
  list, the panes, tips and messages) it is `Enter`; footers still fit their width.
- In French, dates use French day and month names (`mer. 02/12`) whatever the system's locale: the Usage view,
  `ccbar usage`, reset times and the clock (`%a %A %b %B` of a date format too), and desktop alerts.
- Footers at 60 columns kept `⏎` and esc but lost the hints a view is for (Usage lost `←→ days · projects ·
  models`).
- Add dialog: the "On line N" preview of the line with the new element was cut on the right without `…` when the
  line went on past the pane (a stretching rule, a long line). It ends after the last whole element with `…`.
- The editor in French, as the French test found it:
  - the welcome's step bar went past the edge at 60 columns: what you picked hides when there is no room for it;
  - the welcome's section titles and tags were cut mid-word: they end with `…`;
  - in Presets, the `↓` that says more rows follow covered the end of a description;
  - the Presets footer lost `échap retour` at 60 columns (`⏎ sauver sous…` now), and the quit prompt lost its `q`
    answer (`q ne pas sauver`);
  - a long setting label ran into its value; when you type a setting, "Rafraîchissement (s, 0 = jamais)" and the
    budgets ("Budget par semaine") are shorter;
  - the add dialog's category ran into the element's name on a narrow terminal.
- Screenshots: `tools/screenshot.py` draws underlined text (the selected element in the outline, a chosen style).
- A key that the terminal sends as an escape sequence curses does not know (End as `ESC [ F` or `ESC [ 4 ~` when
  the terminfo entry of `$TERM` lists another one, as in tmux and some terminals) was read as esc: it closed the
  view or dialog you were in, and quit the editor from the Layout screen. Home, End, the arrows, PgUp, PgDn and
  Delete sent that way now do what they do otherwise, and any other such key does nothing. Home and End also go
  to the first and last row in Themes and Presets, and to the first and last option in the options and Settings.

## [2.0.0] - 2026-12-05

The editor is reworked: views as tabs, an inspector under your status line, options that change it in place, a
new way to add elements, presets as a view, and a first launch in three steps. Your configs, presets and themes
stay as they are, with nothing to migrate, and every key of 1.x still works with the same meaning. The new keys are
`tab` (and shift-`tab`) to go from one view to the next, `t` for the themes, `?` for all the keys and `/` to search
a list.

### Added
- **Views as tabs**: the header lists Layout, Themes, Presets, Usage and Settings, the one on screen highlighted.
  `tab` and shift-`tab` go from one to the next, `t` `o` `$` `g` open one directly, a click on a tab opens it. On
  the right, where you stand: the preset (`◆ framed`), `● unsaved`, sample or real data, and whether Claude Code
  shows ccbar. While a view previews a preset or a theme, they stay those of your own layout.
- **The inspector** under the canvas: the selected element's name and place (`Cost · line 3 · left zone · 2nd of
  4`), its description and main options with their values (colors in their color, thresholds in yellow and red);
  on a wide terminal, the line zone by zone and the layout in numbers (lines, elements, width, theme, render time).
  An empty line says how to fill it. The ruler above the canvas highlights the selection's zone, and the canvas'
  width shows under its right edge.
- **A theme picker** (`t`): each theme with a row of its colors, the canvas showing it on your layout; `⏎` applies
  it, `u` undoes it.
- **`?` lists all the keys**, grouped (Select & move, Lines, Edit, Preview, Views, Layout), in the editor, its views
  and its options; it scrolls on a small terminal.
- **`/` searches the list** in the Presets and Themes views, filtering as you type; esc clears the search, then
  closes it.

### Changed
- **The bottom line shows the keys for what you are doing** (editing, moving an element, the options, each view
  and dialog) instead of two fixed help lines, with a tip or the last message above it. On a narrow terminal the
  keys at its end go first, `⏎` and `esc` last; text that does not fit ends with `…`.
- **Element options open in place** of the inspector instead of a box over the editor: the canvas stays in view
  and shows each change as you make it. They are grouped (Appearance, Text, the element's own, Spacing,
  Visibility) in columns, with the colors to pick from and a sentence on the focused option; `tab` goes to the
  next group, `r` resets, `esc` goes back to the line. A click picks an option, a click on the canvas goes back.
- **Adding an element** (`a`) opens under the canvas, where a caret `▌` marks where it goes. The 38 elements are
  sorted in six categories (with counts) and typing searches them all; for the one picked, it shows how it looks,
  the line with it in place, its options and what it needs (a git repository, a pull request, a subscription…).
  A click picks, a double-click adds.
- **Presets is a view** (`o`) instead of a dialog: the canvas previews the highlighted preset with your session
  under a banner ("nothing changes until you load it"), the list is grouped (yours, built-in, the gallery) and tags
  the current one and its unsaved changes, and a pane gives its description, author, lines, elements, commands and
  theme. `⏎` loads it (your layout goes to autosave), `s` keeps it as one of yours (a gallery preset, or a copy of
  a built-in one), `d` deletes one of yours.
- **The first launch is one screen with a step bar** (`✓ Layout framed ── 2 Colors ── 3 Claude Code`): the
  status line previews the row you are on, the list sits under it with a note on the right, and each theme shows
  a row of its colors. Showing it in Claude Code is now the third step, with what `ccbar install` changes,
  instead of a y/n question. `←` goes back a step keeping your choices, `esc` skips a step, `q` skips the rest;
  the config is written either way, so it still shows once.
- **In the Usage view, `tab` now switches views**: ←→ switch between days, projects and models, as they already
  did.
- The settings call the yellow threshold "Seuil jaune" in French, like the rest of the editor.

## [1.16.0] - 2026-12-04

### Added
- **A guided first launch**: before there is a config, `ccbar` asks for a layout (built-in or from the gallery)
  and colors, with the status line drawn above as you go, then offers to install it in Claude Code. Esc skips a
  step; it shows only once.
- **`ccbar doctor` times your render** with what Claude Code last sent (sample data before its first call),
  says when it is slow and names the elements that cost the most. A test keeps every built-in and gallery preset
  well under its budget.
- **Tab completion** for bash, zsh and fish: `ccbar completion SHELL` prints the script; it completes commands,
  options, your presets and themes (`ccbar load <Tab>`, `--theme <Tab>`) and files. The AUR and Homebrew packages
  install it.

## [1.15.0] - 2026-12-03

### Added
- **Update element** (`update`): `⇡ ccbar 1.16.0` when a newer release is out, with a link to it and, if you
  want, the command. It checks once a day in the background, so a render never waits, and shows nothing when ccbar
  is up to date, offline, or installed by a package manager. It is in no built-in preset: add it if you want it.
- **Redo and drag-and-drop in the editor**: `U` redoes what `u` undid (until the next change), and dragging an
  element with the mouse moves it, onto another element's place or into the zone under the pointer, on any line.
  Undo skips the steps that changed nothing, such as options opened and closed.
- **`NO_COLOR`** is respected: no colors in the status line, the commands or the editor; bold and dim stay, a
  background shows as reverse video, and the selected element in the editor is also underlined. `ccbar doctor`
  says when it is on.

## [1.14.0] - 2026-12-03

### Added
- **The editor in ASCII mode** too: with ASCII only on (or `CCBAR_ASCII=1`), its boxes, arrows and marks get the
  same stand-ins as the status line, as wide as the original, so nothing moves.

### Changed
- **Tested against the real Claude Code**: a weekly CI job starts it, offline and without an account, with ccbar as
  its status line, and checks that what it shows is what ccbar renders, row by row, and that its JSON still has the
  fields ccbar reads (`tools/claude_code_e2e.py`).
- **Every screenshot made again**, from sample data, by one command: `python3 tools/screenshots.py`. Several
  predated the usage view, the themes and the newer options. A test fails when a page shows an image that has no
  recipe, or a screenshot is shown by no page.

## [1.13.0] - 2026-12-03

### Added
- **`ccbar preview --watch`** (`-w`): the preview is drawn again whenever the config, the project's `.ccbar.json`,
  a preset, a theme or the last input changes, and when the terminal is resized; an error shows until the next
  save fixes it. With `-s`, a preset name, `--theme` or a URL (downloaded once).
- **`ccbar backup` / `ccbar restore`**: your config, presets, themes and, with `--history`, your usage, in one file
  to move to another machine. Restoring checks the file, shows each change and the shell commands it brings, asks
  first, keeps what it replaces (`autosave`, `.bak`) and merges the usage history.
- **ASCII mode** for terminals without Unicode (settings, `g`, or `CCBAR_ASCII=1`): every character of the status
  line gets an ASCII stand-in as wide as it, so the layout does not change. `ccbar doctor` suggests it when the
  locale is not UTF-8.

## [1.12.1] - 2026-12-03

### Fixed
- Installs updated from an earlier version kept running `ccbar.py` directly, without the faster launcher: the
  update is done by the old copy, which could not rewrite Claude Code's command. The first render of the new
  version now does it, once, when the command runs that very `ccbar.py`.

## [1.12.0] - 2026-12-03

### Added
- **Usage in the editor** (`$`): the last 28 days with a bar each, then per project and per model (today, this
  week, this month), with today, this week and this month against your budgets at the top.

### Changed
- **The docs are split into pages** in `docs/`: the editor, elements, colors and themes, usage and budgets, presets
  and projects, commands and configuration, troubleshooting, development. The README keeps the overview, the
  install and a quick start. The element reference (all 37, with every option, its values and its default) and the
  command list are written from the code by `tools/docs.py`; tests fail when they are out of date and when a link
  between the pages leads nowhere.
- **Renders take about half the time** (154 → 76 ms with the default layout). `ccbar install` points Claude Code
  at a two-line launcher next to `ccbar.py` that imports it, so Python keeps its compiled code instead of compiling
  it at every render; `ccbar update` moves an existing install onto it and `ccbar doctor` tells when Claude Code
  still runs `ccbar.py` directly. With both shown, the branch and git status elements share one `git status`.
  Modules only some commands need are imported when used. A test keeps every element's render under a time budget.
- The AUR and Homebrew packages install a `ccbar` launcher that imports ccbar, with its code compiled at install
  time, instead of a link to `ccbar.py`, which Python compiled at every render.

## [1.11.0] - 2026-12-03

### Added

- **Context forecast**: the context element can show when the window fills up at the current pace
  (`→ full ~25 min`, yellow under 30 minutes, red under 10), from the last 30 minutes since the last
  compaction.
- **`ccbar usage --csv`**: the whole usage history as `date,scope,name,cost` rows (the day's total, then per
  project and per model).
- **Theme gallery** (`presets/themes/`, starting with `ember`): `ccbar gallery` lists the themes,
  `ccbar theme add gallery/NAME` installs one, `ccbar share --theme NAME` proposes yours through a theme issue
  form that the gallery workflow checks and, once accepted, adds with a screenshot.

## [1.10.0] - 2026-12-02

### Added

- **Spending per model**: the usage history adds each session's spending to the model it runs. Spent can
  count only this model (`Opus 5.5 today $8.20`); `ccbar usage --models` lists them.
- **Desktop alerts on Windows**: a toast from Windows PowerShell, without a console window.
- **Your own themes**: files in `~/.config/ccbar/themes/` (a base and the shades you change), managed with
  `ccbar themes` and `ccbar theme new|add|use|delete`, installed from a file or a URL, offered in the
  settings, `--theme` and project configs, checked by the doctor.

## [1.9.0] - 2026-12-02

### Added

- **Show only if** on every element: `branch=main`, `model=*opus*`, `dir=~/work/*`, `branch!=main|master`,
  `worktree`, `!agent`, several with commas. Globs, case-insensitive. The doctor reports conditions it cannot
  read, which hide nothing.
- **Windows**: install with pipx or pip (the package brings `windows-curses` for the editor). Text files
  and the render's input and output are UTF-8 there, the history lock uses `msvcrt`, `ccbar install` writes
  a command both cmd.exe and bash run, and the doctor reads Windows paths. CI tests Windows.
- **`ccbar share NAME [PRESET]`**: checks a layout for the gallery and opens a prefilled issue. A workflow
  comments on it with a check and a preview, and once it is labelled `accepted`, adds the preset, its
  screenshot (`tools/screenshot.py`) and its test on a branch.

### Fixed

- Loading a preset (from the gallery too) reset your budgets and alerts: they are now yours, kept across
  layouts and left out of saved presets.

## [1.8.0] - 2026-12-02

### Added

- **Budgets**: daily, weekly and monthly budgets in the settings. With one, Spent shows
  `$12.40/$20 ██████░░░░ 62%`, colored by the share used, and an optional forecast at the current pace
  (`→ $28`, or `⚠ budget 16:40` when the pace passes the budget before the end of the period).
- **Spending per project**: the usage history adds each session's spending to its project (the folder
  Claude Code was started in). Spent can count only this project; `ccbar usage --projects` lists them.
- **Desktop alerts** (off by default): one notification when a quota reaches the alert level (90%) or a
  budget is passed, once per quota window or budget period (notify-send on Linux, osascript on macOS).

## [1.7.0] - 2026-12-02

### Added

- **Spent** element: what all sessions spent today, this week, in the last 7 days or this month.
  `ccbar render` keeps a usage history (`history.json`: spending per day, a trend point a minute per
  recent session), safe with sessions rendering at the same time. `ccbar usage` prints the daily totals.
- **Trend** element: a sparkline `▁▂▅▇` of the context, the cost rate, the 5h or the weekly quota over the
  session, N characters wide, ending with the live value, colored like it.
- **Yellow from / Red from** on every element with a value (cost, cost rate, spent, quotas, context,
  durations, tokens), in its unit: the element is green, yellow or red by its own thresholds. On
  percentages 0 keeps the global setting.

## [1.6.0] - 2026-12-02

### Added

- `ccbar doctor`: checks Claude Code's settings, runs the exact status line command and times it, checks
  the config and the project's, slow elements, the last call from Claude Code and the terminal, with a fix
  for each problem. It leaves Claude Code's last input as it was.
- Mouse in the editor: click to select an element, double-click for its options, the wheel moves between
  lines; in dialogs a click picks a row or changes a value, a double-click is ⏎, a click outside closes.
  `CCBAR_MOUSE=0` turns it off.
- The editor's preset browser (`o`) lists the online gallery, downloaded on demand: the canvas previews a
  gallery preset (commands never run) and ⏎ keeps it as a preset and loads it.
- Packaging: `pyproject.toml` (Python package `ccbar-statusline`, installable with pipx), an AUR
  `PKGBUILD`, a Homebrew formula and `packaging/update.sh` to point them at a release. Releases attach the
  sdist and the wheel, and can publish to PyPI.

### Changed

- Bars that have the same width at full size keep the same width when they shrink: stacked bars (5h above
  7d) stay lined up in narrow terminals and in the editor's width preview.
- `ccbar install` points Claude Code at a package's `ccbar` command, which survives upgrades;
  `ccbar update` refuses to overwrite a copy installed by a package manager and names the right command.

## [1.5.0] - 2026-12-02

### Added

- **Show from** option on every element with a value (quotas, spend, context, cache, cost, cost rate,
  durations, tokens, lines): the element appears only once its value reaches the threshold. The editor's
  canvas shows the condition on a hidden element, e.g. `‹Weekly quota ≥ 50 %›`.
- **Hex colors** (`#d97757`) wherever a color is set, in 24-bit color; ⏎ on a color field types one.
- **Per-project config**: a `.ccbar.json` in a project folder or a parent overrides your config there (a
  preset, settings, or a layout of its own). `ccbar project` shows which one applies, `ccbar project init`
  creates one, `ccbar edit [FILE]` opens the editor on it, `ccbar preview` uses it. Its `cmd` elements only
  run once you `ccbar trust` that exact content; a change to the file withdraws the trust.
- **Themes** (`catppuccin`, `nord`, `dracula`, `gruvbox`, `light`) that recolor the named colors, chosen in
  the settings; `ccbar preview --theme NAME` tries one. Loading a preset keeps your theme.

## [1.4.0] - 2026-12-02

### Added

- Preset gallery in the repository (`presets/`): `powerline`, `zen`, `dashboard`, `gauges`, each with a
  screenshot. `ccbar gallery` lists them.
- `ccbar load gallery/NAME` and `ccbar load https://…/x.json` download a layout, save it as a preset and
  load it; `ccbar preview gallery/NAME` shows one first. A downloaded layout with `cmd` elements needs
  consent (`--allow-commands` when not interactive), and previews never run commands.
- Preview width in the editor (`w`): Claude Code's last width, then 40 to 120 columns; the canvas renders
  as Claude Code would (bars shrunk, elements hidden) and lists the hidden elements. `ccbar render` remembers
  the terminal width Claude Code gives it.
- Tests for the editor: it is driven with keys against a fake curses screen (selection, add, move, options,
  settings, undo, lines, save, quit, presets, save as).

## [1.3.0] - 2026-12-02

### Added

- **Git status** element (`git_status`): `●3 ↑1 ↓2 ⚑1` for changed files, commits ahead / behind the
  upstream and stash entries; each part can be turned off, nothing is shown when clean and in sync. Used by
  `default` and `sections`.
- Quota **forecast** option (5-hour and weekly): `⚠ full 16:40` when the current pace hits the limit before
  the reset, else `→ 54%`, the usage expected at the reset. Used by the `default` preset.
- **Cost rate** element (`burn`): session cost per hour, e.g. `$4.36/h`. Used by `default` and `sections`.

### Changed

- When a row is too wide, bars (quotas, context, spend) get narrower first, widest first and down to 5
  columns, before elements are hidden; after hiding, bars get the freed space back. The `framed` preset now
  fits in 40 columns.

## [1.2.0] - 2026-12-02

### Added

- Elements can hide when the status line is too narrow: a new **Hide order if too narrow** option (`hide`) on
  every element, `0` = never, `1` = hidden first, then `2`… Rules take the space that frees up. The built-in
  presets use it.

- `ccbar update` replaces the installed ccbar with the latest release; `--check` only looks,
  `--ref v1.1.0` installs a given version.
- Tagged releases with this changelog, published by CI when a `v*` tag is pushed.
- A test suite (snapshot tests of every built-in preset, unit and CLI tests) and CI on Python 3.8 to 3.13
  and macOS.
- `install.sh`: `CCBAR_REPO` to install from another repository.

### Changed

- The `sections` preset uses 10-column quota bars, so both quotas fit on one row from 60 columns.

### Fixed

- A row starting with a colored space lost that space in Claude Code.

## [1.1.0] - 2026-12-02

### Added

- Presets: `ccbar presets`, `save`, `load`, `delete`, `export`, `preview NAME`.
- Preset browser in the editor (`o`) with a live preview, and save as (`S`).
- Built-in presets: `default`, `framed`, `minimal`, `sections`.
- Loading a preset from the command line keeps the previous layout as `autosave`.

## [1.0.0] - 2026-12-02

First release.

- Visual editor for Claude Code's status line: 33 elements on three-zone lines, line breaks, rules,
  separators, ornaments, frames, colors and backgrounds, live preview with sample or real data, undo.
- `ccbar install` / `uninstall` hook into Claude Code's settings and restore the previous status line.
- English interface, French when the locale is French.
- One-line curl installer.

[Unreleased]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.9.0...HEAD
[2.9.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.8.0...v2.9.0
[2.8.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.7.0...v2.8.0
[2.7.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.6.2...v2.7.0
[2.6.2]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.6.1...v2.6.2
[2.6.1]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.6.0...v2.6.1
[2.6.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.5.2...v2.6.0
[2.5.2]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.5.1...v2.5.2
[2.5.1]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.5.0...v2.5.1
[2.5.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.4.0...v2.5.0
[2.4.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.3.0...v2.4.0
[2.3.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.2.0...v2.3.0
[2.2.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.16.0...v2.0.0
[1.16.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.15.0...v1.16.0
[1.15.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.14.0...v1.15.0
[1.14.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.13.0...v1.14.0
[1.13.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.12.1...v1.13.0
[1.12.1]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.12.0...v1.12.1
[1.12.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.11.0...v1.12.0
[1.11.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.10.0...v1.11.0
[1.10.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.9.0...v1.10.0
[1.9.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.8.0...v1.9.0
[1.8.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.7.0...v1.8.0
[1.7.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/Tataneeeeeeeeeee/ccbar/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/Tataneeeeeeeeeee/ccbar/releases/tag/v1.0.0
