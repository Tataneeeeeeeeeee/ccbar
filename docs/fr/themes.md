<!-- translated from docs/themes.md: source c98e8483c3d2 -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../themes.md)

# Couleurs et thèmes

Une couleur est l'un des 19 noms (`claude`, `teal`, `gold`…), `auto` pour les valeurs qui passent au jaune puis au rouge, ou n'importe quel code hex : dans les options d'un élément, choisis un champ de couleur et appuie sur ⏎ pour taper `#d97757` (ou un nom, en anglais ou tel que l'éditeur l'affiche dans ta [langue](languages.md#les-noms-que-tu-tapes)). Les couleurs hex s'affichent en couleurs 24 bits, ce que gèrent la plupart des terminaux ; le canevas de l'éditeur utilise la plus proche de ses 256 couleurs.

Un **thème** donne ses teintes aux couleurs nommées, si bien que la même disposition suit la palette de ton terminal. Dans l'éditeur, `t` ouvre la vue Thèmes (voir plus bas) et `⏎` applique le thème en surbrillance (aussi dans les réglages, `g`) ; ou essaie-en un d'abord avec `ccbar preview --theme nord -s`. Thèmes : `none` (les couleurs de ton terminal, par défaut ; `aucun` dans l'éditeur en français), `catppuccin`, `nord`, `dracula`, `gruvbox`, et `light` pour les fonds clairs. Le thème ne fait pas partie d'une disposition : charger un preset garde le tien. Un thème ne change jamais les couleurs hex.

**Ton propre thème** est un petit fichier dans `~/.config/ccbar/themes/` : un thème de base et les teintes que tu changes, pour n'importe lequel des 19 noms de couleurs. L'éditeur le modifie pour toi (`e` dans la vue Thèmes, [plus bas](#modifier-les-couleurs-dun-thème)), ou tu peux l'écrire à la main.

```json
{ "base": "nord", "colors": { "claude": "#e07a5f", "cyan": "#00ffcc" } }
```

```sh
ccbar themes                       # tous les thèmes, les tiens aussi, avec un nuancier de chacun
ccbar demo --themes                # chaque thème tour à tour, ceux de la galerie aussi, sur la disposition par défaut
ccbar theme new sunset nord        # part de nord : écrit chaque couleur, à modifier
ccbar theme use sunset             # l'utiliser (ou le choisir dans les réglages, g)
ccbar theme add gallery/ember     # en installer un de la galerie (un fichier ou une URL marche aussi)
ccbar theme delete sunset
```

La [galerie de thèmes](../../presets/themes/) rassemble des thèmes faits avec ccbar : `ccbar gallery` les liste après les presets, et `ccbar theme add gallery/NOM` en installe un. Propose le tien avec `ccbar share --theme NOM`, qui marche comme le partage d'une disposition (ou `P` dessus dans la vue Thèmes de l'éditeur), ou publie son fichier (le lien « Raw » d'un gist marche avec `theme add`). Tes thèmes marchent partout où un thème marche : les réglages, `--theme`, le `.ccbar.json` d'un projet. `ccbar doctor` prévient quand le thème utilisé est introuvable ou a une couleur qu'il ne sait pas lire.

## La vue Thèmes

![La vue Thèmes](../screenshots/editor-themes.png)

Dans l'éditeur, `t` liste les thèmes fournis, les tiens et ceux de la galerie, chacun avec une rangée de ses couleurs, et `actuel` sur celui que tu utilises. Le canevas au-dessus montre le thème en surbrillance sur ta disposition (« Aperçu de dracula sur ta disposition — rien ne change tant que tu ne l'appliques pas »), et le panneau de droite sa palette (claude, rouge, vert, jaune, bleu, magenta, cyan et gris, avec leurs codes hex) et le nombre de couleurs qu'il nomme.

| Touche | Dans la vue Thèmes |
| --- | --- |
| `↑` `↓` | Aperçu du thème précédent / suivant (Page préc. / suiv., Début et Fin aussi : le premier / le dernier thème) |
| `⏎` | L'appliquer : un pas à annuler avec `u`. Un thème de la galerie est d'abord installé, comme le fait `ccbar theme add gallery/NOM` |
| `n` | Un nouveau thème à toi, à partir de celui en surbrillance : il demande un nom, puis écrit chaque couleur comme `ccbar theme new NOM BASE`, pour que tu les modifies |
| `e` | Modifier ses couleurs (plus bas). Sur un thème fourni ou de la galerie, il demande un nom et fait d'abord une copie à toi, comme `n` |
| `/` | Chercher les thèmes par nom : échap efface la recherche, puis la ferme |
| `d` | Supprimer un des tiens (il demande d'abord) |
| `P` | Proposer un des tiens à la galerie, comme le fait `ccbar share --theme NOM` ([Partager dans la galerie](editor.md#partager-dans-la-galerie)) |
| `échap` | Retour à la disposition, en gardant ton thème |

La galerie n'est téléchargée que quand tu appuies sur `⏎` sur sa rangée (`↓ galerie : thèmes faits par d'autres`). À la souris, un clic sur un thème le montre en aperçu, un double-clic l'applique, et un clic sur une action sous la palette l'exécute.

Pour régler plutôt un thème à la main dans son fichier, garde un aperçu en direct ouvert à côté de ton éditeur de texte : `ccbar preview -s --watch` (ou `-w`) redessine la status line chaque fois que tu sauves le thème, ta config, un preset ou le `.ccbar.json` du projet, et quand le terminal change de taille ; Ctrl-C l'arrête. Un fichier sauvé à moitié écrit affiche son erreur jusqu'à ce que la sauvegarde suivante la corrige. Sans `-s`, il utilise ta dernière vraie session, et la suit au fil des rendus de Claude Code.

## Modifier les couleurs d'un thème

![Modifier les couleurs d'un thème](../screenshots/editor-theme-edit.png)

`e` sur un de tes thèmes ouvre ses couleurs sous le canevas, qui montre le thème sur ta disposition au fil de tes changements. Les 19 couleurs sont en trois groupes : **Base** (noir, blanc, gris, gris foncé), **Couleurs** (rouge, vert, jaune, bleu, magenta, cyan) et **Accents** (claude, orange, or, vert lime, sarcelle, ciel, marine, violet, rose). Chaque rangée a un échantillon, le nom et le code hex, et `de nord` (la base du thème) tant que la couleur est celle de la base. En dessous, la couleur choisie et ce que fait un changement ; sur un petit terminal, cela passe dans la ligne de message.

| Touche | Dans les couleurs d'un thème |
| --- | --- |
| `↑` `↓` | La couleur précédente / suivante (Début et Fin : la première / la dernière) |
| `tab` / maj-`tab` | La première couleur du groupe suivant / précédent |
| `←` `→` | Plus sombre / plus clair, par petits pas, en gardant sa teinte |
| `⏎` | Taper un code hex : `#rgb` ou `#rrggbb` (le `#` peut être omis) ; tout le reste est refusé, avec un message |
| `r` | Retour à la valeur de la base |
| `s` | Sauver |
| `échap` (ou `q`) | Retour à la liste des thèmes ; s'il y a des couleurs non sauvées, il demande d'abord : `s` les sauve, `d` les abandonne, `échap` continue la modification |
| `?` | Toutes les touches |

À la souris, un clic choisit une couleur, un double-clic tape son code hex, et la molette passe de l'une à l'autre. Avec `NO_COLOR`, les échantillons sont `[]` et les codes hex disent tout ; en mode ASCII, ce sont des `##`.

Sauver écrit le fichier du thème comme tu le ferais à la main : sa base, et seulement les couleurs qui en diffèrent (`{"base": "nord", "colors": {"claude": "#e07a5f"}}`), si bien qu'un thème fait avec `n`, qui écrit chaque couleur, ne garde que celles que tu as changées une fois sauvé d'ici. Avec la base `none`, une couleur laissée telle quelle reste celle de ton terminal (l'éditeur montre sa teinte habituelle). Sauver n'applique pas le thème : `⏎` dans la liste le fait. Quand le thème que tu modifies est celui que tu utilises, le canevas et ta status line dans Claude Code suivent, à son prochain rafraîchissement.

![Les presets powerline et gauges dans chaque thème](../screenshots/themes.png)
