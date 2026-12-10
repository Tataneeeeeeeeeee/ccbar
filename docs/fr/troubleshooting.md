<!-- translated from docs/troubleshooting.md: source 24e76e27e6de -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../troubleshooting.md)

# Dépannage

Quand la status line ne s'affiche pas, ou affiche quelque chose de vieux, lance `ccbar doctor`. Il vérifie les réglages de Claude Code (status line définie, qui vise cette copie de ccbar, pas remplacée par le projet, `disableAllHooks`), lance exactement la commande que lance Claude Code et la chronomètre, vérifie ta config et celle du projet, chronomètre un rendu de ta disposition avec ce que Claude Code a envoyé en dernier et nomme les éléments qui coûtent le plus (git, la PR, tes commandes), dit quand Claude Code a appelé ccbar pour la dernière fois, et vérifie le terminal (UTF-8, couleurs 24 bits). Chaque problème vient avec sa solution ; le code de sortie vaut 1 quand quelque chose est cassé.

```
✓ installé dans ~/.claude/settings.json
⚠ Claude Code lance une autre copie de ccbar : ~/.local/share/ccbar/ccbar.py
  celle-ci est ~/ccbar/ccbar.py ; ccbar install la fait utiliser par Claude Code
✓ la commande marche : 7 lignes en 62 ms
✓ dernier appel de Claude Code il y a 12 s
```

Claude Code lit le réglage de la status line à son démarrage : après `ccbar install`, redémarre-le.

Python ne garde jamais le code compilé d'un script qu'il lance directement, si bien que `python3 ccbar.py render` compilerait les milliers de lignes de ccbar à chaque rendu. `ccbar install` écrit donc un lanceur de deux lignes, `ccbar_run.py`, à côté de `ccbar.py`, et y fait pointer Claude Code : le lanceur importe ccbar, dont Python garde le code compilé, et chaque rendu prend environ deux fois moins de temps. Une installation faite par une version plus ancienne passe au lanceur à son premier rendu, et `ccbar doctor` prévient quand Claude Code lance encore `ccbar.py` directement. Les paquets (pipx, AUR, Homebrew) lancent leur commande `ccbar`, qui marche aussi ainsi, avec le code compilé fait à l'installation du paquet.

## Terminaux sans Unicode

Quand les barres, les flèches et les symboles s'affichent en `?` ou en carrés (un terminal qui n'est pas en UTF-8, une police qui ne les a pas), active **ASCII seulement** dans les réglages (`g`), ou définis `CCBAR_ASCII=1` (`0` le force à non). Chaque caractère de la status line prend alors un équivalent ASCII exactement aussi large, si bien que la disposition ne bouge pas : les barres deviennent `###---`, `→` devient `>`, `✓` devient `v`, le stash git `s`, l'heure de reset `@`, les cadres et les traits `| - + < >`, et les lettres perdent leurs accents (`été` → `ete`). Cela vaut aussi pour ton propre texte, puisqu'un terminal qui ne sait pas afficher `→` ne sait pas non plus afficher `é`, et pour l'éditeur : ses cadres, flèches et marques, avec `⏎` écrit `Enter` là où il nomme la touche. `ccbar doctor` le suggère quand la locale n'est pas en UTF-8. Le réglage est à toi : charger un preset le garde.

Claude Code retire les espaces au début d'une rangée, et le caractère blanc que ccbar utilise pour les garder n'est pas de l'ASCII : en mode ASCII, une rangée qui commence par des espaces (une zone alignée à droite, une ligne vide) peut se décaler vers la gauche ou disparaître.

```
Unicode  5h ▰▰▰▰▱▱  63% ↻ 15:59 ⚠ plein 15:46 main ●3 ↑1 ⚑1 │ PR #42 ✓
ASCII    5h ####--  63% @ 15:59 ! plein 15:46 main *3 ^1 s1 | PR #42 v
```

![L'éditeur en mode ASCII](../screenshots/editor-ascii.png)

## Sans couleurs

ccbar suit [`NO_COLOR`](https://no-color.org) : quand cette variable est définie (à autre chose qu'une valeur vide), la status line, `ccbar preview`, les autres commandes et l'éditeur n'affichent aucune couleur. Le gras et l'atténué restent, et un élément qui a un fond s'affiche en vidéo inverse, si bien qu'un bloc reste un bloc ; les barres gardent leurs deux caractères (`█░`, `━─`), qui se distinguent sans couleurs. Dans l'éditeur, l'élément choisi est aussi souligné. `ccbar doctor` dit quand elle est active. Claude Code transmet son environnement à la status line, donc un `NO_COLOR` défini là où tu lances `claude` s'y applique aussi.

## Désinstaller

```sh
ccbar uninstall                               # remet ta status line d'avant
rm -rf ~/.local/bin/ccbar ~/.local/share/ccbar ~/.config/ccbar   # le lanceur est dans ~/.local/share/ccbar
```
