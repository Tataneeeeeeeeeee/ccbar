# Theme gallery

Color themes made with ccbar: each gives the 19 color names its own shades. Install one, then use it:

```sh
ccbar gallery                       # the presets, then the themes
ccbar theme add gallery/ember       # install it (saved in ~/.config/ccbar/themes/)
ccbar theme use ember               # use it, or pick it in the settings (g)
```

## ember

Warm shades on a dark background. `ccbar theme add gallery/ember`

![ember](screenshots/ember.png)

## colorsafe

Colorblind-friendly: blue when fine, yellow then vermilion for warnings, no red-green pair. `ccbar theme add gallery/colorsafe`

![colorsafe](screenshots/colorsafe.png)

## contrast

High contrast: bright, saturated colors, dim text that stays readable. `ccbar theme add gallery/contrast`

![contrast](screenshots/contrast.png)

## pastel

Soft pastel shades on a dark background. `ccbar theme add gallery/pastel`

![pastel](screenshots/pastel.png)

## paper

For light terminals: ink-dark shades on a white or cream background. `ccbar theme add gallery/paper`

![paper](screenshots/paper.png)

## amber

Amber monochrome, like an old terminal: brighter for warnings, orange-red at the limit. `ccbar theme add gallery/amber`

![amber](screenshots/amber.png)

## lagoon

Teal and sea blues, sand for warnings, coral at the limit. `ccbar theme add gallery/lagoon`

![lagoon](screenshots/lagoon.png)

## Add yours

Make a theme (`ccbar theme new NAME BASE`, then edit its file), then run `ccbar share --theme NAME`. It checks the theme and opens a prefilled issue here; once it is accepted, a bot adds the theme and a screenshot of a status line in it.
