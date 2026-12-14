[ccbar](../README.md) · [Docs](README.md) · [Français](fr/usage.md)

# Usage, budgets and alerts

ccbar keeps a small history of what your sessions cost (`~/.config/ccbar/history.json`): the elements below read it, and so do `ccbar usage` and [`ccbar stats`](#the-last-days-ccbar-stats).

## In the editor

Press `$` in the editor for the Usage view, a screen of its own:

- At the top, **Today**, **This week** and **This month**: what all your sessions spent, and with a budget set, `of $15` and a gauge with its percentage, green, yellow or red like the quotas.
- Under them, **Days**, **Projects** and **Models** (`←` `→` switch), and on the right the last 28 days in numbers: their total and the average of a working day (a day with spending).
- **Days** lists the last 28 days with a bar each, today first, and a dotted line at your daily budget. `↑` `↓` pick a day (Page Up / Down, Home and End too): the pane on the right gives its total, its share of the day's budget, and what each project and each model spent that day, with a bar each.
- **Projects** and **Models** list what each spent over the 28 days, the most first; the pane gives the picked one's today, this week and this month, and its days.
- `g` opens the settings on the budgets, `esc` goes back, and `tab` goes on to the editor's next view. `ccbar usage --csv` exports it all.

The mouse works too: a click picks a tab or a row, the wheel moves, a click on `g set the budgets` opens them. On a terminal narrower than 90 columns the pane goes, and the picked row's details take the message line instead.

![The usage view](screenshots/editor-usage.png)

## What you spent

**Spent** adds up every session, not only the current one: each time Claude Code renders the status line, ccbar notes what the session spent since its previous render and adds it to that day (safe with sessions running side by side). Periods: today, this week (from Monday), the last 7 days, this month. It counts from the day you start using a ccbar that has it. `ccbar usage` prints the daily totals of the last 4 weeks (`ccbar usage 8` for 8).

## Per project, per model, and the history

With **Sessions: this project**, Spent counts only the sessions started in the same folder as the current one (Claude Code's project folder): `project today $3.20`. `ccbar usage --projects` lists today, this week and this month per project, the most expensive first. **This model** counts what went to the model the session runs (`Opus 5.5 today $8.20`; a session that switches model sends what follows to the new one), and `ccbar usage --models` lists them the same way. `ccbar usage --csv > usage.csv` exports every day the history keeps (`date,scope,name,cost`: the day's total as `all`, then each `project` and `model`) for a spreadsheet or a chart.

## The last days: ccbar stats

`ccbar stats` sums up the last 7 days in the terminal, in 80 columns: what each day cost, with a bar, the highest 5-hour and weekly quota of the day, and how long your sessions were active; then the total and the averages, the quota peaks and how many times the 5-hour limit was reached, the number of sessions, and the 24 hours of the day in one row, darker where you work most.

![ccbar stats](screenshots/stats.png)

```sh
ccbar stats              # the last 7 days
ccbar stats --days 30    # the last 30 (up to 90)
ccbar stats --json       # the same numbers, for a script
ccbar stats --no-color   # without colors (NO_COLOR too); the ASCII mode applies, as everywhere
```

`--json` prints `from` and `to`, `days` (for each day: `date`, `cost`, `quota_5h_peak` and `quota_7d_peak` in % or `null`, `limit_5h_reached`, `sessions`, `active_minutes`, and `hours`: the active minutes of each hour from midnight), `hours` (the same over all the days), `total` and `recording_since`.

**What it reads.** The cost of each day is the one Spent and `ccbar usage` show. The rest is noted by the same renders, from ccbar 2.8 on, in the same file (the `stats` part of `history.json`), for the last 90 days. For each day: the highest 5-hour and weekly quota Claude Code sent, each 5-hour window that reached 100% (once, however many renders and sessions saw it), the sessions that spent something that day, and per hour of the day the minutes in which at least one session spent something. A minute counts once, whatever the number of sessions, and a session left open, which Claude Code only refreshes, is not active. It adds no write to the render (ccbar notes it in the history it writes anyway), a few hundred bytes a day, under 60 KB in all; days older than 90 go. Days are your local days, as for Spent, and the hour that comes twice when the clock goes back counts in one hour. Days from before ccbar noted all this show their cost only, and the report says since when the rest is there; with no history at all, it says that recording starts now.

**Accounts.** Claude Code does not tell ccbar which account a session uses, so one history holds them all: with two accounts on one machine, the costs add up and the quota peaks are the higher of the two. To keep them apart, give each account's Claude Code its own `CCBAR_HOME` (a config of its own, too).

**Older days.** ccbar does not fill the stats in from Claude Code's transcripts (`~/.claude/projects/`): they hold the tokens of each message but no cost (it would take a price list, which goes out of date and would not match what Claude Code counted) and no quota, their format is Claude Code's own and changes without notice, and Claude Code deletes them after 30 days by default.

**Backups.** `ccbar backup --history` keeps the cost of each day, not these stats: they tell when you work, and the quotas are this machine's account's.

## Budgets

Set a **budget** in the settings (`g`, the Budgets group: Day, Week, Month; the last 7 days use the weekly one) and Spent shows how much of it is gone: `today $12.40/$20 ██████░░░░ 62%`, green, yellow or red like the quotas. Its **forecast** works like theirs, from what was spent since the start of the period: `→ $28` by the end of it, or `⚠ budget 16:40` in red when the pace passes the budget before then. Budgets are for all sessions: a Spent for this project shows no bar.

## Desktop alerts

**Desktop alerts** (settings, off by default): one notification when the 5-hour or weekly quota reaches the alert level (90% by default) or a budget is passed, e.g. `5h quota at 91%, resets 16:40`. Once per quota window or budget period, however many sessions are open. It uses `notify-send` on Linux, `osascript` on macOS and a Windows PowerShell toast on Windows.

They also **warn ahead**: when a quota or the context will be full within so many minutes at the current pace (**Warn ahead** in the settings, 30 minutes by default, off at 0), e.g. `5h quota full in ~25 min at this pace (78% now)`. The pace is the one of the forecasts: over the last 30 minutes since the last compaction for the [context](#when-the-context-will-be-full), and for the quotas the one **Pace** chooses in the settings (`alert_pace`), as a quota's [Pace option](elements.md) does for its `⚠ full 15:46`: since the start of the window (`window`), the recent pace, over the last 30 minutes for the 5-hour quota and the last 3 hours for the weekly one (`recent`), or by default whichever of the two is full first (`sooner`), so that a burst after a quiet start warns early: `5h quota full in ~40 min at the pace of the last 30 min (52% now)`. Under the same pace, the alert and the element say the same. Once per quota window, and once per session and compaction for the context. It says nothing while the pace is unknown (the first tenth of a quota's window for the window's pace, too little recent history for the recent one, nothing used yet, under 3 minutes of context history), when the quota will last until its reset, or once it reaches the alert level, whose own alert says more.

**When a quota is available again** (**Back after** in the settings, `alert_reset`: 90% by default, off at 0): once a quota's window reached that level, an alert as it resets, e.g. `5h quota available again: it reset at 15:00`, so that you know when you can work again without watching the clock. ccbar only runs when Claude Code draws the status line, and nothing may draw it at the reset: so the status line that sees the quota at that level starts a ccbar that waits for the reset in the background (`ccbar reset-wait`, one at most, whatever the number of sessions), on Linux, macOS and Windows. It reads the clock every minute, so a computer that slept through the reset sends the alert as it wakes up, and it leaves once the alert is sent. When it could not wait until then (the computer restarted, you logged out, something killed it), the first status line drawn after the reset sends the alert instead: Claude Code draws it again every minute while a session is open (**Auto refresh**). Either way, once per window, and not at all more than 15 minutes after the reset: by then you are back, and the status line shows it. To stop it, set **Back after** to 0 (or turn the alerts off): a ccbar that waits then leaves within a minute, without an alert.

## Trends

**Trend** draws how a value moved during the session: the context, the cost rate (between two minutes), the 5-hour or the weekly quota. The history keeps a point a minute for the last 4 hours of each session; the sparkline squeezes them into its number of characters (12 by default), ends with the live value, and is green, yellow or red like that value (the cost rate is yellow). It shows once a session has two minutes of history.

![Trends and spending](screenshots/trends.png)

## When the context will be full

The context element can show a **forecast** too: `42% → full ~25 min`, at the pace of the last 30 minutes since the last compaction, from the points the usage history keeps. It is yellow under 30 minutes and red under 10. It needs 3 minutes of history and is not shown while the context is not growing, or when it would be more than 4 hours.
