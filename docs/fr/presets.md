<!-- translated from docs/presets.md: source 021bc639d67f -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../presets.md)

# Presets et projets

Un preset est une disposition sauvée. Appuie sur `o` dans l'éditeur (ou `tab` jusqu'à son onglet Presets) : le canevas montre en aperçu le preset en surbrillance avec ta session, et rien ne change tant que tu ne le charges pas. La liste est groupée : les tiens (avec la date où tu les as sauvés), les fournis, puis la galerie ; le preset actuel est marqué, avec « changements non sauvés » quand ta disposition en diffère. À côté, les détails du preset en surbrillance : ce que c'est, qui l'a fait (galerie), ses lignes et ses éléments, s'il lance des commandes, et le thème (charger un preset garde toujours le tien).

- `↑` `↓` montrent en aperçu le preset précédent / suivant (Page préc. / suiv., Début et Fin aussi : le premier / le dernier).
- `⏎` le charge ; ta disposition va d'abord dans le preset `autosave` (sauf si c'est déjà un preset), et `u` annule.
- `s` le garde parmi tes presets : un preset de la galerie est téléchargé, un preset fourni est copié sous le nom que tu donnes.
- `d` supprime un des tiens, après confirmation.
- `P` propose un des tiens, ou ta disposition (sur la rangée sous les tiens), à la galerie ([plus bas](#la-galerie-et-le-partage)).
- `/` cherche dans les noms, les descriptions et les auteurs au fil de la frappe ; échap efface la recherche, puis la ferme.
- La rangée sous les tiens sauve la disposition actuelle sous un nouveau nom (`S` fait pareil de n'importe où).

Sur un terminal étroit, les détails disparaissent et la liste montre à la place la description de chaque preset.

![La vue Presets](../screenshots/presets.png)

Quatre presets sont fournis : `default`, `framed` (la disposition en haut du [README](../../README.fr.md)), `minimal` (une seule ligne) et `sections` (des traits avec titre). Sauver un preset sous le nom d'un preset fourni le remplace pour toi.

En ligne de commande :

```sh
ccbar presets                  # liste les presets (● actuel, ◐ actuel mais modifié)
ccbar save work                # sauve la disposition actuelle sous le nom "work"
ccbar load minimal             # passe à un preset
ccbar load ~/Downloads/x.json  # ou à un fichier de disposition partagé par quelqu'un
ccbar preview sections -s      # regarde un preset sans le charger
ccbar demo --presets           # chaque preset tour à tour, ceux de la galerie aussi, avec les données d'exemple
ccbar export my-bar.json       # écrit la disposition actuelle dans un fichier, pour la partager
ccbar delete work              # supprime un preset sauvé
```

## La galerie et le partage

La [galerie](../../presets/) rassemble des status lines faites avec ccbar. Dans la vue Presets de l'éditeur (`o`), la dernière rangée télécharge sa liste ; le canevas montre alors en aperçu celle en surbrillance, `⏎` la garde comme preset et la charge, et `s` ne fait que la garder.

![La galerie dans la vue Presets de l'éditeur](../screenshots/editor-gallery.png)

En ligne de commande, `ccbar gallery` les liste, `ccbar preview gallery/NOM -s` en montre une, et `ccbar load gallery/NOM` la télécharge comme preset et passe dessus. N'importe quel fichier de disposition sur le web se charge de la même façon : `ccbar load https://…/my-bar.json` (pour un gist, prends son lien « Raw »). Pour partager la tienne, `ccbar export my-bar.json` et publie le fichier, ou propose-la à la galerie :

```sh
ccbar share my-bar                       # ta disposition actuelle
ccbar share my-bar minimal -d "One calm line"   # ou un preset, avec sa description
```

`ccbar share` vérifie la disposition (pas d'élément `cmd`, un nom que la galerie n'a pas encore), la montre avec les données d'exemple, et ouvre une issue GitHub préremplie dans ton navigateur : tu n'as plus qu'à cliquer sur Submit. Dans l'éditeur, `P` dans la vue Presets fait pareil pour un de tes presets, ou ta disposition telle qu'elle est ([Partager dans la galerie](editor.md#partager-dans-la-galerie)). Un bot répond avec une vérification et un aperçu. Une fois qu'un mainteneur l'étiquette `accepted`, le preset, sa capture d'écran et son test sont ajoutés sur une branche, prêts pour une pull request. Seuls la disposition et son apparence sont partagées : ni ton thème, ni tes budgets, ni tes alertes.

Un élément `cmd` lance une commande shell à chaque rendu, donc une disposition téléchargée qui en contient un n'est pas chargée tant que tu n'as pas vu les commandes et accepté (`--allow-commands` hors d'un terminal), et un aperçu ne les lance jamais : l'éditeur les montre en `‹cmd›` et t'envoie vers `ccbar load gallery/NOM`. Les presets de la galerie n'en contiennent aucun.

Les presets sauvés sont des fichiers JSON dans `~/.config/ccbar/presets/`, au même format que le fichier de config. Charger un preset, en ligne de commande ou dans l'éditeur, garde d'abord la disposition que tu avais dans le preset `autosave`, sauf si elle est déjà sauvée comme preset, donc `ccbar load autosave` te ramène en arrière.

## Config par projet

Un `.ccbar.json` dans un dossier de projet (ou l'un de ses parents) s'applique chaque fois que Claude Code tourne là. Il remplace ta config, clé par clé :

```jsonc
{ "preset": "minimal" }                       // part d'un de tes presets (par son nom)
{ "theme": "gruvbox", "separator": " · " }    // ne change que des réglages, garde ta disposition
{ "lines": [ … ] }                            // une disposition à lui
```

`ccbar project init [PRESET]` en crée un depuis ta disposition actuelle ou depuis un preset, et `ccbar edit` (ou `ccbar` tout court, dans ce dossier) ouvre l'éditeur dessus (il sauve là, pas dans ta config). `ccbar project` dit quel fichier s'applique dans le dossier courant et ce qu'il change ; `ccbar preview` montre le résultat. Dans l'éditeur, Réglages → [Ce dossier](editor.md#ce-dossier) fait pareil sans la ligne de commande : il montre quelle disposition s'applique, donne au dossier la disposition que tu modifies, ou lui retire la sienne.

Un `.ccbar.json` vient avec le dépôt, donc ses éléments `cmd` pourraient lancer n'importe quoi : ils s'affichent en `‹cmd : ccbar trust›` tant que tu ne les as pas lus (`ccbar project`) et que tu n'as pas lancé `ccbar trust`. L'approbation vaut pour ce contenu exact : quand le fichier change, après un `git pull` par exemple, ses commandes ne tournent plus tant que tu ne l'approuves pas à nouveau. Les fichiers que tu crées ou sauves avec ccbar sont approuvés. Le `preset` d'un projet doit être un nom de preset, jamais un chemin de fichier.

## La disposition par défaut

![La disposition par défaut](../screenshots/statusline-default.png)

La disposition encadrée en haut du README est faite des mêmes éléments, plus quelques morceaux de `text` pour les coins (`╭─`, `─╮`, `├`, `┤`, `╰`, `──╯`), un `text` `│` au début des lignes intérieures et un autre dans la zone de droite, et trois `rule` qui remplissent la largeur restante.
