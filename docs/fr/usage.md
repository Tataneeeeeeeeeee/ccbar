<!-- translated from docs/usage.md: source 108e6629199c -->
[ccbar](../../README.fr.md) · [Docs](README.md) · [English](../usage.md)

# Usage, budgets et alertes

ccbar garde un petit historique de ce que coûtent tes sessions (`~/.config/ccbar/history.json`) : les éléments ci-dessous le lisent, et `ccbar usage` et [`ccbar stats`](#les-derniers-jours--ccbar-stats) aussi.

## Dans l'éditeur

Appuie sur `$` dans l'éditeur pour la vue Usage, un écran à part entière :

- En haut, **Aujourd'hui**, **Cette semaine** et **Ce mois** : ce que toutes tes sessions ont dépensé et, si un budget est réglé, ` sur $15` et une jauge avec son pourcentage, verte, jaune ou rouge comme les quotas.
- En dessous, **Jours**, **Projets** et **Modèles** (`←` `→` passent de l'un à l'autre), et à droite les 28 derniers jours en chiffres : leur total et la moyenne d'un jour travaillé (un jour avec des dépenses).
- **Jours** liste les 28 derniers jours avec une barre chacun, aujourd'hui en premier, et une ligne pointillée à ton budget du jour. `↑` `↓` choisissent un jour (Page préc. / suiv., Début et Fin aussi) : le panneau de droite donne son total, sa part du budget du jour, et ce que chaque projet et chaque modèle a dépensé ce jour-là, avec une barre chacun.
- **Projets** et **Modèles** listent ce que chacun a dépensé sur les 28 jours, le plus gros en premier ; le panneau donne, pour celui choisi, aujourd'hui, cette semaine et ce mois, et ses jours.
- `g` ouvre les réglages sur les budgets, `échap` revient en arrière, et `tab` passe à la vue suivante de l'éditeur. `ccbar usage --csv` exporte tout.

La souris marche aussi : un clic choisit un onglet ou une rangée, la molette fait défiler, un clic sur `g régler les budgets` les ouvre. Sur un terminal de moins de 90 colonnes, le panneau disparaît, et les détails de la rangée choisie prennent la ligne de message à la place.

![La vue Usage](../screenshots/editor-usage.png)

## Ce que tu as dépensé

**Dépensé** additionne toutes les sessions, pas seulement celle en cours : chaque fois que Claude Code fait le rendu de la status line, ccbar note ce que la session a dépensé depuis son rendu précédent et l'ajoute à ce jour-là (sans risque avec des sessions qui tournent côte à côte). Périodes : aujourd'hui, cette semaine (depuis lundi), les 7 derniers jours, ce mois. Le compte commence le jour où tu utilises un ccbar qui l'a. `ccbar usage` affiche les totaux par jour des 4 dernières semaines (`ccbar usage 8` pour 8).

## Par projet, par modèle, et l'historique

Avec **Sessions : ce projet**, Dépensé ne compte que les sessions lancées dans le même dossier que celle en cours (le dossier de projet de Claude Code) : `projet aujourd'hui $3.20`. `ccbar usage --projects` liste aujourd'hui, cette semaine et ce mois par projet, le plus cher en premier. **Ce modèle** compte ce qui est allé au modèle qu'utilise la session (`Opus 5.5 aujourd'hui $8.20` ; une session qui change de modèle envoie la suite au nouveau), et `ccbar usage --models` les liste de la même façon. `ccbar usage --csv > usage.csv` exporte chaque jour que garde l'historique (`date,scope,name,cost` : le total du jour en `all`, puis chaque `project` et chaque `model`) pour un tableur ou un graphique.

## Les derniers jours : ccbar stats

`ccbar stats` résume les 7 derniers jours dans le terminal, en 80 colonnes : ce que chaque jour a coûté, avec une barre, le plus haut quota 5h et semaine du jour, et combien de temps tes sessions ont été actives ; puis le total et les moyennes, les pics des quotas et combien de fois la limite de 5 heures a été atteinte, le nombre de sessions, et les 24 heures de la journée sur une rangée, plus sombre là où tu travailles le plus.

![ccbar stats](../screenshots/stats.png)

```sh
ccbar stats              # les 7 derniers jours
ccbar stats --days 30    # les 30 derniers (jusqu'à 90)
ccbar stats --json       # les mêmes chiffres, pour un script
ccbar stats --no-color   # sans couleurs (NO_COLOR aussi) ; le mode ASCII s'applique, comme partout
```

`--json` affiche `from` et `to`, `days` (pour chaque jour : `date`, `cost`, `quota_5h_peak` et `quota_7d_peak` en % ou `null`, `limit_5h_reached`, `sessions`, `active_minutes`, et `hours` : les minutes actives de chaque heure depuis minuit), `hours` (la même chose sur tous les jours), `total` et `recording_since`.

**Ce qu'il lit.** Le coût de chaque jour est celui que montrent Dépensé et `ccbar usage`. Le reste est noté par les mêmes rendus, à partir de ccbar 2.8, dans le même fichier (la partie `stats` de `history.json`), pour les 90 derniers jours. Pour chaque jour : le plus haut quota 5h et semaine envoyé par Claude Code, chaque fenêtre de 5 heures qui a atteint 100 % (une fois, quel que soit le nombre de rendus et de sessions qui l'ont vue), les sessions qui ont dépensé quelque chose ce jour-là, et pour chaque heure de la journée les minutes où au moins une session a dépensé quelque chose. Une minute compte une fois, quel que soit le nombre de sessions, et une session laissée ouverte, que Claude Code ne fait que rafraîchir, n'est pas active. Ça n'ajoute aucune écriture au rendu (ccbar le note dans l'historique qu'il écrit de toute façon), quelques centaines d'octets par jour, moins de 60 Ko en tout ; les jours de plus de 90 jours s'en vont. Les jours sont tes jours locaux, comme pour Dépensé, et l'heure qui revient deux fois quand on recule l'horloge compte dans une seule heure. Les jours d'avant que ccbar note tout ça ne montrent que leur coût, et le rapport dit depuis quand le reste est là ; sans aucun historique, il dit que l'enregistrement commence maintenant.

**Comptes.** Claude Code ne dit pas à ccbar quel compte utilise une session, donc un seul historique les contient tous : avec deux comptes sur une même machine, les coûts s'additionnent et les pics des quotas sont le plus haut des deux. Pour les garder à part, donne au Claude Code de chaque compte son propre `CCBAR_HOME` (avec sa propre config, du coup).

**Les jours plus anciens.** ccbar ne remplit pas les stats à partir des transcriptions de Claude Code (`~/.claude/projects/`) : elles contiennent les tokens de chaque message mais pas de coût (il faudrait une liste de prix, qui se périme et ne correspondrait pas à ce que Claude Code a compté) ni de quota, leur format est propre à Claude Code et change sans prévenir, et Claude Code les supprime au bout de 30 jours par défaut.

**Sauvegardes.** `ccbar backup --history` garde le coût de chaque jour, pas ces stats : elles disent quand tu travailles, et les quotas sont ceux du compte de cette machine.

## Budgets

Règle un **budget** dans les réglages (`g`, le groupe Budgets : Jour, Semaine, Mois ; les 7 derniers jours utilisent celui de la semaine) et Dépensé montre combien il en est parti : `aujourd'hui $12.40/$20 ██████░░░░ 62%`, en vert, jaune ou rouge comme les quotas. Sa **prévision** marche comme la leur, d'après ce qui a été dépensé depuis le début de la période : `→ $28` à la fin de celle-ci, ou `⚠ budget 16:40` en rouge quand le rythme dépasse le budget avant. Les budgets valent pour toutes les sessions : un Dépensé limité à ce projet n'affiche pas de barre.

## Alertes bureau

**Alertes bureau** (réglages, désactivées par défaut) : une notification quand le quota 5h ou le quota semaine atteint le seuil d'alerte (90 % par défaut) ou qu'un budget est dépassé, par ex. `Quota 5h à 91 %, reset 16:40`. Une fois par fenêtre de quota ou par période de budget, quel que soit le nombre de sessions ouvertes. Elles passent par `notify-send` sous Linux, `osascript` sous macOS et une notification (toast) de Windows PowerShell sous Windows.

Elles **préviennent aussi à l'avance** : quand un quota ou le contexte sera plein dans un certain nombre de minutes au rythme actuel (**Prévenir avant** dans les réglages, 30 minutes par défaut, désactivé à 0), par ex. `Quota 5h plein dans ~25 min à ce rythme (78 % maintenant)`. Le rythme est celui des prévisions : sur les 30 dernières minutes depuis la dernière compaction pour le [contexte](#quand-le-contexte-sera-plein), et pour les quotas celui que choisit **Rythme** dans les réglages (`alert_pace`), comme l'[option Rythme](elements.md) d'un quota le fait pour son `⚠ plein 15:46` : depuis le début de la fenêtre (`window`), le rythme récent, sur les 30 dernières minutes pour le quota 5h et les 3 dernières heures pour celui de la semaine (`recent`), ou par défaut celui des deux qui est plein le plus tôt (`sooner`), pour qu'un emballement après un début calme prévienne tôt : `Quota 5h plein dans ~40 min au rythme des dernières 30 min (52 % maintenant)`. Avec le même rythme, l'alerte et l'élément disent la même chose. Une fois par fenêtre de quota, et une fois par session et par compaction pour le contexte. Elles ne disent rien tant que le rythme est inconnu (le premier dixième de la fenêtre d'un quota pour le rythme de la fenêtre, trop peu d'historique récent pour le rythme récent, rien d'utilisé encore, moins de 3 minutes d'historique du contexte), quand le quota tiendra jusqu'à son reset, ni une fois qu'il atteint le seuil d'alerte, dont l'alerte en dit plus.

**Quand un quota est de nouveau disponible** (**Retour après** dans les réglages, `alert_reset` : 90 % par défaut, désactivé à 0) : une fois que la fenêtre d'un quota a atteint ce niveau, une alerte quand elle repart à zéro, par ex. `Quota 5h de nouveau disponible : reset à 15:00`, pour savoir quand tu peux reprendre sans surveiller l'heure. ccbar ne tourne que quand Claude Code dessine la status line, et rien ne la dessine forcément au moment du reset : la status line qui voit le quota à ce niveau lance donc un ccbar qui attend le reset en arrière-plan (`ccbar reset-wait`, un seul au plus, quel que soit le nombre de sessions), sous Linux, macOS et Windows. Il regarde l'heure chaque minute : un ordinateur qui a dormi pendant le reset envoie l'alerte à son réveil, et il s'arrête une fois l'alerte envoyée. Quand il n'a pas pu attendre jusque-là (l'ordinateur a redémarré, tu t'es déconnecté, quelque chose l'a tué), la première status line dessinée après le reset envoie l'alerte à sa place : Claude Code la redessine chaque minute tant qu'une session est ouverte (**Rafraîchir**). Dans tous les cas, une fois par fenêtre, et pas du tout plus de 15 minutes après le reset : tu es revenu entre-temps, et la status line le montre. Pour l'arrêter, mets **Retour après** à 0 (ou désactive les alertes) : un ccbar qui attend s'arrête alors dans la minute, sans alerte.

## Tendances

**Tendance** dessine comment une valeur a évolué pendant la session : le contexte, le coût horaire (entre deux minutes), le quota 5h ou le quota semaine. L'historique garde un point par minute pour les 4 dernières heures de chaque session ; le mini-graphe les tasse dans son nombre de caractères (12 par défaut), finit par la valeur en direct, et est vert, jaune ou rouge comme cette valeur (le coût horaire est jaune). Il s'affiche dès qu'une session a deux minutes d'historique.

![Tendances et dépenses](../screenshots/trends.png)

## Quand le contexte sera plein

L'élément contexte peut aussi afficher une **prévision** : `42% → plein ~25 min`, au rythme des 30 dernières minutes depuis la dernière compaction, d'après les points que garde l'historique d'usage. Elle est jaune sous 30 minutes et rouge sous 10. Il lui faut 3 minutes d'historique, et elle ne s'affiche pas tant que le contexte ne grandit pas, ni quand elle dépasserait 4 heures.
