<!-- translated from docs/commands.md: source 8c6c18ddf350 -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../commands.md)

# Commandes et configuration

`ccbar --help` affiche cette liste (en anglais, comme les commandes et leurs options) ; la commande que lance Claude Code est `ccbar render`.

<!-- generated: commands -->
```
ccbar                 open the visual editor
ccbar render          render the status line (the command Claude Code runs; JSON on stdin)
ccbar render --format tmux|waybar|polybar|plain  the status line for another bar, from the last session
                      (--preset NAME, --line N, --width N, --join TEXT, -s: sample data)
ccbar watch           a live dashboard: quotas, spending, what Claude is doing, the last days
                      (--interval SECONDS, --once, -s: sample data)
ccbar preview [-s]    print the status line in this terminal (-s: sample data, -w: follow changes)
ccbar install         hook ccbar into ~/.claude/settings.json
ccbar uninstall       restore the status line you had before ccbar
ccbar presets         list saved and built-in presets
ccbar save NAME       save the current layout as a preset
ccbar load NAME|FILE|URL  switch to a preset, a layout file, gallery/NAME or a URL
                      (the current layout goes to 'autosave')
ccbar delete NAME     delete a saved preset
ccbar gallery         list the presets of the online gallery (ccbar load gallery/NAME)
ccbar export FILE     write the current layout to a file, to share it
ccbar export FILE.svg [PRESET]  a picture of the status line, with the sample data
                      (--theme NAME, --width N, --live: your last session's data)
ccbar share NAME [PRESET]  propose your layout (or a preset) for the gallery (--theme NAME: a theme)
ccbar themes          list the themes, yours too (ccbar theme new|add|import|use|delete)
ccbar theme new|add|use|delete NAME  make, install, use or delete a theme of yours
ccbar theme import FILE  make a theme of your terminal's colors: an Alacritty, Kitty, iTerm2, base16,
                      Windows Terminal, Xresources or Ghostty scheme (--use: use it, --name NAME)
ccbar preview NAME    preview a preset without loading it (--theme NAME to try a theme)
ccbar demo            show every preset and theme in turn, the gallery's too, with sample data
                      (--presets or --themes only, --delay SECONDS, --loop, --no-gallery,
                      --mine: yours too, --only-mine: yours only)
ccbar project         which config applies in this folder (a .ccbar.json here or above)
ccbar project init [PRESET]  create ./.ccbar.json from your layout or a preset
ccbar trust [FILE]    let a project's .ccbar.json run its commands
ccbar edit [FILE]     open the editor on a layout file (default: this project's .ccbar.json)
ccbar usage           what your sessions cost, day by day (--projects, --models, --csv)
ccbar stats           the last 7 days: cost per day, quota peaks, busiest hours
                      (--days N: the last N days, up to 90 · --json · --no-color)
ccbar backup [FILE]   save your config, presets and themes in one file, to move them to another machine
                      (--history: your usage too)
ccbar restore FILE    put a backup back, after showing what it changes (--undo: take the last restore back)
ccbar doctor          find out why the status line does not show (or is slow)
                      (--time: what a render's time is made of, element by element)
ccbar update          update ccbar (--check: only look · --ref TAG: install that version)
ccbar modules         list the available elements, and your Python elements (py)
ccbar completion SHELL  print the Tab completion for bash, zsh, fish or powershell (see docs/commands.md)
                      (powershell --install: add it to your PowerShell profile, --uninstall: take it out)
ccbar path            print the config file path
```
<!-- end generated -->

Un dossier à part : `ccbar project`, `ccbar project init` et `ccbar edit` donnent à un dossier sa propre disposition, dans un `.ccbar.json` ([config par projet](presets.md#config-par-projet)). L'éditeur le fait aussi : `g` (Réglages), puis [Ce dossier](editor.md#ce-dossier), montre quelle disposition s'applique dans le dossier courant, y utilise la disposition que tu modifies, ou revient à la disposition globale ; et `ccbar` tout court, dans un dossier qui a sa propre disposition, modifie celle-ci.

## Un tour : ccbar demo

`ccbar demo` montre à quoi ccbar peut ressembler, sans rien changer : chaque preset fourni, puis ceux de la galerie, puis chaque thème, fourni ou de la galerie, chacun avec son nom, sa provenance, sa description et la status line qu'il donne. Il utilise toujours les données d'exemple, jamais tes sessions ; de ta config, il ne garde que ton thème (sur les presets) et le mode ASCII. Un thème est montré sur la disposition par défaut, et un thème de la galerie n'est pas installé pour être montré.

```sh
ccbar demo                  # tout, une étape toutes les 4 secondes ; Ctrl-C arrête
ccbar demo --themes         # seulement les thèmes (--presets : seulement les presets)
ccbar demo --delay 2 --loop # plus vite, et à nouveau depuis le début jusqu'à Ctrl-C
ccbar demo --no-gallery     # seulement ceux fournis, sans le réseau
ccbar demo --mine           # tes presets et thèmes aussi (--only-mine : seulement les tiens)
```

Dans un terminal, chaque étape prend l'écran, qui revient tel qu'il était à la fin ou sur Ctrl-C. Redirigé vers un pipe ou un fichier (`ccbar demo | less -R`), chaque étape s'affiche une fois, l'une après l'autre, sans attendre. Sans réseau, ou quand la galerie ne peut pas être téléchargée, il montre les presets et thèmes fournis et le dit. Les commandes d'un preset de la galerie ne sont jamais lancées (les presets de la galerie n'en ont aucune, et un élément `cmd` s'afficherait en `‹cmd›`). Il suit la largeur du terminal, `NO_COLOR` et le mode ASCII, comme la status line.

Tes propres presets et thèmes sont laissés de côté, sauf si tu le demandes : `--mine` les ajoute, après ceux fournis et ceux de la galerie de leur sorte, avec « ton preset » et « ton thème » ; `--only-mine` ne montre que les tiens, et ne télécharge rien. Tes presets sont ceux que tu as enregistrés (`ccbar presets` les liste), sans `autosave`, la disposition que ccbar garde quand tu en charges une autre, que tu n'as pas choisi de garder. Ils s'affichent eux aussi avec les données d'exemple, jamais tes sessions, et **la démo ne lance jamais de commande** : un élément `cmd` à toi s'affiche en `‹cmd›`, comme celui d'un preset de la galerie. Un fichier de preset illisible, ou un thème qui a une erreur (`ccbar themes` la nomme), est laissé de côté avec une courte note ; quand tu n'en as aucun, la démo le dit et continue avec les autres. Il se combine avec le reste : `ccbar demo --only-mine --themes` passe en revue tes thèmes seulement.

## Une autre barre : tmux, waybar, polybar

Les quotas, ce que tu as dépensé aujourd'hui ou le contexte comptent aussi hors de Claude Code. `ccbar render --format` écrit ta status line pour une autre barre, avec la dernière entrée envoyée par Claude Code (elle suit donc la session qui s'est rafraîchie en dernier), dans le balisage de cette barre :

```sh
ccbar render --format tmux                  # #[fg=#a6e3a1]… : pour le status-right de tmux
ccbar render --format waybar                # du JSON pour waybar : text, tooltip, class, percentage
ccbar render --format polybar               # %{F#a6e3a1}…%{F-} : pour un module polybar
ccbar render --format plain --line 2        # sans couleurs ; seulement la deuxième ligne de la disposition
ccbar render --format tmux --preset minimal # une autre disposition que la tienne
```

Les trois zones d'une ligne viennent l'une après l'autre, et un trait qui remplit la ligne est omis, puisqu'une barre n'a pas de largeur de terminal sur laquelle les étaler ; `--width N` les dispose plutôt sur N colonnes. Les lignes de la disposition sont jointes par deux espaces (`--join TEXTE` pour un autre séparateur), ou une seule est choisie avec `--line N`. Il ne lit jamais l'entrée standard, si bien qu'une barre peut le lancer seule ; `-s` utilise les données d'exemple, pour essayer. Les couleurs sont celles du thème, en couleurs hex ; `NO_COLOR` ne s'applique pas, puisque c'est la barre qui les dessine.

```sh
# ~/.tmux.conf
set -g status-interval 15
set -g status-right '#(ccbar render --format tmux --preset minimal)'
```

```jsonc
// ~/.config/waybar/config
"custom/claude": {"exec": "ccbar render --format waybar --line 1", "return-type": "json", "interval": 30}
```

Pour waybar, `class` vaut `ok`, `warn` ou `crit`, selon le plus haut du quota 5h, du quota semaine et du contexte face à tes seuils, et `percentage` est cette valeur, pour ton CSS (`#custom-claude.crit { color: red; }`) ; l'infobulle contient toutes les lignes.

## Un tableau de bord : ccbar watch

`ccbar watch` remplit le terminal d'un tableau de bord qui suit tes sessions, pour un second écran ou un panneau à lui : ta status line, puis les quotas 5h et semaine, le contexte et la limite de dépense avec de longues barres et leurs prévisions, ce que tu as dépensé aujourd'hui, cette semaine et ce mois, ce que fait Claude (ses tâches, l'outil qu'il utilise, ses sous-agents, les compactions), la machine (batterie, processeur, mémoire), combien de sessions ont été actives ces 10 dernières minutes, et le coût de chacun des 7 derniers jours, comme le dessine [`ccbar stats`](usage.md#les-derniers-jours--ccbar-stats).

```sh
ccbar watch                   # redessiné toutes les 5 secondes, et tout de suite quand Claude Code envoie quelque chose
ccbar watch --interval 2      # plus souvent
ccbar watch --once            # une fois, puis retour au prompt (redirigé, il est dessiné une fois aussi)
ccbar watch -s                # avec les données d'exemple
```

Il utilise la dernière entrée envoyée par Claude Code, ton thème, tes seuils, tes budgets et le mode ASCII. Il prend l'autre écran du terminal et le rend sur Ctrl-C.

## Une image : ccbar export FICHIER.svg

`ccbar export` avec un fichier qui finit par `.svg` écrit une image de ta status line au lieu de la disposition : pour la montrer dans un README, une issue ou une proposition pour la [galerie](presets.md#la-galerie-et-le-partage). C'est un SVG dessiné comme un terminal le dessine, une case par colonne, sur un fond sombre, ou clair pour un thème fait pour les terminaux clairs.

```sh
ccbar export ligne.svg                     # ta disposition, avec les données d'exemple
ccbar export ligne.svg framed --theme nord # un preset (ou un fichier de disposition), dans un thème
ccbar export ligne.svg --width 120         # 92 colonnes sinon
ccbar export ligne.svg --live              # avec les données de ta dernière session
```

Par défaut il utilise les données d'exemple, si bien que l'image ne montre rien de toi : ni dossier, ni branche, ni coût, et tes éléments `cmd` et `py` s'affichent en `‹cmd›` et `‹py›`, puisque ce qu'ils écrivent est à toi. `--live` utilise la dernière entrée envoyée par Claude Code, et les lance.

## Complétion avec Tab

`ccbar completion bash|zsh|fish|powershell` affiche un script de complétion : les commandes, les options, et les noms de tes presets et thèmes là où une commande en prend un (`ccbar load <Tab>`, `--theme <Tab>`), les fichiers aussi là où une commande prend un fichier. Active-la une fois :

```sh
ccbar completion bash > ~/.local/share/bash-completion/completions/ccbar     # bash
echo 'eval "$(ccbar completion bash)"' >> ~/.bash_profile                      # ou ceci : le bash 3.2 de macOS
echo 'eval "$(ccbar completion zsh)"' >> ~/.zshrc                              # zsh, après compinit
ccbar completion fish > ~/.config/fish/completions/ccbar.fish                 # fish
```

Dans PowerShell (Windows PowerShell 5.1 ou PowerShell 7, sur n'importe quel système), une commande l'ajoute à ton profil :

```powershell
ccbar completion powershell --install
```

Elle demande à chaque PowerShell où est son profil (`$PROFILE.CurrentUserAllHosts` : sous Windows, PowerShell 7 et Windows PowerShell 5.1 ont chacun le leur, les deux le reçoivent, où que soit Documents), crée le fichier s'il le faut et ajoute un bloc entre `# >>> ccbar completion >>>` et `# <<< ccbar completion <<<`, en gardant le reste du fichier et son encodage. La relancer ne change rien. Elle prend effet dans une nouvelle session PowerShell. `ccbar completion powershell --uninstall` retire le bloc, et `ccbar uninstall` aussi.

Ou ajoute toi-même la ligne à ton profil, le fichier que nomme `$PROFILE` :

```powershell
New-Item -ItemType Directory -Force (Split-Path $PROFILE) | Out-Null
Add-Content $PROFILE 'ccbar completion powershell | Out-String | Invoke-Expression'
```

Si PowerShell dit alors que l'exécution de scripts est désactivée, il ne peut pas du tout lancer ton profil : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` l'autorise (`--install` te prévient quand ta stratégie d'exécution le bloque). `ccbar completion pwsh` marche aussi.

À chaque Tab, le script demande à `ccbar complete` ce qui convient, si bien que les nouveaux presets et thèmes apparaissent tout de suite ; rien ne passe par le réseau. Les paquets AUR et Homebrew l'installent pour bash, zsh et fish.

## Passer à une autre machine

Un seul fichier contient toute ta configuration, pour la passer à une autre machine (ou la garder en lieu sûr) :

```sh
ccbar backup                      # ccbar-backup-2026-12-03.json : config, presets, thèmes
ccbar backup my.json --history    # avec ton historique d'usage aussi (- l'écrit sur stdout)
ccbar restore my.json             # sur l'autre machine : montre ce qu'il change, puis demande
ccbar restore --undo              # tu as changé d'avis : retour à l'état d'avant
```

**Ce que contient le fichier :** ta disposition (ses lignes, le séparateur, les seuils, la largeur, le rafraîchissement et le padding, et le preset d'où elle vient), tes réglages (thème, langue, ASCII seulement), tes budgets, tes alertes, chaque preset que tu as sauvé et chaque thème que tu as fait. Avec `--history`, ton historique d'usage aussi : le coût de chaque jour, par dossier de projet et par modèle.

**Ce qui reste dehors :** ce qui appartient à cette machine ou en dit sur toi : la status line que ccbar a remplacée (`ccbar uninstall` la remet), les projets que tu as approuvés pour lancer des commandes, le `.ccbar.json` de tes dossiers de projet, la dernière entrée envoyée par Claude Code (avec ses dossiers et sa session), l'état de l'éditeur et la dernière vérification de mise à jour ; et ton historique d'usage, sauf si tu ajoutes `--history` (et même alors, sans ce que [`ccbar stats`](usage.md#les-derniers-jours--ccbar-stats) note en plus des coûts : les pics des quotas et les heures où tu travailles). Une sauvegarde ne contient aucun secret propre à ccbar, mais elle contient telles quelles les commandes shell de tes éléments Commande : `ccbar backup` les liste, pour que tu vérifies qu'aucune n'a de mot de passe, de jeton ou de chemin de cette machine avant d'envoyer le fichier. Un preset ou un thème cassé à la main, qu'une restauration refuserait, est laissé de côté, et `ccbar backup` le nomme.

**La restauration** vérifie tout le fichier avant d'écrire quoi que ce soit, puis montre chaque changement, partie par partie : la disposition, les réglages, les budgets et les alertes (chaque réglage qui change, de ta valeur à celle du fichier, comme la vue Réglages les affiche ; un réglage que le fichier n'a pas, venu d'un ccbar plus ancien, reste le tien), puis chaque preset et chaque thème : nouveau, remplace le tien, ou déjà identique. L'historique d'usage est fusionné, pas remplacé : chaque jour garde le montant le plus grand, si bien que restaurer deux fois ne compte rien deux fois. Elle demande avant d'écrire ; `--yes` restaure sans demander, pour les scripts. Un fichier dont les dispositions lancent des commandes shell (éléments Commande) suit la règle d'une disposition téléchargée : elles sont listées, et `--yes` ne les couvre pas : dans un terminal, elle demande quand même, ailleurs il faut aussi `--allow-commands`. Les commandes que tes propres dispositions lancent déjà n'ont pas besoin d'un nouvel accord.

**Annuler :** avant d'écrire, chaque restauration garde l'état d'avant dans `~/.config/ccbar/backups/` (les 10 dernières), avec ce qu'elle ajoute. `ccbar restore --undo` revient sur la dernière, après avoir montré ce qu'il change comme toute restauration : ce que la restauration a remplacé revient, ce qu'elle a ajouté (presets, thèmes, ta config si tu n'en avais pas, les jours d'usage fusionnés) s'en va, sauf si tu l'as changé depuis. Relance-le pour refaire. Ce qu'une restauration remplace est aussi gardé à côté : chaque fichier remplacé en `.bak`, et ta disposition dans le preset `autosave`, sauf si c'est un de tes presets.

## Configuration

La disposition est dans `~/.config/ccbar/config.json` (définis `CCBAR_HOME` pour utiliser un autre dossier). L'éditeur l'écrit pour toi, mais c'est du simple JSON :

```json
{
  "separator": " · ",
  "warn": 50,
  "crit": 80,
  "refresh": 60,
  "lines": [
    {
      "left": [{"type": "model"}, {"type": "effort"}, {"type": "dir"}, {"type": "branch"}],
      "center": [],
      "right": [{"type": "cost", "wrap": "⟨ ⟩"}]
    },
    {
      "left": [{"type": "rule", "title": "quotas", "color": "claude"}],
      "center": [],
      "right": []
    },
    {
      "left": [{"type": "quota_5h", "bar": "pills"}],
      "center": [],
      "right": [{"type": "quota_7d", "width": 0, "remaining": false}]
    }
  ]
}
```

Réglages : `separator`, `separator_color`, `separator_style`, `warn` / `crit` (seuils des couleurs `auto`, en %), `width` (0 = largeur du terminal), `refresh` (secondes entre deux rafraîchissements automatiques, écrit dans le `refreshInterval` de Claude Code ; 0 = seulement sur événement), `padding`, `budget_day` / `budget_week` / `budget_month` (en $, 0 = aucun), `alerts` (notifications de bureau, `false` par défaut), `alert_at` (leur seuil de quota, en %), `alert_ahead` (minutes : une alerte quand un quota ou le contexte sera plein d'ici là au rythme actuel ; 30 par défaut, 0 = non), `alert_pace` (le rythme des quotas pour celle-ci : `window`, `recent` ou `sooner`, par défaut ; voir [Alertes bureau](usage.md#alertes-bureau)), `alert_reset` (% : une alerte quand un quota est de nouveau disponible, quand sa fenêtre repart à zéro après avoir atteint ce niveau ; 90 par défaut, 0 = non), `ascii` (caractères ASCII seulement, `false` par défaut), `language` (`auto`, par défaut, ou une langue : `en`, `de`, `es`, `fr` ; voir plus bas).

Les options d'un élément ne doivent être présentes que si elles diffèrent des valeurs par défaut ; `ccbar modules` liste les types d'éléments.

## Comment ça marche

Claude Code lance la commande `statusLine` de ses réglages et lui passe la session en JSON sur stdin (modèle, dossier de travail, coût, fenêtre de contexte, limites d'usage, PR…). `ccbar render` la lit, dispose chaque ligne pour la largeur du terminal (`COLUMNS`), et affiche une rangée par ligne avec des couleurs ANSI.

- Claude Code retire les lignes qui ne contiennent que des espaces et les espaces en début de ligne, donc ccbar dessine les lignes vides et le début des rangées alignées à droite avec `U+2800`, un caractère blanc qui n'est pas un espace.
- Chaque rendu enregistre la dernière entrée dans `~/.config/ccbar/last-input.json`, que l'éditeur utilise pour son aperçu avec les données réelles.
- Un rendu ne passe jamais par le réseau, sauf pour l'élément `update` quand il est dans ta disposition : une fois par jour, il lance une vérification en arrière-plan (une requête à `api.github.com` pour la dernière release de ccbar, sans rien sur toi) et affiche ce qu'a trouvé la dernière vérification, dans `~/.config/ccbar/update-check.json`. Il n'affiche rien quand ccbar est à jour ou installé par un gestionnaire de paquets.
- L'élément PR avec **Checks de CI (gh)** est l'autre exception : il lance `gh pr view` en arrière-plan pour la pull request que Claude Code nomme, avec ta propre connexion gh, et affiche ce qu'a trouvé la dernière vérification, dans `~/.config/ccbar/pr-checks.json` (voir [Éléments](elements.md)).
- Les éléments sur ce que fait Claude lisent le transcript de la session (`transcript_path`), et gardent jusqu'où ils ont lu chacun dans `~/.config/ccbar/transcripts.json` : les tâches, le dernier outil et son fichier ou sa commande, les sous-agents et les compactions des dernières sessions, rien d'autre.
- **La langue** de l'interface est l'anglais, le français, l'allemand ou l'espagnol. Par défaut, ccbar suit ta locale (`LC_ALL`, `LC_MESSAGES`, puis `LANG` : l'allemand quand elle est `de_…`, l'espagnol quand elle est `es_…`, le français quand elle est `fr_…`, sinon l'anglais). Le réglage **Langue** (`g`, sous Apparence ; `"language"` dans la config) en choisit une quelle que soit la locale, et `CCBAR_LANG=en`, `de`, `es` ou `fr` passe avant les deux, pour une commande ou un shell. Une langue que ccbar n'a pas (`CCBAR_LANG=ja`) donne l'anglais. Un nouveau réglage s'applique au prochain lancement de ccbar : la status line à son prochain rafraîchissement, l'éditeur quand tu le rouvres.
