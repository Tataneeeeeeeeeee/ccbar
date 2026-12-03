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

## Add yours

Make a theme (`ccbar theme new NAME BASE`, then edit its file), then run `ccbar share --theme NAME`. It checks the theme and opens a prefilled issue here; once it is accepted, a bot adds the theme and a screenshot of a status line in it.
