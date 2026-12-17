<!-- translated from docs/elements.md: source 70a6800f7370 -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../elements.md)

# Éléments

Appuie sur `a` dans l'[éditeur](editor.md) pour en ajouter un ; `ccbar modules` les liste dans le terminal. Chaque élément a aussi les [conditions d'affichage et les seuils](editor.md#afficher-à-partir-dune-valeur) de l'éditeur, et les éléments de dépense sont expliqués dans [Usage, budgets et alertes](usage.md).

Les quotas 5h et semaine peuvent afficher une **prévision** au rythme actuel (l'usage jusqu'ici ÷ le temps écoulé dans la fenêtre) : `⚠ plein 16:40` en rouge quand ce rythme atteint la limite avant le reset, sinon `→ 54%`, l'usage attendu au reset. Il n'y a pas de prévision dans les premiers 10 % d'une fenêtre, où le rythme ne veut pas dire grand-chose.

Ce rythme est celui de toute la fenêtre : après un début calme, un emballement soudain se voit tard. L'option **Rythme** (`pace`) le choisit : `window` (par défaut, comme ci-dessus), `recent` (le rythme des 30 dernières minutes pour le quota 5h, des 3 dernières heures pour celui de la semaine, d'après les points que l'[historique d'usage](usage.md#tendances) garde pour la session, comme s'il continuait), ou `sooner` (celui des deux qui est plein le plus tôt ; si aucun ne l'est, le plus haut au reset). Le rythme récent demande 3 points sur 10 minutes (5h) ou une heure (semaine) de la fenêtre en cours, et ne dit rien tant que le quota ne monte pas : `recent` n'affiche alors pas de prévision, `sooner` celle de la fenêtre. Les [alertes bureau](usage.md#alertes-bureau) qui préviennent à l'avance ont le même choix.

L'élément Statut git affiche `●3 ↑1 ↓2 ⚑1` : les fichiers modifiés (indexés, non indexés ou non suivis), les commits d'avance et de retard sur la branche amont, et les entrées du stash. Chaque partie peut être désactivée, et rien ne s'affiche quand l'arbre est propre et synchronisé. Il lance un seul `git status` par rafraîchissement (et une seconde commande pour compter le stash, quand il y en a un, avec un git antérieur à 2.35), sans prendre le verrou d'index de git, et aucun hors d'un dépôt git ; quand il est affiché, l'élément Branche git lit la branche dans cette même commande. Seul, l'élément Branche git ne lance git que quand la branche a pu changer : ccbar garde la branche que git a donnée pour chaque dossier dans `~/.config/ccbar/git-branches.json`, avec la date du fichier `HEAD` du dépôt, et redemande quand un checkout le change (un `HEAD` détaché est redemandé à chaque fois).

Une partie de ce qu'envoie Claude Code ne s'affiche que si tu le demandes. L'élément Dossier peut afficher son chemin depuis le dossier du projet, celui où Claude Code a démarré, avec **Chemin depuis le dossier du projet** (`from_project`) : `my-app/src/api` une fois qu'une commande est allée dans `src/api`, et le dossier comme d'habitude hors du projet. L'élément Dossiers ajoutés compte les dossiers ajoutés par `/add-dir` ou `--add-dir` (`+2 dossiers`), ou les nomme (`+shared-lib +docs`), et n'affiche rien quand il n'y en a pas. L'élément Worktree affiche le worktree d'une session worktree, et sinon le worktree git où est le dossier, créé par `git worktree add` : désactive **Tout worktree git** (`linked`) pour celui de la session seulement. Le cache de prompt peut ajouter combien de requêtes l'ont raté (`2 ratés`, `✗2` quand la ligne est étroite) : des requêtes qui ont retraité ce que le cache avait déjà, ce qui coûte plus. Derrière une gateway avec une limite de dépense, l'élément Budget peut afficher les dollars (`$60/$500`) avec **Montant en dollars** (`amount`) ; Claude Code les envoie environ toutes les cinq minutes, après le pourcentage, donc ils peuvent apparaître un peu plus tard. L'élément Dépôt est un lien vers la page du dépôt, dans les terminaux qui ouvrent les liens.

**Ce que fait Claude** vient du transcript de la session, le fichier dont Claude Code envoie le chemin (`transcript_path`), que ccbar lit quelques nouvelles lignes à la fois : il garde jusqu'où il a lu chaque transcript dans `~/.config/ccbar/transcripts.json`, si bien qu'un rendu ne lit que ce qui a été écrit depuis le précédent, même quand le transcript pèse des dizaines de mégaoctets. L'élément Tâches affiche la liste de tâches de Claude (celle qu'il tient avec ses outils de todo ou de tâches) : `✓ 3/7 Running the tests`, les tâches faites sur le total, puis celle en cours (**Tâche en cours**, `current`), avec une barre si tu lui donnes une largeur ; il se masque une fois toutes les tâches finies, sauf avec **Garder une fois tout fini** (`done`). L'élément Activité affiche l'outil que Claude utilise, `▸ Edit render.py` (ce sur quoi il travaille : un fichier, la première ligne d'une commande, le motif d'une recherche, un site), le dernier sans `▸` entre deux outils, et rien une fois son tour fini ; **Nombre d'appels** (`calls`) ajoute combien d'outils il a appelés dans la session. L'élément Sous-agents compte les sous-agents au travail (`◇ 2 agents`), ceux qui tournent en arrière-plan aussi, jusqu'à leur avis de fin, ou dit ce que fait chacun (**Ce que fait chacun**, `descriptions`). L'élément Compactions compte les fois où le contexte a été compacté dans la session (`⟲ 1 compaction`), et depuis quand avec **Temps depuis la dernière** (`since`). Chacun se masque quand il n'a rien à dire, et aucun ne lit quoi que ce soit hors d'une session.

**La CI d'une pull request** : active **Checks de CI (gh)** (`checks`) de l'élément PR, et il ajoute les checks de la pull request : `CI ✓` quand ils sont tous passés, `CI ● 3` tant que 3 tournent encore, `CI ✗ 2` quand 2 ont échoué. Ils viennent de [gh](https://cli.github.com), qui doit être installé et connecté, pour une pull request sur GitHub : un rendu ne l'attend jamais, il affiche ce que la dernière vérification a trouvé (dans `~/.config/ccbar/pr-checks.json`) et, quand elle est ancienne, lance `gh pr view` en arrière-plan : toutes les 20 secondes tant que des checks tournent, toutes les 90 secondes une fois finis, toutes les 10 minutes quand gh ne peut pas répondre.

**La machine** : l'élément Batterie affiche le niveau de la batterie (`bat 76%`, `↑` pendant qu'elle charge ; **Seulement sur batterie**, `unplugged`, le masque quand l'ordinateur est branché), en rouge sous 15 % et en jaune sous 30 %. L'élément Processeur affiche sa charge (`cpu 23%` : le load average de la dernière minute sur le nombre de processeurs sous Linux et macOS, la part de temps occupé depuis le dernier rafraîchissement sous Windows), l'élément Mémoire la mémoire utilisée (`mém 58%`) ; les deux passent au jaune et au rouge aux seuils habituels et peuvent afficher une barre. Ils lisent le système sans commande sous Linux (`/sys`, `/proc`) et Windows ; sous macOS, la batterie et la mémoire viennent de `pmset` et `vm_stat`, gardées une minute. Chacun se masque là où il n'y a rien à lire (pas de batterie sur un ordinateur de bureau).

Les quotas et la dépense n'apparaissent que pour les abonnés claude.ai (ou derrière une gateway avec une limite de dépense), après la première réponse d'une session. L'élément `cmd` lance sa commande avec le JSON de la session sur stdin et affiche la première ligne qu'elle écrit, donc tu peux afficher n'importe quoi Il la lance à chaque rafraîchissement, sauf si tu lui donnes un délai, **Relancer après** (`every`, en secondes) : il garde alors ce que la commande a écrit aussi longtemps, pour chaque dossier, dans `~/.config/ccbar/commands.json`, et les rafraîchissements entre les deux l'affichent sans rien lancer. Et l'élément `py` affiche un élément à toi écrit en Python, [plus bas](#tes-propres-éléments-en-python).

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
| [`tasks`](#tasks) | Tâches | La liste de tâches de Claude : faites / total, la tâche en cours |
| [`activity`](#activity) | Activité | L'outil que Claude utilise : ▸ Edit render.py |
| [`subagents`](#subagents) | Sous-agents | Sous-agents au travail |
| [`compacts`](#compacts) | Compactions | Combien de fois le contexte a été compacté |
| [`dir`](#dir) | Dossier | Dossier courant |
| [`branch`](#branch) | Branche git | Branche git courante |
| [`git_status`](#git_status) | Statut git | Fichiers modifiés ●, avance ↑ / retard ↓, stash ⚑ |
| [`repo`](#repo) | Dépôt | owner/nom du dépôt (remote origin) |
| [`worktree`](#worktree) | Worktree | Worktree de la session ou du dossier |
| [`added_dirs`](#added_dirs) | Dossiers ajoutés | Dossiers ajoutés par /add-dir |
| [`pr`](#pr) | PR | PR ouverte + état de review (cliquable) |
| [`quota_5h`](#quota_5h) | Quota 5h | Usage de la fenêtre de 5h + reset |
| [`quota_7d`](#quota_7d) | Quota semaine | Usage hebdomadaire + reset |
| [`spend`](#spend) | Budget | Dépense vs limite (gateway Claude apps) |
| [`battery`](#battery) | Batterie | Niveau de batterie, ↑ en charge |
| [`cpu`](#cpu) | Processeur | Charge du processeur (load average sous Linux et macOS) |
| [`memory`](#memory) | Mémoire | Mémoire utilisée |
| [`clock`](#clock) | Heure | Heure actuelle |
| [`text`](#text) | Texte libre | Un texte fixe de ton choix |
| [`cmd`](#cmd) | Commande | Sortie d'une commande shell (reçoit le JSON sur stdin) |
| [`py`](#py) | Python | Un élément à toi : render() de ~/.config/ccbar/elements/NOM.py |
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
| `misses` | Ratés du cache | oui / non | non |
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

### tasks

**Tâches** : La liste de tâches de Claude : faites / total, la tâche en cours.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `0` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `current` | Tâche en cours | oui / non | oui |
| `done` | Garder une fois tout fini | oui / non | non |

Ses valeurs par défaut : `color` `auto`.

### activity

**Activité** : L'outil que Claude utilise : ▸ Edit render.py.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `target` | Sur quoi il travaille | oui / non | oui |
| `calls` | Nombre d'appels | oui / non | non |

Ses valeurs par défaut : `color` `claude`.

### subagents

**Sous-agents** : Sous-agents au travail.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `descriptions` | Ce que fait chacun | oui / non | non |

Ses valeurs par défaut : `color` `purple`.

### compacts

**Compactions** : Combien de fois le contexte a été compacté.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `since` | Temps depuis la dernière | oui / non | non |

Ses valeurs par défaut : `style` `dim`.

### dir

**Dossier** : Dossier courant.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `full` | Chemin complet | oui / non | non |
| `from_project` | Chemin depuis le dossier du projet | oui / non | non |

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

**Worktree** : Worktree de la session ou du dossier.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `linked` | Tout worktree git | oui / non | oui |

Ses valeurs par défaut : `color` `teal`.

### added_dirs

**Dossiers ajoutés** : Dossiers ajoutés par /add-dir.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `names` | Noms des dossiers | oui / non | non |

Ses valeurs par défaut : `style` `dim`.

### pr

**PR** : PR ouverte + état de review (cliquable).

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `checks` | Checks de CI (gh) | oui / non | non |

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
| `amount` | Montant en dollars | oui / non | non |
| `reset` | Heure de reset | oui / non | oui |
| `remaining` | Temps restant | oui / non | non |
| `format` | Format de date (strftime, vide = auto) | du texte | vide |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`, `label` `budget`.

### battery

**Batterie** : Niveau de batterie, ↑ en charge.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `0` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `pct` | Afficher le % | oui / non | oui |
| `charging` | ↑ en charge | oui / non | oui |
| `unplugged` | Seulement sur batterie | oui / non | non |

Ses valeurs par défaut : `color` `auto`, `label` `bat`.

### cpu

**Processeur** : Charge du processeur (load average sous Linux et macOS).

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `0` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `pct` | Afficher le % | oui / non | oui |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`, `label` `cpu`.

### memory

**Mémoire** : Mémoire utilisée.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `width` | Largeur (0 = aucune / toute la ligne) | un nombre entier | `0` |
| `bar` | Style de barre | au choix : `blocks`, `pills`, `squares`, `line`, `dots`, `braille`, `ascii` | `pills` |
| `pct` | Afficher le % | oui / non | oui |
| `show_from` | Afficher à partir de (0 = toujours) | un nombre | `0` |
| `warn_at` | Jaune à partir de | un nombre | `0` |
| `crit_at` | Rouge à partir de | un nombre | `0` |

Ses valeurs par défaut : `color` `auto`, `label` `mém`.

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
| `every` | Relancer après (s, 0 = à chaque rafraîchissement) | un nombre | `0` |

### py

**Python** : Un élément à toi : render() de ~/.config/ccbar/elements/NOM.py.

| Option | Dans l'éditeur | Valeur | Par défaut |
| --- | --- | --- | --- |
| `plugin` | Plugin (un fichier de ~/.config/ccbar/elements) | du texte | vide |
| `arg` | Argument | du texte | vide |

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

## Terminaux étroits

Quand une rangée est trop large pour le terminal, ccbar rétrécit ses barres, masque des éléments selon leur niveau **Masquer si étroit**, puis fait prendre aux éléments des formes plus courtes (voir [Terminaux étroits](editor.md#terminaux-étroits) dans la page de l'éditeur). Une fois que chaque élément de la rangée les a prises (un quota sans son temps restant, sa prévision, son heure de reset et sa barre ; le contexte sans sa prévision, ses tokens et sa barre), les éléments prennent les formes compactes ci-dessous, une à la fois en partant de la droite de la rangée, avant que quoi que ce soit ne soit coupé avec `…`. Les mots sont dans la langue de l'interface (l'effort `élevé` devient `élev`, `moyen` devient `moy`).

| Élément | Formes compactes, dans l'ordre |
| --- | --- |
| `model` | `Opus 5.5` → `Op5.5` → `O5.5` → `O5`, et de même pour toutes les familles : `Sonnet 4.6 (1M context)` → `Sonnet 4.6 1M` → `So4.6 1M` → `S4.6 1M` → `S4.6` → `S4`. Un nom qui n'est pas une famille et une version est seulement coupé |
| `effort` | `bas`, `moyen`, `élevé`, `élevé+`, `max` → `bas`, `moy`, `élev`, `élev+`, `max` |
| `thinking` | `réflexion` → `réfl.` |
| `vim` | `INSERT` → `INS` → `I` |
| `update` | `⇡ ccbar 2.7.0 ccbar update` → `⇡ 2.7.0` |
| `version` | `v2.1.300` → `2.1.300` |
| `context` | ses tokens, quand c'est tout ce qu'il affiche : `84.0k/200.0k` → `84k/200k` → `84k` |
| `tokens` | `ent. 152.3k sort. 9.9k` → `ent. 152k sort. 10k` → `↑152k ↓10k` |
| `cache` | `cache chaud 91% (40m)` → `cache chaud 91%` → `chaud 91%` |
| `cost` | `$12.40` → `$12` (sous 10 $, `$1.84` reste) |
| `burn` | `$4.36/h` → `$4.4/h` (`$11/h` à partir de 10 $) |
| `spent` | `cette semaine $58.10 → $157` → `cette semaine $58.10` → `semaine $58.10` (`Opus 5.5 aujourd'hui` → `O5.5 auj.`) → sans sa barre → `$58.10` |
| `trend` | la moitié de ses points (4 au moins) → sans son nom (`ctx`) |
| `duration` | `25m20s` → `25m` ; `1h06m` → `1h06` → `1h` |
| `api_duration` | `api 10m10s` → `api 10m` |
| `lines` | `+1234/-23` → `+1k/-23` |
| `dir` | avec **Chemin complet**, le nom du dossier seul |
| `branch` | `feat/narrow-forms` → `narrow-forms` |
| `git_status` | `●3 ↑1 ⚑1` → `●3 ↑1` (le stash part, sauf s'il est seul) → `●3↑1` |
| `repo` | `acme/my-app` → `my-app` |
| `pr` | `PR #42 ✓ CI ● 2` → `#42 ✓ CI●2` |
| `quota_5h`, `quota_7d`, `spend` | sans barre ni pourcentage, le reset reste : `↻ dim. 01h` → `↻ dim.`, `(dans 3j11h)` → `(3j11h)` |
| `clock` | noms des jours et des mois abrégés, sans les secondes : `samedi 10:09:23` → `sam. 10:09` |
| `tasks` | `✓ 3/7 Running the tests` → `✓ 3/7` (sa forme plus courte) → `3/7` |
| `activity` | `▸ Edit render.py 128 appels` → `▸ Edit render.py` → `▸ Edit` (ses formes plus courtes) → `Edit` |
| `subagents` | `◇ 2 agents` → `◇2` |
| `compacts` | `⟲ 1 compaction (il y a 25m)` → `⟲1` |
| `battery` | `bat 50% ↑` → `bat 50%↑` |
| `py` | ce que son `render()` renvoie quand `options["compact"]` vaut 1 |

En dernier recours, les éléments sont coupés avec `…`, une colonne à la fois en partant du plus large. Les noms et les mots d'abord : un dossier, une branche, un dépôt, un worktree ou un agent en son milieu (`narr…orms` : son début et sa fin le distinguent des autres), et un préfixe de plus de 3 colonnes avant la valeur qu'il nomme (`ses… $1.84`, pas `session…`). Les nombres (quotas, contexte, coût, durées…) ne sont coupés que si ça ne suffit pas, car un nombre coupé se lit comme un autre (`5h 6…`), les textes fixes après eux, et jamais les séparateurs, les traits ni les ornements.

## Tes propres éléments en Python

Quand aucun élément n'affiche ce que tu veux, écris-en un : un fichier Python dans `~/.config/ccbar/elements/`, disons `meteo.py`, avec une fonction `render(session, options)`. Ajoute ensuite l'élément **Python** (`py`) dans l'éditeur et donne à son option **Plugin** le nom du fichier sans `.py` (`meteo`) ; `ccbar modules` liste tes fichiers.

```python
# ~/.config/ccbar/elements/tickets.py
import os

def render(session, options):
    # session : le JSON envoyé par Claude Code (un dict : model, workspace, cost...)
    # options : {"arg": l'option Argument de l'élément, "compact": 0, ou 1 sur une ligne étroite,
    #            "sample": True dans un aperçu avec les données d'exemple, "now": l'heure, en secondes}
    folder = session.get("workspace", {}).get("current_dir") or "."
    try:
        with open(os.path.join(folder, "TODO")) as f:
            n = sum(1 for line in f if line.strip())
    except OSError:
        return None                          # rien à afficher : l'élément se masque
    if options["compact"]:
        return f"☐{n}"
    return [("todo ", None, "dim"), (str(n), "yellow" if n else "green", "bold")]
```

Elle renvoie un texte, ou une liste de morceaux, chacun `(texte, couleur, style)` avec la couleur et le style facultatifs : une couleur est un des noms de ccbar (`yellow`, `claude`…) ou `#rrggbb`, le style `bold` ou `dim` ; un morceau sans les siens prend ceux de l'élément. `None` ou un texte vide masque l'élément. L'option **Argument** (`arg`) est un texte que la fonction reçoit dans `options["arg"]`, pour qu'un fichier serve à plusieurs éléments.

- **Il tourne dans le processus de ccbar**, à chaque rendu : aucun shell ne démarre, donc il coûte moins qu'un élément `cmd`, mais il doit être rapide (Claude Code attend la status line), et tout ce qu'il importe est chargé à chaque rafraîchissement. `ccbar doctor --time` montre ce qu'il coûte.
- **C'est ton code**, comme une commande : une disposition que tu n'as pas écrite (le `.ccbar.json` d'un projet que tu n'as pas approuvé, un preset de la galerie, l'aperçu d'une disposition téléchargée) ne le lance jamais, et affiche `‹py›` à sa place ; `ccbar trust` l'autorise comme il autorise les commandes d'un projet. Une image faite avec `ccbar export FICHIER.svg` l'affiche aussi comme `‹py›`, sauf avec `--live`.
- **Quand ça se passe mal**, un fichier absent, qui ne compile pas, sans `render`, ou un `render` qui lève une exception, l'élément n'affiche rien, et `ccbar doctor` dit pourquoi. Un fichier que tu modifies est relu au rafraîchissement suivant.
