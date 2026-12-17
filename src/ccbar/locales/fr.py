"""French (Français): ccbar's texts by their English template. See docs/development.md, "Translations"."""

from .en import English


class French(English):
    name = "Français"  # the language's own name, in the settings

    # Day and month names as a French locale writes them: when the UI is French, dates use them whatever locale the
    # system has (often none in French), so they match the words around them.
    dates = {
        "a": ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."),
        "A": ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
        "b": ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."),
        "B": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
              "novembre", "décembre"),
    }

    @staticmethod
    def singular(n):
        """Whether a count of n takes the singular (_n): 0 and 1 in French (0 ligne, 1 ligne, 2 lignes)."""
        return n in (0, 1)

    @staticmethod
    def ordinal(n):
        """1er, 2e, 3e…"""
        return "1er" if n == 1 else f"{n}e"

    @staticmethod
    def strings():
        """{English template: French template}, built only when ccbar runs in French."""
        return {
            # src/ccbar/alerts.py
            "5h quota": "Quota 5h",
            "Weekly quota": "Quota semaine",
            "{name} full in ~{time} at this pace ({pct}% now)":
                "{name} plein dans ~{time} à ce rythme ({pct} % maintenant)",
            "{name} full in ~{time} at the pace of the last {span} ({pct}% now)":
                "{name} plein dans ~{time} au rythme des dernières {span} ({pct} % maintenant)",
            "{name} at {pct}%": "{name} à {pct} %",
            ", resets {when}": ", reset {when}",
            "Today's budget": "Budget du jour",
            "This week's budget": "Budget de la semaine",
            "This month's budget": "Budget du mois",
            "{name} passed: ${value} of {budget}": "{name} dépassé : ${value} sur {budget}",
            "Context full in ~{time} at this pace ({pct}% now)":
                "Contexte plein dans ~{time} à ce rythme ({pct} % maintenant)",
            "{name} available again: it reset at {when}": "{name} de nouveau disponible : reset à {when}",

            # src/ccbar/backup.py
            "preset '{name}'": "preset « {name} »",
            "theme '{name}'": "thème « {name} »",
            "cannot read {path}: {error}": "impossible de lire {path} : {error}",
            "{path} is not a ccbar backup (ccbar backup makes one)":
                "{path} n'est pas une sauvegarde ccbar (ccbar backup en fait une)",
            "config: not a ccbar config": "config : pas une config ccbar",
            "not an object": "pas un objet",
            "preset '{name}': not a preset name": "preset « {name} » : nom invalide",
            "preset '{name}': not a layout": "preset « {name} » : pas une disposition",
            "theme '{name}': not a name for your own theme": "thème « {name} » : nom invalide",
            "theme '{name}': ": "thème « {name} » : ",
            "history: not a usage history": "historique : pas un historique d'usage",
            "undo: not what a restore added": "undo : pas ce qu'une restauration a ajouté",
            "{path} cannot be restored:": "{path} ne peut pas être restauré :",
            "{setting}: {yours} → {theirs}": "{setting} : {yours} → {theirs}",
            "usage: ccbar backup [FILE] [--history] [--force]": "usage : ccbar backup [FICHIER] [--history] [--force]",
            "{path} already exists: add --force to replace it": "{path} existe déjà : ajoute --force pour le remplacer",
            "config": "config",
            "{presets} presets": "{presets} presets",
            "{themes} themes": "{themes} thèmes",
            "usage of {days} days": "usage de {days} jours",
            "on the other machine: ccbar restore {file}": "sur l'autre machine : ccbar restore {file}",
            "left out, since a restore would refuse it: {names}":
                "laissé de côté, une restauration le refuserait : {names}",
            "it holds the shell commands of your layouts: check that none has a password, a token or a path of this "
            "machine before you send it":
                "il contient les commandes shell de tes dispositions : vérifie qu'aucune n'a de mot de passe, de "
                "jeton ou de chemin de cette machine avant de l'envoyer",
            "new": "nouveau",
            "replaces yours (kept as .bak)": "remplace le tien (gardé en .bak)",
            "already the same": "déjà identique",
            "merged with yours": "fusionné avec le tien",
            "added by the restore: removed (kept as .bak)": "ajouté par la restauration : supprimé (gardé en .bak)",
            "added by the restore, changed since: kept": "ajouté par la restauration, modifié depuis : gardé",
            "the days the restore added are taken out": "les jours ajoutés par la restauration sont retirés",
            "Config": "Config",
            "Preset": "Preset",
            "Theme": "Thème",
            "Usage": "Usage",
            "Layout": "Disposition",
            "Settings": "Réglages",
            "Budgets": "Budgets",
            "Alerts": "Alertes",
            "{n} is already the same": "{n} déjà identique",
            "{n} are already the same": "{n} déjà identiques",
            "replaces yours (kept as the autosave preset unless it is one of your presets)":
                "remplace la tienne (gardée dans le preset autosave si ce n'est pas déjà un de tes presets)",
            "replaces yours": "remplace tes valeurs",
            "days": "jours",
            "usage: ccbar restore FILE [--yes] [--allow-commands] · ccbar restore --undo":
                "usage : ccbar restore FICHIER [--yes] [--allow-commands] · ccbar restore --undo",
            "no restore to take back: each restore keeps how things were in {folder}":
                "aucune restauration à annuler : chaque restauration garde l'état d'avant dans {folder}",
            "Back to how things were before the restore of {created}:":
                "Retour à l'état d'avant la restauration du {created} :",
            "Backup of ccbar {version}, {created}:": "Sauvegarde de ccbar {version}, {created} :",
            "Nothing to change.": "Rien à changer.",
            "these layouts run shell commands at every render:":
                "ces dispositions exécutent des commandes shell à chaque rendu :",
            "add --yes to restore it": "ajoute --yes pour la restaurer",
            "Restore? [y/N] ": "Restaurer ? [o/N] ",
            "cancelled": "annulé",
            "add --allow-commands if you trust these commands":
                "ajoute --allow-commands si tu fais confiance à ces commandes",
            "restored: {n} changes": "restauré : {n} changements",
            "to take it back: ccbar restore --undo (how things were is in {path})":
                "pour l'annuler : ccbar restore --undo (l'état d'avant est dans {path})",

            # src/ccbar/cli.py
            "unknown command '{cmd}'": "commande inconnue « {cmd} »",

            # src/ccbar/commands.py
            "no theme named '{theme}' (themes: {themes})": "aucun thème nommé « {theme} » (thèmes : {themes})",
            "(commands are not run in a preview)": "(les commandes ne sont pas lancées en aperçu)",
            "(project config: ": "(config du projet : ",
            "(sample data)": "(données d'exemple)",
            "watching · updated {stamp} · Ctrl-C to stop": "surveillance · mis à jour à {stamp} · Ctrl-C pour arrêter",
            "ccbar installed in": "ccbar installé dans",
            "previous status line saved (ccbar uninstall restores it)":
                "ancienne status line sauvegardée (ccbar uninstall pour la restaurer)",
            "Tab completion in your shell: ccbar completion bash|zsh|fish|powershell (see docs/commands.md)":
                "complétion avec Tab dans ton shell : ccbar completion bash|zsh|fish|powershell (voir "
                "docs/commands.md)",
            "ccbar is not installed.": "ccbar n'est pas installé.",
            "previous status line restored": "ancienne status line restaurée",
            "status line removed": "status line retirée",
            "saved": "sauvé",
            "built-in": "fourni",
            "loaded, then modified": "chargé puis modifié",
            "saved presets live in {folder}": "les presets sauvés sont dans {folder}",
            "usage: ccbar save NAME": "usage : ccbar save NOM",
            "preset updated:": "preset mis à jour :",
            "preset saved:": "preset sauvé :",
            "usage: ccbar load NAME|FILE|URL": "usage : ccbar load NOM|FICHIER|URL",
            "downloaded as preset": "téléchargé dans le preset",
            "loaded": "chargé",
            "the previous layout was kept as preset 'autosave' (ccbar load autosave)":
                "l'ancienne disposition est gardée dans le preset « autosave » (ccbar load autosave)",
            "usage: ccbar delete NAME": "usage : ccbar delete NOM",
            "deleted": "supprimé",
            "usage: ccbar export FILE": "usage : ccbar export FICHIER",
            "exported to": "exporté dans",
            "Your Python elements (py, Plugin: the name):": "Tes éléments en Python (py, Plugin : le nom) :",

            # src/ccbar/completion.py
            "no PowerShell found (pwsh, or powershell on Windows). Or add this line to your PowerShell profile by "
            "hand: ccbar completion powershell | Out-String | Invoke-Expression":
                "aucun PowerShell trouvé (pwsh, ou powershell sous Windows). Ou ajoute cette ligne à ton profil "
                "PowerShell à la main : ccbar completion powershell | Out-String | Invoke-Expression",
            "PowerShell completion added to": "complétion PowerShell ajoutée à",
            "PowerShell completion updated in": "complétion PowerShell mise à jour dans",
            "PowerShell completion already in": "complétion PowerShell déjà dans",
            "a line of yours loads the completion already in": "une ligne à toi charge déjà la complétion dans",
            "Open a new PowerShell session to use it.": "Ouvre une nouvelle session PowerShell pour l'utiliser.",
            "Your execution policy keeps PowerShell from running your profile; this allows it:":
                "ta stratégie d'exécution empêche PowerShell de lancer ton profil ; ceci l'autorise :",
            "PowerShell completion removed from": "complétion PowerShell retirée de",
            "The PowerShell completion is not in your profile.": "La complétion PowerShell n'est pas dans ton profil.",
            "usage: ccbar completion bash|zsh|fish|powershell (powershell --install|--uninstall)":
                "usage : ccbar completion bash|zsh|fish|powershell (powershell --install|--uninstall)",

            # src/ccbar/config.py
            "Color": "Couleur",
            "Background": "Fond",
            "Style": "Style",
            "Prefix": "Préfixe",
            "Frame": "Encadrer",
            "Link to previous element": "Lien avec l'élément précédent",
            "Left margin (spaces)": "Marge à gauche (espaces)",
            "Right margin (spaces)": "Marge à droite (espaces)",
            "Hide order if too narrow": "Ordre de masquage si étroit",
            "Width (0 = none / full line)": "Largeur (0 = aucune / toute la ligne)",
            "Bar style": "Style de barre",
            "Show %": "Afficher le %",
            "Show tokens": "Afficher les tokens",
            "Reset time": "Heure de reset",
            "Time left": "Temps restant",
            "Forecast at the current pace": "Prévision au rythme actuel",
            "Pace of the forecast": "Rythme de la prévision",
            "Period": "Période",
            "Sessions": "Sessions",
            "Value": "Valeur",
            "Points (characters)": "Points (caractères)",
            "Show the name": "Afficher le nom",
            "Show the current value": "Afficher la valeur actuelle",
            "Show the command (ccbar update)": "Afficher la commande (ccbar update)",
            "Show the period": "Afficher la période",
            "Show from (0 = always)": "Afficher à partir de (0 = toujours)",
            "Show only if (branch=main, model=*opus*…)": "Afficher seulement si (branch=main, model=*opus*…)",
            "Yellow from": "Jaune à partir de",
            "Red from": "Rouge à partir de",
            "Changed files ●": "Fichiers modifiés ●",
            "Ahead ↑ / behind ↓": "Avance ↑ / retard ↓",
            "Stash ⚑": "Stash ⚑",
            "Full path": "Chemin complet",
            "Path from the project folder": "Chemin depuis le dossier du projet",
            "Folder names": "Noms des dossiers",
            "Any git worktree": "Tout worktree git",
            "Cache misses": "Ratés du cache",
            "Amount in dollars": "Montant en dollars",
            "Task in progress": "Tâche en cours",
            "Keep when all done": "Garder une fois tout fini",
            "What it works on": "Sur quoi il travaille",
            "Number of calls": "Nombre d'appels",
            "What each one does": "Ce que fait chacun",
            "Time since the last one": "Temps depuis la dernière",
            "CI checks (gh)": "Checks de CI (gh)",
            "↑ when charging": "↑ en charge",
            "Only on battery": "Seulement sur batterie",
            "Date format (strftime, empty = auto)": "Format de date (strftime, vide = auto)",
            "Text": "Texte",
            "Shell command": "Commande shell",
            "Run again after (s, 0 = each refresh)": "Relancer après (s, 0 = à chaque rafraîchissement)",
            "Plugin (a file of ~/.config/ccbar/elements)": "Plugin (un fichier de ~/.config/ccbar/elements)",
            "Argument": "Argument",
            "Rule pattern": "Motif du trait",
            "Title in the rule": "Titre dans le trait",
            "Title position": "Position du titre",
            "Title color": "Couleur du titre",
            "Symbol (←→ pick · ⏎ type)": "Symbole (←→ choisir · ⏎ taper)",
            "Repeat": "Répétitions",
            "Spaces around": "Espaces autour",
            "today": "aujourd'hui",
            "this week (from Monday)": "cette semaine (depuis lundi)",
            "last 7 days": "7 derniers jours",
            "this month": "ce mois",
            "all": "toutes",
            "this project": "ce projet",
            "this model": "ce modèle",
            "context": "contexte",
            "cost rate": "coût horaire",
            ("5h quota", "metric"): "quota 5h",
            "weekly quota": "quota semaine",
            "whole window": "toute la fenêtre",
            "recent": "récent",
            "sooner of the two": "le plus tôt",
            "separator": "séparateur",
            "space": "espace",
            "none": "aucun",
            "left": "gauche",
            "center": "centre",
            "right": "droite",
            "thin": "fin",
            "thick": "épais",
            "dotted": "pointillé",
            "dashed": "tirets",
            "dots": "points",
            "bullets": "puces",
            "hyphen": "tiret",
            "equals": "égal",
            "wave": "vague",
            "block": "bloc",
            "shade": "ombre",
            "Separator (←→ pick · ⏎ type)": "Séparateur (←→ choisir · ⏎ taper)",
            "Separator color": "Couleur du séparateur",
            "Separator style": "Style du séparateur",
            "Color theme": "Thème de couleurs",
            "Yellow threshold (%)": "Seuil jaune (%)",
            "Red threshold (%)": "Seuil rouge (%)",
            "Total width (0 = auto)": "Largeur totale (0 = auto)",
            "Auto refresh (s, 0 = off)": "Rafraîchissement (s, 0 = jamais)",
            "Claude Code padding": "Padding Claude Code",
            "Daily budget ($, 0 = none)": "Budget par jour ($, 0 = aucun)",
            "Weekly budget ($, 0 = none)": "Budget par semaine ($, 0 = aucun)",
            "Monthly budget ($, 0 = none)": "Budget par mois ($, 0 = aucun)",
            "Desktop alerts (quotas, budgets)": "Alertes bureau (quotas, budgets)",
            "Alert when a quota reaches (%)": "Alerte quand un quota atteint (%)",
            "Warn ahead of time (min, 0 = off)": "Prévenir à l'avance (min, 0 = non)",
            "Pace for warning ahead": "Rythme pour prévenir avant",
            "Alert when a quota is back after (%, 0 = off)": "Alerte au retour d'un quota, s'il a atteint (%, 0 = non)",
            "ASCII only (terminals without Unicode)": "ASCII seulement (terminaux sans Unicode)",
            "Language (auto: the system's)": "Langue (auto : celle du système)",
            "Separator": "Séparateur",
            ("Separator color", "short"): "Couleur sép.",
            ("Separator style", "short"): "Style sép.",
            "ASCII only": "ASCII seul",
            "Language": "Langue",
            ("Yellow from", "short"): "Jaune dès",
            ("Red from", "short"): "Rouge dès",
            "Total width": "Largeur totale",
            "Padding": "Marge",
            "Auto refresh": "Rafraîchir",
            "Day": "Jour",
            "Week": "Semaine",
            "Month": "Mois",
            "Desktop alerts": "Alertes bureau",
            "Alert at": "Alerte à",
            "Warn ahead": "Prévenir avant",
            "Pace": "Rythme",
            "Back after": "Retour après",
            "on": "oui",
            "off": "non",
            "auto": "auto",
            "{value} cols": "{value} col.",

            # src/ccbar/demo.py
            "--delay takes a number of seconds, such as 2.5": "--delay prend un nombre de secondes, comme 2.5",
            "usage: ccbar demo [--presets] [--themes] [--delay SECONDS] [--loop] [--no-gallery] [--mine | --only-mine]":
                "usage : ccbar demo [--presets] [--themes] [--delay SECONDES] [--loop] [--no-gallery] [--mine | "
                "--only-mine]",
            "the gallery could not be downloaded: built-in presets and themes only":
                "la galerie n'a pas pu être téléchargée : presets et thèmes fournis seulement",
            "the gallery could not be downloaded: it is left out":
                "la galerie n'a pas pu être téléchargée : elle est laissée de côté",
            "you have no presets or themes of your own": "tu n'as ni preset ni thème à toi",
            "you have no presets of your own": "tu n'as pas de preset à toi",
            "you have no themes of your own": "tu n'as pas de thème à toi",
            "your preset {names} cannot be read: left out": "ton preset {names} ne peut pas être lu : laissé de côté",
            "your presets {names} cannot be read: left out":
                "tes presets {names} ne peuvent pas être lus : laissés de côté",
            "your theme {names} has mistakes: left out": "ton thème {names} a des erreurs : laissé de côté",
            "your themes {names} have mistakes: left out": "tes thèmes {names} ont des erreurs : laissés de côté",
            "built-in preset": "preset fourni",
            "gallery preset": "preset de la galerie",
            "built-in theme": "thème fourni",
            "gallery theme": "thème de la galerie",
            "your preset": "ton preset",
            "your theme": "ton thème",
            "to use a preset: ccbar load NAME, or gallery/NAME\n"
            "to use a theme: ccbar theme use NAME, or ccbar theme add gallery/NAME":
                "pour un preset : ccbar load NOM, ou gallery/NOM\n"
                "pour un thème : ccbar theme use NOM, ou ccbar theme add gallery/NOM",
            "{n}/{total} · sample data · Ctrl-C to stop": "{n}/{total} · données d'exemple · Ctrl-C pour arrêter",

            # src/ccbar/doctor.py
            "{seconds} s ago": "il y a {seconds} s",
            "{minutes} min ago": "il y a {minutes} min",
            "{hours} h ago": "il y a {hours} h",
            "{days} days ago": "il y a {days} jours",
            "{command}: it takes long each time it runs; make it faster":
                "{command} : il prend du temps à chaque lancement ; rends-le plus rapide",
            "{command}: it runs at each refresh; give it a delay (Run again after, every) or make it faster":
                "{command} : il tourne à chaque rafraîchissement ; donne-lui un délai (Relancer après, every) ou "
                "rends-le plus rapide",
            "git status is slow in this repository: git config core.untrackedCache true and core.fsmonitor true speed "
            "it up, or show the branch alone":
                "git status est lent dans ce dépôt : git config core.untrackedCache true et core.fsmonitor true "
                "l'accélèrent, ou affiche la branche seule",
            "git is slow in this repository": "git est lent dans ce dépôt",
            "{settings} is not valid JSON": "{settings} n'est pas du JSON valide",
            "Claude Code ignores it: fix it ({error})": "Claude Code l'ignore : corrige-le ({error})",
            "ccbar is not installed in Claude Code": "ccbar n'est pas installé dans Claude Code",
            "no statusLine in {settings}: run ccbar install": "pas de statusLine dans {settings} : lance ccbar install",
            "Claude Code runs another status line": "Claude Code lance une autre status line",
            "the status line command points at a missing file: {missing}":
                "la commande de la status line vise un fichier absent : {missing}",
            "run ccbar install again from the copy you use": "relance ccbar install depuis la copie que tu utilises",
            "installed in ": "installé dans ",
            "Claude Code runs another copy of ccbar: {other}": "Claude Code lance une autre copie de ccbar : {other}",
            "this one is {file}; ccbar install makes Claude Code use it":
                "celle-ci est {file} ; ccbar install la fait utiliser par Claude Code",
            "Claude Code runs ccbar.py directly: Python compiles it at every render":
                "Claude Code lance ccbar.py directement : Python le compile à chaque rendu",
            "ccbar install makes each render about 70 ms faster":
                "ccbar install rend chaque rendu environ 70 ms plus rapide",
            "disableAllHooks is on: Claude Code shows no custom status line":
                "disableAllHooks est activé : Claude Code n'affiche aucune status line perso",
            "remove it from {settings}": "retire-le de {settings}",
            "this project sets its own status line: {path}": "ce projet définit sa propre status line : {path}",
            "it replaces yours here: remove its statusLine to see ccbar":
                "elle remplace la tienne ici : retire son statusLine pour voir ccbar",
            "the status line command fails (exit {code})": "la commande de la status line échoue (code {code})",
            "the status line command prints nothing": "la commande de la status line n'affiche rien",
            "check your layout: ccbar preview -s": "vérifie ta disposition : ccbar preview -s",
            "ccbar fails while rendering": "ccbar échoue pendant le rendu",
            "the command works: {n} line in {ms} ms": "la commande marche : {n} ligne en {ms} ms",
            "the command works: {n} lines in {ms} ms": "la commande marche : {n} lignes en {ms} ms",
            "the status line is slow": "la status line est lente",
            "Claude Code waits for it at each update: see the slow elements below":
                "Claude Code l'attend à chaque mise à jour : vois les éléments lents plus bas",
            "the status line command takes more than 10 s": "la commande de la status line prend plus de 10 s",
            "a cmd element probably hangs": "un élément cmd bloque sans doute",
            "the status line command cannot start": "la commande de la status line ne démarre pas",
            "{config} is not valid JSON: the default layout is shown":
                "{config} n'est pas du JSON valide : la disposition par défaut s'affiche",
            "no config yet: the default layout is shown (ccbar opens the editor)":
                "pas encore de config : la disposition par défaut s'affiche (ccbar ouvre l'éditeur)",
            "project config: ": "config du projet : ",
            "its commands are not trusted, so they are not run":
                "ses commandes ne sont pas approuvées, donc pas lancées",
            "ccbar project to read them, ccbar trust to allow them":
                "ccbar project pour les lire, ccbar trust pour les autoriser",
            "{project} is ignored: {error}": "{project} est ignoré : {error}",
            "unknown elements are skipped: ": "éléments inconnus ignorés : ",
            "written by a newer ccbar? ccbar update": "écrits par un ccbar plus récent ? ccbar update",
            "no theme named '{theme}': your terminal's colors are used":
                "aucun thème nommé « {theme} » : les couleurs du terminal sont utilisées",
            "ccbar themes lists them": "ccbar themes les liste",
            "theme '{theme}': ": "thème « {theme} » : ",
            "{element}: its condition '{condition}' is ignored": "{element} : sa condition « {condition} » est ignorée",
            "{element} '{plugin}': it shows nothing": "{element} '{plugin}' : il n'affiche rien",
            "the layout is empty": "la disposition est vide",
            "ccbar to add elements": "ccbar pour ajouter des éléments",
            "with sample data (no call from Claude Code yet)":
                "avec les données d'exemple (pas encore d'appel de Claude Code)",
            "with Claude Code's last input": "avec la dernière entrée de Claude Code",
            "the render takes {ms} {with_what}": "le rendu prend {ms} {with_what}",
            "Claude Code waits for it at each refresh; the heaviest: ":
                "Claude Code l'attend à chaque rafraîchissement ; les plus lourds : ",
            "render: {ms} {with_what}": "rendu : {ms} {with_what}",
            "the heaviest: ": "les plus lourds : ",
            "slow element: {element} ({ms} ms)": "élément lent : {element} ({ms} ms)",
            "{cols} columns": "{cols} colonnes",
            "last call from Claude Code ": "dernier appel de Claude Code ",
            "Claude Code has not run ccbar yet": "Claude Code n'a pas encore lancé ccbar",
            "restart Claude Code: it reads the status line setting when it starts":
                "redémarre Claude Code : il lit le réglage de la status line au démarrage",
            "NO_COLOR is set: no colors (a background shows as reverse video)":
                "NO_COLOR est défini : pas de couleurs (un fond s'affiche en vidéo inverse)",
            "unset NO_COLOR to see them": "retire NO_COLOR pour les voir",
            "ASCII mode is on: no Unicode in the status line": "mode ASCII activé : pas d'Unicode dans la status line",
            "settings (g) or CCBAR_ASCII=0 to turn it off": "réglages (g) ou CCBAR_ASCII=0 pour l'enlever",
            "the locale is not UTF-8 ({encoding}): bars and symbols may show as '?'":
                "la locale n'est pas en UTF-8 ({encoding}) : barres et symboles peuvent s'afficher en « ? »",
            "export LANG=en_US.UTF-8, or turn on ASCII mode in the settings (g)":
                "export LANG=fr_FR.UTF-8, ou active le mode ASCII dans les réglages (g)",
            "hex colors or a theme are used, but this terminal does not say it shows 24-bit color":
                "des couleurs hex ou un thème sont utilisés, mais ce terminal n'annonce pas les couleurs 24 bits",
            "if colors look wrong, use theme none and named colors":
                "si les couleurs sont fausses, prends le thème aucun et des couleurs nommées",
            "the status line command": "la commande de la status line",
            "median of {n} runs": "médiane de {n} essais",
            "Python starts": "démarrage de Python",
            "ccbar loads": "chargement de ccbar",
            "the render": "le rendu",
            "the rest: files, elements, git": "le reste : fichiers, éléments, git",
            "the render, in this process": "le rendu, dans ce processus",
            "each element as in a new process": "chaque élément comme dans un nouveau processus",
            "{n} other element": "{n} autre élément",
            "{n} other elements": "{n} autres éléments",
            "{fails} problem(s) to fix": "{fails} problème(s) à corriger",
            "everything looks fine": "tout a l'air bon",
            " ({warns} warning(s))": " ({warns} avertissement(s))",

            # src/ccbar/editor/add_dialog.py
            "it goes at the start of line {line}, {where} zone": "il va au début de la ligne {line}, zone {where}",
            "it goes after {name} on line {line}, {where} zone": "il va après {name} sur la ligne {line}, zone {where}",
            "on line {line} marks where it goes · ⇧←→ moves it after adding":
                "sur la ligne {line} marque où il va · ⇧←→ le déplace après l'ajout",
            "Add an element": "Ajouter un élément",
            "Search ": "Chercher ",
            "type to search all {n} elements": "tape pour chercher parmi les {n} éléments",
            "{n} match": "{n} résultat",
            "{n} matches": "{n} résultats",
            "no element matches": "aucun élément ne correspond",
            "nothing here": "rien ici",
            "Looks like": "Aperçu",
            "On line {line}": "Ligne {line}",
            "Options": "Options",
            "Needs": "Requiert",
            "what follows goes to the next line": "la suite passe à la ligne en dessous",
            "(empty with this data)": "(vide avec ces données)",

            # src/ccbar/editor/chrome.py
            "Themes": "Thèmes",
            "Presets": "Presets",
            "esc": "échap",
            "all keys": "touches",
            "quit": "quitter",
            "views": "vues",
            "close": "fermer",
            "type": "tape",
            "select": "choisir",
            "move": "bouger",
            "options": "options",
            "add": "ajouter",
            ("delete", "short"): "suppr.",
            "undo": "annuler",
            "save": "sauver",
            "along the line and across zones": "dans la ligne et entre zones",
            "to another line": "vers une autre ligne",
            "done": "terminé",
            "to search": "pour chercher",
            "pick": "choisir",
            "category": "catégorie",
            "add here": "ajouter ici",
            "cancel": "annuler",
            "option": "option",
            "change": "changer",
            "type a value": "taper une valeur",
            "reset": "défaut",
            "next group": "groupe suivant",
            "back to the line": "retour à la ligne",
            "setting": "réglage",
            "what's new": "nouveautés",
            "back": "retour",
            "preview": "aperçu",
            "load": "charger",
            "keep": "garder",
            "search": "chercher",
            "delete yours": "suppr. les tiens",
            "share": "partager",
            "delete": "supprimer",
            "save your layout as…": "sauver sous…",
            "download the gallery": "télécharger la galerie",
            "to filter": "pour filtrer",
            "clear · close": "effacer · fermer",
            "days · projects · models": "jours · projets · modèles",
            "pick a day": "choisir un jour",
            "budgets": "budgets",
            "pick a project": "choisir un projet",
            "pick a model": "choisir un modèle",
            "apply": "appliquer",
            "new from this": "nouveau depuis",
            "edit": "modifier",
            "import": "importer",
            "install and apply": "installer et appliquer",
            "color": "couleur",
            "darker · lighter": "plus sombre · plus clair",
            "type a hex": "taper un hex",
            "discard": "abandonner",
            "keep editing": "continuer",
            "scroll": "défiler",
            "continue": "continuer",
            "look": "regarder",
            "choose": "choisir",
            "skip this step": "passer cette étape",
            "skip all": "tout passer",
            "back to layouts": "retour aux dispositions",
            ("choose", "install"): "valider",
            "back to colors": "retour aux couleurs",
            "not now": "pas maintenant",
            "next": "suivant",
            "field": "champ",
            "clear": "effacer",
            "confirm": "valider",
            "y": "o",
            "yes": "oui",
            "no": "non",
            "save and quit": "sauver et quitter",
            "quit without saving": "ne pas sauver",
            "drag an element with the mouse to move it; double-click opens its options.":
                "glisse un élément à la souris pour le déplacer ; un double-clic ouvre ses options.",
            "y duplicates an element: show its bar on one copy and its reset time on the other.":
                "y duplique un élément : sa barre sur une copie, son heure de reset sur l'autre.",
            "w previews the line at Claude Code's width, and lists what it hides.":
                "w montre la ligne à la largeur de Claude Code, et liste ce qu'elle masque.",
            "p shows your last real Claude Code session instead of the sample.":
                "p montre ta dernière vraie session Claude Code au lieu de l'exemple.",
            "t tries the themes on your layout; ⏎ keeps one, u undoes it.":
                "t essaie les thèmes sur ta disposition ; ⏎ en garde un, u l'annule.",
            "folder {name}": "dossier {name}",
            ("global", "layout"): "globale",
            " (modified)": " (modifié)",
            "unsaved": "non sauvé",
            "sample": "exemple",
            "real": "réel",
            " · raw": " · brut",
            "installed": "installé",
            "not installed": "pas installé",
            "MOVING ": "DÉPLACEMENT ",
            "Tip: ": "Astuce : ",

            # src/ccbar/editor/core.py
            "nothing to undo": "rien à annuler",
            "undone · U to redo": "annulé · U pour rétablir",
            "nothing to redo": "rien à rétablir",
            "redone": "rétabli",
            "preview at the editor's width": "aperçu à la largeur de l'éditeur",
            "preview at": "aperçu à",
            "elements are shrunk and hidden as in Claude Code": "éléments réduits et masqués comme dans Claude Code",
            "Claude Code's width ({cols})": "la largeur de Claude Code ({cols})",
            "Terminal too small for ccbar (min 60×16)": "Terminal trop petit pour ccbar (min 60×16)",
            "(empty line · a to add an element)": "(ligne vide · a pour y ajouter un élément)",
            "{cols} cols": "{cols} col.",
            "… {n} rows (↑↓ to scroll)": "… {n} rangées (↑↓ pour défiler)",
            "at {cols} columns, hidden: ": "à {cols} colonnes, masqués : ",
            "line": "ligne",
            "nothing": "rien",
            " · wider than the editor: the end is cut here": " · plus large que l'éditeur : la fin est coupée ici",
            " added · ⇧+arrows to place it · ⏎ for its options":
                " ajouté · ⇧+flèches pour le placer · ⏎ pour ses options",
            "duplicated · pick which parts each copy shows (⏎) and place them anywhere":
                "dupliqué · règle les morceaux affichés de chaque copie (⏎) et place-les où tu veux",
            "Delete line {line} and its {n} elements?": "Supprimer la ligne {line} et ses {n} éléments ?",
            "saved to": "sauvegardé dans",
            "no real data yet: install (i), then send a message in Claude Code":
                "pas encore de données réelles : installe (i) puis envoie un message dans Claude Code",
            "installed in settings.json · shows up at Claude Code's next refresh":
                "installé dans settings.json · visible au prochain rafraîchissement de Claude Code",
            "Reset to the default layout?": "Revenir à la configuration par défaut ?",
            "Unsaved changes: save them before quitting?": "Modifications non sauvées : les sauver avant de quitter ?",

            # src/ccbar/editor/editor.py
            "{path} runs commands you have not trusted: check them with ccbar project, then ccbar trust":
                "{path} lance des commandes non approuvées : vérifie-les avec ccbar project, puis ccbar trust",
            "The editor needs curses, which Windows' Python lacks: pip install windows-curses (pipx and pip\n"
            "installs of ccbar-statusline bring it). ccbar preview, load and the other commands work without it.":
                "L'éditeur a besoin de curses, absent du Python de Windows : pip install windows-curses (les "
                "installations\n"
                "pipx et pip de ccbar-statusline l'apportent). ccbar preview, load et les autres commandes marchent "
                "sans.",
            "usage: ccbar edit FILE (no {project_file} here or in a parent folder)":
                "usage : ccbar edit FICHIER (aucun {project_file} ici ni plus haut)",

            # src/ccbar/editor/input.py
            "{name} moved · u to undo": "{name} déplacé · u pour annuler",
            " (y/n)": " (o/n)",

            # src/ccbar/editor/inspector.py
            "· line {line} · {zone} zone · {ordinal} of {n}": "· ligne {line} · zone {zone} · {ordinal} sur {n}",
            "(not shown at this width)": "(pas affiché à cette largeur)",
            "unknown element": "élément inconnu",
            "Line {line}": "Ligne {line}",
            "· empty": "· vide",
            "Empty line · a adds an element · D deletes the line":
                "Ligne vide · a y ajoute un élément · D supprime la ligne",
            "always": "toujours",
            "global": "global",
            "Margins": "Marges",
            "… {more} more: ⏎": "… {more} de plus : ⏎",
            "all options": "toutes les options",
            "background": "fond",
            "{n} lines · {count} elements · ": "{n} lignes · {count} éléments · ",
            "theme  ": "thème  ",
            "none (terminal colors)": "aucun (couleurs du terminal)",
            "render ": "rendu  ",
            "· options · changes show above as you type": "· options · les changements s'affichent au-dessus",
            "the canvas shows it with the sample": "le canevas le montre avec l'exemple",
            "the canvas shows it with your last session": "le canevas le montre avec ta dernière session",
            "{label}: ": "{label} : ",
            "Color choices": "Couleurs",
            "auto  #hex  … {more} more with ←→": "auto  #hex  … {more} de plus avec ←→",
            "Color: a name or #rrggbb": "Couleur : un nom ou #rrvvbb",
            "not a color: {color}": "pas une couleur : {color}",
            "{label}: back to its default": "{label} : retour au défaut",

            # src/ccbar/editor/key_list.py
            "Select & move": "Choisir et bouger",
            "select an element": "choisir un élément",
            "the same": "pareil",
            "⇧+arrows": "⇧+flèches",
            "move it": "le déplacer",
            "move mode": "mode déplacement",
            "click": "clic",
            "drag": "glisser",
            "move with the mouse": "déplacer à la souris",
            "double-click": "double-clic",
            "its options": "ses options",
            "wheel": "molette",
            "line to line": "de ligne en ligne",
            "In the views": "Dans les vues",
            "Themes: new from it": "Thèmes : nouveau depuis",
            "Themes: edit colors": "Thèmes : modif. couleurs",
            "Themes: delete yours": "Thèmes : suppr. les tiens",
            "Themes: import colors": "Thèmes : importer",
            "share to the gallery": "partager à la galerie",
            "Usage: budgets": "Usage : budgets",
            "Settings: this folder": "Réglages : ce dossier",
            "Home End": "Début Fin",
            "first, last row": "1re, dernière ligne",
            "Edit": "Modifier",
            "add an element": "ajouter un élément",
            "duplicate": "dupliquer",
            "redo": "rétablir",
            "Lines": "Lignes",
            "new line below": "nouvelle ligne dessous",
            "delete the line": "supprimer la ligne",
            "Preview": "Aperçu",
            "real session / sample": "vraie session / exemple",
            "width": "largeur",
            "raw, as Claude Code shows it": "brut, comme Claude Code",
            "Views": "Vues",
            "next view": "vue suivante",
            "previous view": "vue précédente",
            "presets": "presets",
            "themes": "thèmes",
            "usage": "usage",
            "settings": "réglages",
            "search a list": "chercher dans une liste",
            "this list": "cette liste",
            "save as a preset": "sauver comme preset",
            "show it in Claude Code": "l'afficher dans Claude Code",
            "back to the default": "revenir au défaut",
            "New in 2.9:": "Nouveau en 2.9 :",
            "a, then Claude at work: what Claude is doing.": "a, puis Claude au travail : ce que fait Claude.",
            "All keys": "Toutes les touches",
            "· the line at the bottom shows the ones for what you are doing":
                "· la ligne du bas montre celles de ce que tu fais",

            # src/ccbar/editor/news_view.py
            "Nothing new to tell for this version.": "Rien de neuf à dire pour cette version.",
            "What's new in ccbar {version}": "Les nouveautés de ccbar {version}",
            "· since your last update": "· depuis ta dernière mise à jour",
            "· the last versions": "· les dernières versions",

            # src/ccbar/editor/options.py
            "(empty)": "(vide)",
            "never": "jamais",
            "each refresh": "chaque rafraîchissement",
            ("Frame", "short"): "Cadre",
            "Join previous": "Lien au précédent",
            "Left margin": "Marge gauche",
            "Right margin": "Marge droite",
            "Hide if narrow": "Masquer si étroit",
            "Show only if": "Seulement si",
            "Width": "Largeur",
            "Forecast": "Prévision",
            "Tokens": "Tokens",
            "Points": "Points",
            "Current value": "Valeur actuelle",
            "Show the command": "Montrer la commande",
            "Period name": "Nom de la période",
            "Show from": "Afficher dès",
            "Date format": "Format de date",
            "Command": "Commande",
            "Run again after": "Relancer après",
            "Plugin": "Plugin",
            "Pattern": "Motif",
            "Title": "Titre",
            "Symbol": "Symbole",
            "Ahead / behind": "Avance / retard",
            "From the project": "Depuis le projet",
            "Amount": "Montant",
            "In progress": "En cours",
            "When all done": "Tout fini",
            "Target": "Cible",
            "Descriptions": "Descriptions",
            "Since": "Depuis",
            "Charging": "En charge",
            "On battery only": "Sur batterie",
            "The text's color; auto follows the level: green, then yellow, then red.":
                "La couleur du texte ; auto suit le niveau : vert, puis jaune, puis rouge.",
            "A background behind the element; none keeps the terminal's.":
                "Un fond derrière l'élément ; aucun garde celui du terminal.",
            "Normal, bold or dim text.": "Texte normal, gras ou atténué.",
            "Brackets around the element: [ ] ( ) ⟨ ⟩…": "Des crochets autour de l'élément : [ ] ( ) ⟨ ⟩…",
            "A text shown before the value, like 5h before a quota.":
                "Un texte affiché avant la valeur, comme 5h avant un quota.",
            "What links it to the element before: the separator, a space or nothing.":
                "Ce qui le lie à l'élément d'avant : le séparateur, une espace ou rien.",
            "Spaces added on its left.": "Espaces ajoutées à sa gauche.",
            "Spaces added on its right.": "Espaces ajoutées à sa droite.",
            "When the line is too narrow, the highest numbers go first; never keeps it.":
                "Quand la ligne est trop étroite, les plus grands numéros partent d'abord ; jamais le garde.",
            "Show it only when this holds: branch=main, model=*opus*, !agent… Empty: always.":
                "Ne l'afficher que si c'est vrai : branch=main, model=*opus*, !agent… Vide : toujours.",
            "Its width in characters; 0: no bar (a rule: the whole line).":
                "Sa largeur en caractères ; 0 : pas de barre (un trait : toute la ligne).",
            "The look of the bar.": "L'allure de la barre.",
            "Show the percentage.": "Afficher le pourcentage.",
            "Show the tokens used, out of the window's size.":
                "Afficher les tokens utilisés, sur la taille de la fenêtre.",
            "Show when the window resets.": "Afficher l'heure de remise à zéro.",
            "Show the time left until the reset.": "Afficher le temps restant avant la remise à zéro.",
            "Where it will be at the end, at the current pace.": "Où il en sera à la fin, au rythme actuel.",
            "Which days it adds up.": "Quels jours il additionne.",
            "All the sessions, or only this project's or this model's.":
                "Toutes les sessions, ou seulement celles de ce projet ou de ce modèle.",
            "What the sparkline follows.": "Ce que suit le mini-graphe.",
            "How many points the sparkline keeps, one character each.":
                "Combien de points garde le mini-graphe, un caractère chacun.",
            "Show what it follows before the sparkline.": "Afficher ce qu'il suit avant le mini-graphe.",
            "Show the current value after the sparkline.": "Afficher la valeur actuelle après le mini-graphe.",
            "Add the command that updates: ccbar update.": "Ajouter la commande qui met à jour : ccbar update.",
            "Show the period's name before the amount.": "Afficher le nom de la période avant le montant.",
            "Show the number of changed files ●.": "Afficher le nombre de fichiers modifiés ●.",
            "Show the commits ahead ↑ and behind ↓ the remote.": "Afficher les commits d'avance ↑ et de retard ↓.",
            "Show the stashes ⚑.": "Afficher les stashs ⚑.",
            "The whole path instead of the folder's name.": "Le chemin entier au lieu du nom du dossier.",
            "The path from the folder Claude Code started in: my-app/src.":
                "Le chemin depuis le dossier où Claude Code a démarré : my-app/src.",
            "The names of the folders instead of how many there are.": "Le nom des dossiers au lieu de leur nombre.",
            "Also a worktree made with git worktree add, outside a worktree session.":
                "Aussi un worktree créé par git worktree add, hors d'une session worktree.",
            "Show how many requests missed the cache.": "Afficher combien de requêtes ont raté le cache.",
            "Show the amount spent and the limit, in dollars: $60/$500.":
                "Afficher le montant dépensé et la limite, en dollars : $60/$500.",
            "Show the task Claude is working on.": "Afficher la tâche sur laquelle Claude travaille.",
            "Keep the list once every task is done, in green.":
                "Garder la liste une fois toutes les tâches finies, en vert.",
            "Show what the tool works on: a file, a command, a search.":
                "Afficher sur quoi l'outil travaille : un fichier, une commande, une recherche.",
            "Show how many tools Claude called in the session.":
                "Afficher combien d'outils Claude a appelés dans la session.",
            "What each subagent does instead of how many there are.":
                "Ce que fait chaque sous-agent au lieu de leur nombre.",
            "Show how long ago the context was last compacted.": "Afficher depuis quand le contexte a été compacté.",
            "Show ↑ while the battery charges.": "Afficher ↑ pendant que la batterie charge.",
            "Hide it while the computer is plugged in.": "Le masquer quand l'ordinateur est branché.",
            "Show the CI checks of the pull request: ✓ passed, ● running, ✗ failed. Needs gh.":
                "Afficher les checks de CI de la pull request : ✓ passés, ● en cours, ✗ échoués. Il faut gh.",
            "A strftime format like %H:%M or %a %d; empty picks one.":
                "Un format strftime comme %H:%M ou %a %d ; vide en choisit un.",
            "The text it shows.": "Le texte qu'il affiche.",
            "A shell command; it gets the session's JSON on stdin, its first line shows.":
                "Une commande shell ; elle reçoit le JSON de la session sur stdin, sa première ligne s'affiche.",
            "The name of a file of ~/.config/ccbar/elements, without .py; its render() says what shows.":
                "Le nom d'un fichier de ~/.config/ccbar/elements, sans .py ; son render() dit ce qui s'affiche.",
            'A text given to render() as options["arg"]: one file, several uses.':
                'Un texte donné à render() dans options["arg"] : un fichier, plusieurs usages.',
            "Keep its output this many seconds instead of running it at each refresh; 0: each refresh.":
                "Garder sa sortie autant de secondes au lieu de la lancer à chaque rafraîchissement ; 0 : à chaque "
                "fois.",
            "The pattern the rule repeats.": "Le motif que le trait répète.",
            "A title inside the rule; empty: none.": "Un titre dans le trait ; vide : aucun.",
            "Where the title sits in the rule.": "Où le titre se place dans le trait.",
            "The title's color.": "La couleur du titre.",
            "←→ picks one, ⏎ types any.": "←→ en choisit un, ⏎ en tape un.",
            "How many times the symbol repeats.": "Combien de fois le symbole se répète.",
            "A space on each side of it.": "Une espace de chaque côté.",
            "Appearance": "Apparence",
            "Spacing": "Espacement",
            "Visibility": "Visibilité",
            "From {yellow} the {name} turns yellow, from {red} red. ":
                "Dès {yellow} : {name} en jaune, dès {red} en rouge. ",
            "From {yellow} the {name} turns yellow. ": "Dès {yellow} : {name} en jaune. ",
            "From {red} the {name} turns red. ": "Dès {red} : {name} en rouge. ",
            "0 uses the global thresholds.": "0 garde les seuils globaux.",
            "0 turns that step off.": "0 désactive ce palier.",
            "Hidden until the value reaches this ({unit}); 0 shows it always.":
                "Masqué tant que la valeur n'atteint pas ce seuil ({unit}) ; 0 l'affiche toujours.",
            "The forecast's pace: since the window started, the recent one (the last {span}), or the sooner of the "
            "two, which sees a sudden burst early.":
                "Le rythme de la prévision : depuis le début de la fenêtre, le récent (les dernières {span}), ou le "
                "plus tôt des deux, qui voit tôt un emballement soudain.",

            # src/ccbar/editor/presets_view.py
            "Save the layout as preset:": "Sauver la disposition comme preset :",
            "Replace preset '{name}'?": "Remplacer le preset « {name} » ?",
            "Yours": "Les tiens",
            "Built-in": "Fournis",
            "Gallery": "Galerie",
            "preset '{name}' loaded · s to keep it · u to undo":
                "preset « {name} » chargé · s pour le garder · u pour annuler",
            "downloading the gallery…": "téléchargement de la galerie…",
            "'{name}' runs commands: ccbar load gallery/{name} shows them first":
                "« {name} » lance des commandes : ccbar load gallery/{name} les montre d'abord",
            "Replace your preset '{name}' with the gallery's?":
                "Remplacer ton preset « {name} » par celui de la galerie ?",
            "d deletes your own presets only": "d ne supprime que tes propres presets",
            "Delete preset '{name}'?": "Supprimer le preset « {name} » ?",
            "preset '{name}' deleted": "preset « {name} » supprimé",
            "'{name}' is one of yours already": "« {name} » est déjà à toi",
            "'{name}' is one of your presets now · ⏎ loads it": "« {name} » fait partie de tes presets · ⏎ le charge",
            "Keep a copy of '{name}' as:": "Garder une copie de « {name} » sous :",
            "Replace preset '{new}'?": "Remplacer le preset « {new} » ?",
            "kept as your preset '{new}' · ⏎ loads it": "gardé dans ton preset « {new} » · ⏎ le charge",
            "saved just now": "sauvé à l'instant",
            "saved ": "sauvé ",
            "No preset matches: this is your layout": "Aucun preset ne correspond : voici ta disposition",
            "Your layout as it is now": "Ta disposition telle qu'elle est",
            " — ⏎ saves it as one of your presets": " — ⏎ la garde parmi tes presets",
            "gallery: ": "galerie : ",
            "Your layout": "Ta disposition",
            " — ⏎ downloads the gallery: presets made by others":
                " — ⏎ télécharge la galerie : des presets faits par d'autres",
            " — this is your layout": " — voici ta disposition",
            "Previewing ": "Aperçu de ",
            ", your current layout": ", ta disposition actuelle",
            " — as saved, without your unsaved changes": " — telle que sauvée, sans tes changements",
            " with your session — nothing changes until you load it":
                " avec ta session — rien ne change tant que tu ne le charges pas",
            "also yours": "aussi à toi",
            "current · unsaved changes": "actuel · changements non sauvés",
            "current": "actuel",
            "nothing matches '{query}'": "rien ne correspond à « {query} »",
            "+ save the current layout as…": "+ sauver la disposition actuelle sous…",
            "↓ gallery: presets made by others": "↓ galerie : presets faits par d'autres",
            "No match": "Aucun résultat",
            "No preset has '{query}' in its name or description.":
                "Aucun preset n'a « {query} » dans son nom ou sa description.",
            "clear the search": "effacer la recherche",
            "· presets made by others": "· presets faits par d'autres",
            "Status lines that people made with ccbar and shared, from the ccbar repository on GitHub.":
                "Des lignes de statut faites avec ccbar et partagées, depuis le dépôt de ccbar sur GitHub.",
            "try again": "réessayer",
            "download the list": "télécharger la liste",
            "· as it is now": "· telle qu'elle est",
            "Keep it as a preset, to come back to it later or to share it.":
                "Garde-la comme preset, pour y revenir plus tard ou la partager.",
            "· from the gallery": "· de la galerie",
            "· built-in": "· fourni",
            "· yours": "· à toi",
            "Your layout before the last preset you loaded": "Ta disposition d'avant le dernier preset chargé",
            "by ": "par ",
            "Your current layout, with unsaved changes": "Ta disposition actuelle, avec des changements non sauvés",
            "Your current layout": "Ta disposition actuelle",
            "Elements": "Éléments",
            "Commands": "Commandes",
            ("none", "commands"): "aucune",
            "{n}, removed until you load it with ccbar load gallery/{name}":
                "{n}, retirées tant que tu ne le charges pas avec ccbar load gallery/{name}",
            "keeps yours": "garde le tien",
            " · made with {made}": " · fait avec {made}",
            "save it as one of your presets": "la garder parmi tes presets",
            ("share it to the gallery", "layout"): "la proposer à la galerie",
            "load it (your layout goes to autosave)": "le charger (ta disposition va dans autosave)",
            "share it to the gallery": "le proposer à la galerie",
            "delete it": "le supprimer",
            "keep a copy as one of your presets": "en garder une copie dans tes presets",
            "keep it as one of your presets": "le garder dans tes presets",

            # src/ccbar/editor/settings_view.py
            "Look": "Apparence",
            "Thresholds": "Seuils",
            "Size": "Taille",
            "This folder": "Ce dossier",
            "Gives the named colors its own shades; hex colors stay as they are. t shows each theme on your layout "
            "before you pick one.":
                "Donne ses teintes aux couleurs nommées ; les couleurs hex restent telles quelles. t montre chaque "
                "thème sur ta disposition avant de choisir.",
            "Goes between the elements linked by the separator (an element's Link option). ⏎ types your own.":
                "Se place entre les éléments liés par le séparateur (l'option Lien d'un élément). ⏎ pour taper le "
                "tien.",
            "The separator's color; default is the terminal's text color.":
                "La couleur du séparateur ; défaut est celle du texte du terminal.",
            "Normal, dim or bold: dim keeps the separators in the background.":
                "Normal, atténué ou gras : atténué laisse les séparateurs en retrait.",
            "Draws everything with ASCII stand-ins of the same width, for terminals and fonts without Unicode.":
                "Dessine tout avec des équivalents ASCII de même largeur, pour les terminaux et polices sans Unicode.",
            "The language of ccbar's texts; auto follows your system's (LANG), and CCBAR_LANG comes before both. It "
            "applies the next time ccbar starts: the status line at its next refresh, the editor when you open it "
            "again.":
                "La langue des textes de ccbar ; auto suit celle du système (LANG), et CCBAR_LANG passe avant les "
                "deux. Elle s'applique au prochain lancement de ccbar : la status line à son prochain "
                "rafraîchissement, l'éditeur quand tu le rouvres.",
            "Percentages (context, quotas, budgets) turn yellow from here. An element can have its own threshold.":
                "Les pourcentages (contexte, quotas, budgets) passent en jaune dès ce seuil. Un élément peut avoir le "
                "sien.",
            "Percentages turn red from here. An element can have its own threshold.":
                "Les pourcentages passent en rouge dès ce seuil. Un élément peut avoir le sien.",
            "The width the status line fills, in columns; auto follows Claude Code's width.":
                "La largeur que remplit la status line, en colonnes ; auto suit la largeur de Claude Code.",
            "Blank columns Claude Code adds on the left of the status line; ccbar leaves room for them.":
                "Les colonnes vides que Claude Code ajoute à gauche de la status line ; ccbar leur laisse la place.",
            "Claude Code draws the status line again every so many seconds, so times and quotas stay current; off "
            "draws it only as the session changes.":
                "Claude Code redessine la status line toutes les tant de secondes, pour que les heures et les quotas "
                "restent à jour ; non la redessine seulement quand la session change.",
            "The {spent} element and the Usage view compare today's cost with it; 0 means no budget.\n"
            "Alerts, when on, also warn you once a budget is passed.":
                "L'élément {spent} et la vue Usage y comparent le coût du jour ; 0 veut dire aucun budget.\n"
                "Les alertes, si elles sont activées, préviennent aussi quand un budget est dépassé.",
            "The same for the week, from Monday (the last 7 days use it too); 0 means no budget.":
                "Pareil pour la semaine, depuis lundi (les 7 derniers jours aussi) ; 0 veut dire aucun budget.",
            "The same for the calendar month; 0 means no budget.":
                "Pareil pour le mois civil ; 0 veut dire aucun budget.",
            "A desktop notification when a quota reaches the alert level or a budget is passed, once per window, "
            "whatever the number of sessions.":
                "Une notification de bureau quand un quota atteint le seuil d'alerte ou qu'un budget est dépassé, une "
                "fois par fenêtre, quel que soit le nombre de sessions.",
            "The quota percentage that sends an alert, when the alerts are on.":
                "Le pourcentage de quota qui déclenche une alerte, quand les alertes sont activées.",
            "An alert when a quota or the context will be full within so many minutes at the current pace, once per "
            "window, when the alerts are on; off sends none.":
                "Une alerte quand un quota ou le contexte sera plein dans ce nombre de minutes au rythme actuel, une "
                "fois par fenêtre, quand les alertes sont activées ; avec « non », aucune.",
            "The quotas' pace for warning ahead: since the window started, the recent one (the last {span_5h} for 5h, "
            "{span_7d} for the week), or the sooner of the two, which warns early of a burst. A quota's Pace option "
            "chooses the same for its forecast.":
                "Le rythme des quotas pour prévenir avant : depuis le début de la fenêtre, le récent (les dernières "
                "{span_5h} pour le 5h, {span_7d} pour la semaine), ou le plus tôt des deux, qui prévient tôt d'un "
                "emballement. L'option Rythme d'un quota fait le même choix pour sa prévision.",
            "An alert as a quota is available again: when its window resets after reaching this percentage, once per "
            "window, when the alerts are on; off sends none. A ccbar waits in the background for the reset.":
                "Une alerte quand un quota est de nouveau disponible : quand sa fenêtre repart à zéro après avoir "
                "atteint ce pourcentage, une fois par fenêtre, quand les alertes sont activées ; avec « non », "
                "aucune. Un ccbar attend le reset en arrière-plan.",
            "this folder has its own layout: you edit {path}":
                "ce dossier a sa propre disposition : tu modifies {path}",
            "{path} applies here, but has commands not trusted or an error: you edit the global layout":
                "{path} s'applique ici, mais a des commandes non approuvées ou une erreur : tu modifies la "
                "disposition globale",
            "Claude Code shows your global layout in {folder}. f gives this folder its own: this layout, in a "
            ".ccbar.json there (as ccbar project init), which the editor then edits and saves.":
                "Claude Code montre ta disposition globale dans {folder}. f donne à ce dossier la sienne : cette "
                "disposition, dans un .ccbar.json (comme ccbar project init), que l'éditeur modifie et sauvegarde "
                "ensuite.",
            "Claude Code shows this folder's own layout in {folder}, from its .ccbar.json: the editor edits and saves "
            "it. f removes the file, after asking: back to the global layout.":
                "Claude Code montre la disposition propre à ce dossier dans {folder}, d'après son .ccbar.json : "
                "l'éditeur la modifie et la sauvegarde. f supprime le fichier, après confirmation : retour à la "
                "disposition globale.",
            "{folder} has its own layout, which the editor does not edit (ccbar project tells why). f removes its "
            ".ccbar.json, after asking: back to the global layout.":
                "{folder} a sa propre disposition, que l'éditeur ne modifie pas (ccbar project dit pourquoi). f "
                "supprime son .ccbar.json, après confirmation : retour à la disposition globale.",
            "back to the global layout": "revenir à la disposition globale",
            "use this layout here": "l'utiliser pour ce dossier",
            "this folder has its own layout now: {path}": "ce dossier a maintenant sa propre disposition : {path}",
            "Back to the global layout? It removes {path}": "Revenir à la disposition globale ? Cela supprime {path}",
            "removed {path}: back to the global layout": "{path} supprimé : retour à la disposition globale",
            ("its own", "layout"): "dédiée",
            "installed in Claude Code": "installé dans Claude Code",
            "not installed in Claude Code": "pas installé dans Claude Code",
            "not showing? ": "pas affiché ? ",
            "Your layout — settings apply to every line and show here as you change them":
                "Ta disposition — les réglages valent pour chaque ligne et s'affichent ici dès que tu les changes",
            "About": "À propos",
            "· for the whole status line": "· pour toute la status line",

            # src/ccbar/editor/share_dialog.py
            "your preset {name}": "ton preset {name}",
            "your layout as it is now": "ta disposition telle qu'elle est",
            "'{name}' comes with ccbar: s keeps a copy of yours, which P then shares":
                "« {name} » est fourni avec ccbar : s en garde une copie à toi, que P partage ensuite",
            "'{name}' is in the gallery already": "« {name} » est déjà dans la galerie",
            "P shares one of your presets, or your layout (its row is under yours)":
                "P partage un de tes presets, ou ta disposition (sa ligne est sous les tiens)",
            "your theme {name}": "ton thème {name}",
            "'{name}' comes with ccbar: n makes a theme of yours from it, which P then shares":
                "« {name} » est fourni avec ccbar : n en fait un thème à toi, que P partage ensuite",
            "P shares one of your themes: highlight one": "P partage un de tes thèmes : mets-en un en surbrillance",
            "not shared": "pas partagé",
            "checking the gallery's names…": "vérification des noms de la galerie…",
            "no answer": "pas de réponse",
            "opened in your browser: check it and press Submit":
                "ouvert dans ton navigateur : relis et clique sur Submit",
            "copy the link into a browser, then press Submit":
                "copie le lien dans un navigateur, puis clique sur Submit",
            "Sharing ": "Partage de ",
            " — the gallery shows it on its default layout, with sample data":
                " — la galerie l'affiche sur sa disposition par défaut, avec des données d'exemple",
            " — the gallery shows it with sample data": " — la galerie l'affiche avec des données d'exemple",
            "Shared": "Partagé",
            "No browser opened: open this link in one, check it and press Submit:":
                "Aucun navigateur ouvert : ouvre ce lien dans un navigateur, relis et clique sur Submit :",
            "Opened in your browser: check it and press Submit.":
                "Ouvert dans ton navigateur : relis et clique sur Submit.",
            "No browser opened: open the link in one, check it and press Submit.":
                "Aucun navigateur ouvert : ouvre le lien dans un navigateur, relis et clique sur Submit.",
            "The link, too long to show here, is in:": "Le lien, trop long pour s'afficher ici, est dans :",
            "Cannot share": "Partage impossible",
            "This theme": "Ce thème",
            "This layout": "Cette disposition",
            "{what} cannot go into the gallery:": "{what} ne peut pas aller dans la galerie :",
            "Change it, then P again. esc closes.": "Modifie-le, puis P à nouveau. échap ferme.",
            "Share to the gallery": "Partager dans la galerie",
            "Name": "Nom",
            "Description": "Description",
            "you can share anyway · ": "tu peux partager quand même · ",
            "no such name in the gallery yet": "ce nom n'est pas encore dans la galerie",
            "Only its colors are shared.": "Seules ses couleurs sont partagées.",
            "Only the layout and its look are shared: not your theme, budgets or alerts.":
                "Seuls la disposition et son apparence sont partagées : ni ton thème, ni tes budgets, ni tes alertes.",
            "opens a prefilled GitHub issue in your browser; it becomes public once you submit it":
                "ouvre une issue GitHub préremplie dans ton navigateur ; elle devient publique une fois envoyée",

            # src/ccbar/editor/theme_editor.py
            "Base": "Base",
            "Colors": "Couleurs",
            "Accents": "Accents",
            "e edits a theme: highlight one first": "e modifie un thème : mets-en un en surbrillance",
            "{made}: a copy of {name}, yours to edit": "{made} : une copie de {name}, à toi de la modifier",
            "{name} saved · {n} of 19 colors its own": "{name} sauvé · {n} couleurs sur 19 à lui",
            " · your status line follows": " · ta status line suit",
            " · ⏎ in Themes applies it": " · ⏎ dans Thèmes l'applique",
            "Unsaved colors: save them?": "Couleurs non sauvées : les sauver ?",
            "colors of {theme} left as they were": "couleurs de {theme} laissées telles quelles",
            "as light as it goes": "on ne peut pas plus clair",
            "as dark as it goes": "on ne peut pas plus sombre",
            "{name}: a hex color, #rgb or #rrggbb": "{name} : une couleur hex, #rvb ou #rrvvbb",
            "not a hex color: {typed} (#rgb or #rrggbb, e.g. #d97757)":
                "pas une couleur hex : {typed} (#rvb ou #rrvvbb, par ex. #d97757)",
            "{name}: back to the terminal's {color}": "{name} : retour au {color} du terminal",
            "{name}: back to {base}'s {color}": "{name} : retour à celui de {base}, {color}",
            "Editing ": "Modification de ",
            ", your current theme — s saves it, and your status line follows":
                ", ton thème actuel — s le sauve, et ta status line suit",
            " on your layout — s saves it, ⏎ in Themes applies it":
                " sur ta disposition — s le sauve, ⏎ dans Thèmes l'applique",
            "· from none": "· sans thème de base",
            "· from {base}": "· depuis {base}",
            "Colors of {theme}": "Couleurs de {theme}",
            "from none": "du terminal",
            "from {base}": "de {base}",
            "From none: the terminal's own {name}, shown here with its usual shade. ←→ makes it darker or lighter, ⏎ "
            "types a hex.":
                "Sans thème : le {name} du terminal, montré ici dans sa teinte habituelle. ←→ l'assombrit ou "
                "l'éclaircit, ⏎ pour taper un hex.",
            "As in {base}. ←→ makes it darker or lighter keeping its hue, ⏎ types a hex.":
                "Comme dans {base}. ←→ l'assombrit ou l'éclaircit en gardant sa teinte, ⏎ pour taper un hex.",
            "Yours: the terminal has {color}, r goes back to it.": "À toi : le terminal a {color}, r y revient.",
            "Yours: {base} has {color}, r goes back to it.": "À toi : {base} a {color}, r y revient.",

            # src/ccbar/editor/themes_view.py
            "theme {picked}: already yours": "thème {picked} : déjà le tien",
            "theme {picked} · s to save · u to undo": "thème {picked} · s pour sauver · u pour annuler",
            "downloading the theme gallery…": "téléchargement de la galerie de thèmes…",
            "Replace your theme '{name}' with the gallery's?":
                "Remplacer ton thème « {name} » par celui de la galerie ?",
            "{base} is not yours: edit a copy of it, named:": "{base} n'est pas à toi : modifier une copie, nommée :",
            "A new theme of yours, from {base}, named:": "Un nouveau thème à toi, depuis {base}, nommé :",
            "Replace your theme '{name}'?": "Remplacer ton thème « {name} » ?",
            "theme '{name}' made from {base} · e edits its colors · ⏎ applies it":
                "thème « {name} » fait depuis {base} · e modifie ses couleurs · ⏎ l'applique",
            "Import a scheme, file:": "Importer un schéma, fichier :",
            "Name of the theme:": "Nom du thème :",
            "theme '{name}' imported · ⏎ applies it": "thème « {name} » importé · ⏎ l'applique",
            "{n} color made easier to read": "{n} couleur rendue plus lisible",
            "{n} colors made easier to read": "{n} couleurs rendues plus lisibles",
            "d deletes your own themes only": "d ne supprime que tes propres thèmes",
            "Delete theme '{name}'?": "Supprimer le thème « {name} » ?",
            "theme '{name}' deleted": "thème « {name} » supprimé",
            " · your layout still names it: the terminal's colors until you pick another":
                " · ta disposition le nomme encore : couleurs du terminal tant que tu n'en choisis pas un autre",
            "n starts from a theme: highlight one first": "n part d'un thème : mets-en un en surbrillance",
            "No theme matches: this is your layout": "Aucun thème ne correspond : voici ta disposition",
            " — ⏎ downloads the gallery: themes made by others":
                " — ⏎ télécharge la galerie : des thèmes faits par d'autres",
            ("Previewing ", "none"): "Aperçu : ",
            ", your current theme": ", ton thème actuel",
            " on your layout — nothing changes until you apply it":
                " sur ta disposition — rien ne change tant que tu ne l'appliques pas",
            "none yet: n makes one from a theme": "aucun : n en fait un depuis un thème",
            "↓ gallery: themes made by others": "↓ galerie : thèmes faits par d'autres",
            "No theme has '{query}' in its name.": "Aucun thème n'a « {query} » dans son nom.",
            "· themes made by others": "· thèmes faits par d'autres",
            "Themes that people made with ccbar and shared, from the ccbar repository on GitHub.":
                "Des thèmes faits avec ccbar et partagés, depuis le dépôt de ccbar sur GitHub.",
            "Palette": "Palette",
            "none: your terminal's own colors": "aucune : celles de ton terminal",
            "{n} named colors; your elements keep theirs": "{n} couleurs nommées ; tes éléments gardent les leurs",
            "File": "Fichier",
            "install it, then apply it (one step to undo)": "l'installer, puis l'appliquer (un pas à annuler)",
            "keep it (it is your theme)": "le garder (c'est ton thème)",
            "apply it (one step to undo)": "l'appliquer (un pas à annuler)",
            "a new theme of yours, starting from this one": "un nouveau thème à toi, à partir de celui-ci",
            "edit its colors": "modifier ses couleurs",
            "edit its colors in a copy of yours": "modifier ses couleurs dans une copie à toi",
            "delete (yours only)": "supprimer (les tiens seulement)",

            # src/ccbar/editor/usage_view.py
            "Today": "Aujourd'hui",
            "This week": "Cette semaine",
            "This month": "Ce mois",
            " of {budget}": " sur {budget}",
            "Days": "Jours",
            "Projects": "Projets",
            "Models": "Modèles",
            "last {days} days · ${total}": "{days} derniers jours · ${total}",
            " · ${per_day} a working day": " · ${per_day} par jour travaillé",
            "No spending in the last 28 days.": "Aucune dépense ces 28 derniers jours.",
            "No usage yet: ccbar notes what your sessions spend each time Claude Code renders the status line.":
                "Pas encore d'usage : ccbar note ce que tes sessions dépensent à chaque rendu de la status line.",
            "{first}-{last} of {n}": "{first}-{last} sur {n}",
            "budget {budget}": "budget {budget}",
            " · {pct}% of the day's budget": " · {pct} % du budget du jour",
            " over {days} days · {pct}% of all": " en {days} jours · {pct} % du total",
            "Nothing spent that day.": "Rien de dépensé ce jour-là.",
            "No split by project or model recorded for that day.":
                "Aucune répartition par projet ou modèle notée ce jour-là.",
            "… {hidden} more": "… {hidden} de plus",
            "set the budgets": "régler les budgets",
            "exports it all": "exporte tout",

            # src/ccbar/editor/welcome.py
            "installed: Claude Code shows it at its next refresh":
                "installé : Claude Code l'affiche à son prochain rafraîchissement",
            "saved · i installs it in Claude Code": "sauvé · i l'installe dans Claude Code",
            " · now change anything: ⏎ options, a add, ? all keys":
                " · change ce que tu veux : ⏎ options, a ajout, ? touches",
            ("default", "layout"): "par défaut",
            "Pick a layout": "Choisis une disposition",
            "· the line above shows the one you are on": "· la ligne au-dessus montre celle où tu es",
            "Built-in layouts, or more from the gallery.": "Celles fournies, ou d'autres de la galerie.",
            "Next": "Ensuite",
            "Colors, then Claude Code.": "Les couleurs, puis Claude Code.",
            "Everything can be changed in the editor.": "Tout se change ensuite dans l'éditeur.",
            "↓ more in the gallery…": "↓ plus dans la galerie…",
            "gallery · ": "galerie · ",
            "your terminal's own colors": "les couleurs du terminal",
            ("yours", "welcome"): "le tien",
            "Pick colors": "Choisis les couleurs",
            "· the line above follows the one you are on": "· la ligne au-dessus suit celle où tu es",
            "Only the status line changes color:": "Seule la status line change de couleur :",
            "your terminal and Claude Code keep theirs.": "le terminal et Claude Code gardent les leurs.",
            "Show it in Claude Code now, or later with i.": "L'afficher maintenant, ou plus tard avec i.",
            "Show it in Claude Code now": "L'afficher maintenant",
            "Not now": "Pas maintenant",
            "i installs it later": "i l'installe plus tard",
            "Show it in Claude Code": "L'afficher dans Claude Code",
            "· at its next refresh": "· à son prochain rafraîchissement",
            "Install sets the statusLine in ~/.claude/settings.json.":
                "Install règle le statusLine de ~/.claude/settings.json.",
            "The one you had is kept: ccbar uninstall puts it back.": "L'ancien est gardé : ccbar uninstall le remet.",
            "The editor: ⏎ options, a add, ? all keys.": "L'éditeur : ⏎ options, a ajout, ? touches.",
            "Everything can be changed there.": "Tout s'y change.",
            "Welcome — three steps, then the editor": "Bienvenue — trois étapes, puis l'éditeur",
            "… {hidden} more rows": "… {hidden} rangées de plus",

            # src/ccbar/elements.py
            "full": "plein",
            "in {input} out {output}": "ent. {input} sort. {output}",
            ("low", "effort"): "bas",
            ("medium", "effort"): "moyen",
            ("high", "effort"): "élevé",
            ("xhigh", "effort"): "élevé+",
            ("max", "effort"): "max",
            ("lo", "effort, short"): "bas",
            ("med", "effort, short"): "moy",
            ("hi", "effort, short"): "élev",
            ("xhi", "effort, short"): "élev+",
            "warm": "chaud",
            "cold": "froid",
            "cache": "cache",
            "{n} miss": "{n} raté",
            "{n} misses": "{n} ratés",
            "+{n} folder": "+{n} dossier",
            "+{n} folders": "+{n} dossiers",
            "{n} call": "{n} appel",
            "{n} calls": "{n} appels",
            "{n} agent": "{n} agent",
            "{n} agents": "{n} agents",
            "{n} compaction": "{n} compaction",
            "{n} compactions": "{n} compactions",
            "{time} ago": "il y a {time}",
            "draft": "brouillon",
            "in": "dans",
            "Model": "Modèle",
            "Model name (Opus 5.5…)": "Nom du modèle (Opus 5.5…)",
            "Effort": "Effort",
            "Reasoning effort (low → max)": "Niveau d'effort (bas → max)",
            "Thinking": "Réflexion",
            "Shown when extended thinking is on": "Affiché si la réflexion étendue est active",
            "thinking": "réflexion",
            "think": "réfl.",
            "Fast mode": "Mode rapide",
            "Shown when fast mode is on": "Affiché si le mode rapide est actif",
            "fast": "rapide",
            "Output style": "Style de sortie",
            "Active output style (hidden when default)": "Style de sortie actif (masqué si default)",
            "Session name": "Nom de session",
            "Name from /rename, else the generated title": "Nom donné par /rename, sinon titre auto",
            "Agent": "Agent",
            "Active agent (--agent)": "Agent actif (--agent)",
            "Vim mode": "Mode vim",
            "NORMAL / INSERT / VISUAL": "NORMAL / INSERT / VISUAL",
            "Update": "Mise à jour",
            "A newer ccbar exists (checked once a day)": "Un ccbar plus récent existe (vérifié une fois par jour)",
            "Version": "Version",
            "Claude Code version": "Version de Claude Code",
            "Context": "Contexte",
            "Context window usage": "Remplissage de la fenêtre de contexte",
            "200k warning": "Alerte 200k",
            "Shown when the context exceeds 200k tokens": "Affiché si le contexte dépasse 200k tokens",
            "Tokens in/out": "Tokens ent./sort.",
            "Session token totals": "Tokens consommés sur la session",
            "Prompt cache": "Cache de prompt",
            "Warm/cold, hit ratio, expiry": "Chaud/froid, hit ratio, expiration",
            "Cost": "Coût",
            "Estimated session cost": "Coût estimé de la session",
            "Cost rate": "Coût horaire",
            "Session cost per hour ($/h)": "Coût de la session par heure ($/h)",
            "Spent": "Dépensé",
            "All sessions, this project or this model: today, this week, 7 days or this month":
                "Toutes les sessions, ce projet ou ce modèle : aujourd'hui, la semaine, 7 jours ou le mois",
            "Trend": "Tendance",
            "Sparkline ▁▂▅▇ of context, cost rate or a quota over the session":
                "Mini-graphe ▁▂▅▇ du contexte, du coût horaire ou d'un quota sur la session",
            "Duration": "Durée",
            "Session duration": "Durée de la session",
            "API time": "Durée API",
            "Time spent waiting for the API": "Temps passé à attendre l'API",
            "Lines +/-": "Lignes +/-",
            "Lines added / removed": "Lignes ajoutées / supprimées",
            "Tasks": "Tâches",
            "Claude's task list: done / total, the task in progress":
                "La liste de tâches de Claude : faites / total, la tâche en cours",
            "Activity": "Activité",
            "The tool Claude is running: ▸ Edit render.py": "L'outil que Claude utilise : ▸ Edit render.py",
            "Subagents": "Sous-agents",
            "Subagents at work": "Sous-agents au travail",
            "Compactions": "Compactions",
            "Times the context was compacted": "Combien de fois le contexte a été compacté",
            "Folder": "Dossier",
            "Current folder": "Dossier courant",
            "Git branch": "Branche git",
            "Current git branch": "Branche git courante",
            "Git status": "Statut git",
            "Changed files ●, ahead ↑ / behind ↓, stash ⚑": "Fichiers modifiés ●, avance ↑ / retard ↓, stash ⚑",
            "Repository": "Dépôt",
            "owner/name of the origin remote": "owner/nom du dépôt (remote origin)",
            "Worktree": "Worktree",
            "Worktree of the session or the folder": "Worktree de la session ou du dossier",
            "Added folders": "Dossiers ajoutés",
            "Folders added with /add-dir": "Dossiers ajoutés par /add-dir",
            "PR": "PR",
            "Open PR + review state (clickable)": "PR ouverte + état de review (cliquable)",
            "5-hour window usage + reset": "Usage de la fenêtre de 5h + reset",
            "Weekly usage + reset": "Usage hebdomadaire + reset",
            "7d": "7j",
            "Spend": "Budget",
            "Spend vs limit (Claude apps gateway)": "Dépense vs limite (gateway Claude apps)",
            "spend": "budget",
            "Battery": "Batterie",
            "Battery level, ↑ when charging": "Niveau de batterie, ↑ en charge",
            "bat": "bat",
            "Processor": "Processeur",
            "Processor load (load average on Linux and macOS)":
                "Charge du processeur (load average sous Linux et macOS)",
            "Memory": "Mémoire",
            "Memory in use": "Mémoire utilisée",
            "mem": "mém",
            "Clock": "Heure",
            "Current time": "Heure actuelle",
            ("Text", "element"): "Texte libre",
            "Any fixed text": "Un texte fixe de ton choix",
            "Output of a shell command (gets the JSON on stdin)":
                "Sortie d'une commande shell (reçoit le JSON sur stdin)",
            "Python": "Python",
            "An element of your own: render() of ~/.config/ccbar/elements/NAME.py":
                "Un élément à toi : render() de ~/.config/ccbar/elements/NOM.py",
            "Spacer": "Espace",
            "Blank of a given width": "Un blanc de la largeur voulue",
            "Line break": "Saut de ligne",
            "Breaks the line here · alone or doubled: blank line": "Coupe la ligne ici · seul ou doublé : ligne vide",
            "Rule": "Trait",
            "Horizontal line ─── filling the width, optional title":
                "Ligne horizontale ─── qui remplit la largeur, titre possible",
            "A separator you place yourself: │ ┃ · • / ❯ »…": "Un séparateur à placer à la main : │ ┃ · • / ❯ »…",
            "Ornament": "Ornement",
            "A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓…": "Un symbole décoratif : ✻ ✦ ◆ ● ▸ ★ ░▒▓…",
            "Model & session": "Modèle et session",
            "Context & tokens": "Contexte et tokens",
            "Cost & time": "Coût et temps",
            "Project & git": "Projet et git",
            "Claude at work": "Claude au travail",
            "Limits": "Limites",
            "This machine": "Cette machine",
            "Text & layout": "Texte et décor",
            "a git repository; hidden elsewhere": "un dépôt git ; masqué ailleurs",
            "a session started with --agent": "une session lancée avec --agent",
            "vim mode on in Claude Code": "le mode vim actif dans Claude Code",
            "extended thinking on": "la réflexion étendue active",
            "fast mode on": "le mode rapide actif",
            "a ccbar installed by hand (not by a package manager or git)":
                "un ccbar installé à la main (pas par un gestionnaire de paquets ni git)",
            "a context over 200k tokens": "un contexte de plus de 200k tokens",
            "a few refreshes of the session": "quelques rafraîchissements de la session",
            "a git repository with a remote": "un dépôt git avec un remote",
            "a git worktree (a worktree session, git worktree add)":
                "un worktree git (session worktree, git worktree add)",
            "folders added with /add-dir or --add-dir": "des dossiers ajoutés par /add-dir ou --add-dir",
            "an open pull request for the branch": "une pull request ouverte pour la branche",
            "a claude.ai subscription, from the first response": "un abonnement claude.ai, dès la 1re réponse",
            "a gateway with a spend limit": "une gateway avec une limite de dépense",
            "a task list Claude wrote in the session": "une liste de tâches écrite par Claude dans la session",
            "a tool Claude runs; hidden between two turns": "un outil que Claude utilise ; masqué entre deux tours",
            "subagents at work": "des sous-agents au travail",
            "a compacted context": "un contexte compacté",
            "a battery": "une batterie",
            "a file of yours in ~/.config/ccbar/elements (Plugin: its name)":
                "un fichier à toi dans ~/.config/ccbar/elements (Plugin : son nom)",
            "k tokens": "k tokens",
            "lines": "lignes",
            "cannot read '{part}'": "illisible : « {part} »",
            "unknown field '{field}' (fields: {fields})": "champ inconnu « {field} » (champs : {fields})",
            "one = is enough in '{part}'": "un seul = suffit dans « {part} »",
            "empty value in '{part}'": "valeur vide dans « {part} »",

            # src/ccbar/formats.py
            "{option} needs a value": "{option} attend une valeur",
            "unknown option '{option}'": "option inconnue « {option} »",
            "--format: one of {formats}": "--format : un de {formats}",
            "{option} needs a number from 1": "{option} attend un nombre à partir de 1",
            "the layout has {n} line": "la disposition a {n} ligne",
            "the layout has {n} lines": "la disposition a {n} lignes",
            "usage: ccbar export FILE.svg [PRESET|FILE] [--theme NAME] [--width N] [--live]":
                "usage : ccbar export FICHIER.svg [PRESET|FICHIER] [--theme NOM] [--width N] [--live]",
            "--width takes a number of columns, from 20 to 400": "--width prend un nombre de colonnes, de 20 à 400",
            "picture of the status line written to {path}": "image de la status line écrite dans {path}",

            # src/ccbar/gallery.py
            "not a web address: {url}": "pas une adresse web : {url}",
            "cannot download {url}: {error}": "téléchargement impossible de {url} : {error}",
            "{url} is too big": "{url} est trop gros",
            "{url} is not text": "{url} n'est pas du texte",
            "the gallery index is not JSON": "l'index de la galerie n'est pas du JSON",
            "{url} is not JSON": "{url} n'est pas du JSON",
            "ccbar preview gallery/NAME -s to look · ccbar load gallery/NAME to use":
                "ccbar preview gallery/NOM -s pour voir · ccbar load gallery/NOM pour l'utiliser",
            "ccbar theme add gallery/NAME to install one": "ccbar theme add gallery/NOM pour en installer un",

            # src/ccbar/helpers.py
            "d": "j",

            # src/ccbar/plugins.py
            "'{name}' is not a plugin name (letters, digits, - and _)":
                "'{name}' n'est pas un nom de plugin (lettres, chiffres, - et _)",
            "no file {path}": "pas de fichier {path}",
            "{path} has no function render(session, options)": "{path} n'a pas de fonction render(session, options)",

            # src/ccbar/presets.py
            "A line each for the session, the context, the spend and the two quotas":
                "Une ligne chacun pour la session, le contexte, la dépense et les deux quotas",
            "Everything in a frame, the quotas under a titled rule":
                "Tout dans un cadre, les quotas sous une règle titrée",
            "One calm line: model and folder, then context and the 5h quota":
                "Une seule ligne calme : modèle et dossier, puis contexte et quota 5h",
            "Titled rules split the session from the usage": "Des règles titrées séparent la session de l'usage",
            "no preset or file named '{ref}'": "aucun preset ni fichier nommé « {ref} »",
            '{source} is not a ccbar layout (no "lines")':
                "{source} n'est pas une disposition ccbar (pas de \"lines\")",
            "preset names use letters, digits, '.', '-' and '_'":
                "un nom de preset contient des lettres, chiffres, « . », « - » et « _ »",
            "no saved preset named '{name}'": "aucun preset sauvé nommé « {name} »",

            # src/ccbar/project.py
            "{path} is not a JSON object": "{path} n'est pas un objet JSON",
            '{path}: "lines" must be a list': "{path} : « lines » doit être une liste",
            "‹cmd: ccbar trust›": "‹cmd : ccbar trust›",
            "No {project_file} here or in a parent folder: your config applies ({config}).":
                "Aucun {project_file} ici ni plus haut : ta config s'applique ({config}).",
            "ccbar project init [PRESET] creates one": "ccbar project init [PRESET] en crée un",
            "Project config: ": "Config du projet : ",
            "starts from preset ": "part du preset ",
            "its own layout ({n} line)": "sa propre disposition ({n} ligne)",
            "its own layout ({n} lines)": "sa propre disposition ({n} lignes)",
            "settings: ": "réglages : ",
            "trusted: they run": "approuvées : elles tournent",
            "not trusted: shown as text (ccbar trust)": "non approuvées : affichées en texte (ccbar trust)",
            "commands ({state}):": "commandes ({state}) :",
            "{path} already exists (--force to replace it)": "{path} existe déjà (--force pour le remplacer)",
            "created": "créé",
            "ccbar edit .ccbar.json to change it; commit it to share it":
                "ccbar edit .ccbar.json pour le modifier ; commite-le pour le partager",
            "no {project_file} here or in a parent folder": "aucun {project_file} ici ni plus haut",
            "trusted": "approuvé",
            "a change to the file withdraws the trust": "une modification du fichier retire l'approbation",

            # src/ccbar/render.py
            "if": "si",

            # src/ccbar/schemes.py
            "line {n}: an inline table ends on its line": "ligne {n} : une table en ligne se termine sur sa ligne",
            "line {n}: a string is not closed": "ligne {n} : une chaîne n'est pas fermée",
            "line {n}: empty key": "ligne {n} : clé vide",
            "line {n}: '{key}' is not a table": "ligne {n} : « {key} » n'est pas une table",
            "line {n}: expected key = value": "ligne {n} : clé = valeur attendu",
            "line {n}: a table header ends with ]": "ligne {n} : un en-tête de table se termine par ]",
            "no scheme named '{name}' (schemes: {names})": "aucun schéma nommé « {name} » (schémas : {names})",
            "{n} schemes: pick one with --scheme NAME ({names})":
                "{n} schémas : choisis-en un avec --scheme NOM ({names})",
            "unknown format '{format}' (formats: {formats})": "format inconnu « {format} » (formats : {formats})",
            "it is not text (UTF-8)": "ce n'est pas du texte (UTF-8)",
            "cannot tell which terminal it is for: add --format ({formats})":
                "impossible de savoir pour quel terminal il est : ajoute --format ({formats})",
            "not a color: {colors}": "pas une couleur : {colors}",
            "not a {format} color scheme: it has no {names}":
                "pas un schéma de couleurs {format} : il n'a pas de {names}",

            # src/ccbar/settings.py
            "your AUR helper, e.g. yay -Syu ccbar": "ton assistant AUR, par ex. yay -Syu ccbar",

            # src/ccbar/share.py
            'it is not a ccbar layout (no "lines")': "ce n'est pas une disposition ccbar (pas de \"lines\")",
            "it is empty": "elle est vide",
            "it has Command elements: they run shell commands, which the gallery does not take":
                "elle contient des éléments Commande : ils lancent des commandes shell, refusées par la galerie",
            "unknown element: {type}": "élément inconnu : {type}",
            "{element}: unknown options {unknown}": "{element} : options inconnues {unknown}",
            "it is too big (over {max_kb} KB)": "elle est trop grosse (plus de {max_kb} Ko)",
            "it does not render: {error}": "elle ne s'affiche pas : {error}",
            "it shows nothing with sample data": "elle n'affiche rien avec les données d'exemple",
            "you have no theme named '{name}' (ccbar themes)": "tu n'as pas de thème nommé « {name} » (ccbar themes)",
            "the gallery already has a theme named '{name}': pick another name":
                "la galerie a déjà un thème nommé « {name} » : choisis un autre nom",
            "the gallery already has a preset named '{name}': pick another name":
                "la galerie a déjà un preset nommé « {name} » : choisis un autre nom",
            "could not check the gallery's names: {error}": "impossible de vérifier les noms de la galerie : {error}",
            "the description takes one line of at most 100 characters, without < > ` [ ]":
                "la description tient sur une ligne de 100 caractères au plus, sans < > ` [ ]",
            "Opened in your browser: check it and press Submit. The link, in case:":
                "Ouvert dans ton navigateur : relis et clique sur Submit. Le lien, au cas où :",
            "Everything you shared is public once you submit the issue. A maintainer then adds it to the gallery.":
                "Tout ce que tu partages devient public une fois l'issue envoyée. Un mainteneur l'ajoute ensuite à la "
                "galerie.",
            "It is too long for a link: paste the content of {path} into the issue's Theme field.":
                "C'est trop long pour un lien : colle le contenu de {path} dans le champ Theme de l'issue.",
            "It is too long for a link: paste the content of {path} into the issue's Layout field.":
                "C'est trop long pour un lien : colle le contenu de {path} dans le champ Layout de l'issue.",
            "-d needs a description": "-d attend une description",
            "usage: ccbar share NAME [PRESET|FILE] [-d DESCRIPTION] [--print] · ccbar share --theme NAME":
                "usage : ccbar share NOM [PRESET|FICHIER] [-d DESCRIPTION] [--print] · ccbar share --theme NOM",
            "this theme": "ce thème",
            "this layout": "cette disposition",
            "(sample data: this is how the gallery will show it)":
                "(données d'exemple : c'est ainsi que la galerie l'affichera)",
            'add a description: -d "…"': 'ajoute une description : -d "…"',
            "One-line description: ": "Description en une ligne : ",
            "you already have a different preset named '{name}': add --force to replace it":
                "tu as déjà un autre preset nommé « {name} » : ajoute --force pour le remplacer",
            "this preset runs shell commands at every render:\n{listing}":
                "ce preset exécute des commandes shell à chaque rendu :\n{listing}",
            "load it with --allow-commands if you trust them":
                "charge-le avec --allow-commands si tu leur fais confiance",
            "Load it anyway? [y/N] ": "Le charger quand même ? [o/N] ",

            # src/ccbar/stats.py
            "last {n} day": "{n} dernier jour",
            "last {n} days": "{n} derniers jours",
            "cost": "coût",
            "active": "actif",
            "total": "total",
            "activity": "activité",
            "hours": "heures",
            "{amount} a day": "{amount} par jour",
            "{n} active day": "{n} jour actif",
            "{n} active days": "{n} jours actifs",
            "{amount} an active day": "{amount} par jour actif",
            "none recorded (quotas come with a claude.ai subscription)":
                "aucun noté (les quotas viennent avec un abonnement claude.ai)",
            "peak {pct} on {day}": "pic à {pct} le {day}",
            "limit reached {n} time": "limite atteinte {n} fois",
            "limit reached {n} times": "limite atteinte {n} fois",
            "limit never reached": "limite jamais atteinte",
            "{n} session": "{n} session",
            "{n} sessions": "{n} sessions",
            "{time} active": "{time} d'activité",
            "busiest: {start}–{end}": "heure la plus chargée : {start}–{end}",
            "Quotas, sessions and hours are recorded from now on.":
                "Les quotas, les sessions et les heures sont notés à partir de maintenant.",
            "Quotas, sessions and hours are only recorded since {day}.":
                "Les quotas, les sessions et les heures ne sont notés que depuis le {day}.",
            "--days takes a number of days, from 1 to {most}": "--days prend un nombre de jours, de 1 à {most}",
            "usage: ccbar stats [--days N] [--json] [--no-color]":
                "usage : ccbar stats [--days N] [--json] [--no-color]",
            "No usage recorded yet: ccbar records it from now on, each time Claude Code renders the status line. Come "
            "back after a few sessions.":
                "Aucun usage noté pour l'instant : ccbar le note à partir de maintenant, à chaque rendu de la status "
                "line. Reviens après quelques sessions.",

            # src/ccbar/style.py
            "Your terminal's own colors": "Les couleurs de ton terminal",
            "Soft pastels on a dark background (Catppuccin Mocha)":
                "Des pastels doux sur fond sombre (Catppuccin Mocha)",
            "Cool, muted arctic blues": "Des bleus arctiques, froids et sourds",
            "Bright, vivid colors on a dark background": "Des couleurs vives et éclatantes sur fond sombre",
            "Warm, earthy retro colors": "Des couleurs rétro, chaudes et terreuses",
            "For light terminals: dark text, light backgrounds":
                "Pour les terminaux clairs : texte foncé, fonds clairs",
            "a theme is a JSON object": "un thème est un objet JSON",
            "unknown base '{base}' (bases: {themes})": "base inconnue « {base} » (bases : {themes})",
            '"colors" is not an object': "\"colors\" n'est pas un objet",
            "unknown color name '{key}'": "nom de couleur inconnu « {key} »",
            "{key}: '{value}' is not a #rrggbb color": "{key} : « {value} » n'est pas une couleur #rrvvbb",
            "no theme named '{name}'": "aucun thème nommé « {name} »",
            ("default", "color"): "défaut",
            ("black", "color"): "noir",
            ("red", "color"): "rouge",
            ("green", "color"): "vert",
            ("yellow", "color"): "jaune",
            ("blue", "color"): "bleu",
            ("magenta", "color"): "magenta",
            ("cyan", "color"): "cyan",
            ("white", "color"): "blanc",
            ("gray", "color"): "gris",
            ("darkgray", "color"): "gris foncé",
            ("orange", "color"): "orange",
            ("gold", "color"): "or",
            ("lime", "color"): "vert lime",
            ("teal", "color"): "sarcelle",
            ("sky", "color"): "ciel",
            ("navy", "color"): "marine",
            ("purple", "color"): "violet",
            ("pink", "color"): "rose",
            ("normal", "style"): "normal",
            ("dim", "style"): "atténué",
            ("bold", "style"): "gras",
            ("none", "theme"): "aucun",

            # src/ccbar/themes.py
            "yours": "à toi",
            "ccbar theme use NAME · ccbar theme new NAME [BASE] · ccbar theme add FILE|URL [NAME]":
                "ccbar theme use NOM · ccbar theme new NOM [BASE] · ccbar theme add FICHIER|URL [NOM]",
            "'{name}' is a built-in theme: pick another name": "« {name} » est un thème intégré : choisis un autre nom",
            "you already have a theme named '{name}': add --force to replace it":
                "tu as déjà un thème nommé « {name} » : ajoute --force pour le remplacer",
            "no theme named '{base}'": "aucun thème nommé « {base} »",
            "usage: ccbar theme import FILE [--name NAME] [--format FORMAT] [--scheme NAME] [--use] [--exact] "
            "[--force]":
                "usage : ccbar theme import FICHIER [--name NOM] [--format FORMAT] [--scheme NOM] [--use] [--exact] "
                "[--force]",
            "name the theme: --name NAME": "nomme le thème : --name NOM",
            "a light scheme": "un schéma clair",
            "a dark scheme": "un schéma sombre",
            "theme '{name}' imported: {format}, {kind}": "thème « {name} » importé : {format}, {kind}",
            "hard to read on its background ({color}), kept as they are:":
                "difficiles à lire sur son fond ({color}), gardées telles quelles :",
            "made easier to read on its background ({color}):": "rendues plus lisibles sur son fond ({color}) :",
            "contrast {was}, {wanted} wanted": "contraste {was}, {wanted} voulu",
            "contrast {was} → {now}": "contraste {was} → {now}",
            "--exact keeps the scheme's colors as they are": "--exact garde les couleurs du schéma telles quelles",
            "use it: ccbar theme use {name}": "pour l'utiliser : ccbar theme use {name}",
            "theme: {name}": "thème : {name}",
            "theme '{name}' created: edit {path}, then ccbar theme use {name}":
                "thème « {name} » créé : modifie {path}, puis ccbar theme use {name}",
            "{src} is not JSON: {error}": "{src} n'est pas du JSON : {error}",
            "{src} is not a ccbar theme:": "{src} n'est pas un thème ccbar :",
            "theme '{name}' added: ccbar theme use {name}": "thème « {name} » ajouté : ccbar theme use {name}",
            "no theme named '{name}' (themes: {themes})": "aucun thème nommé « {name} » (thèmes : {themes})",
            "you have no theme named '{name}'": "tu n'as pas de thème nommé « {name} »",
            "  your config still names it: its colors are your terminal's until you pick another":
                "  ta config le nomme encore : ses couleurs sont celles du terminal tant que tu n'en choisis pas un "
                "autre",
            "usage: ccbar theme [list | new NAME [BASE] | add FILE|URL|gallery/NAME [NAME] | import FILE | use NAME | "
            "delete NAME]":
                "usage : ccbar theme [list | new NOM [BASE] | add FICHIER|URL|gallery/NOM [NOM] | import FICHIER | "
                "use NOM | delete NOM]",

            # src/ccbar/update.py
            "no version in the latest release": "pas de version dans la dernière release",
            "this ccbar was installed with {manager}: update it with {command}":
                "ce ccbar a été installé avec {manager} : mets-le à jour avec {command}",
            "{folder} is a git checkout: update it with git pull":
                "{folder} est un dépôt git : mets-le à jour avec git pull",
            "the downloaded file is not ccbar": "le fichier téléchargé n'est pas ccbar",
            "the downloaded file does not compile: {error}": "le fichier téléchargé ne compile pas : {error}",
            "ccbar {old} is up to date": "ccbar {old} est à jour",
            "update available: {old} → {new}   (ccbar update)":
                "mise à jour disponible : {old} → {new}   (ccbar update)",
            "cannot write {file}: {error}": "impossible d'écrire {file} : {error}",
            "ccbar {old} → {new}": "ccbar {old} → {new}",
            "What's new in {version}:": "Nouveautés de la {version} :",
            "Run ccbar to see what's new": "Lance ccbar pour voir les nouveautés",

            # src/ccbar/usage.py
            ("today", "short"): "auj.",
            "week": "semaine",
            "month": "mois",
            "this week": "cette semaine",
            "7 days": "7 jours",
            "project": "projet",
            "budget": "budget",
            "model": "modèle",
            "No spending this month.": "Aucune dépense ce mois-ci.",
            "  … and {below} more": "  … et {below} autres",

            # src/ccbar/watch.py
            "every {n} s · Ctrl-C to stop": "toutes les {n} s · Ctrl-C pour arrêter",
            "sample data": "données d'exemple",
            "Claude Code has not shown ccbar yet: the dashboard fills in from its next refresh (ccbar install, then "
            "start a session).":
                "Claude Code n'a pas encore affiché ccbar : le tableau de bord se remplit à son prochain "
                "rafraîchissement (ccbar install, puis lance une session).",
            "{n} session active in the last 10 minutes": "{n} session active ces 10 dernières minutes",
            "{n} sessions active in the last 10 minutes": "{n} sessions actives ces 10 dernières minutes",
            "--interval takes a number of seconds, from 0.5": "--interval prend un nombre de secondes, à partir de 0.5",
            "usage: ccbar watch [--interval SECONDS] [--sample] [--once]":
                "usage : ccbar watch [--interval SECONDES] [--sample] [--once]",

            # src/ccbar/whats_new.py
            "Claude at work, in the add dialog (a): Claude's task list, the tool it is running, its subagents and the "
            "compactions.":
                "Claude au travail, dans l'ajout d'élément (a) : la liste de tâches de Claude, l'outil qu'il utilise, "
                "ses sous-agents et les compactions.",
            "The PR element can show the pull request's CI checks (CI checks, with gh), and the battery, processor "
            "and memory have elements too.":
                "L'élément PR peut afficher les checks de CI de la pull request (Checks de CI, avec gh), et la "
                "batterie, le processeur et la mémoire ont aussi leurs éléments.",
            "A cmd element can keep its output a while (Run again after), and the py element shows an element of "
            "yours written in Python.":
                "Un élément cmd peut garder sa sortie un moment (Relancer après), et l'élément py affiche un élément "
                "à toi écrit en Python.",
            "ccbar render --format puts the status line in tmux, waybar or polybar, and ccbar watch is a live "
            "dashboard.":
                "ccbar render --format met la status line dans tmux, waybar ou polybar, et ccbar watch est un tableau "
                "de bord en direct.",
            "ccbar export line.svg makes a picture of your status line, to share it.":
                "ccbar export ligne.svg fait une image de ta status line, pour la partager.",
            "ccbar theme import FILE makes a theme of your terminal's colors (Alacritty, Kitty, iTerm2, Ghostty…); i "
            "in Themes (t) does the same.":
                "ccbar theme import FICHIER fait un thème des couleurs de ton terminal (Alacritty, Kitty, iTerm2, "
                "Ghostty…) ; i dans Thèmes (t) fait de même.",
            "The desktop alerts can say when a 5-hour or weekly quota is available again: Back after, in Settings (g).":
                "Les alertes bureau peuvent dire quand un quota de 5 h ou de la semaine est de nouveau disponible : "
                "Retour après, dans les Réglages (g).",
            "ccbar stats shows the last days at a glance: cost per day, quota peaks, busiest hours.":
                "ccbar stats montre les derniers jours d'un coup d'œil : coût par jour, pics des quotas, heures les "
                "plus actives.",
            "More of what Claude Code sends: Added folders, cache misses, the spend limit in dollars, the folder from "
            "the project, the linked git worktree.":
                "Plus de ce qu'envoie Claude Code : Dossiers ajoutés, ratés du cache, la limite de dépense en "
                "dollars, le dossier depuis le projet, le worktree git lié.",
            "The status line starts faster, and ccbar doctor --time says what a render's time is made of.":
                "La ligne de statut démarre plus vite, et ccbar doctor --time dit de quoi est fait le temps d'un "
                "rendu.",
            "The quota forecasts can follow your recent pace, so a sudden burst shows early: Pace, in a quota's "
            "options, and in Settings (g) for the alerts.":
                "Les prévisions des quotas peuvent suivre ton rythme récent, pour voir tôt un emballement soudain : "
                "Rythme, dans les options d'un quota, et dans les Réglages (g) pour les alertes.",
            "ccbar demo --mine adds your own presets and themes to the tour, and ccbar demo --only-mine shows only "
            "yours.":
                "ccbar demo --mine ajoute tes propres presets et thèmes à la visite, et ccbar demo --only-mine ne "
                "montre que les tiens.",
            "On a narrow terminal, elements first take short forms that still read, such as Op5.5, hi and 25m, before "
            "anything is cut.":
                "Dans un terminal étroit, les éléments prennent d'abord des formes courtes qui restent lisibles, "
                "comme Op5.5, élev et 25m, avant que rien ne soit coupé.",
            "The website's gallery shows every preset in every theme, live: ethanvertforest.fr/ccbar/gallery.html.":
                "La galerie du site montre chaque preset dans chaque thème, en direct : "
                "ethanvertforest.fr/ccbar/fr/gallery.html.",
            "A preview no longer runs the shell commands of a layout whose lines are in the old format (a plain "
            "list): it shows them as ‹cmd›.":
                "Un aperçu ne lance plus les commandes shell d'une disposition dont les lignes sont à l'ancien format "
                "(une simple liste) : il les affiche en ‹cmd›.",
            "It affected ccbar preview URL, ccbar demo and the gallery in the editor; loading a layout always asked "
            "first.":
                "Cela concernait ccbar preview URL, ccbar demo et la galerie dans l'éditeur ; charger une disposition "
                "demandait toujours avant.",
            "A narrow status line no longer goes past the edge: elements get shorter, then are cut with …, and a "
            "frame stays closed.":
                "Une status line étroite ne dépasse plus du bord : les éléments raccourcissent, puis sont coupés avec "
                "…, et un cadre reste fermé.",
            "The docs are in French too, in docs/fr and on the website: ethanvertforest.fr/ccbar/fr.":
                "La doc existe aussi en français, dans docs/fr et sur le site : ethanvertforest.fr/ccbar/fr.",
            "The desktop alerts also warn before a quota or the context runs out at your pace: Warn ahead, in "
            "Settings (g), says how many minutes ahead.":
                "Les alertes bureau préviennent aussi avant qu'un quota ou le contexte s'épuise à ton rythme : "
                "Prévenir avant, dans les Réglages (g), dit combien de minutes avant.",
            "ccbar restore shows what it changes, setting by setting, and ccbar restore --undo takes a restore back.":
                "ccbar restore montre ce qu'il change, réglage par réglage, et ccbar restore --undo annule une "
                "restauration.",
            "ccbar backup lists the shell commands the file holds, so you can check them before you send it.":
                "ccbar backup liste les commandes shell que le fichier contient, pour les vérifier avant de l'envoyer.",
            "ccbar demo shows every preset and theme in your terminal, one after the other.":
                "ccbar demo montre chaque preset et chaque thème dans ton terminal, l'un après l'autre.",
            "ccbar has a website: the docs, the gallery and the changelog, at ethanvertforest.fr/ccbar.":
                "ccbar a un site : la doc, la galerie et le changelog, sur ethanvertforest.fr/ccbar.",
            "Type a color as the editor shows it in your language (rouge, rojo, rot), and none as aucun, ninguno or "
            "keins in ccbar theme use.":
                "Tape une couleur comme l'éditeur l'affiche dans ta langue (rouge, jaune), et le thème aucun dans "
                "ccbar theme use.",
            "The commands' messages leave no English word in French, Spanish and German either.":
                "Les messages des commandes ne laissent plus de mot anglais non plus.",
            "French, Spanish and German leave no English word in the status line and the editor: tokens, effort, "
            "colors, styles and the theme none.":
                "Le français, l'espagnol et l'allemand ne laissent plus de mot anglais dans la status line et "
                "l'éditeur : tokens, effort, couleurs, styles et le thème aucun.",
            "A wrapped text no longer leaves a short word alone on its last line, as on the welcome screen.":
                "Un texte sur plusieurs lignes ne laisse plus un mot court seul sur sa dernière ligne, comme sur "
                "l'écran de bienvenue.",
            "Every element's name shows in your language in the editor, Prompt cache and Fast mode included.":
                "Le nom de chaque élément s'affiche dans ta langue dans l'éditeur, Cache de prompt et Mode rapide "
                "compris.",
            "This folder, in Settings (g): f gives the folder you are in a layout of its own, f again takes it away.":
                "Ce dossier, dans les Réglages (g) : f donne au dossier où tu es sa propre disposition, f à nouveau "
                "la retire.",
            "Plain ccbar in a folder that has its own layout edits that layout, and s saves it there.":
                "ccbar seul, dans un dossier qui a sa propre disposition, édite celle-ci, et s l'y enregistre.",
            "The gallery has six new presets and six new themes: see them in Presets (o) and Themes (t).":
                "La galerie a six nouveaux presets et six nouveaux thèmes : vois-les dans Presets (o) et Thèmes (t).",
            "A row with a Spent element no longer goes past the edge of a narrow terminal.":
                "Une ligne avec un élément Dépensé ne dépasse plus le bord d'un terminal étroit.",
            "ccbar speaks Spanish and German too, next to English and French.":
                "ccbar parle aussi espagnol et allemand, en plus de l'anglais et du français.",
            "The Language setting (g, under Look) picks one whatever your locale; auto follows it, as before.":
                "Le réglage Langue (g, sous Apparence) en choisit une quelle que soit ta locale ; auto la suit, comme "
                "avant.",
            "A click on w what's new in the About block of Settings opens this screen, as the key does.":
                "Un clic sur w nouveautés dans le bloc À propos des Réglages ouvre cet écran, comme la touche.",
            "The share dialog never cuts its link: when it does not fit, the link goes to a file and the dialog says "
            "where.":
                "La fenêtre de partage ne coupe jamais son lien : s'il ne tient pas, il va dans un fichier et la "
                "fenêtre dit où.",
            "P in Presets and Themes proposes one of your presets, your layout or one of your themes to the gallery: "
            "a dialog checks it, then opens the GitHub issue for you.":
                "P dans Presets et Thèmes propose un de tes presets, ta disposition ou un de tes thèmes à la galerie "
                ": une fenêtre le vérifie, puis ouvre l'issue GitHub pour toi.",
            "This screen: after an update, the editor shows what changed. w in Settings or in the key list (?) shows "
            "it again.":
                "Cet écran : après une mise à jour, l'éditeur montre ce qui a changé. w dans Réglages ou dans la "
                "liste des touches (?) le remontre.",
            "ccbar completion powershell --install turns on Tab completion in PowerShell in one command; --uninstall "
            "takes it out.":
                "ccbar completion powershell --install active la complétion Tab dans PowerShell en une commande ; "
                "--uninstall la retire.",
            "ccbar update tells what the version it installed brings.":
                "ccbar update dit ce qu'apporte la version qu'il installe.",
            "e in Themes edits a theme's colors, live on your layout: darker, lighter, or a hex code you type.":
                "e dans Thèmes modifie les couleurs d'un thème, que ta disposition montre en direct : plus sombre, "
                "plus clair, ou un code hex tapé.",
            "Tab completion in PowerShell: ccbar completion powershell, like bash, zsh and fish.":
                "La complétion Tab dans PowerShell : ccbar completion powershell, comme bash, zsh et fish.",
            "Home and End go to the first and last row in the add dialog and the key list too.":
                "Début et Fin vont à la première et à la dernière ligne dans l'ajout et la liste des touches aussi.",
            "Themes, Usage and Settings are full views, like Presets: tab goes from one to the next.":
                "Thèmes, Usage et Réglages sont des vues entières, comme Presets : tab passe de l'une à l'autre.",
            "n in Themes makes a theme of yours from any theme, d deletes one of yours, and the gallery's themes "
            "preview on your layout.":
                "n dans Thèmes fait un thème à toi depuis n'importe quel thème, d en supprime un des tiens, et les "
                "thèmes de la galerie s'essaient sur ta disposition.",
            "g in Usage sets your budgets.": "g dans Usage règle tes budgets.",
            "In ASCII mode ⏎ reads Enter, and in French the dates have French day names.":
                "En mode ASCII ⏎ s'écrit Enter, et en français les dates ont des noms de jours français.",
        }
