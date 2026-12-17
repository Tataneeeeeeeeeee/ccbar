<!-- translated from README.md: source 0610401401aa -->
# ccbar

[![CI](https://github.com/Tataneeeeeeeeeee/ccbar/actions/workflows/ci.yml/badge.svg)](https://github.com/Tataneeeeeeeeeee/ccbar/actions/workflows/ci.yml)

[English](README.md) · **Français**

Construis ta propre status line pour [Claude Code](https://code.claude.com) dans un éditeur visuel en terminal : choisis des éléments, place-les sur une grille à trois zones, stylise-les, encadre-les, et vois tout en direct.

![Une status line encadrée faite avec ccbar](docs/screenshots/fr/statusline-framed.png)

- **47 éléments** : modèle, effort, fenêtre de contexte, tokens, coût et coût horaire, ce que tu as dépensé aujourd'hui ou cette semaine sur toutes tes sessions, mini-graphes du contexte, du coût horaire et des quotas, branche et statut git, état de review et checks de CI de la PR, quotas 5h et semaine avec une prévision au rythme actuel, cache de prompt, la liste de tâches de Claude, l'outil qu'il utilise, ses sous-agents et les compactions, batterie, processeur et mémoire, heure, texte libre, n'importe quelle commande shell, une alerte quand un ccbar plus récent est sorti…
- **Disposition libre** : autant de lignes que tu veux, chacune avec une zone gauche, centre et droite ; sauts de ligne, espaces, traits qui s'étirent pour remplir la largeur.
- **Style** : 20 couleurs (avec des seuils vert / jaune / rouge automatiques), fonds, marges, styles de barre, cadres comme `[ ]` ou `⟨ ⟩`, séparateurs, ornements.
- **Éditeur visuel** : ta status line dessinée en direct pendant que tu la modifies, avec les données réelles de ta session ou un exemple ; déplace les éléments avec les flèches ou la souris, change leurs options sur place pendant que la ligne suit, ajoute-les par catégorie ou par nom, annule et rétablis. Thèmes, presets, usage et réglages sont des vues à un `tab` de distance, et `?` liste toutes les touches.
- **Tes couleurs** : 19 couleurs nommées, n'importe quelle couleur hex (`#d97757`), et des thèmes (catppuccin, nord, dracula, gruvbox, light) qui recolorent n'importe quelle disposition, ou les tiens, modifiés couleur par couleur dans l'éditeur ou faits du schéma de couleurs de ton terminal (`ccbar theme import`).
- **Par projet** : un `.ccbar.json` dans un dépôt lui donne sa propre status line, ou juste son propre thème.
- **Affiche ce qui compte quand ça compte** : un élément peut attendre que sa valeur atteigne un seuil, par ex. le quota semaine à partir de 50 %.
- **Tient dans les panneaux étroits** : les barres rétrécissent, puis les éléments les moins importants (ton ordre de masquage) disparaissent, puis le reste raccourcit, si bien qu'une rangée ne dépasse jamais du bord et qu'un cadre reste fermé.
- **Ce que tu dépenses** : sur toutes tes sessions, par projet et par modèle, avec des budgets, des prévisions et des alertes bureau.
- **Presets** : sauve autant de dispositions que tu veux, passe de l'une à l'autre, partage-les en fichiers JSON ; quatre presets fournis et une [galerie](presets/) en ligne pour démarrer, avec des [thèmes](presets/themes/) aussi.
- **Tes propres éléments** : n'importe quelle commande shell, gardée aussi longtemps que tu veux, ou quelques lignes de Python dans `~/.config/ccbar/elements/`.
- **Au-delà de Claude Code** : la même status line dans tmux, waybar ou polybar (`ccbar render --format`), un tableau de bord en direct pour un second écran (`ccbar watch`), et une image à partager (`ccbar export ligne.svg`).
- **Aucune dépendance** : un seul fichier Python (3.8+).

## Installation

```sh
curl -fsSL https://raw.githubusercontent.com/Tataneeeeeeeeeee/ccbar/main/install.sh | sh
```

Cela met `ccbar` dans `~/.local/bin`. Ensuite, branche-le dans Claude Code et ouvre l'éditeur :

```sh
ccbar install   # règle la commande statusLine dans ~/.claude/settings.json
ccbar           # ouvre l'éditeur
```

`ccbar install` garde ta status line d'avant (et une copie de `settings.json` en `settings.json.bak-ccbar`) ; `ccbar uninstall` la remet.

Pour installer une version précise, passe son tag (vois les [releases](https://github.com/Tataneeeeeeeeeee/ccbar/releases) et le [changelog](CHANGELOG.md)) :

```sh
curl -fsSL https://raw.githubusercontent.com/Tataneeeeeeeeeee/ccbar/main/install.sh | CCBAR_REF=v1.1.0 sh
```

Avec [pipx](https://pipx.pypa.io) à la place (le paquet Python s'appelle `ccbar-statusline`, la commande reste `ccbar`) :

```sh
pipx install git+https://github.com/Tataneeeeeeeeeee/ccbar
```

Une copie installée par un gestionnaire de paquets est mise à jour par lui (`pipx upgrade ccbar-statusline`), pas par `ccbar update`, et `ccbar install` fait alors pointer Claude Code sur sa commande `ccbar`, qui continue de marcher d'une mise à jour à l'autre. Les fichiers de paquet pour l'AUR et un tap Homebrew sont dans [packaging/](packaging/).

Prérequis : Python 3.8+. Le rendu est meilleur dans un terminal avec Unicode et 256 couleurs ; sans eux, vois le [mode ASCII](docs/fr/troubleshooting.md#terminaux-sans-unicode) et [`NO_COLOR`](docs/fr/troubleshooting.md#sans-couleurs).

#### Windows

L'installeur shell est pour Linux et macOS (et WSL). Sous Windows, installe le paquet avec pipx ou pip, qui apporte aussi `windows-curses` pour l'éditeur, puis branche-le :

```powershell
pipx install git+https://github.com/Tataneeeeeeeeeee/ccbar   # ou : py -m pip install --user git+https://github.com/Tataneeeeeeeeeee/ccbar
ccbar install
ccbar
```

`ccbar install` écrit le chemin complet de `ccbar.exe` entre guillemets doubles, ce que savent lancer cmd.exe comme le Git Bash qu'utilise Claude Code sous Windows. Tout marche comme sur les autres systèmes, alertes bureau comprises (une notification de Windows PowerShell). Les éléments `cmd` lancent leur commande avec cmd.exe, donc utilise des commandes qu'il comprend. Utilise Windows Terminal, dont les polices ont les caractères de barres et de blocs.

### Mise à jour

```sh
ccbar update                 # installe la dernière version
ccbar update --check         # dit seulement s'il y en a une
ccbar update --ref v1.0.0    # installe une version donnée (retour en arrière compris)
```

`ccbar update` télécharge `ccbar.py`, le vérifie et remplace le fichier installé ; ta config et tes presets ne sont pas touchés. Il affiche ce qu'apporte la nouvelle version, et l'éditeur le montre aussi à sa prochaine ouverture ([Nouveautés](docs/fr/editor.md#nouveautés)). Dans un clone git de ce dépôt, utilise plutôt `git pull`.

## Premiers pas

Lance `ccbar`. La première fois, trois étapes choisissent une disposition, des couleurs, et si Claude Code l'affiche tout de suite. Ensuite l'éditeur : ta status line en haut, dessinée avec les données d'exemple, et en dessous l'inspecteur de l'élément choisi. Choisis un élément avec les flèches, déplace-le avec `⇧` + flèches, ajoutes-en un avec `a`, change ses options avec `⏎`, et sauve avec `s` ; une fois ccbar installé, Claude Code affiche la nouvelle disposition à son prochain rafraîchissement. `tab` passe par les vues de l'en-tête : Thèmes (`t`), Presets et la galerie (`o`), Usage (`$`) et Réglages (`g`). La ligne du bas montre les touches pour ce que tu es en train de faire, `?` toutes.

![L'éditeur de ccbar](docs/screenshots/fr/editor.png)

Rien ne s'affiche ? `ccbar doctor` dit pourquoi.

Juste pour voir ? `ccbar demo` montre chaque preset et chaque thème tour à tour, ceux de la galerie aussi, avec les données d'exemple, et ne change rien ([plus](docs/fr/commands.md#un-tour--ccbar-demo)).

### Dans ta langue

ccbar parle anglais, français, espagnol et allemand : il suit ta locale, ou le réglage **Langue** (`g`), ou `CCBAR_LANG=en|de|es|fr` ([plus](docs/fr/languages.md)).

| Français | Español | Deutsch |
| --- | --- | --- |
| [![L'éditeur en français](docs/screenshots/fr/editor.png)](docs/screenshots/fr/editor.png) | [![L'éditeur en espagnol](docs/screenshots/es/editor.png)](docs/screenshots/es/editor.png) | [![L'éditeur en allemand](docs/screenshots/de/editor.png)](docs/screenshots/de/editor.png) |

## Documentation

- [L'éditeur](docs/fr/editor.md) : touches et souris, options, conditions, terminaux étroits
- [Éléments](docs/fr/elements.md) : les 47, avec leurs options, et les tiens en Python
- [Couleurs et thèmes](docs/fr/themes.md)
- [Usage, budgets et alertes](docs/fr/usage.md)
- [Presets et projets](docs/fr/presets.md) : la galerie, le partage, un `.ccbar.json` par projet
- [Commandes et configuration](docs/fr/commands.md)
- [Langues](docs/fr/languages.md) : en choisir une, avec des captures d'écran dans chacune
- [Dépannage](docs/fr/troubleshooting.md) · [Développement](docs/development.md) (en anglais) · [Changelog](CHANGELOG.md) (en anglais)

Les mêmes pages, avec la galerie et le changelog, forment aussi un site web, en français sur https://ethanvertforest.fr/ccbar/fr/ ([comment](docs/development.md#the-site), en anglais).

## Licence

[MIT](LICENSE)
