[ccbar](../README.md) · [Docs](README.md) · [Français](fr/elements.md)

# Elements

Press `a` in the [editor](editor.md) to add one; `ccbar modules` lists them in the terminal. Every element also has the [display conditions and thresholds](editor.md#show-only-from-a-value) of the editor, and the spending elements are explained in [Usage, budgets and alerts](usage.md).

The 5-hour and weekly quotas can show a **forecast** at the current pace (usage so far ÷ time elapsed in the window): `⚠ full 16:40` in red when that pace hits the limit before the reset, otherwise `→ 54%`, the usage expected at the reset. There is no forecast in the first 10% of a window, where the pace means little.

That pace is the whole window's, so after a quiet start a sudden burst shows late. The **Pace** option (`pace`) chooses it: `window` (the default, as above), `recent` (the pace of the last 30 minutes for the 5-hour quota, the last 3 hours for the weekly one, from the points the [usage history](usage.md#trends) keeps for the session, as if it kept going), or `sooner` (whichever of the two is full first; neither full, the higher at the reset). The recent pace needs 3 points over 10 minutes (5 hours) or an hour (weekly) of the current window, and says nothing while the quota is not growing: `recent` then shows no forecast, `sooner` the window's. The [desktop alerts](usage.md#desktop-alerts) that warn ahead have the same choice.

The git status element shows `●3 ↑1 ↓2 ⚑1`: files changed (staged, unstaged or untracked), commits ahead of and behind the upstream branch, and stash entries. Each part can be turned off, and nothing is shown when the tree is clean and in sync. It runs `git status` at most every 2 seconds, without taking git's index lock; when it is shown, the branch element reads the branch from that same command.

Quotas and spend only appear for claude.ai subscribers (or behind a gateway with a spend limit), after the first response of a session. The `cmd` element runs its command with the session JSON on stdin and shows the first line it prints, so you can display anything.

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
| [`dir`](#dir) | Folder | Current folder |
| [`branch`](#branch) | Git branch | Current git branch |
| [`git_status`](#git_status) | Git status | Changed files ●, ahead ↑ / behind ↓, stash ⚑ |
| [`repo`](#repo) | Repository | owner/name of the origin remote |
| [`worktree`](#worktree) | Worktree | Session worktree |
| [`pr`](#pr) | PR | Open PR + review state (clickable) |
| [`quota_5h`](#quota_5h) | 5h quota | 5-hour window usage + reset |
| [`quota_7d`](#quota_7d) | Weekly quota | Weekly usage + reset |
| [`spend`](#spend) | Spend | Spend vs limit (Claude apps gateway) |
| [`clock`](#clock) | Clock | Current time |
| [`text`](#text) | Text | Any fixed text |
| [`cmd`](#cmd) | Command | Output of a shell command (gets the JSON on stdin) |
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

### dir

**Folder**: Current folder.

| Option | In the editor | Value | Default |
| --- | --- | --- | --- |
| `full` | Full path | on / off | empty |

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

**Worktree**: Session worktree.

Its own defaults: `color` `teal`.

### pr

**PR**: Open PR + review state (clickable).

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
| `reset` | Reset time | on / off | on |
| `remaining` | Time left | on / off | off |
| `format` | Date format (strftime, empty = auto) | text | empty |
| `show_from` | Show from (0 = always) | a number | `0` |
| `warn_at` | Yellow from | a number | `0` |
| `crit_at` | Red from | a number | `0` |

Its own defaults: `color` `auto`, `label` `spend`.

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
