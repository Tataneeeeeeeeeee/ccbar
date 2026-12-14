<!-- translated from docs/editor.md: source 4c4d5c756a1a -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../editor.md)

# L'éditeur

![L'éditeur de ccbar](../screenshots/fr/editor.png)

Lance `ccbar` pour ouvrir l'éditeur. De haut en bas : un en-tête avec les vues en onglets et l'endroit où tu en es, ta status line dessinée en direct sur un canevas, l'inspecteur de l'élément choisi, et une ligne avec les touches pour ce que tu es en train de faire. Toutes les touches de l'éditeur 1.x marchent encore ; la 2.0 ajoute `tab` (les vues), `t` (les thèmes), `/` (chercher dans une liste) et `?` (toutes les touches) ; dans la 2.1, Thèmes, Usage et Réglages sont des vues entières comme Presets, avec `n` et `d` dans Thèmes (créer et supprimer un thème à toi), `g` dans Usage (les budgets), et Début et Fin pour aller à la première ou à la dernière rangée d'une liste ; la 2.2 ajoute `e` dans Thèmes, qui modifie les couleurs d'un thème ; la 2.3 ajoute `P` dans Presets et Thèmes, qui propose un des tiens à la galerie, et un écran [Nouveautés](#nouveautés) après une mise à jour (`w` dans Réglages et dans `?` le remontre). Ta config, tes presets et tes thèmes sont les mêmes fichiers qu'avant.

## L'écran

L'**en-tête** a les vues de l'éditeur en onglets (Disposition, Thèmes, Presets, Usage, Réglages : `tab` et maj-`tab` passent de l'une à l'autre) et, à droite, l'endroit où tu en es : `◆ framed` quand la disposition vient d'un preset (`◆ dossier my-app` quand tu modifies la disposition propre à un dossier, voir [Ce dossier](#ce-dossier), et `◆ globale` quand le dossier en a une mais que tu modifies la tienne), `● non sauvé` quand il y a des changements à sauver, `◉ exemple` ou `◉ réel` pour les données de l'aperçu, et `✓ installé` quand Claude Code affiche ccbar (`✗ pas installé` sinon). Sur un terminal étroit, les moins importants partent en premier.

En dessous, le **canevas** : la status line elle-même, dessinée avec les données d'exemple (ou avec ta dernière vraie session Claude Code, appuie sur `p`). L'élément choisi est en surbrillance, tout comme sa zone sur la règle au-dessus ; la largeur du canevas est sous son bord droit. Les éléments qui n'ont rien à afficher pour l'instant apparaissent en `‹emplacements›`, pour que tu puisses quand même les choisir (`v` les masque).

Sous le canevas, l'**inspecteur** montre l'élément choisi : son nom et sa place (`Coût · ligne 3 · zone gauche · 2e sur 4`), ce qu'il affiche, et ses options principales avec leurs valeurs (les couleurs dans leur couleur, les seuils en jaune et en rouge). À droite, quand le terminal est assez large (environ 100 colonnes), la ligne choisie zone par zone, l'élément choisi souligné, puis la disposition en chiffres : lignes, éléments, largeur, thème et temps de rendu. Une ligne vide le dit, et indique que `a` y ajoute un élément.

La ligne du bas liste les touches pour ce que tu es en train de faire (modifier, déplacer un élément, une vue, une fenêtre de dialogue), avec une astuce ou le dernier message au-dessus ; quand le terminal est étroit, les touches les moins utiles partent en premier et ce pour quoi tu es là reste, avec `⏎` et `échap` (à 60 colonnes, Usage garde `←→ jours · projets · modèles`) ; `tab vues` et `? touches` sont parmi les premières à partir, mais les onglets restent dans l'en-tête et `?` marche toujours. `?` montre toutes les touches d'un coup, groupées, de l'éditeur, de ses vues et de ses options (dans la liste d'ajout, `?` est une lettre de la recherche) ; quand elles ne tiennent pas, `↑` `↓`, Page préc. / suiv., Début et Fin ou la molette les font défiler, et `échap`, `?` ou `q` la ferment ; `w` y montre les [nouveautés](#nouveautés) :

![Toutes les touches (?)](../screenshots/editor-keys.png)

## Touches

| Touche | Action |
| --- | --- |
| `←` `→` `↑` `↓` (ou `h` `j` `k` `l`) | Choisir un élément |
| `⇧` + flèches (ou `H` `J` `K` `L`, ou `m` puis les flèches) | Déplacer l'élément : dans la ligne et entre zones (gauche → centre → droite), ou vers une autre ligne |
| `a` | Ajouter un élément après la sélection (par catégorie ou par nom, voir plus bas) |
| `⏎` | Les options de l'élément, à la place de l'inspecteur |
| `c` / `b` | Faire défiler la couleur du texte / la couleur de fond |
| `y` | Dupliquer l'élément |
| `d` (ou `x`, Suppr) | Supprimer l'élément |
| `n` / `D` | Nouvelle ligne / supprimer la ligne |
| `u` / `U` | Annuler / rétablir (rétablir marche jusqu'au changement suivant) |
| `g` | [Réglages](#réglages) : thème, séparateur, seuils de couleur, largeur, padding, intervalle de rafraîchissement, budgets, alertes, ASCII seulement, langue |
| `v` | Aperçu brut (exactement ce que Claude Code affichera) |
| `w` | Largeur de l'aperçu : l'éditeur, la dernière largeur de Claude Code, 40, 60, 80, 100, 120 colonnes |
| `p` | Basculer entre les données d'exemple et les données de ta vraie session |
| `tab` / maj-`tab` | Vue suivante / précédente : Disposition, Thèmes, Presets, Usage, Réglages |
| `t` | [Thèmes](themes.md#la-vue-thèmes) : le canevas montre chacun sur ta disposition ; `⏎` l'applique (`u` l'annule), `n` en fait un thème à toi, `e` modifie ses couleurs, `d` supprime un des tiens, `P` propose un des tiens à la galerie |
| `o` | [Presets](presets.md) : les tiens, les fournis et la galerie, en aperçu sur le canevas ; `⏎` en charge un, `s` le garde parmi les tiens, `d` supprime un des tiens, `P` propose un des tiens (ou ta disposition) à la galerie |
| `/` | Chercher dans la liste, dans Presets et Thèmes : elle se filtre au fil de la frappe ; échap efface la recherche, puis la ferme |
| `$` | [Usage](usage.md#dans-léditeur) : ce que tes sessions ont dépensé, par jour, projet et modèle ; `g` y règle les budgets |
| `?` | Toutes les touches, groupées |
| `s` | Sauver |
| `S` | Sauver la disposition comme preset nommé |
| `i` | Sauver et installer dans Claude Code |
| `R` | Revenir à la disposition par défaut (il demande d'abord ; `u` l'annule) |
| `q` | Quitter (il demande d'abord s'il y a des changements non sauvés : `s` sauve, `q` non) |

Sauver suffit une fois ccbar installé : Claude Code prend la nouvelle disposition à son prochain rafraîchissement.

La souris marche aussi : clique sur un onglet pour ouvrir sa vue, sur un élément pour le choisir, double-clique dessus pour ses options, glisse-le pour le déplacer, et utilise la molette pour passer de ligne en ligne. Lâché sur un autre élément, il prend sa place ; lâché sur la partie vide d'une ligne, il va dans la zone sous le pointeur (gauche, centre ou droite). Un glisser est un pas à annuler. Dans les options, un clic en choisit une, un clic sur sa valeur la change, un double-clic vaut ⏎, la molette passe de l'une à l'autre, et un clic sur le canevas revient à la ligne (en choisissant ce sur quoi tu as cliqué). Dans les vues Presets et Thèmes, un clic sur une rangée la montre en aperçu, un double-clic la charge ou l'applique, et un clic sur une action sous ses détails l'exécute. Dans Usage, un clic choisit un onglet ou une rangée. Dans Réglages, comme dans les options, un clic choisit un réglage, un clic sur sa valeur la change et un double-clic vaut ⏎ ; un clic sur `w nouveautés` dans le bloc À propos montre les [nouveautés](#nouveautés). Dans la fenêtre d'ajout, un clic choisit une rangée, un double-clic l'ajoute, et un clic à l'extérieur la ferme. Pour sélectionner du texte à la souris comme d'habitude, maintiens Maj (dans la plupart des terminaux), ou désactive la souris avec `CCBAR_MOUSE=0`.

## Vues

Les onglets de l'en-tête sont des vues : `tab` et maj-`tab` passent de l'une à l'autre, `t`, `o`, `$` et `g` en ouvrent une directement, un clic sur un onglet l'ouvre, et `échap` (ou `q`) revient à la disposition.

- **Thèmes** (`t`) : les thèmes fournis, les tiens et ceux de la galerie, chacun avec une rangée de ses couleurs ; le canevas montre celui en surbrillance sur ta disposition, et un panneau sa palette. `⏎` l'applique (un pas à annuler ; un thème de la galerie est d'abord installé), `n` en fait un nouveau thème à toi, `e` modifie ses couleurs ([plus bas](#les-couleurs-dun-thème)), `d` supprime un des tiens, `P` propose un des tiens à la galerie ([plus bas](#partager-dans-la-galerie)), `échap` garde le tien. Plus dans [Couleurs et thèmes](themes.md#la-vue-thèmes).
- **Presets** (`o`) : les tiens, les fournis et la galerie, celui en surbrillance en aperçu sur le canevas avec ta session ; `⏎` le charge (ta disposition va dans autosave), `s` le garde parmi les tiens, `d` supprime un des tiens, `P` propose un des tiens, ou ta disposition, à la galerie ([plus bas](#partager-dans-la-galerie)). Plus dans [Presets](presets.md).
- **Usage** (`$`) : un écran à part entière. Aujourd'hui, cette semaine et ce mois face à tes budgets ; les 28 derniers jours avec une barre chacun et ton budget du jour en pointillé, ou les projets, ou les modèles (`←` `→`) ; `↑` `↓` en choisissent un, et un panneau donne ses détails. `g` règle les budgets. Plus dans [Usage](usage.md#dans-léditeur).
- **Réglages** (`g`) : les réglages de toute la status line, modifiés sur place comme les options d'un élément, le canevas montrant chaque changement. Plus [bas](#réglages).

Dans Presets et Thèmes, `/` cherche dans la liste : elle se filtre au fil de la frappe (les lettres sont alors du texte, `q` compris), `↑` `↓` déplacent toujours, `⏎` charge ou applique, `échap` efface la recherche, puis la ferme.

Les vues partagent leurs touches, pour qu'une touche apprise dans une vue marche dans les autres :

| Touche | Thèmes | Presets | Usage | Réglages |
| --- | --- | --- | --- | --- |
| `↑` `↓` (ou `k` `j`) | Aperçu du thème précédent / suivant | Aperçu du preset précédent / suivant | Choisir un jour, un projet ou un modèle | Le réglage précédent / suivant |
| Page préc. / suiv. | Une page plus haut / plus bas | Une page plus haut / plus bas | Une page plus haut / plus bas | |
| Début / Fin | Le premier / dernier thème | Le premier / dernier preset | La première / dernière rangée | Le premier / dernier réglage |
| `←` `→` | | | Jours, Projets, Modèles | Changer le réglage |
| `⏎` | L'appliquer | Le charger | | Taper une valeur |
| Ses propres touches | `n` un thème à toi depuis celui-ci, `e` modifier ses couleurs, `d` supprimer un des tiens, `P` proposer un des tiens | `s` le garder, `S` sauver ta disposition comme preset, `d` supprimer un des tiens, `P` proposer un des tiens | `g` les budgets | `r` défaut, `tab` / maj-`tab` le groupe suivant / précédent, `f` [ce dossier](#ce-dossier) |
| `/` | Chercher | Chercher | | |
| `tab` / maj-`tab` | La vue suivante / précédente | La vue suivante / précédente | La vue suivante / précédente | (le groupe suivant / précédent) |
| `échap` ou `q` | Retour à la disposition | Retour à la disposition | Retour à la disposition | Retour à la disposition |
| `?` | Toutes les touches | Toutes les touches | Toutes les touches | Toutes les touches |

Pendant qu'une vue montre un preset ou un thème en aperçu, l'en-tête continue d'afficher l'état de ta propre disposition (`◆` son preset, `● non sauvé`), pas celui de l'aperçu.

## Réglages

![La vue Réglages](../screenshots/fr/editor-settings.png)

`g` ouvre les réglages de toute la status line sous le canevas, qui montre chaque changement au moment où tu le fais. Ils sont en groupes : **Apparence** (thème, séparateur, sa couleur et son style, ASCII seulement, la langue : auto suit ta locale, et une nouvelle langue s'applique au prochain lancement de ccbar), **Seuils** (les niveaux jaune et rouge des pourcentages), **Taille** (largeur totale, padding de Claude Code, fréquence de rafraîchissement par Claude Code), **Budgets** (jour, semaine, mois) et **Alertes** (alertes bureau, le niveau de quota qui en envoie une, combien de minutes à l'avance prévenir avant qu'un quota ou le contexte soit plein, à quel rythme, et le niveau après lequel le reset d'un quota en envoie une quand il est de nouveau disponible). **Ce dossier** dit quelle disposition Claude Code affiche dans le dossier où tourne l'éditeur ([plus bas](#ce-dossier)). En dessous, une phrase sur le réglage choisi ; sur un terminal large, un bloc À propos : la version de ccbar (avec `w`, les [nouveautés](#nouveautés)), si Claude Code l'affiche, ton fichier de config, et `ccbar doctor` quand elle ne s'affiche pas.

Les touches sont celles des options (plus bas) : `↑` `↓` choisissent un réglage, Début et Fin le premier et le dernier, `←` `→` le changent, `⏎` tape une valeur, `r` le remet par défaut, `tab` / maj-`tab` passent au groupe suivant / précédent, `w` montre les [nouveautés](#nouveautés), `f` est l'action de Ce dossier, et `échap` (ou `q`) revient en arrière. Tout ce qui est changé dans les réglages est un pas à annuler. Les touches des autres vues (`t`, `o`, `$`) les ouvrent ; dans Réglages, `tab` passe au groupe suivant plutôt qu'à la vue suivante. Les budgets et les alertes sont [dans Usage](usage.md#budgets).

### Ce dossier

Un dossier peut avoir sa propre disposition : un `.ccbar.json` dedans (ou dans un parent), que Claude Code affiche dans les sessions lancées là à la place de ta disposition globale ([config par projet](presets.md#config-par-projet)). L'éditeur tourne dans le dossier de ton shell et trouve ce fichier comme le font la status line et `ccbar project`. **Ce dossier**, dans Réglages, dit quelle disposition s'y applique : `globale`, avec le dossier, ou `dédiée`, avec son fichier.

- **L'utiliser pour ce dossier** (`f`, ou `⏎` sur Disposition) : la disposition que tu modifies, changements non sauvés compris, devient celle du dossier, écrite dans `.ccbar.json` dans le dossier, comme le fait `ccbar project init`. Ta disposition globale reste telle qu'elle a été sauvée, et l'éditeur continue avec le fichier du dossier : `s` sauve là.
- **Revenir à la disposition globale** (`f` à nouveau) : après que tu as répondu `o`, le `.ccbar.json` du dossier s'en va, et l'éditeur revient à ta disposition globale telle que sauvée.

`ccbar` tout court, lancé dans un dossier qui a sa propre disposition, ouvre l'éditeur dessus, comme le fait `ccbar edit`, et le dit : l'en-tête affiche `◆ dossier my-app`, sauver écrit le fichier du dossier, et le canevas montre ce que Claude Code y affiche. Les réglages qui sont à toi quelle que soit la disposition (budgets, alertes, ASCII seulement, langue) vont toujours dans ta config. Quand le fichier du dossier a des commandes que tu n'as pas approuvées (`ccbar trust`), ou une erreur, l'éditeur ouvre ta disposition globale à la place, avec `◆ globale` dans l'en-tête et un message qui dit pourquoi.

## Les couleurs d'un thème

`e` dans Thèmes ouvre les couleurs du thème en surbrillance sous le canevas, qui montre le thème au fil de tes changements (un thème fourni ou de la galerie : d'abord une copie à toi, pour laquelle il demande un nom). Elles marchent comme les réglages : les couleurs en trois groupes (Base, Couleurs, Accents), chacune avec un échantillon, son code hex et `de` sa base tant qu'elle est celle de la base ; `↑` `↓` en choisissent une (Début et Fin : la première et la dernière), `tab` passe au groupe suivant, `←` `→` l'assombrissent ou l'éclaircissent, `⏎` tape un code hex, `r` reprend celle de la base, `s` sauve, et `échap` revient à la liste, en demandant d'abord s'il y a des couleurs non sauvées (`s` sauver, `d` abandonner, `échap` continuer). Sauver garde la base et les couleurs qui en diffèrent ; `⏎` dans la liste applique le thème. Plus dans [Couleurs et thèmes](themes.md#modifier-les-couleurs-dun-thème).

## Partager dans la galerie

![Proposer un preset à la galerie](../screenshots/editor-share.png)

`P` propose ce qui est en surbrillance à la [galerie](presets.md#la-galerie-et-le-partage), comme le fait `ccbar share` : dans Presets, un de tes presets, ou ta disposition telle qu'elle est (la rangée `+ sauver la disposition actuelle sous…`) ; dans Thèmes, un de tes thèmes. Un preset ou un thème fourni est déjà livré avec ccbar : garde-en d'abord une copie à toi (`s` dans Presets, `n` dans Thèmes), puis partage celle-ci. Une fenêtre s'ouvre sous le canevas, qui continue de montrer ce que tu partages :

- **Nom** : le nom qu'il aura dans la galerie, prérempli avec le tien ; des lettres, des chiffres, `.`, `-` et `_`. Les noms de la galerie sont vérifiés en arrière-plan, donc tu peux taper pendant ce temps : un nom qu'elle a déjà est refusé. Hors ligne, elle dit qu'elle n'a pas pu les vérifier, et tu peux partager quand même (le bot de la galerie revérifie).
- **Description** : une ligne, 100 caractères au plus, sans `<` `>` `` ` `` `[` `]`.
- Ce qui bloque, s'il y a quelque chose (un élément `cmd`, une option que ccbar ne connaît pas, une couleur qu'il ne sait pas lire…) : une liste avec des ✗, et rien à taper tant que tu ne l'as pas changé.

`↑` `↓` (ou `tab`) passent d'un champ à l'autre, `⏎` passe à la description, puis partage, `ctrl-u` efface un champ, et `échap` annule. Partager ouvre une issue GitHub préremplie dans ton navigateur, et affiche son lien, à copier dans un navigateur quand aucun ne s'ouvre (en SSH). Rien n'est public tant que tu n'as pas cliqué sur Submit sur GitHub. Quand le lien serait trop long (ou trop long à copier depuis l'écran), la disposition va dans `~/.config/ccbar/share-NOM.json`, à coller dans l'issue : la fenêtre dit où. Quand même le lien sans elle ne tient pas dans la fenêtre (une longue description dans un petit terminal), le lien entier va à la place dans `~/.config/ccbar/share-NOM.url`, et la fenêtre montre ce fichier : elle ne montre jamais un lien coupé. Seuls la disposition et son apparence sont partagées, ni ton thème, ni tes budgets, ni tes alertes ; pour un thème, seulement ses couleurs.

## Options

Chaque élément a une couleur, un fond, un style (normal, atténué, gras), un préfixe, un cadre, des marges gauche et droite, un lien avec l'élément précédent (le séparateur global, une espace, ou rien), et un ordre de masquage pour les terminaux étroits. Beaucoup ont aussi leurs propres options : largeur et style de barre, les morceaux à afficher (barre, pourcentage, heure de reset, temps restant), format de date, motif et titre du trait…

`⏎` (ou un double-clic sur l'élément) les ouvre à la place de l'inspecteur, si bien que le canevas reste en vue et montre chaque changement au moment où tu le fais. Elles sont groupées : Apparence (couleur, fond, style, cadre), Texte (le préfixe), les options propres à l'élément sous son nom, Espacement (marges, lien avec l'élément précédent) et Visibilité (masquer si étroit, afficher seulement si). Les groupes sont en colonnes, moins nombreuses sur un terminal étroit, et défilent quand ils ne tiennent pas. En dessous, les couleurs parmi lesquelles choisir et une phrase sur l'option choisie.

| Touche | Dans les options |
| --- | --- |
| `↑` `↓` | L'option précédente / suivante (depuis la dernière, `↓` revient à la première) |
| Début / Fin | La première / dernière option |
| `←` `→` | Changer sa valeur |
| `⏎` | Taper une valeur (une couleur par son nom ou en `#rrggbb`, un nombre, un texte, une condition) |
| `r` | Revenir à sa valeur par défaut |
| `tab` / maj-`tab` | La première option du groupe suivant / précédent |
| `échap` | Retour à la ligne ; `u` annule alors tout ce qui a été changé dans les options |
| `?` | Toutes les touches |

![Les options d'un élément](../screenshots/editor-options.png)

Astuce : duplique un élément (`y`) et affiche des morceaux différents sur chaque copie, par ex. la barre d'un quota à gauche et son heure de reset à droite.

## Ajouter des éléments

![Ajouter un élément](../screenshots/editor-add.png)

`a` ouvre la liste des éléments sous le canevas, qui reste en vue : un curseur `▌` marque où va le nouvel élément, juste après celui choisi (au début d'une ligne vide), et le titre le dit aussi.

- Les éléments sont en six catégories : Modèle et session, Contexte et tokens, Coût et temps, Projet et git, Limites, Texte et décor. `←→` change de catégorie, `↑↓` choisit un élément, Début et Fin le premier et le dernier.
- Tape pour chercher parmi tous les éléments, par nom ou par description : les catégories comptent alors les résultats, et la liste les montre tous ; `←→` saute à la catégorie suivante qui en a. Retour arrière modifie la recherche.
- Le côté droit montre l'élément choisi : ce que c'est, son aperçu avec les données actuelles, la ligne avec lui en place (en surbrillance), ses options et, quand il ne s'affiche que dans certaines sessions, ce qu'il requiert (un dépôt git, une pull request ouverte, un abonnement claude.ai…).
- `⏎` l'ajoute (`u` l'annule), `échap` annule. À la souris, un clic choisit une catégorie ou un élément, un double-clic l'ajoute.

Dans un terminal de moins de 100 colonnes, la catégorie est une ligne au-dessus de la liste (`◂ Coût et temps 7 ▸`, un clic sur les flèches la change) au lieu d'une colonne. La [référence des éléments](elements.md) dit ce que chaque élément affiche et ses options ; `ccbar modules` les liste dans le terminal.

## Afficher à partir d'une valeur

Les éléments qui ont une valeur (quotas, budget, contexte, cache de prompt, coût, coût horaire, durée, durée API, tokens, lignes) ont une option **Afficher dès** : l'élément reste masqué tant que sa valeur n'atteint pas le seuil, et son séparateur part avec lui. `0`, la valeur par défaut, l'affiche toujours. Les décimales marchent (`0.5`).

| Élément | Unité |
|---|---|
| quota 5h / semaine, budget, contexte, cache de prompt | % |
| coût, dépensé · coût horaire | $ · $/h |
| durée, durée API | minutes |
| tokens · lignes | milliers de tokens · lignes ajoutées + supprimées |

Par exemple, le quota semaine à partir de 50 %, le coût à partir de 5 $, le coût horaire à partir de 10 $/h. Sur le canevas de l'éditeur, un élément masqué reste visible avec sa condition, par ex. `‹Quota semaine ≥ 50 %›`.

## Afficher seulement si

Chaque élément a une option **Seulement si** : il n'apparaît que quand la session correspond.

| Condition | Affiche l'élément |
|---|---|
| `branch=main` | sur la branche `main` |
| `branch=main\|master` | sur l'une ou l'autre (`\|` sépare les possibilités) |
| `branch!=main` | partout sauf sur `main` |
| `model=*opus*` | avec un modèle Opus (nom ou id) |
| `dir=~/work/*` · `dir=api` | dans un dossier, par chemin ou par nom |
| `project=ccbar` | dans les sessions lancées dans ce dossier de projet |
| `worktree` · `!agent` | quand il y a un worktree · quand il n'y a pas d'agent |
| `branch=main, model=*opus*` | quand les deux sont vrais |

Champs : `model`, `branch`, `dir`, `project`, `effort`, `agent`, `style` (style de sortie), `vim`, `worktree`, `session`. Les valeurs sont des motifs glob (`*`, `?`), sans distinction de casse. Deux copies d'un élément avec des conditions opposées lui donnent une couleur par cas, par ex. la branche en rouge sur `main` et en vert ailleurs. Sur le canevas, un élément masqué affiche sa condition (`‹Agent · si branch=dev›`) ; une condition que ccbar ne sait pas lire ne masque rien, et `ccbar doctor` la signale.

## Seuils de couleur par élément

Les pourcentages passent en jaune à 50 % et en rouge à 80 % (les réglages, `g`). Tout élément qui a une valeur peut avoir ses propres **Jaune dès** et **Rouge dès**, dans son unité : le coût en rouge dès 10 $, le coût horaire en jaune dès 5 $/h, le quota semaine en jaune dès 30 % pendant que le contexte garde 50 %. L'élément est alors vert, jaune ou rouge selon sa valeur, quelle que soit sa couleur. Sur les pourcentages, `0` garde le seuil global ; ailleurs, `0` veut dire pas de palier. Le cache de prompt (où plus, c'est mieux) et les lignes +/- (déjà en vert et en rouge) n'en ont pas.

## Terminaux étroits

Quand Claude Code tourne dans un panneau étroit, il couperait à droite une rangée trop large, la zone de droite (ou le bord d'un cadre) en premier : ccbar fait plutôt tenir chaque rangée dans la largeur. Donne aux éléments un niveau **Masquer si étroit** pour choisir ce qui part : `0` (par défaut) ne masque jamais, `1` est masqué en premier, puis `2`, et ainsi de suite. Quand une rangée est trop large, ccbar commence par rétrécir ses barres (quotas, contexte, budget ; les plus larges d'abord, jusqu'à 5 colonnes). Si ça ne suffit pas, il masque les éléments de niveau 1 de la rangée, puis ceux de niveau 2, jusqu'à ce qu'elle tienne ; les barres et les traits récupèrent la place ainsi libérée. Quand il n'y a plus rien à masquer, les éléments prennent des formes plus courtes, une étape à la fois en partant de la droite de la rangée : un quota perd son temps restant (son heure de reset dit la même chose), puis sa prévision, son heure de reset et sa barre ; le contexte sa prévision, ses tokens et sa barre. Puis, de la même façon, les éléments prennent des formes compactes qui se lisent encore : le modèle `Opus 5.5` devient `Op5.5`, `O5.5`, puis `O5` (les premières lettres de sa famille et sa version, pour tous les modèles), l'effort `élevé` devient `élev`, une durée `25m20s` devient `25m`, des tokens `152.3k` deviennent `152k`, `PR #42` devient `#42`, une branche `feat/narrow-forms` devient `narrow-forms`, la version `v2.1.300` devient `2.1.300`, et ainsi de suite (celles de chaque élément sont dans la [référence des éléments](elements.md#terminaux-étroits)). En dernier recours, les éléments sont coupés avec `…`, les plus larges d'abord : les noms et les mots d'abord (un dossier, une branche ou un dépôt en son milieu, `narr…orms`, un préfixe avant la valeur qu'il nomme, `ses… $1.84`), les nombres seulement si ça ne suffit pas (un nombre coupé se lit comme un autre), les textes fixes en dernier, et jamais les séparateurs, les traits ni les ornements. Une rangée n'est donc jamais plus large que la largeur, et un cadre reste fermé : les presets fournis tiennent dès 25 colonnes, dans toutes les langues. Les barres qui ont la même largeur en taille normale gardent la même largeur en rétrécissant, si bien que des barres empilées (5h au-dessus de 7j) restent alignées. Les presets fournis s'en servent déjà, par ex. `minimal` :

```
90 colonnes │Opus 5.5  my-app main                                   ▰▰▱▱▱ 42%  5h ▰▰▰▰▰▱▱▱  63%  $1.84
40 colonnes │Opus 5.5     ▰▰▱▱▱ 42%  5h ▰▰▰▰▰▱▱▱  63%
```

L'éditeur garde chaque élément sur son canevas pour que tu puisses le choisir. Appuie sur `w` pour un aperçu à une autre largeur : la largeur de Claude Code (retenue de son dernier rendu), puis 40, 60, 80, 100 et 120 colonnes. Le canevas fait alors le rendu exactement comme Claude Code, barres rétrécies et éléments masqués, et liste ce qui est masqué ; un élément choisi qui est masqué le dit.

![Aperçu à 40 colonnes](../screenshots/editor-width.png)

## Premier lancement

La première fois, avant qu'il y ait une config, `ccbar` s'ouvre sur trois étapes, montrées dans une barre d'étapes en haut (`✓ Disposition framed ── 2 Couleurs ── 3 Claude Code` : les étapes faites en vert avec ce que tu as choisi, celle en cours en surbrillance). La status line est dessinée en dessous au fur et à mesure, et montre la rangée où tu es :

1. **Disposition** : une disposition de départ, parmi les presets fournis ou la galerie en ligne (`↓ plus dans la galerie…` télécharge sa liste).
2. **Couleurs** : un thème, chacun avec une rangée de ses couleurs, ou `aucun` pour les couleurs de ton terminal. Seule la status line change de couleur : le terminal et Claude Code gardent les leurs.
3. **Claude Code** : l'afficher dans Claude Code maintenant (`ccbar install`, qui règle le `statusLine` de `~/.claude/settings.json` et garde celui que tu avais pour `ccbar uninstall`), ou pas maintenant (`i` l'installe plus tard, depuis l'éditeur).

| Touche | Action |
| --- | --- |
| `↑` `↓` | Regarder une rangée : la status line au-dessus la montre |
| `⏎` | La choisir et passer à l'étape suivante |
| `←` | Revenir d'une étape, en gardant ce que tu as choisi (ou clique sur une étape faite dans la barre d'étapes) |
| `échap` | Passer cette étape : la disposition ou les couleurs restent telles quelles, et à l'étape 3 cela veut dire pas maintenant |
| `q` | Tout passer et ouvrir l'éditeur |

La souris marche aussi : un clic choisit une rangée, un double-clic la valide, la molette fait défiler. Quoi que tu fasses, ta config est écrite à la fin, donc cet écran ne s'affiche qu'une fois, et tout se change ensuite dans l'éditeur.

![Le premier lancement : choisir les couleurs](../screenshots/fr/welcome.png)

## Nouveautés

![Les nouveautés après une mise à jour](../screenshots/editor-whats-new.png)

Après une mise à jour (`ccbar update`, une mise à jour du paquet ou un nouveau `ccbar.py`), l'éditeur s'ouvre sur un écran **Les nouveautés de ccbar X** : quelques lignes sur chaque version depuis la dernière que tu as vue, la plus récente en premier. `↑` `↓`, Page préc. / suiv., Début, Fin et la molette le font défiler quand il ne tient pas ; n'importe quelle autre touche, ou un clic, le ferme, et il ne s'affiche plus pour cette version. `w` dans Réglages (le bloc À propos) et dans la liste des touches (`?`) le remontre, avec les dernières versions.

Il ne s'affiche pas au tout premier lancement (l'écran de bienvenue le fait), ni quand ccbar tourne sans terminal. ccbar retient la dernière version que tu as vue dans `~/.config/ccbar/state.json`, à part de ta config ; si tu utilisais ccbar avant qu'il garde ce fichier (2.2 et avant), tu ne vois que les nouveautés de la 2.3. `ccbar update` affiche aussi les lignes de la nouvelle version, puis te rappelle de lancer `ccbar`.

Les couleurs et les thèmes ont [leur propre page](themes.md).
