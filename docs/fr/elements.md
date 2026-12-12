<!-- translated from docs/elements.md: source 1a6811dc64f6 -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../elements.md)

# Éléments

Appuie sur `a` dans l'[éditeur](editor.md) pour en ajouter un ; `ccbar modules` les liste dans le terminal. Chaque élément a aussi les [conditions d'affichage et les seuils](editor.md#afficher-à-partir-dune-valeur) de l'éditeur, et les éléments de dépense sont expliqués dans [Usage, budgets et alertes](usage.md).

Les quotas 5h et semaine peuvent afficher une **prévision** au rythme actuel (l'usage jusqu'ici ÷ le temps écoulé dans la fenêtre) : `⚠ plein 16:40` en rouge quand ce rythme atteint la limite avant le reset, sinon `→ 54%`, l'usage attendu au reset. Il n'y a pas de prévision dans les premiers 10 % d'une fenêtre, où le rythme ne veut pas dire grand-chose.

Ce rythme est celui de toute la fenêtre : après un début calme, un emballement soudain se voit tard. L'option **Rythme** (`pace`) le choisit : `window` (par défaut, comme ci-dessus), `recent` (le rythme des 30 dernières minutes pour le quota 5h, des 3 dernières heures pour celui de la semaine, d'après les points que l'[historique d'usage](usage.md#tendances) garde pour la session, comme s'il continuait), ou `sooner` (celui des deux qui est plein le plus tôt ; si aucun ne l'est, le plus haut au reset). Le rythme récent demande 3 points sur 10 minutes (5h) ou une heure (semaine) de la fenêtre en cours, et ne dit rien tant que le quota ne monte pas : `recent` n'affiche alors pas de prévision, `sooner` celle de la fenêtre. Les [alertes bureau](usage.md#alertes-bureau) qui préviennent à l'avance ont le même choix.

L'élément Statut git affiche `●3 ↑1 ↓2 ⚑1` : les fichiers modifiés (indexés, non indexés ou non suivis), les commits d'avance et de retard sur la branche amont, et les entrées du stash. Chaque partie peut être désactivée, et rien ne s'affiche quand l'arbre est propre et synchronisé. Il lance `git status` au plus toutes les 2 secondes, sans prendre le verrou d'index de git ; quand il est affiché, l'élément Branche git lit la branche dans cette même commande.

Les quotas et la dépense n'apparaissent que pour les abonnés claude.ai (ou derrière une gateway avec une limite de dépense), après la première réponse d'une session. L'élément `cmd` lance sa commande avec le JSON de la session sur stdin et affiche la première ligne qu'elle écrit, donc tu peux afficher n'importe quoi.

Les tableaux ci-dessous sont écrits à partir du code de ccbar par `python3 tools/docs.py`, avec les noms et les libellés que l'éditeur affiche en français : les noms d'options sont les clés du [fichier de config](commands.md#configuration), et l'éditeur affiche le libellé à côté. La config d'un élément n'a besoin que des options qui diffèrent des valeurs par défaut.

<!-- generated: elements -->
| Élément | Nom | Affiche |
| --- | --- | --- |
| [`model`](#model) | Modèle | Nom du modèle (Opus 5.5…) |
| [`effort`](#effort) | Effort | Niveau d'effort (bas → max) |
| [`thinking`](#thinking) | Réflexion | Affiché si la réflexion étendue est active |
| [`fast`](#fast) | Mode rapide | Affiché si le mode rapide est actif |
| [`output_style`](#output_style) | Style de sortie | Style de sortie actif (masqué si default) |
| [`session`](#session) | Nom de session | Nom donné par /rename, sinon titre auto |
| [`agent`](#agent) | Agent | Agent actif (--agent) |
| [`vim`](#vim) | Mode vim | NORMAL / INSERT / VISUAL |
| [`update`](#update) | Mise à jour | Un ccbar plus récent existe (vérifié une fois par jour) |
| [`version`](#version) | Version | Version de Claude Code |
| [`context`](#context) | Contexte | Remplissage de la fenêtre de contexte |
| [`over200k`](#over200k) | Alerte 200k | Affiché si le contexte dépasse 200k tokens |
| [`tokens`](#tokens) | Tokens ent./sort. | Tokens consommés sur la session |
| [`cache`](#cache) | Cache de prompt | Chaud/froid, hit ratio, expiration |
| [`cost`](#cost) | Coût | Coût estimé de la session |
| [`burn`](#burn) | Coût horaire | Coût de la session par heure ($/h) |
| [`spent`](#spent) | Dépensé | Toutes les sessions, ce projet ou ce modèle : aujourd'hui, la semaine, 7 jours ou le mois |
| [`trend`](#trend) | Tendance | Mini-graphe ▁▂▅▇ du contexte, du coût horaire ou d'un quota sur la session |
| [`duration`](#duration) | Durée | Durée de la session |
| [`api_duration`](#api_duration) | Durée API | Temps passé à attendre l'API |
| [`lines`](#lines) | Lignes +/- | Lignes ajoutées / supprimées |
| [`dir`](#dir) | Dossier | Dossier courant |
| [`branch`](#branch) | Branche git | Branche git courante |
| [`git_status`](#git_status) | Statut git | Fichiers modifiés ●, avance ↑ / retard ↓, stash ⚑ |
| [`repo`](#repo) | Dépôt | owner/nom du dépôt (remote origin) |
| [`worktree`](#worktree) | Worktree | Worktree de la session |
| [`pr`](#pr) | PR | PR ouverte + état de review (cliquable) |
| [`quota_5h`](#quota_5h) | Quota 5h | Usage de la fenêtre de 5h + reset |
| [`quota_7d`](#quota_7d) | Quota semaine | Usage hebdomadaire + reset |
| [`spend`](#spend) | Budget | Dépense vs limite (gateway Claude apps) |
| [`clock`](#clock) | Heure | Heure actuelle |
| [`text`](#text) | Texte libre | Un texte fixe de ton choix |
| [`cmd`](#cmd) | Commande | Sortie d'une commande shell (reçoit le JSON sur stdin) |
| [`spacer`](#spacer) | Espace | Un blanc de la largeur voulue |
| [`newline`](#newline) | Saut de ligne | Coupe la ligne ici · seul ou doublé : ligne vide |
| [`rule`](#rule) | Trait | Ligne horizontale ─── qui remplit la largeur, titre possible |
| [`sep`](#sep) | Séparateur | Un séparateur à placer à la main : │ ┃ · • / ❯ »… |
| [`deco`](#deco) | Ornement | Un symbole décoratif : ✻ ✦ ◆ ● ▸ ★ ░▒▓… |

### Les options de tous les éléments

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `color` | Couleur | un nom de couleur, `auto` ou `#rrggbb` | `default` |
| `bg` | Fond | un nom de couleur ou `#rrggbb` | `default` |
| `style` | Style | au choix : `normal`, `dim`, `bold` | `normal` |
| `label` | Préfixe | du texte | vide |
| `wrap` | Encadrer | au choix : `none`, `[ ]`, `( )`, `⟨ ⟩`, `{ }`, `« »`, `‹ ›`, `▕ ▏`, `│ │`, `⌈ ⌋`, `╭ ╯` | `none` |
| `join` | Lien avec l'élément précédent | au choix : `sep`, `space`, `none` | `sep` |
| `pad_left` | Marge à gauche (espaces) | un nombre entier | `0` |
| `pad_right` | Marge à droite (espaces) | un nombre entier | `0` |
| `hide` | Ordre de masquage si étroit | un nombre entier | `0` |
| `when` | Afficher seulement si (branch=main, model=\*opus\*…) | du texte | vide |

### model

**Modèle** : Nom du modèle (Opus 5.5…).

Ses valeurs par défaut : `color` `cyan`.

### effort

**Effort** : Niveau d'effort (bas → max).

Ses valeurs par défaut : `style` `dim`, `join` `space`.

### thinking

**Réflexion** : Affiché si la réflexion étendue est active.

Ses valeurs par défaut : `color` `purple`.

### fast

**Mode rapide** : Affiché si le mode rapide est actif.

Ses valeurs par défaut : `color` `gold`.

### output_style

**Style de sortie** : Style de sortie actif (masqué si default).

Ses valeurs par défaut : `style` `dim`.

### session

**Nom de session** : Nom donné par /rename, sinon titre auto.

Ses valeurs par défaut : `color` `white`.

### agent

**Agent** : Agent actif (--agent).

Ses valeurs par défaut : `color` `pink`.

### vim

**Mode vim** : NORMAL / INSERT / VISUAL.

Ses valeurs par défaut : `color` `auto`.

### update

**Mise à jour** : Un ccbar plus récent existe (vérifié une fois par jour).

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `how` | Afficher la commande (ccbar update) | oui / non | non |

Ses valeurs par défaut : `color` `claude`.

### version

**Version** : Version de Claude Code.

Ses valeurs par défaut : `style` `dim`.

### context

**Contexte** : Remplissage de la fenêtre de contexte.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `5` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `pct` | Afficher le % | oui / non | oui |
| `show_tokens` | Afficher les tokens | oui / non | oui |
| `forecast` | Prévision au rythme actuel | oui / non | non |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`.

### over200k

**Alerte 200k** : Affiché si le contexte dépasse 200k tokens.

Ses valeurs par défaut : `color` `red`, `style` `bold`.

### tokens

**Tokens ent./sort.** : Tokens consommés sur la session.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `blue`.

### cache

**Cache de prompt** : Chaud/froid, hit ratio, expiration.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`.

### cost

**Coût** : Coût estimé de la session.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `yellow`.

### burn

**Coût horaire** : Coût de la session par heure ($/h).

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `yellow`, `style` `dim`.

### spent

**Dépensé** : Toutes les sessions, ce projet ou ce modèle : aujourd'hui, la semaine, 7 jours ou le mois.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `period` | Période | au choix : `today`, `week`, `7d`, `month` | `today` |
| `scope` | Sessions | au choix : `all`, `project`, `model` | `all` |
| `period_name` | Afficher la période | oui / non | oui |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `10` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `blocks` |
| `pct` | Afficher le % | oui / non | oui |
| `forecast` | Prévision au rythme actuel | oui / non | non |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`.

### trend

**Tendance** : Mini-graphe ▁▂▅▇ du contexte, du coût horaire ou d'un quota sur la session.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `metric` | Valeur | au choix : `context`, `burn`, `quota_5h`, `quota_7d` | `context` |
| `points` | Points (caractères) | un nombre entier | `12` |
| `show_name` | Afficher le nom | oui / non | oui |
| `show_value` | Afficher la valeur actuelle | oui / non | non |

Ses valeurs par défaut : `color` `auto`.

### duration

**Durée** : Durée de la session.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `style` `dim`.

### api_duration

**Durée API** : Temps passé à attendre l'API.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `style` `dim`.

### lines

**Lignes +/-** : Lignes ajoutées / supprimées.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |

### dir

**Dossier** : Dossier courant.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `full` | Chemin complet | oui / non | vide |

Ses valeurs par défaut : `color` `magenta`.

### branch

**Branche git** : Branche git courante.

Ses valeurs par défaut : `color` `green`, `join` `space`.

### git_status

**Statut git** : Fichiers modifiés ●, avance ↑ / retard ↓, stash ⚑.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `changes` | Fichiers modifiés ● | oui / non | oui |
| `sync` | Avance ↑ / retard ↓ | oui / non | oui |
| `stash` | Stash ⚑ | oui / non | oui |

Ses valeurs par défaut : `join` `space`.

### repo

**Dépôt** : owner/nom du dépôt (remote origin).

Ses valeurs par défaut : `style` `dim`.

### worktree

**Worktree** : Worktree de la session.

Ses valeurs par défaut : `color` `teal`.

### pr

**PR** : PR ouverte + état de review (cliquable).

Ses valeurs par défaut : `color` `blue`.

### quota_5h

**Quota 5h** : Usage de la fenêtre de 5h + reset.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `20` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `blocks` |
| `pct` | Afficher le % | oui / non | oui |
| `reset` | Heure de reset | oui / non | oui |
| `remaining` | Temps restant | oui / non | oui |
| `forecast` | Prévision au rythme actuel | oui / non | non |
| `pace` | Rythme de la prévision | au choix : `window`, `recent`, `sooner` | `window` |
| `format` | Format de date (strftime, vide = auto) | du texte | vide |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`, `label` `5h`.

### quota_7d

**Quota semaine** : Usage hebdomadaire + reset.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `20` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `blocks` |
| `pct` | Afficher le % | oui / non | oui |
| `reset` | Heure de reset | oui / non | oui |
| `remaining` | Temps restant | oui / non | oui |
| `forecast` | Prévision au rythme actuel | oui / non | non |
| `pace` | Rythme de la prévision | au choix : `window`, `recent`, `sooner` | `window` |
| `format` | Format de date (strftime, vide = auto) | du texte | vide |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`, `label` `7j`.

### spend

**Budget** : Dépense vs limite (gateway Claude apps).

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `20` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `blocks` |
| `pct` | Afficher le % | oui / non | oui |
| `reset` | Heure de reset | oui / non | oui |
| `remaining` | Temps restant | oui / non | non |
| `format` | Format de date (strftime, vide = auto) | du texte | vide |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`, `label` `budget`.

### clock

**Heure** : Heure actuelle.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `format` | Format de date (strftime, vide = auto) | du texte | `%H:%M` |

Ses valeurs par défaut : `style` `dim`.

### text

**Texte libre** : Un texte fixe de ton choix.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `text` | Texte | du texte | `✻` |

Ses valeurs par défaut : `color` `claude`.

### cmd

**Commande** : Sortie d'une commande shell (reçoit le JSON sur stdin).

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `command` | Commande shell | du texte | `date +%A` |

### spacer

**Espace** : Un blanc de la largeur voulue.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `4` |

Ses valeurs par défaut : `join` `none`.

### newline

**Saut de ligne** : Coupe la ligne ici · seul ou doublé : ligne vide.

Ses valeurs par défaut : `join` `space`.

### rule

**Trait** : Ligne horizontale ─── qui remplit la largeur, titre possible.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `char` | Motif du trait | au choix : `thin`, `thick`, `double`, `dotted`, `dashed`, `dots`, `bullets`, `hyphen`, `equals`, `wave`, `block`, `shade` | `thin` |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `0` |
| `title` | Titre dans le trait | du texte | vide |
| `title_pos` | Position du titre | au choix : `left`, `center`, `right` | `left` |
| `title_color` | Couleur du titre | un nom de couleur, `auto` ou `#rrggbb` | `default` |

Ses valeurs par défaut : `color` `gray`.

### sep

**Séparateur** : Un séparateur à placer à la main : │ ┃ · • / ❯ »….

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `symbol` | Symbole (←→ choisir · ⏎ taper) | au choix, ou tout texte : `✻`, `✦`, `✧`, `◆`, `◇`, `●`, `○`, `■`, `□`, `▶`, `▸`, `❯`, `➜`, `★`, `☆`, `❖`, `⟡`, `∙`, `⋯`, `▌`, `▐`, `░`, `▒`, `▓`, `█`, `╱`, `╲`, `⣿` | `│` |
| `spaces` | Espaces autour | oui / non | oui |

Ses valeurs par défaut : `color` `gray`.

### deco

**Ornement** : Un symbole décoratif : ✻ ✦ ◆ ● ▸ ★ ░▒▓….

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `symbol` | Symbole (←→ choisir · ⏎ taper) | au choix, ou tout texte : `✻`, `✦`, `✧`, `◆`, `◇`, `●`, `○`, `■`, `□`, `▶`, `▸`, `❯`, `➜`, `★`, `☆`, `❖`, `⟡`, `∙`, `⋯`, `▌`, `▐`, `░`, `▒`, `▓`, `█`, `╱`, `╲`, `⣿` | `✻` |
| `count` | Répétitions | un nombre entier | `1` |

Ses valeurs par défaut : `color` `claude`.
<!-- end generated -->
