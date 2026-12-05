[ccbar](../README.md) · [Docs](README.md)

# Usage, budgets and alerts

ccbar keeps a small history of what your sessions cost (`~/.config/ccbar/history.json`): the elements below read it, and so does `ccbar usage`.

## In the editor

Press `$` in the editor: the last 28 days with a bar each, then (←→) today, this week and this month per project and per model, the most expensive first. The top line has today, this week and this month against your budgets, green, yellow or red. ↑↓ and Page Up / Down scroll, a click picks a tab, esc closes, and `tab` goes on to the editor's next view.

![The usage view](screenshots/editor-usage.png)

## What you spent

**Spent** adds up every session, not only the current one: each time Claude Code renders the status line, ccbar notes what the session spent since its previous render and adds it to that day (safe with sessions running side by side). Periods: today, this week (from Monday), the last 7 days, this month. It counts from the day you start using a ccbar that has it. `ccbar usage` prints the daily totals of the last 4 weeks (`ccbar usage 8` for 8).

## Per project, per model, and the history

With **Sessions: this project**, Spent counts only the sessions started in the same folder as the current one (Claude Code's project folder): `project today $3.20`. `ccbar usage --projects` lists today, this week and this month per project, the most expensive first. **This model** counts what went to the model the session runs (`Opus 5.5 today $8.20`; a session that switches model sends what follows to the new one), and `ccbar usage --models` lists them the same way. `ccbar usage --csv > usage.csv` exports every day the history keeps (`date,scope,name,cost`: the day's total as `all`, then each `project` and `model`) for a spreadsheet or a chart.

## Budgets

Set a **budget** in the settings (`g`: daily, weekly, monthly; the last 7 days use the weekly one) and Spent shows how much of it is gone: `today $12.40/$20 ██████░░░░ 62%`, green, yellow or red like the quotas. Its **forecast** works like theirs, from what was spent since the start of the period: `→ $28` by the end of it, or `⚠ budget 16:40` in red when the pace passes the budget before then. Budgets are for all sessions: a Spent for this project shows no bar.

## Desktop alerts

**Desktop alerts** (settings, off by default): one notification when the 5-hour or weekly quota reaches the alert level (90% by default) or a budget is passed, e.g. `5h quota at 91%, resets 16:40`. Once per quota window or budget period, however many sessions are open. It uses `notify-send` on Linux, `osascript` on macOS and a Windows PowerShell toast on Windows.

## Trends

**Trend** draws how a value moved during the session: the context, the cost rate (between two minutes), the 5-hour or the weekly quota. The history keeps a point a minute for the last 4 hours of each session; the sparkline squeezes them into its number of characters (12 by default), ends with the live value, and is green, yellow or red like that value (the cost rate is yellow). It shows once a session has two minutes of history.

![Trends and spending](screenshots/trends.png)

## When the context will be full

The context element can show a **forecast** too: `42% → full ~25 min`, at the pace of the last 30 minutes since the last compaction, from the points the usage history keeps. It is yellow under 30 minutes and red under 10. It needs 3 minutes of history and is not shown while the context is not growing, or when it would be more than 4 hours.
