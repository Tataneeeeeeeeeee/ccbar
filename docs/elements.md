[ccbar](../README.md) · [Docs](README.md) · [Français](fr/elements.md)

# Elements

Press `a` in the [editor](editor.md) to add one; `ccbar modules` lists them in the terminal. Every element also has the [display conditions and thresholds](editor.md#show-only-from-a-value) of the editor, and the spending elements are explained in [Usage, budgets and alerts](usage.md).

The 5-hour and weekly quotas can show a **forecast** at the current pace (usage so far ÷ time elapsed in the window): `⚠ full 16:40` in red when that pace hits the limit before the reset, otherwise `→ 54%`, the usage expected at the reset. There is no forecast in the first 10% of a window, where the pace means little.

That pace is the whole window's, so after a quiet start a sudden burst shows late. The **Pace** option (`pace`) chooses it: `window` (the default, as above), `recent` (the pace of the last 30 minutes for the 5-hour quota, the last 3 hours for the weekly one, from the points the [usage history](usage.md#trends) keeps for the session, as if it kept going), or `sooner` (whichever of the two is full first; neither full, the higher at the reset). The recent pace needs 3 points over 10 minutes (5 hours) or an hour (weekly) of the current window, and says nothing while the quota is not growing: `recent` then shows no forecast, `sooner` the window's. The [desktop alerts](usage.md#desktop-alerts) that warn ahead have the same choice.

The git status element shows `●3 ↑1 ↓2 ⚑1`: files changed (staged, unstaged or untracked), commits ahead of and behind the upstream branch, and stash entries. Each part can be turned off, and nothing is shown when the tree is clean and in sync. It runs one `git status` per refresh (and a second command to count the stash, when there is one, with a git older than 2.35), without taking git's index lock, and none outside a git repository; when it is shown, the branch element reads the branch from that same command. The branch element alone starts git only when the branch may have changed: ccbar keeps the branch git gave for each folder in `~/.config/ccbar/git-branches.json`, with the date of the repository's `HEAD` file, and asks again once a checkout changes it (a detached `HEAD` is asked each time).

Some of what Claude Code sends shows only when you ask for it. The folder element can show its path from the project folder, the one Claude Code started in, with **Path from the project folder** (`from_project`): `my-app/src/api` once a command has moved into `src/api`, and the folder as usual outside the project. The added folders element counts the folders added with `/add-dir` or `--add-dir` (`+2 folders`), or names them (`+shared-lib +docs`), and shows nothing when there are none. The worktree element shows the worktree of a worktree session, and otherwise the git worktree the folder is in, made with `git worktree add`: turn off **Any git worktree** (`linked`) for the session's alone. The prompt cache can add how many requests missed it (`2 misses`, `✗2` when the row is narrow): requests that processed again what the cache already held, which costs more. Behind a gateway with a spend limit, the spend element can show the dollars (`$60/$500`) with **Amount in dollars** (`amount`); Claude Code sends them about every five minutes, after the percentage, so they can show a little later. The repository element links to the repository's page, in terminals that open links.

**What Claude is doing** comes from the session's transcript, the file whose path Claude Code sends (`transcript_path`), which ccbar reads a few new lines at a time: it keeps how far it read each transcript in `~/.config/ccbar/transcripts.json`, so a render reads only what was written since the last one, even when the transcript weighs tens of megabytes. The tasks element shows Claude's task list (the one it keeps with its todo or task tools): `✓ 3/7 Running the tests`, the tasks done out of all of them, then the one in progress (**Task in progress**, `current`), with a bar if you give it a width; it hides once every task is done, unless **Keep when all done** (`done`) is on. The activity element shows the tool Claude is running, `▸ Edit render.py` (what it works on: a file, the first line of a command, a search's pattern, a site), the last one without `▸` between two tools, and nothing once its turn is over; **Number of calls** (`calls`) adds how many tools it called in the session. The subagents element counts the subagents at work (`◇ 2 agents`), those that run in the background too, until their notice comes, or says what each does (**What each one does**, `descriptions`). The compactions element counts the times the context was compacted in the session (`⟲ 1 compaction`), and how long ago the last one was with **Time since the last one** (`since`). Each hides when it has nothing to say, and none reads anything outside a session.

**The CI of a pull request**: turn on **CI checks** (`checks`) of the PR element, and it adds the checks of the pull request: `CI ✓` when they all passed, `CI ● 3` while 3 still run, `CI ✗ 2` when 2 failed. They come from [gh](https://cli.github.com), which must be installed and logged in, for a pull request on GitHub: a render never waits for it, it shows what the last check found (in `~/.config/ccbar/pr-checks.json`) and, when that is old, starts `gh pr view` in the background: every 20 seconds while checks run, every 90 seconds once they are over, every 10 minutes when gh cannot answer.

**The machine**: the battery element shows the battery's level (`bat 76%`, `↑` while it charges; **Only on battery**, `unplugged`, hides it while the computer is plugged in), in red under 15% and yellow under 30%. The processor element shows its load (`cpu 23%`: the load average of the last minute out of the number of processors on Linux and macOS, the share of time busy since the last refresh on Windows), the memory element the memory in use (`mem 58%`); both turn yellow and red at the usual thresholds and can show a bar. They read the system without a command on Linux (`/sys`, `/proc`) and Windows; on macOS, the battery and the memory come from `pmset` and `vm_stat`, kept a minute. Each hides where there is nothing to read (no battery on a desktop).

Quotas and spend only appear for claude.ai subscribers (or behind a gateway with a spend limit), after the first response of a session. The `cmd` element runs its command with the session JSON on stdin and shows the first line it prints, so you can display anything. It runs at each refresh, unless you give it a delay, **Run again after** (`every`, in seconds): it then keeps what the command printed that long, for each folder, in `~/.config/ccbar/commands.json`, and the refreshes in between show it without running anything. And the `py` element shows an element of yours written in Python, [below](#your-own-elements-in-python).

The tables below are written from ccbar's code by `python3 tools/docs.py`: option names are the keys of the [config file](commands.md#configuration), and the editor shows the label next to them. An element's config only needs the options that differ from the defaults.

<!-- generated: elements -->
| Element | Name | Shows |
| --- | --- | --- |
| [`model`](#model) | Model | Model name (Opus 5.5…) |
| [`effort`](#effort) | Effort | Reasoning effort (low → max) |
| [`thinking`](#thinking) | Thinking | Shown when extended thinking is on |
| [`fast`](#fast) | Fast mode | Shown when fast mode is on |
| [`output_style`](#output_style) | Output style | Active output style (hidden when default) |
| [`session`](#session) | Session name | Name from /rename, else the generated title |
| [`agent`](#agent) | Agent | Active agent (--agent) |
| [`vim`](#vim) | Vim mode | NORMAL / INSERT / VISUAL |
| [`update`](#update) | Update | A newer ccbar exists (checked once a day) |
| [`version`](#version) | Version | Claude Code version |
| [`context`](#context) | Context | Context window usage |
| [`over200k`](#over200k) | 200k warning | Shown when the context exceeds 200k tokens |
| [`tokens`](#tokens) | Tokens in/out | Session token totals |
| [`cache`](#cache) | Prompt cache | Warm/cold, hit ratio, expiry |
| [`cost`](#cost) | Cost | Estimated session cost |
| [`burn`](#burn) | Cost rate | Session cost per hour ($/h) |
| [`spent`](#spent) | Spent | All sessions, this project or this model: today, this week, 7 days or this month |
| [`trend`](#trend) | Trend | Sparkline ▁▂▅▇ of context, cost rate or a quota over the session |
| [`duration`](#duration) | Duration | Session duration |
| [`api_duration`](#api_duration) | API time | Time spent waiting for the API |
| [`lines`](#lines) | Lines +/- | Lines added / removed |
| [`tasks`](#tasks) | Tasks | Claude's task list: done / total, the task in progress |
| [`activity`](#activity) | Activity | The tool Claude is running: ▸ Edit render.py |
| [`subagents`](#subagents) | Subagents | Subagents at work |
| [`compacts`](#compacts) | Compactions | Times the context was compacted |
| [`dir`](#dir) | Folder | Current folder |
| [`branch`](#branch) | Git branch | Current git branch |
| [`git_status`](#git_status) | Git status | Changed files ●, ahead ↑ / behind ↓, stash ⚑ |
| [`repo`](#repo) | Repository | owner/name of the origin remote |
| [`worktree`](#worktree) | Worktree | Worktree of the session or the folder |
| [`added_dirs`](#added_dirs) | Added folders | Folders added with /add-dir |
| [`pr`](#pr) | PR | Open PR + review state (clickable) |
| [`quota_5h`](#quota_5h) | 5h quota | 5-hour window usage + reset |
| [`quota_7d`](#quota_7d) | Weekly quota | Weekly usage + reset |
| [`spend`](#spend) | Spend | Spend vs limit (Claude apps gateway) |
| [`battery`](#battery) | Battery | Battery level, ↑ when charging |
| [`cpu`](#cpu) | Processor | Processor load (load average on Linux and macOS) |
| [`memory`](#memory) | Memory | Memory in use |
| [`clock`](#clock) | Clock | Current time |
| [`text`](#text) | Text | Any fixed text |
| [`cmd`](#cmd) | Command | Output of a shell command (gets the JSON on stdin) |
| [`py`](#py) | Python | An element of your own: render() of ~/.config/ccbar/elements/NAME.py |
| [`spacer`](#spacer) | Spacer | Blank of a given width |
| [`newline`](#newline) | Line break | Breaks the line here · alone or doubled: blank line |
| [`rule`](#rule) | Rule | Horizontal line ─── filling the width, optional title |
| [`sep`](#sep) | Separator | A separator you place yourself: │ ┃ · • / ❯ »… |
| [`deco`](#deco) | Ornament | A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓… |

### Options every element has

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `color` | Color | a color name, `auto` or `#rrggbb` | `default` |
| `bg` | Background | a color name or `#rrggbb` | `default` |
| `style` | Style | one of: `normal`, `dim`, `bold` | `normal` |
| `label` | Prefix | text | empty |
| `wrap` | Frame | one of: `none`, `[ ]`, `( )`, `⟨ ⟩`, `{ }`, `« »`, `‹ ›`, `▕ ▏`, `│ │`, `⌈ ⌋`, `╭ ╯` | `none` |
| `join` | Link to previous element | one of: `sep`, `space`, `none` | `sep` |
| `pad_left` | Left margin (spaces) | a whole number | `0` |
| `pad_right` | Right margin (spaces) | a whole number | `0` |
| `hide` | Hide order if too narrow | a whole number | `0` |
| `when` | Show only if (branch=main, model=\*opus\*…) | text | empty |

### model

**Model**: Model name (Opus 5.5…).

Its own defaults: `color` `cyan`.

### effort

**Effort**: Reasoning effort (low → max).

Its own defaults: `style` `dim`, `join` `space`.

### thinking

**Thinking**: Shown when extended thinking is on.

Its own defaults: `color` `purple`.

### fast

**Fast mode**: Shown when fast mode is on.

Its own defaults: `color` `gold`.

### output_style

**Output style**: Active output style (hidden when default).

Its own defaults: `style` `dim`.

### session

**Session name**: Name from /rename, else the generated title.

Its own defaults: `color` `white`.

### agent

**Agent**: Active agent (--agent).

Its own defaults: `color` `pink`.

### vim

**Vim mode**: NORMAL / INSERT / VISUAL.

Its own defaults: `color` `auto`.

### update

**Update**: A newer ccbar exists (checked once a day).

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `how` | Show the command (ccbar update) | on / off | off |

Its own defaults: `color` `claude`.

### version

**Version**: Claude Code version.

Its own defaults: `style` `dim`.

### context

**Context**: Context window usage.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `5` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `pct` | Show % | on / off | on |
| `show_tokens` | Show tokens | on / off | on |
| `forecast` | Forecast at the current pace | on / off | off |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `auto`.

### over200k

**200k warning**: Shown when the context exceeds 200k tokens.

Its own defaults: `color` `red`, `style` `bold`.

### tokens

**Tokens in/out**: Session token totals.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `blue`.

### cache

**Prompt cache**: Warm/cold, hit ratio, expiry.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `misses` | Cache misses | on / off | off |
| `show_from` | Show from (0 = always) | a number | `0` |

Its own defaults: `color` `auto`.

### cost

**Cost**: Estimated session cost.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `yellow`.

### burn

**Cost rate**: Session cost per hour ($/h).

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `yellow`, `style` `dim`.

### spent

**Spent**: All sessions, this project or this model: today, this week, 7 days or this month.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `period` | Period | one of: `today`, `week`, `7d`, `month` | `today` |
| `scope` | Sessions | one of: `all`, `project`, `model` | `all` |
| `period_name` | Show the period | on / off | on |
| `width` | Width (0 = none / full line) | a whole number | `10` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `blocks` |
| `pct` | Show % | on / off | on |
| `forecast` | Forecast at the current pace | on / off | off |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `auto`.

### trend

**Trend**: Sparkline ▁▂▅▇ of context, cost rate or a quota over the session.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `metric` | Value | one of: `context`, `burn`, `quota_5h`, `quota_7d` | `context` |
| `points` | Points (characters) | a whole number | `12` |
| `show_name` | Show the name | on / off | on |
| `show_value` | Show the current value | on / off | off |

Its own defaults: `color` `auto`.

### duration

**Duration**: Session duration.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `style` `dim`.

### api_duration

**API time**: Time spent waiting for the API.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `style` `dim`.

### lines

**Lines +/-**: Lines added / removed.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `show_from` | Show from (0 = always) | a number | `0` |

### tasks

**Tasks**: Claude's task list: done / total, the task in progress.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `0` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `current` | Task in progress | on / off | on |
| `done` | Keep when all done | on / off | off |

Its own defaults: `color` `auto`.

### activity

**Activity**: The tool Claude is running: ▸ Edit render.py.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `target` | What it works on | on / off | on |
| `calls` | Number of calls | on / off | off |

Its own defaults: `color` `claude`.

### subagents

**Subagents**: Subagents at work.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `descriptions` | What each one does | on / off | off |

Its own defaults: `color` `purple`.

### compacts

**Compactions**: Times the context was compacted.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `since` | Time since the last one | on / off | off |

Its own defaults: `style` `dim`.

### dir

**Folder**: Current folder.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `full` | Full path | on / off | off |
| `from_project` | Path from the project folder | on / off | off |

Its own defaults: `color` `magenta`.

### branch

**Git branch**: Current git branch.

Its own defaults: `color` `green`, `join` `space`.

### git_status

**Git status**: Changed files ●, ahead ↑ / behind ↓, stash ⚑.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `changes` | Changed files ● | on / off | on |
| `sync` | Ahead ↑ / behind ↓ | on / off | on |
| `stash` | Stash ⚑ | on / off | on |

Its own defaults: `join` `space`.

### repo

**Repository**: owner/name of the origin remote.

Its own defaults: `style` `dim`.

### worktree

**Worktree**: Worktree of the session or the folder.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `linked` | Any git worktree | on / off | on |

Its own defaults: `color` `teal`.

### added_dirs

**Added folders**: Folders added with /add-dir.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `names` | Folder names | on / off | off |

Its own defaults: `style` `dim`.

### pr

**PR**: Open PR + review state (clickable).

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `checks` | CI checks (gh) | on / off | off |

Its own defaults: `color` `blue`.

### quota_5h

**5h quota**: 5-hour window usage + reset.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `20` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `blocks` |
| `pct` | Show % | on / off | on |
| `reset` | Reset time | on / off | on |
| `remaining` | Time left | on / off | on |
| `forecast` | Forecast at the current pace | on / off | off |
| `pace` | Pace of the forecast | one of: `window`, `recent`, `sooner` | `window` |
| `format` | Date format (strftime, empty = auto) | text | empty |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `auto`, `label` `5h`.

### quota_7d

**Weekly quota**: Weekly usage + reset.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `20` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `blocks` |
| `pct` | Show % | on / off | on |
| `reset` | Reset time | on / off | on |
| `remaining` | Time left | on / off | on |
| `forecast` | Forecast at the current pace | on / off | off |
| `pace` | Pace of the forecast | one of: `window`, `recent`, `sooner` | `window` |
| `format` | Date format (strftime, empty = auto) | text | empty |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `auto`, `label` `7d`.

### spend

**Spend**: Spend vs limit (Claude apps gateway).

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `20` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `blocks` |
| `pct` | Show % | on / off | on |
| `amount` | Amount in dollars | on / off | off |
| `reset` | Reset time | on / off | on |
| `remaining` | Time left | on / off | off |
| `format` | Date format (strftime, empty = auto) | text | empty |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `auto`, `label` `spend`.

### battery

**Battery**: Battery level, ↑ when charging.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `0` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `pct` | Show % | on / off | on |
| `charging` | ↑ when charging | on / off | on |
| `unplugged` | Only on battery | on / off | off |

Its own defaults: `color` `auto`, `label` `bat`.

### cpu

**Processor**: Processor load (load average on Linux and macOS).

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `0` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `pct` | Show % | on / off | on |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `auto`, `label` `cpu`.

### memory

**Memory**: Memory in use.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `0` |
| `bar` | Bar style | one of: `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `pct` | Show % | on / off | on |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `auto`, `label` `mem`.

### clock

**Clock**: Current time.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `format` | Date format (strftime, empty = auto) | text | `%H:%M` |

Its own defaults: `style` `dim`.

### text

**Text**: Any fixed text.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `text` | Text | text | `✻` |

Its own defaults: `color` `claude`.

### cmd

**Command**: Output of a shell command (gets the JSON on stdin).

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `command` | Shell command | text | `date +%A` |
| `every` | Run again after (s, 0 = each refresh) | a number | `0` |

### py

**Python**: An element of your own: render() of ~/.config/ccbar/elements/NAME.py.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `plugin` | Plugin (a file of ~/.config/ccbar/elements) | text | empty |
| `arg` | Argument | text | empty |

### spacer

**Spacer**: Blank of a given width.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `width` | Width (0 = none / full line) | a whole number | `4` |

Its own defaults: `join` `none`.

### newline

**Line break**: Breaks the line here · alone or doubled: blank line.

Its own defaults: `join` `space`.

### rule

**Rule**: Horizontal line ─── filling the width, optional title.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `char` | Rule pattern | one of: `thin`, `thick`, `double`, `dotted`, `dashed`, `dots`, `bullets`, `hyphen`, `equals`, `wave`, `block`, `shade` | `thin` |
| `width` | Width (0 = none / full line) | a whole number | `0` |
| `title` | Title in the rule | text | empty |
| `title_pos` | Title position | one of: `left`, `center`, `right` | `left` |
| `title_color` | Title color | a color name, `auto` or `#rrggbb` | `default` |

Its own defaults: `color` `gray`.

### sep

**Separator**: A separator you place yourself: │ ┃ · • / ❯ »….

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `symbol` | Symbol (←→ pick · ⏎ type) | one of, or any text: `✻`, `✦`, `✧`, `◆`, `◇`, `●`, `○`, `■`, `□`, `▶`, `▸`, `❯`, `➜`, `★`, `☆`, `❖`, `⟡`, `∙`, `⋯`, `▌`, `▐`, `░`, `▒`, `▓`, `█`, `╱`, `╲`, `⣿` | `│` |
| `spaces` | Spaces around | on / off | on |

Its own defaults: `color` `gray`.

### deco

**Ornament**: A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓….

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `symbol` | Symbol (←→ pick · ⏎ type) | one of, or any text: `✻`, `✦`, `✧`, `◆`, `◇`, `●`, `○`, `■`, `□`, `▶`, `▸`, `❯`, `➜`, `★`, `☆`, `❖`, `⟡`, `∙`, `⋯`, `▌`, `▐`, `░`, `▒`, `▓`, `█`, `╱`, `╲`, `⣿` | `✻` |
| `count` | Repeat | a whole number | `1` |

Its own defaults: `color` `claude`.
<!-- end generated -->

## Narrow terminals

When a row is too wide for the terminal, ccbar makes its bars narrower, hides elements by their **Hide if narrow** level, then has elements take shorter forms (see [Narrow terminals](editor.md#narrow-terminals) in the editor's page). Once every element of the row has taken those (a quota without its time left, forecast, reset time and bar; the context without its forecast, tokens and bar), elements take the compact forms below, one at a time from the right of the row, before anything is cut with `…`. The words are in the interface's language (the effort `élev` in French, `alto` in Spanish, `hoch` in German).

| Element | Compact forms, in order |
| --- | --- |
| `model` | `Opus 5.5` → `Op5.5` → `O5.5` → `O5`, and the same for every family: `Sonnet 4.6 (1M context)` → `Sonnet 4.6 1M` → `So4.6 1M` → `S4.6 1M` → `S4.6` → `S4`. A name that is not a family and a version is only cut |
| `effort` | `low`, `medium`, `high`, `xhigh`, `max` → `lo`, `med`, `hi`, `xhi`, `max` |
| `thinking` | `thinking` → `think` |
| `vim` | `INSERT` → `INS` → `I` |
| `update` | `⇡ ccbar 2.7.0 ccbar update` → `⇡ 2.7.0` |
| `version` | `v2.1.300` → `2.1.300` |
| `context` | its tokens, when they are all it shows: `84.0k/200.0k` → `84k/200k` → `84k` |
| `tokens` | `in 152.3k out 9.9k` → `in 152k out 10k` → `↑152k ↓10k` |
| `cache` | `cache warm 91% (40m)` → `cache warm 91%` → `warm 91%` |
| `cost` | `$12.40` → `$12` (under $10, `$1.84` stays) |
| `burn` | `$4.36/h` → `$4.4/h` (`$11/h` from $10) |
| `spent` | `this week $58.10 → $157` → `this week $58.10` → `week $58.10` (`Opus 5.5 today` → `O5.5 today`) → without its bar → `$58.10` |
| `trend` | half its points (4 at least) → without its name (`ctx`) |
| `duration` | `25m20s` → `25m`; `1h06m` → `1h06` → `1h` |
| `api_duration` | `api 10m10s` → `api 10m` |
| `lines` | `+1234/-23` → `+1k/-23` |
| `dir` | with **Full path**, the folder's name alone |
| `branch` | `feat/narrow-forms` → `narrow-forms` |
| `git_status` | `●3 ↑1 ⚑1` → `●3 ↑1` (the stash goes, unless it is all there is) → `●3↑1` |
| `repo` | `acme/my-app` → `my-app` |
| `pr` | `PR #42 ✓ CI ● 2` → `#42 ✓ CI●2` |
| `quota_5h`, `quota_7d`, `spend` | without a bar or a percentage, the reset stays: `↻ Sun 01h` → `↻ Sun`, `(in 3d11h)` → `(3d11h)` |
| `clock` | day and month names abbreviated, no seconds: `Saturday 10:09:23` → `Sat 10:09` |
| `tasks` | `✓ 3/7 Running the tests` → `✓ 3/7` (its shorter form) → `3/7` |
| `activity` | `▸ Edit render.py 128 calls` → `▸ Edit render.py` → `▸ Edit` (its shorter forms) → `Edit` |
| `subagents` | `◇ 2 agents` → `◇2` |
| `compacts` | `⟲ 1 compaction (25m ago)` → `⟲1` |
| `battery` | `bat 50% ↑` → `bat 50%↑` |
| `py` | what its `render()` returns when `options["compact"]` is 1 |

The last resort then cuts elements with `…`, a column at a time from the widest. Names and words go first: a folder, a branch, a repository, a worktree or an agent in its middle (`narr…orms`: its start and its end tell it from the others), and a prefix longer than 3 columns before the value it names (`ses… $1.84`, not `session…`). Numbers (quotas, context, cost, durations…) are cut only when that is not enough, since a cut number reads as another (`5h 6…`), fixed texts after them, and separators, rules and ornaments never.

## Your own elements in Python

When no element shows what you want, write one: a Python file in `~/.config/ccbar/elements/`, say `weather.py`, with a function `render(session, options)`. Then add the **Python** element (`py`) in the editor and give its **Plugin** option the file's name without `.py` (`weather`); `ccbar modules` lists your files.

```python
# ~/.config/ccbar/elements/tickets.py
import os

def render(session, options):
    # session: the JSON Claude Code sent (a dict: model, workspace, cost...)
    # options: {"arg": the element's Argument option, "compact": 0, or 1 on a narrow row,
    #           "sample": True in a preview with the sample data, "now": the time, in seconds}
    folder = session.get("workspace", {}).get("current_dir") or "."
    try:
        with open(os.path.join(folder, "TODO")) as f:
            n = sum(1 for line in f if line.strip())
    except OSError:
        return None                          # nothing to show: the element hides
    if options["compact"]:
        return f"☐{n}"
    return [("todo ", None, "dim"), (str(n), "yellow" if n else "green", "bold")]
```

It returns a text, or a list of parts, each `(text, color, style)` with the color and the style optional: a color is one of ccbar's names (`yellow`, `claude`…) or `#rrggbb`, the style `bold` or `dim`; a part without its own takes the element's. `None` or an empty text hides the element. The **Argument** option (`arg`) is a text the function gets in `options["arg"]`, so one file can serve several elements.

- **It runs in ccbar's own process**, at each render: no shell starts, so it costs less than a `cmd` element, but it must be quick (Claude Code waits for the status line), and anything it imports is loaded at each refresh. `ccbar doctor --time` shows what it costs.
- **It is your code**, as a command is: a layout you did not write (a project's `.ccbar.json` you have not trusted, a preset of the gallery, a preview of a downloaded layout) never runs it, and shows `‹py›` in its place; `ccbar trust` allows it as it allows a project's commands. A picture made with `ccbar export FILE.svg` shows it as `‹py›` too, unless `--live`.
- **When it goes wrong**, a file missing, one that cannot be compiled, without `render`, or a `render` that raises, the element shows nothing, and `ccbar doctor` says why. A file you change is read again at the next refresh.
