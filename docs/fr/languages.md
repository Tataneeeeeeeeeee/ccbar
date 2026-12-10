<!-- translated from docs/languages.md: source fcfc0cdaefd8 -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../languages.md)

# Langues

ccbar parle anglais, français, espagnol et allemand : l'éditeur, les messages de ses commandes, et les mots de la status line elle-même (l'heure de reset d'un quota, les jours, les unités). Ce que tu nommes reste tel que tu l'as tapé : presets, thèmes, texte libre.

## Choisir la langue

Le premier de ces choix qui est défini l'emporte :

1. **`CCBAR_LANG`** : `en`, `de`, `es` ou `fr`, pour une commande ou un shell (`CCBAR_LANG=es ccbar`).
2. **Le réglage Langue** : dans l'éditeur, `g` ouvre les [Réglages](editor.md#réglages), où Langue est sous **Apparence** (`"language"` dans le [fichier de config](commands.md#comment-ça-marche)). `auto`, la valeur par défaut, laisse le choix à la locale.
3. **La locale** : `LC_ALL`, `LC_MESSAGES`, puis `LANG`, d'après leur début : `fr_FR.UTF-8` donne le français, `de_AT.UTF-8` l'allemand.

Une langue que ccbar n'a pas (`CCBAR_LANG=ja`) donne l'anglais. Un nouveau réglage s'applique au prochain lancement de ccbar : la status line au prochain rafraîchissement de Claude Code, l'éditeur quand tu le rouvres. Pour ajouter une langue, vois [Translations](../development.md#translations) (en anglais).

## Les noms que tu tapes

L'éditeur affiche les couleurs, les styles et le thème `none` dans ta langue (`rouge`, `atténué`, `aucun` en français), et tu peux aussi les taper ainsi : dans les options d'un élément, ⏎ sur un champ de couleur accepte `rouge` comme `red`, en majuscules ou minuscules, avec ou sans accents (`defaut` pour `défaut`) ni espaces (`gris fonce`). Il en va de même pour `ccbar theme use aucun`, `ccbar theme new NOM aucun` et `--theme aucun`, et `ccbar themes` le liste sous ce nom ; un thème à toi nommé `aucun` passerait en premier. Les noms anglais marchent dans toutes les langues. Ce que ccbar écrit reste en anglais (`"color": "red"`, `"theme": "none"`), si bien qu'une config, un preset ou un thème marche quelle que soit la langue de qui le lit : dans un fichier que tu écris à la main, comme la `"base"` d'un thème, utilise les noms anglais. Les commandes, les options, les noms de fichiers, les clés d'une condition (`branch=main`) et `ccbar --help` restent aussi en anglais.

Les captures ci-dessous montrent la même session d'exemple que le reste de la doc : la status line, l'éditeur, la vue Réglages et le premier lancement.

## Français

![La status line encadrée, en français](../screenshots/fr/statusline-framed.png)

![L'éditeur, en français](../screenshots/fr/editor.png)

![La vue Réglages, en français](../screenshots/fr/editor-settings.png)

![Le premier lancement, en français](../screenshots/fr/welcome.png)

## Español

![La status line encadrée, en espagnol](../screenshots/es/statusline-framed.png)

![L'éditeur, en espagnol](../screenshots/es/editor.png)

![La vue Réglages, en espagnol](../screenshots/es/editor-settings.png)

![Le premier lancement, en espagnol](../screenshots/es/welcome.png)

## Deutsch

![La status line encadrée, en allemand](../screenshots/de/statusline-framed.png)

![L'éditeur, en allemand](../screenshots/de/editor.png)

![La vue Réglages, en allemand](../screenshots/de/editor-settings.png)

![Le premier lancement, en allemand](../screenshots/de/welcome.png)
