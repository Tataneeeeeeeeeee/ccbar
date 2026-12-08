# Preset gallery

Looking for colors? See the [theme gallery](themes/).

Status lines made with ccbar. Try one without changing yours, then load it:

```sh
ccbar gallery                       # list them
ccbar preview gallery/zen -s        # look at one with sample data
ccbar load gallery/zen              # use it (saved as a preset; your layout is kept as 'autosave')
```

## powerline

Colored blocks, like a shell prompt. `ccbar load gallery/powerline`

![powerline](screenshots/powerline.png)

## zen

One quiet line: model, context, pace, cost. `ccbar load gallery/zen`

![zen](screenshots/zen.png)

## dashboard

Two columns: session on the left, limits on the right. `ccbar load gallery/dashboard`

![dashboard](screenshots/dashboard.png)

## gauges

A gauge per resource, aligned, with the pace. `ccbar load gallery/gauges`

![gauges](screenshots/gauges.png)

## focus

One line, only what runs out: context, 5h and weekly quotas. `ccbar load gallery/focus`

![focus](screenshots/focus.png)

## workbench

Two lines for coding: folder, branch, worktree, git status and PR, then model and context. `ccbar load gallery/workbench`

![workbench](screenshots/workbench.png)

## ledger

Watch the money: session cost and rate, spending by day, week and month, against your budgets. `ccbar load gallery/ledger`

![ledger](screenshots/ledger.png)

## stage

For demos and screen sharing: session, repo, PR and model, no costs or limits. `ccbar load gallery/stage`

![stage](screenshots/stage.png)

## blueprint

Double rules and frames around the session, a dashed rule over the quotas. `ccbar load gallery/blueprint`

![blueprint](screenshots/blueprint.png)

## pulse

Sparklines of the context, the cost rate and the 5h quota over the session. `ccbar load gallery/pulse`

![pulse](screenshots/pulse.png)

## Add yours

The easy way: make your layout in the editor, then run `ccbar share NAME`. It checks the layout and opens a prefilled issue here; once it is accepted, a bot adds the preset, its screenshot and its test.

By hand, with a pull request:

1. Make your layout in the editor, then `ccbar export presets/NAME.json` in a clone of this repository.
2. Add it to `index.json` with a one-line description and your GitHub name.
3. Add a screenshot as `screenshots/NAME.png` (your status line in a terminal, about 90 columns wide, sample data: `ccbar preview presets/NAME.json -s`).
4. Run `UPDATE_GOLDEN=1 python3 -m unittest`, check the new `tests/golden/gallery-NAME-90.txt`, and open a pull request.

Gallery presets may not contain `cmd` elements: they run shell commands, and the tests refuse them. Names use letters, digits, `.`, `-` and `_`.
