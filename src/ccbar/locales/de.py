"""German (Deutsch): ccbar's texts by their English template. See docs/development.md, "Translations"."""

from .en import English


class German(English):
    name = "Deutsch"  # the language's own name, in the settings

    # Day and month names as a German locale writes them: when the UI is German, dates use them whatever locale the
    # system has, so they match the words around them. The singular is English's (1 only).
    dates = {
        "a": ("Mo.", "Di.", "Mi.", "Do.", "Fr.", "Sa.", "So."),
        "A": ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"),
        "b": ("Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sept.", "Okt.", "Nov.", "Dez."),
        "B": ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
              "November", "Dezember"),
    }

    capital_nouns = True  # "Farbe, Präfix", not "farbe, präfix"

    @staticmethod
    def ordinal(n):
        """1., 2., 3.…"""
        return f"{n}."

    @staticmethod
    def strings():
        """{English template: German template}, built only when ccbar runs in German."""
        return {
            # src/ccbar/alerts.py
            "5h quota": "5h-Limit",
            "Weekly quota": "Wochenlimit",
            "{name} full in ~{time} at this pace ({pct}% now)":
                "{name} voll in ~{time} bei diesem Tempo (jetzt {pct} %)",
            "{name} full in ~{time} at the pace of the last {span} ({pct}% now)":
                "{name} voll in ~{time} beim Tempo der letzten {span} (jetzt {pct} %)",
            "{name} at {pct}%": "{name} bei {pct} %",
            ", resets {when}": ", Reset {when}",
            "Today's budget": "Budget heute",
            "This week's budget": "Budget dieser Woche",
            "This month's budget": "Budget dieses Monats",
            "{name} passed: ${value} of {budget}": "{name} überschritten: ${value} von {budget}",
            "Context full in ~{time} at this pace ({pct}% now)":
                "Kontext voll in ~{time} bei diesem Tempo (jetzt {pct} %)",
            "{name} available again: it reset at {when}": "{name} wieder verfügbar: Reset um {when}",

            # src/ccbar/backup.py
            "preset '{name}'": "Preset „{name}“",
            "theme '{name}'": "Theme „{name}“",
            "cannot read {path}: {error}": "{path} nicht lesbar: {error}",
            "{path} is not a ccbar backup (ccbar backup makes one)":
                "{path} ist kein ccbar-Backup (ccbar backup erstellt eins)",
            "config: not a ccbar config": "Config: keine ccbar-Config",
            "not an object": "kein Objekt",
            "preset '{name}': not a preset name": "Preset „{name}“: ungültiger Name",
            "preset '{name}': not a layout": "Preset „{name}“: kein Layout",
            "theme '{name}': not a name for your own theme": "Theme „{name}“: ungültiger Name",
            "theme '{name}': ": "Theme „{name}“: ",
            "history: not a usage history": "Verlauf: kein Nutzungsverlauf",
            "undo: not what a restore added": "undo: nicht das, was eine Wiederherstellung hinzugefügt hat",
            "{path} cannot be restored:": "{path} kann nicht wiederhergestellt werden:",
            "{setting}: {yours} → {theirs}": "{setting}: {yours} → {theirs}",
            "usage: ccbar backup [FILE] [--history] [--force]": "Aufruf: ccbar backup [DATEI] [--history] [--force]",
            "{path} already exists: add --force to replace it": "{path} existiert bereits: --force ersetzt die Datei",
            "config": "Config",
            "{presets} presets": "{presets} Presets",
            "{themes} themes": "{themes} Themes",
            "usage of {days} days": "Verbrauch von {days} Tagen",
            "on the other machine: ccbar restore {file}": "auf dem anderen Rechner: ccbar restore {file}",
            "left out, since a restore would refuse it: {names}":
                "weggelassen, eine Wiederherstellung würde es ablehnen: {names}",
            "it holds the shell commands of your layouts: check that none has a password, a token or a path of this "
            "machine before you send it":
                "es enthält die Shell-Befehle deiner Layouts: prüfe vor dem Weitergeben, dass keiner ein Passwort, "
                "ein Token oder einen Pfad dieses Rechners enthält",
            "new": "neu",
            "replaces yours (kept as .bak)": "ersetzt deine (als .bak behalten)",
            "already the same": "bereits gleich",
            "merged with yours": "mit deinen zusammengeführt",
            "added by the restore: removed (kept as .bak)":
                "von der Wiederherstellung hinzugefügt: entfernt (als .bak behalten)",
            "added by the restore, changed since: kept":
                "von der Wiederherstellung hinzugefügt, seitdem geändert: bleibt",
            "the days the restore added are taken out":
                "die Tage, die die Wiederherstellung hinzugefügt hat, werden entfernt",
            "Config": "Config",
            "Preset": "Preset",
            "Theme": "Theme",
            "Usage": "Verbrauch",
            "Layout": "Layout",
            "Settings": "Einstellungen",
            "Budgets": "Budgets",
            "Alerts": "Alarme",
            "{n} is already the same": "{n} bereits gleich",
            "{n} are already the same": "{n} bereits gleich",
            "replaces yours (kept as the autosave preset unless it is one of your presets)":
                "ersetzt deins (als Preset autosave behalten, falls es nicht schon eins deiner Presets ist)",
            "replaces yours": "ersetzt deine Werte",
            "days": "Tage",
            "usage: ccbar restore FILE [--yes] [--allow-commands] · ccbar restore --undo":
                "Aufruf: ccbar restore DATEI [--yes] [--allow-commands] · ccbar restore --undo",
            "no restore to take back: each restore keeps how things were in {folder}":
                "keine Wiederherstellung zum Rückgängigmachen: jede hält den Stand davor in {folder} fest",
            "Back to how things were before the restore of {created}:":
                "Zurück zum Stand vor der Wiederherstellung vom {created}:",
            "Backup of ccbar {version}, {created}:": "Backup von ccbar {version}, {created}:",
            "Nothing to change.": "Nichts zu ändern.",
            "these layouts run shell commands at every render:":
                "diese Layouts führen bei jedem Rendern Shell-Befehle aus:",
            "add --yes to restore it": "--yes stellt es wieder her",
            "Restore? [y/N] ": "Wiederherstellen? [j/N] ",
            "cancelled": "abgebrochen",
            "add --allow-commands if you trust these commands": "--allow-commands, wenn du diesen Befehlen vertraust",
            "restored: {n} changes": "wiederhergestellt: {n} Änderungen",
            "to take it back: ccbar restore --undo (how things were is in {path})":
                "zum Rückgängigmachen: ccbar restore --undo (der Stand davor ist in {path})",

            # src/ccbar/cli.py
            "unknown command '{cmd}'": "unbekannter Befehl „{cmd}“",

            # src/ccbar/commands.py
            "no theme named '{theme}' (themes: {themes})": "kein Theme namens „{theme}“ (Themes: {themes})",
            "(commands are not run in a preview)": "(Befehle laufen in der Vorschau nicht)",
            "(project config: ": "(Projekt-Config: ",
            "(sample data)": "(Beispieldaten)",
            "watching · updated {stamp} · Ctrl-C to stop": "beobachte · aktualisiert {stamp} · Strg-C beendet",
            "ccbar installed in": "ccbar installiert in",
            "previous status line saved (ccbar uninstall restores it)":
                "bisherige Statuszeile gesichert (ccbar uninstall stellt sie wieder her)",
            "Tab completion in your shell: ccbar completion bash|zsh|fish|powershell (see docs/commands.md)":
                "Tab-Vervollständigung in deiner Shell: ccbar completion bash|zsh|fish|powershell (siehe "
                "docs/commands.md)",
            "ccbar is not installed.": "ccbar ist nicht installiert.",
            "previous status line restored": "bisherige Statuszeile wiederhergestellt",
            "status line removed": "Statuszeile entfernt",
            "saved": "gespeichert",
            "built-in": "eingebaut",
            "loaded, then modified": "geladen, dann geändert",
            "saved presets live in {folder}": "gespeicherte Presets liegen in {folder}",
            "usage: ccbar save NAME": "Aufruf: ccbar save NAME",
            "preset updated:": "Preset aktualisiert:",
            "preset saved:": "Preset gespeichert:",
            "usage: ccbar load NAME|FILE|URL": "Aufruf: ccbar load NAME|DATEI|URL",
            "downloaded as preset": "heruntergeladen als Preset",
            "loaded": "geladen",
            "the previous layout was kept as preset 'autosave' (ccbar load autosave)":
                "das bisherige Layout liegt im Preset „autosave“ (ccbar load autosave)",
            "usage: ccbar delete NAME": "Aufruf: ccbar delete NAME",
            "deleted": "gelöscht",
            "usage: ccbar export FILE": "Aufruf: ccbar export DATEI",
            "exported to": "exportiert nach",
            "Your Python elements (py, Plugin: the name):": "Deine Python-Elemente (py, Plugin: der Name):",

            # src/ccbar/completion.py
            "no PowerShell found (pwsh, or powershell on Windows). Or add this line to your PowerShell profile by "
            "hand: ccbar completion powershell | Out-String | Invoke-Expression":
                "kein PowerShell gefunden (pwsh, oder powershell unter Windows). Oder füge diese Zeile von Hand in "
                "dein PowerShell-Profil ein: ccbar completion powershell | Out-String | Invoke-Expression",
            "PowerShell completion added to": "PowerShell-Vervollständigung hinzugefügt zu",
            "PowerShell completion updated in": "PowerShell-Vervollständigung aktualisiert in",
            "PowerShell completion already in": "PowerShell-Vervollständigung bereits in",
            "a line of yours loads the completion already in":
                "eine Zeile von dir lädt die Vervollständigung bereits in",
            "Open a new PowerShell session to use it.": "Öffne eine neue PowerShell-Sitzung, um sie zu nutzen.",
            "Your execution policy keeps PowerShell from running your profile; this allows it:":
                "Deine Ausführungsrichtlinie hindert PowerShell daran, dein Profil auszuführen; dies erlaubt es:",
            "PowerShell completion removed from": "PowerShell-Vervollständigung entfernt aus",
            "The PowerShell completion is not in your profile.":
                "Die PowerShell-Vervollständigung ist nicht in deinem Profil.",
            "usage: ccbar completion bash|zsh|fish|powershell (powershell --install|--uninstall)":
                "Aufruf: ccbar completion bash|zsh|fish|powershell (powershell --install|--uninstall)",

            # src/ccbar/config.py
            "Color": "Farbe",
            "Background": "Hintergrund",
            "Style": "Stil",
            "Prefix": "Präfix",
            "Frame": "Rahmen",
            "Link to previous element": "Mit vorigem Element verbinden",
            "Left margin (spaces)": "Rand links (Leerzeichen)",
            "Right margin (spaces)": "Rand rechts (Leerzeichen)",
            "Hide order if too narrow": "Ausblend-Reihenfolge, wenn eng",
            "Width (0 = none / full line)": "Breite (0 = keine / ganze Zeile)",
            "Bar style": "Balkenstil",
            "Show %": "% zeigen",
            "Show tokens": "Tokens zeigen",
            "Reset time": "Reset-Zeit",
            "Time left": "Restzeit",
            "Forecast at the current pace": "Prognose beim aktuellen Tempo",
            "Pace of the forecast": "Tempo der Prognose",
            "Period": "Zeitraum",
            "Sessions": "Sitzungen",
            "Value": "Wert",
            "Points (characters)": "Punkte (Zeichen)",
            "Show the name": "Namen zeigen",
            "Show the current value": "Aktuellen Wert zeigen",
            "Show the command (ccbar update)": "Befehl zeigen (ccbar update)",
            "Show the period": "Zeitraum zeigen",
            "Show from (0 = always)": "Zeigen ab (0 = immer)",
            "Show only if (branch=main, model=*opus*…)": "Nur zeigen, wenn (branch=main, model=*opus*…)",
            "Yellow from": "Gelb ab",
            "Red from": "Rot ab",
            "Changed files ●": "Geänderte Dateien ●",
            "Ahead ↑ / behind ↓": "Voraus ↑ / zurück ↓",
            "Stash ⚑": "Stash ⚑",
            "Full path": "Ganzer Pfad",
            "Path from the project folder": "Pfad ab dem Projektordner",
            "Folder names": "Ordnernamen",
            "Any git worktree": "Jeder Git-Worktree",
            "Cache misses": "Cache-Fehlgriffe",
            "Amount in dollars": "Betrag in Dollar",
            "Task in progress": "Laufende Aufgabe",
            "Keep when all done": "Behalten, wenn alles erledigt",
            "What it works on": "Woran es arbeitet",
            "Number of calls": "Anzahl der Aufrufe",
            "What each one does": "Was jeder tut",
            "Time since the last one": "Zeit seit der letzten",
            "CI checks (gh)": "CI-Checks (gh)",
            "↑ when charging": "↑ beim Laden",
            "Only on battery": "Nur im Akkubetrieb",
            "Date format (strftime, empty = auto)": "Datumsformat (strftime, leer = auto)",
            "Text": "Text",
            "Shell command": "Shell-Befehl",
            "Run again after (s, 0 = each refresh)": "Erneut nach (s, 0 = bei jeder Aktualisierung)",
            "Plugin (a file of ~/.config/ccbar/elements)": "Plugin (eine Datei in ~/.config/ccbar/elements)",
            "Argument": "Argument",
            "Rule pattern": "Linienmuster",
            "Title in the rule": "Titel in der Linie",
            "Title position": "Titelposition",
            "Title color": "Titelfarbe",
            "Symbol (←→ pick · ⏎ type)": "Symbol (←→ wählen · ⏎ tippen)",
            "Repeat": "Wiederholungen",
            "Spaces around": "Abstand drumherum",
            "today": "heute",
            "this week (from Monday)": "diese Woche (ab Montag)",
            "last 7 days": "letzte 7 Tage",
            "this month": "dieser Monat",
            "all": "alle",
            "this project": "dieses Projekt",
            "this model": "dieses Modell",
            "context": "Kontext",
            "cost rate": "Kosten pro Stunde",
            ("5h quota", "metric"): "5h-Limit",
            "weekly quota": "Wochenlimit",
            "whole window": "ganzes Fenster",
            "recent": "zuletzt",
            "sooner of the two": "das frühere",
            "separator": "Trenner",
            "space": "Leerzeichen",
            "none": "keine",
            "left": "links",
            "center": "Mitte",
            "right": "rechts",
            "thin": "dünn",
            "thick": "dick",
            "dotted": "gepunktet",
            "dashed": "gestrichelt",
            "dots": "Punkte",
            "bullets": "Bullets",
            "hyphen": "Bindestrich",
            "equals": "Gleich",
            "wave": "Welle",
            "block": "Block",
            "shade": "Schatten",
            "Separator (←→ pick · ⏎ type)": "Trenner (←→ wählen · ⏎ tippen)",
            "Separator color": "Trennerfarbe",
            "Separator style": "Trennerstil",
            "Color theme": "Farbtheme",
            "Yellow threshold (%)": "Gelb-Schwelle (%)",
            "Red threshold (%)": "Rot-Schwelle (%)",
            "Total width (0 = auto)": "Gesamtbreite (0 = auto)",
            "Auto refresh (s, 0 = off)": "Auto-Refresh (s, 0 = aus)",
            "Claude Code padding": "Claude-Code-Padding",
            "Daily budget ($, 0 = none)": "Tagesbudget ($, 0 = keins)",
            "Weekly budget ($, 0 = none)": "Wochenbudget ($, 0 = keins)",
            "Monthly budget ($, 0 = none)": "Monatsbudget ($, 0 = keins)",
            "Desktop alerts (quotas, budgets)": "Desktop-Alarme (Limits, Budgets)",
            "Alert when a quota reaches (%)": "Alarm, wenn ein Limit erreicht (%)",
            "Warn ahead of time (min, 0 = off)": "Vorwarnung (Min., 0 = aus)",
            "Pace for warning ahead": "Tempo der Vorwarnung",
            "Alert when a quota is back after (%, 0 = off)": "Alarm, wenn ein Limit zurück ist, ab (%, 0 = aus)",
            "ASCII only (terminals without Unicode)": "Nur ASCII (Terminals ohne Unicode)",
            "Language (auto: the system's)": "Sprache (auto: die des Systems)",
            "Separator": "Trenner",
            ("Separator color", "short"): "Trennerfarbe",
            ("Separator style", "short"): "Trennerstil",
            "ASCII only": "Nur ASCII",
            "Language": "Sprache",
            ("Yellow from", "short"): "Gelb ab",
            ("Red from", "short"): "Rot ab",
            "Total width": "Gesamtbreite",
            "Padding": "Padding",
            "Auto refresh": "Auto-Refresh",
            "Day": "Tag",
            "Week": "Woche",
            "Month": "Monat",
            "Desktop alerts": "Desktop-Alarme",
            "Alert at": "Alarm bei",
            "Warn ahead": "Vorwarnung",
            "Pace": "Tempo",
            "Back after": "Zurück ab",
            "on": "an",
            "off": "aus",
            "auto": "auto",
            "{value} cols": "{value} Sp.",

            # src/ccbar/demo.py
            "--delay takes a number of seconds, such as 2.5": "--delay erwartet Sekunden, etwa 2.5",
            "usage: ccbar demo [--presets] [--themes] [--delay SECONDS] [--loop] [--no-gallery] [--mine | --only-mine]":
                "Aufruf: ccbar demo [--presets] [--themes] [--delay SEKUNDEN] [--loop] [--no-gallery] [--mine | "
                "--only-mine]",
            "the gallery could not be downloaded: built-in presets and themes only":
                "die Galerie ließ sich nicht laden: nur die eingebauten Presets und Themes",
            "the gallery could not be downloaded: it is left out": "die Galerie ließ sich nicht laden: sie fehlt",
            "you have no presets or themes of your own": "du hast keine eigenen Presets oder Themes",
            "you have no presets of your own": "du hast keine eigenen Presets",
            "you have no themes of your own": "du hast keine eigenen Themes",
            "your preset {names} cannot be read: left out": "dein Preset {names} ist nicht lesbar: ausgelassen",
            "your presets {names} cannot be read: left out": "deine Presets {names} sind nicht lesbar: ausgelassen",
            "your theme {names} has mistakes: left out": "dein Theme {names} hat Fehler: ausgelassen",
            "your themes {names} have mistakes: left out": "deine Themes {names} haben Fehler: ausgelassen",
            "built-in preset": "eingebautes Preset",
            "gallery preset": "Preset der Galerie",
            "built-in theme": "eingebautes Theme",
            "gallery theme": "Theme der Galerie",
            "your preset": "dein Preset",
            "your theme": "dein Theme",
            "to use a preset: ccbar load NAME, or gallery/NAME\n"
            "to use a theme: ccbar theme use NAME, or ccbar theme add gallery/NAME":
                "ein Preset nutzen: ccbar load NAME oder gallery/NAME\n"
                "ein Theme nutzen: ccbar theme use NAME oder ccbar theme add gallery/NAME",
            "{n}/{total} · sample data · Ctrl-C to stop": "{n}/{total} · Beispieldaten · Strg-C beendet",

            # src/ccbar/doctor.py
            "{seconds} s ago": "vor {seconds} s",
            "{minutes} min ago": "vor {minutes} min",
            "{hours} h ago": "vor {hours} h",
            "{days} days ago": "vor {days} Tagen",
            "{command}: it takes long each time it runs; make it faster":
                "{command}: braucht bei jedem Lauf lange; mach ihn schneller",
            "{command}: it runs at each refresh; give it a delay (Run again after, every) or make it faster":
                "{command}: läuft bei jeder Aktualisierung; gib ihm eine Pause (Erneut nach, every) oder mach ihn "
                "schneller",
            "git status is slow in this repository: git config core.untrackedCache true and core.fsmonitor true speed "
            "it up, or show the branch alone":
                "git status ist in diesem Repository langsam: git config core.untrackedCache true und core.fsmonitor "
                "true beschleunigen es, oder zeig nur den Branch",
            "git is slow in this repository": "git ist in diesem Repository langsam",
            "{settings} is not valid JSON": "{settings} ist kein gültiges JSON",
            "Claude Code ignores it: fix it ({error})": "Claude Code ignoriert sie: korrigiere sie ({error})",
            "ccbar is not installed in Claude Code": "ccbar ist nicht in Claude Code installiert",
            "no statusLine in {settings}: run ccbar install": "keine statusLine in {settings}: führe ccbar install aus",
            "Claude Code runs another status line": "Claude Code nutzt eine andere Statuszeile",
            "the status line command points at a missing file: {missing}":
                "der Befehl der Statuszeile zeigt auf eine fehlende Datei: {missing}",
            "run ccbar install again from the copy you use":
                "führe ccbar install erneut aus der Kopie aus, die du nutzt",
            "installed in ": "installiert in ",
            "Claude Code runs another copy of ccbar: {other}": "Claude Code nutzt eine andere Kopie von ccbar: {other}",
            "this one is {file}; ccbar install makes Claude Code use it":
                "diese ist {file}; ccbar install lässt Claude Code sie nutzen",
            "Claude Code runs ccbar.py directly: Python compiles it at every render":
                "Claude Code startet ccbar.py direkt: Python kompiliert es bei jedem Rendern",
            "ccbar install makes each render about 70 ms faster":
                "ccbar install macht jedes Rendern etwa 70 ms schneller",
            "disableAllHooks is on: Claude Code shows no custom status line":
                "disableAllHooks ist an: Claude Code zeigt keine eigene Statuszeile",
            "remove it from {settings}": "entferne es aus {settings}",
            "this project sets its own status line: {path}": "dieses Projekt setzt eine eigene Statuszeile: {path}",
            "it replaces yours here: remove its statusLine to see ccbar":
                "sie ersetzt deine hier: entferne ihre statusLine, um ccbar zu sehen",
            "the status line command fails (exit {code})": "der Befehl der Statuszeile schlägt fehl (Exit {code})",
            "the status line command prints nothing": "der Befehl der Statuszeile gibt nichts aus",
            "check your layout: ccbar preview -s": "prüfe dein Layout: ccbar preview -s",
            "ccbar fails while rendering": "ccbar schlägt beim Rendern fehl",
            "the command works: {n} line in {ms} ms": "der Befehl funktioniert: {n} Zeile in {ms} ms",
            "the command works: {n} lines in {ms} ms": "der Befehl funktioniert: {n} Zeilen in {ms} ms",
            "the status line is slow": "die Statuszeile ist langsam",
            "Claude Code waits for it at each update: see the slow elements below":
                "Claude Code wartet bei jedem Update darauf: siehe die langsamen Elemente unten",
            "the status line command takes more than 10 s": "der Befehl der Statuszeile braucht mehr als 10 s",
            "a cmd element probably hangs": "ein cmd-Element hängt vermutlich",
            "the status line command cannot start": "der Befehl der Statuszeile startet nicht",
            "{config} is not valid JSON: the default layout is shown":
                "{config} ist kein gültiges JSON: das Standard-Layout wird gezeigt",
            "no config yet: the default layout is shown (ccbar opens the editor)":
                "noch keine Config: das Standard-Layout wird gezeigt (ccbar öffnet den Editor)",
            "project config: ": "Projekt-Config: ",
            "its commands are not trusted, so they are not run":
                "ihren Befehlen wird nicht vertraut, sie laufen also nicht",
            "ccbar project to read them, ccbar trust to allow them":
                "ccbar project zum Lesen, ccbar trust zum Erlauben",
            "{project} is ignored: {error}": "{project} wird ignoriert: {error}",
            "unknown elements are skipped: ": "unbekannte Elemente übersprungen: ",
            "written by a newer ccbar? ccbar update": "von einem neueren ccbar geschrieben? ccbar update",
            "no theme named '{theme}': your terminal's colors are used":
                "kein Theme namens „{theme}“: die Farben des Terminals werden genutzt",
            "ccbar themes lists them": "ccbar themes listet sie",
            "theme '{theme}': ": "Theme „{theme}“: ",
            "{element}: its condition '{condition}' is ignored":
                "{element}: seine Bedingung „{condition}“ wird ignoriert",
            "{element} '{plugin}': it shows nothing": "{element} '{plugin}': zeigt nichts",
            "the layout is empty": "das Layout ist leer",
            "ccbar to add elements": "ccbar, um Elemente hinzuzufügen",
            "with sample data (no call from Claude Code yet)": "mit Beispieldaten (noch kein Aufruf von Claude Code)",
            "with Claude Code's last input": "mit der letzten Eingabe von Claude Code",
            "the render takes {ms} {with_what}": "das Rendern dauert {ms} {with_what}",
            "Claude Code waits for it at each refresh; the heaviest: ":
                "Claude Code wartet bei jedem Refresh darauf; die schwersten: ",
            "render: {ms} {with_what}": "Rendern: {ms} {with_what}",
            "the heaviest: ": "die schwersten: ",
            "slow element: {element} ({ms} ms)": "langsames Element: {element} ({ms} ms)",
            "{cols} columns": "{cols} Spalten",
            "last call from Claude Code ": "letzter Aufruf von Claude Code ",
            "Claude Code has not run ccbar yet": "Claude Code hat ccbar noch nicht gestartet",
            "restart Claude Code: it reads the status line setting when it starts":
                "starte Claude Code neu: es liest die Statuszeilen-Einstellung beim Start",
            "NO_COLOR is set: no colors (a background shows as reverse video)":
                "NO_COLOR ist gesetzt: keine Farben (ein Hintergrund wird invertiert gezeigt)",
            "unset NO_COLOR to see them": "entferne NO_COLOR, um sie zu sehen",
            "ASCII mode is on: no Unicode in the status line": "ASCII-Modus ist an: kein Unicode in der Statuszeile",
            "settings (g) or CCBAR_ASCII=0 to turn it off": "Einstellungen (g) oder CCBAR_ASCII=0 schaltet ihn aus",
            "the locale is not UTF-8 ({encoding}): bars and symbols may show as '?'":
                "die Locale ist nicht UTF-8 ({encoding}): Balken und Symbole erscheinen evtl. als „?“",
            "export LANG=en_US.UTF-8, or turn on ASCII mode in the settings (g)":
                "export LANG=de_DE.UTF-8, oder schalte den ASCII-Modus in den Einstellungen (g) ein",
            "hex colors or a theme are used, but this terminal does not say it shows 24-bit color":
                "Hex-Farben oder ein Theme sind in Gebrauch, aber dieses Terminal meldet keine 24-Bit-Farben",
            "if colors look wrong, use theme none and named colors":
                "wenn die Farben falsch aussehen, nimm das Theme keins und benannte Farben",
            "the status line command": "der Befehl der Statuszeile",
            "median of {n} runs": "Median von {n} Läufen",
            "Python starts": "Start von Python",
            "ccbar loads": "Laden von ccbar",
            "the render": "das Rendern",
            "the rest: files, elements, git": "der Rest: Dateien, Elemente, git",
            "the render, in this process": "das Rendern, in diesem Prozess",
            "each element as in a new process": "jedes Element wie in einem neuen Prozess",
            "{n} other element": "{n} weiteres Element",
            "{n} other elements": "{n} weitere Elemente",
            "{fails} problem(s) to fix": "{fails} Problem(e) zu beheben",
            "everything looks fine": "alles sieht gut aus",
            " ({warns} warning(s))": " ({warns} Warnung(en))",

            # src/ccbar/editor/add_dialog.py
            "it goes at the start of line {line}, {where} zone":
                "es kommt an den Anfang von Zeile {line}, Zone {where}",
            "it goes after {name} on line {line}, {where} zone": "es kommt nach {name} in Zeile {line}, Zone {where}",
            "on line {line} marks where it goes · ⇧←→ moves it after adding":
                "in Zeile {line} zeigt, wo es hinkommt · ⇧←→ verschiebt es danach",
            "Add an element": "Element hinzufügen",
            "Search ": "Suche ",
            "type to search all {n} elements": "tippe, um alle {n} Elemente zu durchsuchen",
            "{n} match": "{n} Treffer",
            "{n} matches": "{n} Treffer",
            "no element matches": "kein Element passt",
            "nothing here": "nichts hier",
            "Looks like": "Vorschau",
            "On line {line}": "In Zeile {line}",
            "Options": "Optionen",
            "Needs": "Braucht",
            "what follows goes to the next line": "der Rest kommt in die nächste Zeile",
            "(empty with this data)": "(leer mit diesen Daten)",

            # src/ccbar/editor/chrome.py
            "Themes": "Themes",
            "Presets": "Presets",
            "esc": "esc",
            "all keys": "Tasten",
            "quit": "beenden",
            "views": "Ansichten",
            "close": "schließen",
            "type": "tippen",
            "select": "wählen",
            "move": "bewegen",
            "options": "Optionen",
            "add": "hinzufügen",
            ("delete", "short"): "löschen",
            "undo": "rückgängig",
            "save": "speichern",
            "along the line and across zones": "in der Zeile und zwischen Zonen",
            "to another line": "in eine andere Zeile",
            "done": "fertig",
            "to search": "zum Suchen",
            "pick": "wählen",
            "category": "Kategorie",
            "add here": "hier hinzufügen",
            "cancel": "abbrechen",
            "option": "Option",
            "change": "ändern",
            "type a value": "Wert tippen",
            "reset": "Standard",
            "next group": "nächste Gruppe",
            "back to the line": "zurück zur Zeile",
            "setting": "Einstellung",
            "what's new": "Neuigkeiten",
            "back": "zurück",
            "preview": "Vorschau",
            "load": "laden",
            "keep": "behalten",
            "search": "suchen",
            "delete yours": "deine löschen",
            "share": "teilen",
            "delete": "löschen",
            "save your layout as…": "speichern unter…",
            "download the gallery": "Galerie laden",
            "to filter": "zum Filtern",
            "clear · close": "leeren · schließen",
            "days · projects · models": "Tage · Projekte · Modelle",
            "pick a day": "Tag wählen",
            "budgets": "Budgets",
            "pick a project": "Projekt wählen",
            "pick a model": "Modell wählen",
            "apply": "anwenden",
            "new from this": "neu daraus",
            "edit": "bearbeiten",
            "import": "importieren",
            "install and apply": "installieren und anwenden",
            "color": "Farbe",
            "darker · lighter": "dunkler · heller",
            "type a hex": "Hex tippen",
            "discard": "verwerfen",
            "keep editing": "weiter bearbeiten",
            "scroll": "scrollen",
            "continue": "weiter",
            "look": "ansehen",
            "choose": "wählen",
            "skip this step": "Schritt überspringen",
            "skip all": "alle überspringen",
            "back to layouts": "zurück zu den Layouts",
            ("choose", "install"): "bestätigen",
            "back to colors": "zurück zu den Farben",
            "not now": "nicht jetzt",
            "next": "weiter",
            "field": "Feld",
            "clear": "leeren",
            "confirm": "bestätigen",
            "y": "j",
            "yes": "ja",
            "no": "nein",
            "save and quit": "speichern und beenden",
            "quit without saving": "verwerfen",
            "drag an element with the mouse to move it; double-click opens its options.":
                "zieh ein Element mit der Maus, um es zu bewegen; Doppelklick öffnet seine Optionen.",
            "y duplicates an element: show its bar on one copy and its reset time on the other.":
                "y dupliziert ein Element: zeig den Balken auf einer Kopie, die Reset-Zeit auf der anderen.",
            "w previews the line at Claude Code's width, and lists what it hides.":
                "w zeigt die Zeile in der Breite von Claude Code und listet, was sie ausblendet.",
            "p shows your last real Claude Code session instead of the sample.":
                "p zeigt deine letzte echte Claude-Code-Sitzung statt des Beispiels.",
            "t tries the themes on your layout; ⏎ keeps one, u undoes it.":
                "t probiert die Themes an deinem Layout; ⏎ behält eins, u macht es rückgängig.",
            "folder {name}": "Ordner {name}",
            ("global", "layout"): "global",
            " (modified)": " (geändert)",
            "unsaved": "ungespeichert",
            "sample": "Beispiel",
            "real": "echt",
            " · raw": " · roh",
            "installed": "installiert",
            "not installed": "nicht installiert",
            "MOVING ": "VERSCHIEBEN ",
            "Tip: ": "Tipp: ",

            # src/ccbar/editor/core.py
            "nothing to undo": "nichts rückgängig zu machen",
            "undone · U to redo": "rückgängig · U stellt wieder her",
            "nothing to redo": "nichts wiederherzustellen",
            "redone": "wiederhergestellt",
            "preview at the editor's width": "Vorschau in der Breite des Editors",
            "preview at": "Vorschau bei",
            "elements are shrunk and hidden as in Claude Code": "Elemente gekürzt und ausgeblendet wie in Claude Code",
            "Claude Code's width ({cols})": "der Breite von Claude Code ({cols})",
            "Terminal too small for ccbar (min 60×16)": "Terminal zu klein für ccbar (min. 60×16)",
            "(empty line · a to add an element)": "(leere Zeile · a fügt ein Element hinzu)",
            "{cols} cols": "{cols} Sp.",
            "… {n} rows (↑↓ to scroll)": "… {n} Zeilen (↑↓ zum Scrollen)",
            "at {cols} columns, hidden: ": "bei {cols} Spalten ausgeblendet: ",
            "line": "Zeile",
            "nothing": "nichts",
            " · wider than the editor: the end is cut here":
                " · breiter als der Editor: das Ende ist hier abgeschnitten",
            " added · ⇧+arrows to place it · ⏎ for its options":
                " hinzugefügt · ⇧+Pfeile zum Platzieren · ⏎ für Optionen",
            "duplicated · pick which parts each copy shows (⏎) and place them anywhere":
                "dupliziert · wähle, was jede Kopie zeigt (⏎), und platziere sie beliebig",
            "Delete line {line} and its {n} elements?": "Zeile {line} und ihre {n} Elemente löschen?",
            "saved to": "gespeichert in",
            "no real data yet: install (i), then send a message in Claude Code":
                "noch keine echten Daten: installiere (i), dann schreib eine Nachricht in Claude Code",
            "installed in settings.json · shows up at Claude Code's next refresh":
                "in settings.json installiert · erscheint beim nächsten Refresh von Claude Code",
            "Reset to the default layout?": "Auf das Standard-Layout zurücksetzen?",
            "Unsaved changes: save them before quitting?": "Ungespeicherte Änderungen: vor dem Beenden speichern?",

            # src/ccbar/editor/editor.py
            "{path} runs commands you have not trusted: check them with ccbar project, then ccbar trust":
                "{path} führt Befehle aus, denen du nicht vertraut hast: prüfe sie mit ccbar project, dann ccbar trust",
            "The editor needs curses, which Windows' Python lacks: pip install windows-curses (pipx and pip\n"
            "installs of ccbar-statusline bring it). ccbar preview, load and the other commands work without it.":
                "Der Editor braucht curses, das dem Python unter Windows fehlt: pip install windows-curses (pipx- "
                "und\n"
                "pip-Installationen von ccbar-statusline bringen es mit). ccbar preview, load und die anderen Befehle "
                "gehen ohne.",
            "usage: ccbar edit FILE (no {project_file} here or in a parent folder)":
                "Aufruf: ccbar edit DATEI (keine {project_file} hier oder in einem übergeordneten Ordner)",

            # src/ccbar/editor/input.py
            "{name} moved · u to undo": "{name} verschoben · u macht es rückgängig",
            " (y/n)": " (j/n)",

            # src/ccbar/editor/inspector.py
            "· line {line} · {zone} zone · {ordinal} of {n}": "· Zeile {line} · Zone {zone} · {ordinal} von {n}",
            "(not shown at this width)": "(bei dieser Breite nicht gezeigt)",
            "unknown element": "unbekanntes Element",
            "Line {line}": "Zeile {line}",
            "· empty": "· leer",
            "Empty line · a adds an element · D deletes the line":
                "Leere Zeile · a fügt ein Element hinzu · D löscht die Zeile",
            "always": "immer",
            "global": "global",
            "Margins": "Ränder",
            "… {more} more: ⏎": "… {more} weitere: ⏎",
            "all options": "alle Optionen",
            "background": "Hintergrund",
            "{n} lines · {count} elements · ": "{n} Zeilen · {count} Elemente · ",
            "theme  ": "Theme  ",
            "none (terminal colors)": "keins (Terminalfarben)",
            "render ": "Render ",
            "· options · changes show above as you type": "· Optionen · Änderungen erscheinen oben beim Tippen",
            "the canvas shows it with the sample": "die Leinwand zeigt es mit dem Beispiel",
            "the canvas shows it with your last session": "die Leinwand zeigt es mit deiner letzten Sitzung",
            "{label}: ": "{label}: ",
            "Color choices": "Farbauswahl",
            "auto  #hex  … {more} more with ←→": "auto  #hex  … {more} weitere mit ←→",
            "Color: a name or #rrggbb": "Farbe: ein Name oder #rrggbb",
            "not a color: {color}": "keine Farbe: {color}",
            "{label}: back to its default": "{label}: zurück auf Standard",

            # src/ccbar/editor/key_list.py
            "Select & move": "Wählen & bewegen",
            "select an element": "Element wählen",
            "the same": "dasselbe",
            "⇧+arrows": "⇧+Pfeile",
            "move it": "verschieben",
            "move mode": "Verschiebemodus",
            "click": "Klick",
            "drag": "ziehen",
            "move with the mouse": "mit der Maus bewegen",
            "double-click": "Doppelklick",
            "its options": "seine Optionen",
            "wheel": "Mausrad",
            "line to line": "Zeile für Zeile",
            "In the views": "In den Ansichten",
            "Themes: new from it": "Themes: neu daraus",
            "Themes: edit colors": "Themes: Farben ändern",
            "Themes: delete yours": "Themes: deine löschen",
            "Themes: import colors": "Themes: Farben importieren",
            "share to the gallery": "in die Galerie teilen",
            "Usage: budgets": "Verbrauch: Budgets",
            "Settings: this folder": "Einstellungen: dieser Ordner",
            "Home End": "Pos1 Ende",
            "first, last row": "erste, letzte Zeile",
            "Edit": "Bearbeiten",
            "add an element": "Element hinzufügen",
            "duplicate": "duplizieren",
            "redo": "wiederherstellen",
            "Lines": "Zeilen",
            "new line below": "neue Zeile darunter",
            "delete the line": "Zeile löschen",
            "Preview": "Vorschau",
            "real session / sample": "echte Sitzung / Beispiel",
            "width": "Breite",
            "raw, as Claude Code shows it": "roh, wie Claude Code",
            "Views": "Ansichten",
            "next view": "nächste Ansicht",
            "previous view": "vorige Ansicht",
            "presets": "Presets",
            "themes": "Themes",
            "usage": "Verbrauch",
            "settings": "Einstellungen",
            "search a list": "Liste durchsuchen",
            "this list": "diese Liste",
            "save as a preset": "als Preset speichern",
            "show it in Claude Code": "in Claude Code zeigen",
            "back to the default": "zurück zum Standard",
            "New in 2.9:": "Neu in 2.9:",
            "a, then Claude at work: what Claude is doing.": "a, dann Claude arbeitet: was Claude gerade tut.",
            "All keys": "Alle Tasten",
            "· the line at the bottom shows the ones for what you are doing":
                "· die Zeile unten zeigt die für das, was du gerade tust",

            # src/ccbar/editor/news_view.py
            "Nothing new to tell for this version.": "Nichts Neues zu dieser Version.",
            "What's new in ccbar {version}": "Neu in ccbar {version}",
            "· since your last update": "· seit deinem letzten Update",
            "· the last versions": "· die letzten Versionen",

            # src/ccbar/editor/options.py
            "(empty)": "(leer)",
            "never": "nie",
            "each refresh": "jede Aktualisierung",
            ("Frame", "short"): "Rahmen",
            "Join previous": "An vorigem",
            "Left margin": "Rand links",
            "Right margin": "Rand rechts",
            "Hide if narrow": "Ausblenden",
            "Show only if": "Nur wenn",
            "Width": "Breite",
            "Forecast": "Prognose",
            "Tokens": "Tokens",
            "Points": "Punkte",
            "Current value": "Akt. Wert",
            "Show the command": "Befehl zeigen",
            "Period name": "Zeitraumname",
            "Show from": "Zeigen ab",
            "Date format": "Datumsformat",
            "Command": "Befehl",
            "Run again after": "Erneut nach",
            "Plugin": "Plugin",
            "Pattern": "Muster",
            "Title": "Titel",
            "Symbol": "Symbol",
            "Ahead / behind": "Voraus / zurück",
            "From the project": "Ab dem Projekt",
            "Amount": "Betrag",
            "In progress": "Laufend",
            "When all done": "Alles erledigt",
            "Target": "Ziel",
            "Descriptions": "Beschreibungen",
            "Since": "Seit",
            "Charging": "Laden",
            "On battery only": "Nur Akku",
            "The text's color; auto follows the level: green, then yellow, then red.":
                "Die Textfarbe; auto folgt dem Pegel: grün, dann gelb, dann rot.",
            "A background behind the element; none keeps the terminal's.":
                "Ein Hintergrund hinter dem Element; keine behält den des Terminals.",
            "Normal, bold or dim text.": "Normaler, fetter oder blasser Text.",
            "Brackets around the element: [ ] ( ) ⟨ ⟩…": "Klammern um das Element: [ ] ( ) ⟨ ⟩…",
            "A text shown before the value, like 5h before a quota.": "Ein Text vor dem Wert, wie 5h vor einem Limit.",
            "What links it to the element before: the separator, a space or nothing.":
                "Was es mit dem Element davor verbindet: der Trenner, ein Leerzeichen oder nichts.",
            "Spaces added on its left.": "Leerzeichen links davon.",
            "Spaces added on its right.": "Leerzeichen rechts davon.",
            "When the line is too narrow, the highest numbers go first; never keeps it.":
                "Ist die Zeile zu schmal, gehen die höchsten Zahlen zuerst; never behält es.",
            "Show it only when this holds: branch=main, model=*opus*, !agent… Empty: always.":
                "Nur zeigen, wenn dies gilt: branch=main, model=*opus*, !agent… Leer: immer.",
            "Its width in characters; 0: no bar (a rule: the whole line).":
                "Breite in Zeichen; 0: kein Balken (eine Linie: die ganze Zeile).",
            "The look of the bar.": "Das Aussehen des Balkens.",
            "Show the percentage.": "Den Prozentwert zeigen.",
            "Show the tokens used, out of the window's size.": "Die verbrauchten Tokens zeigen, von der Fenstergröße.",
            "Show when the window resets.": "Zeigen, wann das Fenster zurückgesetzt wird.",
            "Show the time left until the reset.": "Die Zeit bis zum Reset zeigen.",
            "Where it will be at the end, at the current pace.": "Wo es am Ende sein wird, beim aktuellen Tempo.",
            "Which days it adds up.": "Welche Tage es zusammenzählt.",
            "All the sessions, or only this project's or this model's.":
                "Alle Sitzungen, oder nur die dieses Projekts oder Modells.",
            "What the sparkline follows.": "Was die Sparkline verfolgt.",
            "How many points the sparkline keeps, one character each.":
                "Wie viele Punkte die Sparkline behält, je ein Zeichen.",
            "Show what it follows before the sparkline.": "Vor der Sparkline zeigen, was sie verfolgt.",
            "Show the current value after the sparkline.": "Den aktuellen Wert nach der Sparkline zeigen.",
            "Add the command that updates: ccbar update.": "Den Befehl zum Aktualisieren anhängen: ccbar update.",
            "Show the period's name before the amount.": "Den Namen des Zeitraums vor dem Betrag zeigen.",
            "Show the number of changed files ●.": "Die Zahl geänderter Dateien zeigen ●.",
            "Show the commits ahead ↑ and behind ↓ the remote.": "Die Commits voraus ↑ und zurück ↓ zum Remote zeigen.",
            "Show the stashes ⚑.": "Die Stashes zeigen ⚑.",
            "The whole path instead of the folder's name.": "Der ganze Pfad statt des Ordnernamens.",
            "The path from the folder Claude Code started in: my-app/src.":
                "Der Pfad ab dem Ordner, in dem Claude Code gestartet wurde: my-app/src.",
            "The names of the folders instead of how many there are.": "Die Namen der Ordner statt ihrer Anzahl.",
            "Also a worktree made with git worktree add, outside a worktree session.":
                "Auch ein mit git worktree add angelegter Worktree, außerhalb einer Worktree-Sitzung.",
            "Show how many requests missed the cache.": "Zeigen, wie viele Anfragen den Cache verfehlt haben.",
            "Show the amount spent and the limit, in dollars: $60/$500.":
                "Ausgegebenen Betrag und Limit in Dollar zeigen: $60/$500.",
            "Show the task Claude is working on.": "Die Aufgabe zeigen, an der Claude arbeitet.",
            "Keep the list once every task is done, in green.":
                "Die Liste behalten, wenn alle Aufgaben erledigt sind, in Grün.",
            "Show what the tool works on: a file, a command, a search.":
                "Zeigen, woran das Werkzeug arbeitet: eine Datei, ein Befehl, eine Suche.",
            "Show how many tools Claude called in the session.":
                "Zeigen, wie viele Werkzeuge Claude in der Sitzung aufgerufen hat.",
            "What each subagent does instead of how many there are.": "Was jeder Subagent tut, statt ihrer Anzahl.",
            "Show how long ago the context was last compacted.": "Zeigen, wie lange die letzte Verdichtung her ist.",
            "Show ↑ while the battery charges.": "↑ zeigen, solange der Akku lädt.",
            "Hide it while the computer is plugged in.": "Ausblenden, solange der Rechner am Netz hängt.",
            "Show the CI checks of the pull request: ✓ passed, ● running, ✗ failed. Needs gh.":
                "Die CI-Checks des Pull Requests zeigen: ✓ bestanden, ● laufen, ✗ fehlgeschlagen. Braucht gh.",
            "A strftime format like %H:%M or %a %d; empty picks one.":
                "Ein strftime-Format wie %H:%M oder %a %d; leer wählt eins.",
            "The text it shows.": "Der Text, den es zeigt.",
            "A shell command; it gets the session's JSON on stdin, its first line shows.":
                "Ein Shell-Befehl; er bekommt das JSON der Sitzung auf stdin, seine erste Zeile wird gezeigt.",
            "The name of a file of ~/.config/ccbar/elements, without .py; its render() says what shows.":
                "Der Name einer Datei in ~/.config/ccbar/elements, ohne .py; ihr render() sagt, was erscheint.",
            'A text given to render() as options["arg"]: one file, several uses.':
                'Ein Text, den render() als options["arg"] bekommt: eine Datei, mehrere Verwendungen.',
            "Keep its output this many seconds instead of running it at each refresh; 0: each refresh.":
                "Seine Ausgabe so viele Sekunden behalten, statt ihn bei jeder Aktualisierung auszuführen; 0: jedes "
                "Mal.",
            "The pattern the rule repeats.": "Das Muster, das die Linie wiederholt.",
            "A title inside the rule; empty: none.": "Ein Titel in der Linie; leer: keiner.",
            "Where the title sits in the rule.": "Wo der Titel in der Linie sitzt.",
            "The title's color.": "Die Farbe des Titels.",
            "←→ picks one, ⏎ types any.": "←→ wählt eins, ⏎ tippt ein beliebiges.",
            "How many times the symbol repeats.": "Wie oft sich das Symbol wiederholt.",
            "A space on each side of it.": "Ein Leerzeichen auf jeder Seite.",
            "Appearance": "Aussehen",
            "Spacing": "Abstände",
            "Visibility": "Sichtbarkeit",
            "From {yellow} the {name} turns yellow, from {red} red. ": "Ab {yellow}: {name} gelb, ab {red} rot. ",
            "From {yellow} the {name} turns yellow. ": "Ab {yellow}: {name} gelb. ",
            "From {red} the {name} turns red. ": "Ab {red}: {name} rot. ",
            "0 uses the global thresholds.": "0 nutzt die globalen Schwellen.",
            "0 turns that step off.": "0 schaltet diese Stufe aus.",
            "Hidden until the value reaches this ({unit}); 0 shows it always.":
                "Verborgen, bis der Wert dies erreicht ({unit}); 0 zeigt es immer.",
            "The forecast's pace: since the window started, the recent one (the last {span}), or the sooner of the "
            "two, which sees a sudden burst early.":
                "Das Tempo der Prognose: seit Beginn des Fensters, das der letzten {span} (zuletzt) oder das frühere "
                "der beiden, das einen plötzlichen Schub früh erkennt.",

            # src/ccbar/editor/presets_view.py
            "Save the layout as preset:": "Layout als Preset speichern:",
            "Replace preset '{name}'?": "Preset „{name}“ ersetzen?",
            "Yours": "Deine",
            "Built-in": "Eingebaut",
            "Gallery": "Galerie",
            "preset '{name}' loaded · s to keep it · u to undo":
                "Preset „{name}“ geladen · s behält es · u macht es rückgängig",
            "downloading the gallery…": "lade die Galerie…",
            "'{name}' runs commands: ccbar load gallery/{name} shows them first":
                "„{name}“ führt Befehle aus: ccbar load gallery/{name} zeigt sie vorher",
            "Replace your preset '{name}' with the gallery's?": "Dein Preset „{name}“ durch das der Galerie ersetzen?",
            "d deletes your own presets only": "d löscht nur deine eigenen Presets",
            "Delete preset '{name}'?": "Preset „{name}“ löschen?",
            "preset '{name}' deleted": "Preset „{name}“ gelöscht",
            "'{name}' is one of yours already": "„{name}“ gehört schon dir",
            "'{name}' is one of your presets now · ⏎ loads it": "„{name}“ ist jetzt eins deiner Presets · ⏎ lädt es",
            "Keep a copy of '{name}' as:": "Eine Kopie von „{name}“ behalten als:",
            "Replace preset '{new}'?": "Preset „{new}“ ersetzen?",
            "kept as your preset '{new}' · ⏎ loads it": "als dein Preset „{new}“ behalten · ⏎ lädt es",
            "saved just now": "gerade gespeichert",
            "saved ": "gespeichert ",
            "No preset matches: this is your layout": "Kein Preset passt: das ist dein Layout",
            "Your layout as it is now": "Dein Layout, wie es jetzt ist",
            " — ⏎ saves it as one of your presets": " — ⏎ speichert es als eins deiner Presets",
            "gallery: ": "Galerie: ",
            "Your layout": "Dein Layout",
            " — ⏎ downloads the gallery: presets made by others": " — ⏎ lädt die Galerie: Presets von anderen",
            " — this is your layout": " — das ist dein Layout",
            "Previewing ": "Vorschau von ",
            ", your current layout": ", deinem aktuellen Layout",
            " — as saved, without your unsaved changes": " — wie gespeichert, ohne deine ungespeicherten Änderungen",
            " with your session — nothing changes until you load it":
                " mit deiner Sitzung — nichts ändert sich, bis du es lädst",
            "also yours": "auch deins",
            "current · unsaved changes": "aktuell · ungespeicherte Änderungen",
            "current": "aktuell",
            "nothing matches '{query}'": "nichts passt zu „{query}“",
            "+ save the current layout as…": "+ aktuelles Layout speichern unter…",
            "↓ gallery: presets made by others": "↓ Galerie: Presets von anderen",
            "No match": "Kein Treffer",
            "No preset has '{query}' in its name or description.":
                "Kein Preset hat „{query}“ im Namen oder in der Beschreibung.",
            "clear the search": "Suche leeren",
            "· presets made by others": "· Presets von anderen",
            "Status lines that people made with ccbar and shared, from the ccbar repository on GitHub.":
                "Statuszeilen, die Leute mit ccbar gebaut und geteilt haben, aus dem ccbar-Repository auf GitHub.",
            "try again": "erneut versuchen",
            "download the list": "Liste laden",
            "· as it is now": "· wie es jetzt ist",
            "Keep it as a preset, to come back to it later or to share it.":
                "Behalte es als Preset, um später darauf zurückzukommen oder es zu teilen.",
            "· from the gallery": "· aus der Galerie",
            "· built-in": "· eingebaut",
            "· yours": "· deins",
            "Your layout before the last preset you loaded": "Dein Layout vor dem zuletzt geladenen Preset",
            "by ": "von ",
            "Your current layout, with unsaved changes": "Dein aktuelles Layout, mit ungespeicherten Änderungen",
            "Your current layout": "Dein aktuelles Layout",
            "Elements": "Elemente",
            "Commands": "Befehle",
            ("none", "commands"): "keine",
            "{n}, removed until you load it with ccbar load gallery/{name}":
                "{n}, entfernt, bis du es mit ccbar load gallery/{name} lädst",
            "keeps yours": "behält deins",
            " · made with {made}": " · gemacht mit {made}",
            "save it as one of your presets": "als eins deiner Presets speichern",
            ("share it to the gallery", "layout"): "in die Galerie teilen",
            "load it (your layout goes to autosave)": "laden (dein Layout geht nach autosave)",
            "share it to the gallery": "in die Galerie teilen",
            "delete it": "löschen",
            "keep a copy as one of your presets": "eine Kopie als eigenes Preset behalten",
            "keep it as one of your presets": "als eigenes Preset behalten",

            # src/ccbar/editor/settings_view.py
            "Look": "Aussehen",
            "Thresholds": "Schwellen",
            "Size": "Größe",
            "This folder": "Dieser Ordner",
            "Gives the named colors its own shades; hex colors stay as they are. t shows each theme on your layout "
            "before you pick one.":
                "Gibt den benannten Farben eigene Töne; Hex-Farben bleiben, wie sie sind. t zeigt jedes Theme auf "
                "deinem Layout, bevor du wählst.",
            "Goes between the elements linked by the separator (an element's Link option). ⏎ types your own.":
                "Steht zwischen Elementen, die der Trenner verbindet (Option Verbinden eines Elements). ⏎ tippt einen "
                "eigenen.",
            "The separator's color; default is the terminal's text color.":
                "Die Farbe des Trenners; Standard ist die Textfarbe des Terminals.",
            "Normal, dim or bold: dim keeps the separators in the background.":
                "Normal, blass oder fett: blass hält die Trenner im Hintergrund.",
            "Draws everything with ASCII stand-ins of the same width, for terminals and fonts without Unicode.":
                "Zeichnet alles mit ASCII-Ersatz gleicher Breite, für Terminals und Schriften ohne Unicode.",
            "The language of ccbar's texts; auto follows your system's (LANG), and CCBAR_LANG comes before both. It "
            "applies the next time ccbar starts: the status line at its next refresh, the editor when you open it "
            "again.":
                "Die Sprache der Texte von ccbar; auto folgt der des Systems (LANG), CCBAR_LANG hat Vorrang vor "
                "beiden. Sie gilt ab dem nächsten Start von ccbar: die Statuszeile beim nächsten Refresh, der Editor, "
                "wenn du ihn wieder öffnest.",
            "Percentages (context, quotas, budgets) turn yellow from here. An element can have its own threshold.":
                "Prozente (Kontext, Limits, Budgets) werden ab hier gelb. Ein Element kann eine eigene Schwelle haben.",
            "Percentages turn red from here. An element can have its own threshold.":
                "Prozente werden ab hier rot. Ein Element kann eine eigene Schwelle haben.",
            "The width the status line fills, in columns; auto follows Claude Code's width.":
                "Die Breite, die die Statuszeile füllt, in Spalten; auto folgt der Breite von Claude Code.",
            "Blank columns Claude Code adds on the left of the status line; ccbar leaves room for them.":
                "Leere Spalten, die Claude Code links der Statuszeile einfügt; ccbar lässt Platz dafür.",
            "Claude Code draws the status line again every so many seconds, so times and quotas stay current; off "
            "draws it only as the session changes.":
                "Claude Code zeichnet die Statuszeile alle paar Sekunden neu, damit Zeiten und Limits aktuell "
                "bleiben; aus zeichnet sie nur, wenn sich die Sitzung ändert.",
            "The {spent} element and the Usage view compare today's cost with it; 0 means no budget.\n"
            "Alerts, when on, also warn you once a budget is passed.":
                "Das Element {spent} und die Ansicht Verbrauch vergleichen die heutigen Kosten damit; 0 heißt kein "
                "Budget.\n"
                "Alarme warnen, wenn an, auch einmal, sobald ein Budget überschritten ist.",
            "The same for the week, from Monday (the last 7 days use it too); 0 means no budget.":
                "Dasselbe für die Woche, ab Montag (auch für die letzten 7 Tage); 0 heißt kein Budget.",
            "The same for the calendar month; 0 means no budget.":
                "Dasselbe für den Kalendermonat; 0 heißt kein Budget.",
            "A desktop notification when a quota reaches the alert level or a budget is passed, once per window, "
            "whatever the number of sessions.":
                "Eine Desktop-Benachrichtigung, wenn ein Limit die Alarmstufe erreicht oder ein Budget überschritten "
                "ist, einmal pro Fenster, egal wie viele Sitzungen.",
            "The quota percentage that sends an alert, when the alerts are on.":
                "Der Limit-Prozentwert, der einen Alarm auslöst, wenn Alarme an sind.",
            "An alert when a quota or the context will be full within so many minutes at the current pace, once per "
            "window, when the alerts are on; off sends none.":
                "Ein Alarm, wenn ein Limit oder der Kontext beim aktuellen Tempo in so vielen Minuten voll ist, "
                "einmal pro Fenster, wenn Alarme an sind; aus sendet keinen.",
            "The quotas' pace for warning ahead: since the window started, the recent one (the last {span_5h} for 5h, "
            "{span_7d} for the week), or the sooner of the two, which warns early of a burst. A quota's Pace option "
            "chooses the same for its forecast.":
                "Das Tempo der Limits für die Vorwarnung: seit Beginn des Fensters, das der letzten {span_5h} "
                "(5h-Limit) bzw. {span_7d} (Wochenlimit) oder das frühere der beiden, das früh vor einem Schub warnt. "
                "Die Option Tempo eines Limits wählt dasselbe für seine Prognose.",
            "An alert as a quota is available again: when its window resets after reaching this percentage, once per "
            "window, when the alerts are on; off sends none. A ccbar waits in the background for the reset.":
                "Ein Alarm, wenn ein Limit wieder verfügbar ist: wenn sein Fenster zurückgesetzt wird, nachdem es "
                "diesen Prozentsatz erreicht hat, einmal pro Fenster, wenn Alarme an sind; aus sendet keinen. Ein "
                "ccbar wartet im Hintergrund auf den Reset.",
            "this folder has its own layout: you edit {path}":
                "dieser Ordner hat ein eigenes Layout: du bearbeitest {path}",
            "{path} applies here, but has commands not trusted or an error: you edit the global layout":
                "{path} gilt hier, hat aber nicht vertraute Befehle oder einen Fehler: du bearbeitest das globale "
                "Layout",
            "Claude Code shows your global layout in {folder}. f gives this folder its own: this layout, in a "
            ".ccbar.json there (as ccbar project init), which the editor then edits and saves.":
                "Claude Code zeigt in {folder} dein globales Layout. f gibt diesem Ordner ein eigenes: dieses Layout, "
                "in einer .ccbar.json (wie ccbar project init), die der Editor dann bearbeitet und speichert.",
            "Claude Code shows this folder's own layout in {folder}, from its .ccbar.json: the editor edits and saves "
            "it. f removes the file, after asking: back to the global layout.":
                "Claude Code zeigt in {folder} das eigene Layout dieses Ordners, aus seiner .ccbar.json: der Editor "
                "bearbeitet und speichert es. f entfernt die Datei nach Rückfrage: zurück zum globalen Layout.",
            "{folder} has its own layout, which the editor does not edit (ccbar project tells why). f removes its "
            ".ccbar.json, after asking: back to the global layout.":
                "{folder} hat ein eigenes Layout, das der Editor nicht bearbeitet (ccbar project sagt, warum). f "
                "entfernt seine .ccbar.json nach Rückfrage: zurück zum globalen Layout.",
            "back to the global layout": "zurück zum globalen Layout",
            "use this layout here": "dieses Layout hier nutzen",
            "this folder has its own layout now: {path}": "dieser Ordner hat jetzt ein eigenes Layout: {path}",
            "Back to the global layout? It removes {path}": "Zurück zum globalen Layout? Das entfernt {path}",
            "removed {path}: back to the global layout": "{path} entfernt: zurück zum globalen Layout",
            ("its own", "layout"): "eigenes",
            "installed in Claude Code": "Claude Code: installiert",
            "not installed in Claude Code": "Claude Code: nicht installiert",
            "not showing? ": "nicht sichtbar? ",
            "Your layout — settings apply to every line and show here as you change them":
                "Dein Layout — Einstellungen gelten für jede Zeile und erscheinen hier, während du sie änderst",
            "About": "Über",
            "· for the whole status line": "· für die ganze Statuszeile",

            # src/ccbar/editor/share_dialog.py
            "your preset {name}": "dein Preset {name}",
            "your layout as it is now": "dein Layout, wie es jetzt ist",
            "'{name}' comes with ccbar: s keeps a copy of yours, which P then shares":
                "„{name}“ gehört zu ccbar: s behält eine eigene Kopie, die P dann teilt",
            "'{name}' is in the gallery already": "„{name}“ ist schon in der Galerie",
            "P shares one of your presets, or your layout (its row is under yours)":
                "P teilt eins deiner Presets oder dein Layout (seine Zeile steht unter deinen)",
            "your theme {name}": "dein Theme {name}",
            "'{name}' comes with ccbar: n makes a theme of yours from it, which P then shares":
                "„{name}“ gehört zu ccbar: n macht daraus ein eigenes Theme, das P dann teilt",
            "P shares one of your themes: highlight one": "P teilt eins deiner Themes: markiere eins",
            "not shared": "nicht geteilt",
            "checking the gallery's names…": "prüfe die Namen der Galerie…",
            "no answer": "keine Antwort",
            "opened in your browser: check it and press Submit": "im Browser geöffnet: prüfe es und klicke auf Submit",
            "copy the link into a browser, then press Submit":
                "kopiere den Link in einen Browser, dann klicke auf Submit",
            "Sharing ": "Teilen: ",
            " — the gallery shows it on its default layout, with sample data":
                " — die Galerie zeigt es auf ihrem Standard-Layout, mit Beispieldaten",
            " — the gallery shows it with sample data": " — die Galerie zeigt es mit Beispieldaten",
            "Shared": "Geteilt",
            "No browser opened: open this link in one, check it and press Submit:":
                "Kein Browser geöffnet: öffne diesen Link in einem, prüfe es und klicke auf Submit:",
            "Opened in your browser: check it and press Submit.":
                "Im Browser geöffnet: prüfe es und klicke auf Submit.",
            "No browser opened: open the link in one, check it and press Submit.":
                "Kein Browser geöffnet: öffne den Link in einem, prüfe es und klicke auf Submit.",
            "The link, too long to show here, is in:": "Der Link, zu lang für hier, steht in:",
            "Cannot share": "Teilen nicht möglich",
            "This theme": "Dieses Theme",
            "This layout": "Dieses Layout",
            "{what} cannot go into the gallery:": "{what} kann nicht in die Galerie:",
            "Change it, then P again. esc closes.": "Ändere es, dann wieder P. esc schließt.",
            "Share to the gallery": "In die Galerie teilen",
            "Name": "Name",
            "Description": "Beschreibung",
            "you can share anyway · ": "du kannst trotzdem teilen · ",
            "no such name in the gallery yet": "der Name ist noch nicht in der Galerie",
            "Only its colors are shared.": "Nur seine Farben werden geteilt.",
            "Only the layout and its look are shared: not your theme, budgets or alerts.":
                "Nur das Layout und sein Aussehen werden geteilt: nicht dein Theme, Budgets oder Alarme.",
            "opens a prefilled GitHub issue in your browser; it becomes public once you submit it":
                "öffnet ein vorausgefülltes GitHub-Issue im Browser; es wird öffentlich, sobald du es absendest",

            # src/ccbar/editor/theme_editor.py
            "Base": "Basis",
            "Colors": "Farben",
            "Accents": "Akzente",
            "e edits a theme: highlight one first": "e bearbeitet ein Theme: markiere zuerst eins",
            "{made}: a copy of {name}, yours to edit": "{made}: eine Kopie von {name}, zum Bearbeiten",
            "{name} saved · {n} of 19 colors its own": "{name} gespeichert · {n} von 19 Farben eigen",
            " · your status line follows": " · deine Statuszeile folgt",
            " · ⏎ in Themes applies it": " · ⏎ in Themes wendet es an",
            "Unsaved colors: save them?": "Ungespeicherte Farben: speichern?",
            "colors of {theme} left as they were": "Farben von {theme} unverändert gelassen",
            "as light as it goes": "heller geht nicht",
            "as dark as it goes": "dunkler geht nicht",
            "{name}: a hex color, #rgb or #rrggbb": "{name}: eine Hex-Farbe, #rgb oder #rrggbb",
            "not a hex color: {typed} (#rgb or #rrggbb, e.g. #d97757)":
                "keine Hex-Farbe: {typed} (#rgb oder #rrggbb, z. B. #d97757)",
            "{name}: back to the terminal's {color}": "{name}: zurück zu {color} des Terminals",
            "{name}: back to {base}'s {color}": "{name}: zurück zu {color} von {base}",
            "Editing ": "Bearbeite ",
            ", your current theme — s saves it, and your status line follows":
                ", dein aktuelles Theme — s speichert es, und deine Statuszeile folgt",
            " on your layout — s saves it, ⏎ in Themes applies it":
                " auf deinem Layout — s speichert es, ⏎ in Themes wendet es an",
            "· from none": "· ohne Basis-Theme",
            "· from {base}": "· von {base}",
            "Colors of {theme}": "Farben von {theme}",
            "from none": "vom Terminal",
            "from {base}": "von {base}",
            "From none: the terminal's own {name}, shown here with its usual shade. ←→ makes it darker or lighter, ⏎ "
            "types a hex.":
                "Ohne Theme: {name} wie im Terminal, hier in seinem üblichen Ton. ←→ macht es dunkler oder heller, ⏎ "
                "tippt ein Hex.",
            "As in {base}. ←→ makes it darker or lighter keeping its hue, ⏎ types a hex.":
                "Wie in {base}. ←→ macht es dunkler oder heller bei gleichem Farbton, ⏎ tippt ein Hex.",
            "Yours: the terminal has {color}, r goes back to it.":
                "Deins: das Terminal hat {color}, r geht dahin zurück.",
            "Yours: {base} has {color}, r goes back to it.": "Deins: {base} hat {color}, r geht dahin zurück.",

            # src/ccbar/editor/themes_view.py
            "theme {picked}: already yours": "Theme {picked}: schon deins",
            "theme {picked} · s to save · u to undo": "Theme {picked} · s speichert · u macht rückgängig",
            "downloading the theme gallery…": "lade die Theme-Galerie…",
            "Replace your theme '{name}' with the gallery's?": "Dein Theme „{name}“ durch das der Galerie ersetzen?",
            "{base} is not yours: edit a copy of it, named:": "{base} ist nicht deins: bearbeite eine Kopie, namens:",
            "A new theme of yours, from {base}, named:": "Ein neues eigenes Theme, von {base}, namens:",
            "Replace your theme '{name}'?": "Dein Theme „{name}“ ersetzen?",
            "theme '{name}' made from {base} · e edits its colors · ⏎ applies it":
                "Theme „{name}“ aus {base} erstellt · e bearbeitet Farben · ⏎ wendet es an",
            "Import a scheme, file:": "Schema importieren, Datei:",
            "Name of the theme:": "Name des Themes:",
            "theme '{name}' imported · ⏎ applies it": "Theme „{name}“ importiert · ⏎ wendet es an",
            "{n} color made easier to read": "{n} Farbe besser lesbar gemacht",
            "{n} colors made easier to read": "{n} Farben besser lesbar gemacht",
            "d deletes your own themes only": "d löscht nur deine eigenen Themes",
            "Delete theme '{name}'?": "Theme „{name}“ löschen?",
            "theme '{name}' deleted": "Theme „{name}“ gelöscht",
            " · your layout still names it: the terminal's colors until you pick another":
                " · dein Layout nennt es noch: Terminalfarben, bis du ein anderes wählst",
            "n starts from a theme: highlight one first": "n geht von einem Theme aus: markiere zuerst eins",
            "No theme matches: this is your layout": "Kein Theme passt: das ist dein Layout",
            " — ⏎ downloads the gallery: themes made by others": " — ⏎ lädt die Galerie: Themes von anderen",
            ("Previewing ", "none"): "Vorschau: ",
            ", your current theme": ", dein aktuelles Theme",
            " on your layout — nothing changes until you apply it":
                " auf deinem Layout — nichts ändert sich, bis du es anwendest",
            "none yet: n makes one from a theme": "noch keins: n macht eins aus einem Theme",
            "↓ gallery: themes made by others": "↓ Galerie: Themes von anderen",
            "No theme has '{query}' in its name.": "Kein Theme hat „{query}“ im Namen.",
            "· themes made by others": "· Themes von anderen",
            "Themes that people made with ccbar and shared, from the ccbar repository on GitHub.":
                "Themes, die Leute mit ccbar gebaut und geteilt haben, aus dem ccbar-Repository auf GitHub.",
            "Palette": "Palette",
            "none: your terminal's own colors": "keins: die Farben deines Terminals",
            "{n} named colors; your elements keep theirs": "{n} benannte Farben; deine Elemente behalten ihre",
            "File": "Datei",
            "install it, then apply it (one step to undo)":
                "installieren, dann anwenden (ein Schritt zum Rückgängigmachen)",
            "keep it (it is your theme)": "behalten (es ist dein Theme)",
            "apply it (one step to undo)": "anwenden (ein Schritt zum Rückgängigmachen)",
            "a new theme of yours, starting from this one": "ein neues eigenes Theme, ausgehend von diesem",
            "edit its colors": "seine Farben bearbeiten",
            "edit its colors in a copy of yours": "seine Farben in einer eigenen Kopie bearbeiten",
            "delete (yours only)": "löschen (nur deine)",

            # src/ccbar/editor/usage_view.py
            "Today": "Heute",
            "This week": "Diese Woche",
            "This month": "Dieser Monat",
            " of {budget}": " von {budget}",
            "Days": "Tage",
            "Projects": "Projekte",
            "Models": "Modelle",
            "last {days} days · ${total}": "letzte {days} Tage · ${total}",
            " · ${per_day} a working day": " · ${per_day} pro Arbeitstag",
            "No spending in the last 28 days.": "Keine Ausgaben in den letzten 28 Tagen.",
            "No usage yet: ccbar notes what your sessions spend each time Claude Code renders the status line.":
                "Noch kein Verbrauch: ccbar notiert, was deine Sitzungen ausgeben, wann immer Claude Code die "
                "Statuszeile rendert.",
            "{first}-{last} of {n}": "{first}-{last} von {n}",
            "budget {budget}": "Budget {budget}",
            " · {pct}% of the day's budget": " · {pct} % des Tagesbudgets",
            " over {days} days · {pct}% of all": " in {days} Tagen · {pct} % von allem",
            "Nothing spent that day.": "An dem Tag nichts ausgegeben.",
            "No split by project or model recorded for that day.":
                "Keine Aufteilung nach Projekt oder Modell für diesen Tag.",
            "… {hidden} more": "… {hidden} weitere",
            "set the budgets": "Budgets setzen",
            "exports it all": "exportiert alles",

            # src/ccbar/editor/welcome.py
            "installed: Claude Code shows it at its next refresh":
                "installiert: Claude Code zeigt es beim nächsten Refresh",
            "saved · i installs it in Claude Code": "gespeichert · i installiert es in Claude Code",
            " · now change anything: ⏎ options, a add, ? all keys":
                " · jetzt alles ändern: ⏎ Optionen, a hinzufügen, ? Tasten",
            ("default", "layout"): "Standard",
            "Pick a layout": "Wähle ein Layout",
            "· the line above shows the one you are on": "· die Zeile oben zeigt das, auf dem du bist",
            "Built-in layouts, or more from the gallery.": "Eingebaute Layouts, oder mehr aus der Galerie.",
            "Next": "Danach",
            "Colors, then Claude Code.": "Farben, dann Claude Code.",
            "Everything can be changed in the editor.": "Alles lässt sich im Editor ändern.",
            "↓ more in the gallery…": "↓ mehr in der Galerie…",
            "gallery · ": "Galerie · ",
            "your terminal's own colors": "die Farben deines Terminals",
            ("yours", "welcome"): "deins",
            "Pick colors": "Wähle Farben",
            "· the line above follows the one you are on": "· die Zeile oben folgt dem, auf dem du bist",
            "Only the status line changes color:": "Nur die Statuszeile ändert die Farbe:",
            "your terminal and Claude Code keep theirs.": "Terminal und Claude Code behalten ihre.",
            "Show it in Claude Code now, or later with i.": "Jetzt in Claude Code zeigen, oder später mit i.",
            "Show it in Claude Code now": "Jetzt in Claude Code zeigen",
            "Not now": "Nicht jetzt",
            "i installs it later": "i installiert es später",
            "Show it in Claude Code": "In Claude Code zeigen",
            "· at its next refresh": "· beim nächsten Refresh",
            "Install sets the statusLine in ~/.claude/settings.json.":
                "Install setzt die statusLine in ~/.claude/settings.json.",
            "The one you had is kept: ccbar uninstall puts it back.":
                "Deine bisherige bleibt: ccbar uninstall stellt sie zurück.",
            "The editor: ⏎ options, a add, ? all keys.": "Der Editor: ⏎ Optionen, a hinzufügen, ? Tasten.",
            "Everything can be changed there.": "Dort lässt sich alles ändern.",
            "Welcome — three steps, then the editor": "Willkommen — drei Schritte, dann der Editor",
            "… {hidden} more rows": "… {hidden} weitere Zeilen",

            # src/ccbar/elements.py
            "full": "voll",
            "in {input} out {output}": "ein {input} aus {output}",
            ("low", "effort"): "wenig",
            ("medium", "effort"): "mittel",
            ("high", "effort"): "hoch",
            ("xhigh", "effort"): "hoch+",
            ("max", "effort"): "max",
            ("lo", "effort, short"): "wenig",
            ("med", "effort, short"): "mitt",
            ("hi", "effort, short"): "hoch",
            ("xhi", "effort, short"): "hoch+",
            "warm": "warm",
            "cold": "kalt",
            "cache": "Cache",
            "{n} miss": "{n} Fehlgriff",
            "{n} misses": "{n} Fehlgriffe",
            "+{n} folder": "+{n} Ordner",
            "+{n} folders": "+{n} Ordner",
            "{n} call": "{n} Aufruf",
            "{n} calls": "{n} Aufrufe",
            "{n} agent": "{n} Agent",
            "{n} agents": "{n} Agenten",
            "{n} compaction": "{n} Verdichtung",
            "{n} compactions": "{n} Verdichtungen",
            "{time} ago": "vor {time}",
            "draft": "Entwurf",
            "in": "in",
            "Model": "Modell",
            "Model name (Opus 5.5…)": "Modellname (Opus 5.5…)",
            "Effort": "Effort",
            "Reasoning effort (low → max)": "Reasoning-Effort (wenig → max)",
            "Thinking": "Thinking",
            "Shown when extended thinking is on": "Gezeigt, wenn Extended Thinking an ist",
            "thinking": "thinking",
            "think": "think",
            "Fast mode": "Fast Mode",
            "Shown when fast mode is on": "Gezeigt, wenn der Fast Mode an ist",
            "fast": "fast",
            "Output style": "Output-Style",
            "Active output style (hidden when default)": "Aktiver Output-Style (verborgen, wenn default)",
            "Session name": "Sitzungsname",
            "Name from /rename, else the generated title": "Name aus /rename, sonst der erzeugte Titel",
            "Agent": "Agent",
            "Active agent (--agent)": "Aktiver Agent (--agent)",
            "Vim mode": "Vim-Modus",
            "NORMAL / INSERT / VISUAL": "NORMAL / INSERT / VISUAL",
            "Update": "Update",
            "A newer ccbar exists (checked once a day)": "Ein neueres ccbar existiert (einmal täglich geprüft)",
            "Version": "Version",
            "Claude Code version": "Claude-Code-Version",
            "Context": "Kontext",
            "Context window usage": "Belegung des Kontextfensters",
            "200k warning": "200k-Warnung",
            "Shown when the context exceeds 200k tokens": "Gezeigt, wenn der Kontext 200k Tokens übersteigt",
            "Tokens in/out": "Tokens ein/aus",
            "Session token totals": "Token-Summen der Sitzung",
            "Prompt cache": "Prompt-Cache",
            "Warm/cold, hit ratio, expiry": "Warm/kalt, Trefferquote, Ablauf",
            "Cost": "Kosten",
            "Estimated session cost": "Geschätzte Kosten der Sitzung",
            "Cost rate": "Kosten pro Stunde",
            "Session cost per hour ($/h)": "Sitzungskosten pro Stunde ($/h)",
            "Spent": "Ausgaben",
            "All sessions, this project or this model: today, this week, 7 days or this month":
                "Alle Sitzungen, dieses Projekt oder Modell: heute, diese Woche, 7 Tage oder dieser Monat",
            "Trend": "Trend",
            "Sparkline ▁▂▅▇ of context, cost rate or a quota over the session":
                "Sparkline ▁▂▅▇ von Kontext, Kosten pro Stunde oder einem Limit über die Sitzung",
            "Duration": "Dauer",
            "Session duration": "Dauer der Sitzung",
            "API time": "API-Zeit",
            "Time spent waiting for the API": "Wartezeit auf die API",
            "Lines +/-": "Zeilen +/-",
            "Lines added / removed": "Zeilen hinzugefügt / entfernt",
            "Tasks": "Aufgaben",
            "Claude's task list: done / total, the task in progress":
                "Claudes Aufgabenliste: erledigt / gesamt, die laufende Aufgabe",
            "Activity": "Aktivität",
            "The tool Claude is running: ▸ Edit render.py": "Das Werkzeug, das Claude ausführt: ▸ Edit render.py",
            "Subagents": "Subagenten",
            "Subagents at work": "Arbeitende Subagenten",
            "Compactions": "Verdichtungen",
            "Times the context was compacted": "Wie oft der Kontext verdichtet wurde",
            "Folder": "Ordner",
            "Current folder": "Aktueller Ordner",
            "Git branch": "Git-Branch",
            "Current git branch": "Aktueller Git-Branch",
            "Git status": "Git-Status",
            "Changed files ●, ahead ↑ / behind ↓, stash ⚑": "Geänderte Dateien ●, voraus ↑ / zurück ↓, Stash ⚑",
            "Repository": "Repository",
            "owner/name of the origin remote": "owner/name des Remotes origin",
            "Worktree": "Worktree",
            "Worktree of the session or the folder": "Worktree der Sitzung oder des Ordners",
            "Added folders": "Hinzugefügte Ordner",
            "Folders added with /add-dir": "Mit /add-dir hinzugefügte Ordner",
            "PR": "PR",
            "Open PR + review state (clickable)": "Offener PR + Review-Status (klickbar)",
            "5-hour window usage + reset": "Nutzung des 5h-Fensters + Reset",
            "Weekly usage + reset": "Wochennutzung + Reset",
            "7d": "7T",
            "Spend": "Ausgaben",
            "Spend vs limit (Claude apps gateway)": "Ausgaben vs. Limit (Claude-Apps-Gateway)",
            "spend": "Ausgaben",
            "Battery": "Akku",
            "Battery level, ↑ when charging": "Akkustand, ↑ beim Laden",
            "bat": "Akku",
            "Processor": "Prozessor",
            "Processor load (load average on Linux and macOS)": "Prozessorlast (Load Average unter Linux und macOS)",
            "Memory": "Speicher",
            "Memory in use": "Belegter Speicher",
            "mem": "RAM",
            "Clock": "Uhr",
            "Current time": "Aktuelle Uhrzeit",
            ("Text", "element"): "Text",
            "Any fixed text": "Ein beliebiger fester Text",
            "Output of a shell command (gets the JSON on stdin)":
                "Ausgabe eines Shell-Befehls (bekommt das JSON auf stdin)",
            "Python": "Python",
            "An element of your own: render() of ~/.config/ccbar/elements/NAME.py":
                "Ein eigenes Element: render() aus ~/.config/ccbar/elements/NAME.py",
            "Spacer": "Abstand",
            "Blank of a given width": "Leerraum einer festen Breite",
            "Line break": "Zeilenumbruch",
            "Breaks the line here · alone or doubled: blank line":
                "Bricht die Zeile hier um · allein oder doppelt: Leerzeile",
            "Rule": "Linie",
            "Horizontal line ─── filling the width, optional title":
                "Horizontale Linie ─── über die Breite, optional mit Titel",
            "A separator you place yourself: │ ┃ · • / ❯ »…": "Ein Trenner, den du selbst setzt: │ ┃ · • / ❯ »…",
            "Ornament": "Ornament",
            "A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓…": "Ein Ziersymbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓…",
            "Model & session": "Modell & Sitzung",
            "Context & tokens": "Kontext & Tokens",
            "Cost & time": "Kosten & Zeit",
            "Project & git": "Projekt & Git",
            "Claude at work": "Claude arbeitet",
            "Limits": "Limits",
            "This machine": "Dieser Rechner",
            "Text & layout": "Text & Layout",
            "a git repository; hidden elsewhere": "ein Git-Repository; sonst verborgen",
            "a session started with --agent": "eine mit --agent gestartete Sitzung",
            "vim mode on in Claude Code": "Vim-Modus in Claude Code an",
            "extended thinking on": "Extended Thinking an",
            "fast mode on": "Fast Mode an",
            "a ccbar installed by hand (not by a package manager or git)":
                "ein von Hand installiertes ccbar (nicht per Paketmanager oder git)",
            "a context over 200k tokens": "einen Kontext über 200k Tokens",
            "a few refreshes of the session": "ein paar Refreshes der Sitzung",
            "a git repository with a remote": "ein Git-Repository mit einem Remote",
            "a git worktree (a worktree session, git worktree add)":
                "einen Git-Worktree (Worktree-Sitzung, git worktree add)",
            "folders added with /add-dir or --add-dir": "mit /add-dir oder --add-dir hinzugefügte Ordner",
            "an open pull request for the branch": "einen offenen Pull Request für den Branch",
            "a claude.ai subscription, from the first response": "ein claude.ai-Abo, ab der ersten Antwort",
            "a gateway with a spend limit": "ein Gateway mit Ausgabenlimit",
            "a task list Claude wrote in the session": "eine Aufgabenliste, die Claude angelegt hat",
            "a tool Claude runs; hidden between two turns":
                "ein Werkzeug, das Claude ausführt; zwischen zwei Zügen verborgen",
            "subagents at work": "arbeitende Subagenten",
            "a compacted context": "ein verdichteter Kontext",
            "a battery": "ein Akku",
            "a file of yours in ~/.config/ccbar/elements (Plugin: its name)":
                "eine eigene Datei in ~/.config/ccbar/elements (Plugin: ihr Name)",
            "k tokens": "k Tokens",
            "lines": "Zeilen",
            "cannot read '{part}'": "„{part}“ nicht lesbar",
            "unknown field '{field}' (fields: {fields})": "unbekanntes Feld „{field}“ (Felder: {fields})",
            "one = is enough in '{part}'": "ein = reicht in „{part}“",
            "empty value in '{part}'": "leerer Wert in „{part}“",

            # src/ccbar/formats.py
            "{option} needs a value": "{option} braucht einen Wert",
            "unknown option '{option}'": "unbekannte Option „{option}“",
            "--format: one of {formats}": "--format: eines von {formats}",
            "{option} needs a number from 1": "{option} braucht eine Zahl ab 1",
            "the layout has {n} line": "das Layout hat {n} Zeile",
            "the layout has {n} lines": "das Layout hat {n} Zeilen",
            "usage: ccbar export FILE.svg [PRESET|FILE] [--theme NAME] [--width N] [--live]":
                "Aufruf: ccbar export DATEI.svg [PRESET|DATEI] [--theme NAME] [--width N] [--live]",
            "--width takes a number of columns, from 20 to 400": "--width erwartet eine Spaltenzahl von 20 bis 400",
            "picture of the status line written to {path}": "Bild der Statuszeile geschrieben nach {path}",

            # src/ccbar/gallery.py
            "not a web address: {url}": "keine Webadresse: {url}",
            "cannot download {url}: {error}": "{url} nicht ladbar: {error}",
            "{url} is too big": "{url} ist zu groß",
            "{url} is not text": "{url} ist kein Text",
            "the gallery index is not JSON": "der Index der Galerie ist kein JSON",
            "{url} is not JSON": "{url} ist kein JSON",
            "ccbar preview gallery/NAME -s to look · ccbar load gallery/NAME to use":
                "ccbar preview gallery/NAME -s zum Ansehen · ccbar load gallery/NAME zum Nutzen",
            "ccbar theme add gallery/NAME to install one": "ccbar theme add gallery/NAME installiert eins",

            # src/ccbar/helpers.py
            "d": "T",

            # src/ccbar/plugins.py
            "'{name}' is not a plugin name (letters, digits, - and _)":
                "'{name}' ist kein Plugin-Name (Buchstaben, Ziffern, - und _)",
            "no file {path}": "keine Datei {path}",
            "{path} has no function render(session, options)": "{path} hat keine Funktion render(session, options)",

            # src/ccbar/presets.py
            "A line each for the session, the context, the spend and the two quotas":
                "Je eine Zeile für Sitzung, Kontext, Ausgaben und die zwei Limits",
            "Everything in a frame, the quotas under a titled rule":
                "Alles in einem Rahmen, die Limits unter einer Linie mit Titel",
            "One calm line: model and folder, then context and the 5h quota":
                "Eine ruhige Zeile: Modell und Ordner, dann Kontext und 5h-Limit",
            "Titled rules split the session from the usage": "Linien mit Titel trennen die Sitzung vom Verbrauch",
            "no preset or file named '{ref}'": "kein Preset und keine Datei namens „{ref}“",
            '{source} is not a ccbar layout (no "lines")': '{source} ist kein ccbar-Layout (kein "lines")',
            "preset names use letters, digits, '.', '-' and '_'":
                "Preset-Namen bestehen aus Buchstaben, Ziffern, „.“, „-“ und „_“",
            "no saved preset named '{name}'": "kein gespeichertes Preset namens „{name}“",

            # src/ccbar/project.py
            "{path} is not a JSON object": "{path} ist kein JSON-Objekt",
            '{path}: "lines" must be a list': '{path}: "lines" muss eine Liste sein',
            "‹cmd: ccbar trust›": "‹cmd: ccbar trust›",
            "No {project_file} here or in a parent folder: your config applies ({config}).":
                "Keine {project_file} hier oder in einem übergeordneten Ordner: deine Config gilt ({config}).",
            "ccbar project init [PRESET] creates one": "ccbar project init [PRESET] erstellt eine",
            "Project config: ": "Projekt-Config: ",
            "starts from preset ": "basiert auf Preset ",
            "its own layout ({n} line)": "eigenes Layout ({n} Zeile)",
            "its own layout ({n} lines)": "eigenes Layout ({n} Zeilen)",
            "settings: ": "Einstellungen: ",
            "trusted: they run": "vertraut: sie laufen",
            "not trusted: shown as text (ccbar trust)": "nicht vertraut: als Text gezeigt (ccbar trust)",
            "commands ({state}):": "Befehle ({state}):",
            "{path} already exists (--force to replace it)": "{path} existiert bereits (--force ersetzt die Datei)",
            "created": "erstellt",
            "ccbar edit .ccbar.json to change it; commit it to share it":
                "ccbar edit .ccbar.json ändert sie; committe sie, um sie zu teilen",
            "no {project_file} here or in a parent folder":
                "keine {project_file} hier oder in einem übergeordneten Ordner",
            "trusted": "vertraut",
            "a change to the file withdraws the trust": "eine Änderung der Datei entzieht das Vertrauen",

            # src/ccbar/render.py
            "if": "wenn",

            # src/ccbar/schemes.py
            "line {n}: an inline table ends on its line": "Zeile {n}: eine Inline-Tabelle endet in ihrer Zeile",
            "line {n}: a string is not closed": "Zeile {n}: ein String ist nicht geschlossen",
            "line {n}: empty key": "Zeile {n}: leerer Schlüssel",
            "line {n}: '{key}' is not a table": "Zeile {n}: „{key}“ ist keine Tabelle",
            "line {n}: expected key = value": "Zeile {n}: Schlüssel = Wert erwartet",
            "line {n}: a table header ends with ]": "Zeile {n}: ein Tabellenkopf endet mit ]",
            "no scheme named '{name}' (schemes: {names})": "kein Schema namens „{name}“ (Schemata: {names})",
            "{n} schemes: pick one with --scheme NAME ({names})":
                "{n} Schemata: wähle eins mit --scheme NAME ({names})",
            "unknown format '{format}' (formats: {formats})": "unbekanntes Format „{format}“ (Formate: {formats})",
            "it is not text (UTF-8)": "das ist kein Text (UTF-8)",
            "cannot tell which terminal it is for: add --format ({formats})":
                "unklar, für welches Terminal es ist: füge --format hinzu ({formats})",
            "not a color: {colors}": "keine Farbe: {colors}",
            "not a {format} color scheme: it has no {names}": "kein {format}-Farbschema: es fehlt {names}",

            # src/ccbar/settings.py
            "your AUR helper, e.g. yay -Syu ccbar": "dein AUR-Helper, z. B. yay -Syu ccbar",

            # src/ccbar/share.py
            'it is not a ccbar layout (no "lines")': 'es ist kein ccbar-Layout (kein "lines")',
            "it is empty": "es ist leer",
            "it has Command elements: they run shell commands, which the gallery does not take":
                "es hat Command-Elemente: sie führen Shell-Befehle aus, die die Galerie nicht annimmt",
            "unknown element: {type}": "unbekanntes Element: {type}",
            "{element}: unknown options {unknown}": "{element}: unbekannte Optionen {unknown}",
            "it is too big (over {max_kb} KB)": "es ist zu groß (über {max_kb} KB)",
            "it does not render: {error}": "es rendert nicht: {error}",
            "it shows nothing with sample data": "es zeigt nichts mit Beispieldaten",
            "you have no theme named '{name}' (ccbar themes)": "du hast kein Theme namens „{name}“ (ccbar themes)",
            "the gallery already has a theme named '{name}': pick another name":
                "die Galerie hat schon ein Theme namens „{name}“: wähle einen anderen Namen",
            "the gallery already has a preset named '{name}': pick another name":
                "die Galerie hat schon ein Preset namens „{name}“: wähle einen anderen Namen",
            "could not check the gallery's names: {error}": "konnte die Namen der Galerie nicht prüfen: {error}",
            "the description takes one line of at most 100 characters, without < > ` [ ]":
                "die Beschreibung ist eine Zeile mit höchstens 100 Zeichen, ohne < > ` [ ]",
            "Opened in your browser: check it and press Submit. The link, in case:":
                "Im Browser geöffnet: prüfe es und klicke auf Submit. Der Link, für alle Fälle:",
            "Everything you shared is public once you submit the issue. A maintainer then adds it to the gallery.":
                "Alles, was du teilst, ist öffentlich, sobald du das Issue absendest. Ein Maintainer nimmt es dann in "
                "die Galerie auf.",
            "It is too long for a link: paste the content of {path} into the issue's Theme field.":
                "Zu lang für einen Link: füge den Inhalt von {path} in das Feld Theme des Issues ein.",
            "It is too long for a link: paste the content of {path} into the issue's Layout field.":
                "Zu lang für einen Link: füge den Inhalt von {path} in das Feld Layout des Issues ein.",
            "-d needs a description": "-d braucht eine Beschreibung",
            "usage: ccbar share NAME [PRESET|FILE] [-d DESCRIPTION] [--print] · ccbar share --theme NAME":
                "Aufruf: ccbar share NAME [PRESET|DATEI] [-d BESCHREIBUNG] [--print] · ccbar share --theme NAME",
            "this theme": "dieses Theme",
            "this layout": "dieses Layout",
            "(sample data: this is how the gallery will show it)": "(Beispieldaten: so zeigt die Galerie es)",
            'add a description: -d "…"': 'füge eine Beschreibung hinzu: -d "…"',
            "One-line description: ": "Beschreibung in einer Zeile: ",
            "you already have a different preset named '{name}': add --force to replace it":
                "du hast schon ein anderes Preset namens „{name}“: --force ersetzt es",
            "this preset runs shell commands at every render:\n{listing}":
                "dieses Preset führt bei jedem Rendern Shell-Befehle aus:\n{listing}",
            "load it with --allow-commands if you trust them": "lade es mit --allow-commands, wenn du ihnen vertraust",
            "Load it anyway? [y/N] ": "Trotzdem laden? [j/N] ",

            # src/ccbar/stats.py
            "last {n} day": "letzter {n} Tag",
            "last {n} days": "letzte {n} Tage",
            "cost": "Kosten",
            "active": "aktiv",
            "total": "Summe",
            "activity": "Aktivität",
            "hours": "Stunden",
            "{amount} a day": "{amount} pro Tag",
            "{n} active day": "{n} aktiver Tag",
            "{n} active days": "{n} aktive Tage",
            "{amount} an active day": "{amount} pro aktivem Tag",
            "none recorded (quotas come with a claude.ai subscription)":
                "keine notiert (Limits gibt es mit einem claude.ai-Abo)",
            "peak {pct} on {day}": "Spitze {pct} am {day}",
            "limit reached {n} time": "Limit {n}-mal erreicht",
            "limit reached {n} times": "Limit {n}-mal erreicht",
            "limit never reached": "Limit nie erreicht",
            "{n} session": "{n} Sitzung",
            "{n} sessions": "{n} Sitzungen",
            "{time} active": "{time} aktiv",
            "busiest: {start}–{end}": "meiste Aktivität: {start}–{end}",
            "Quotas, sessions and hours are recorded from now on.":
                "Limits, Sitzungen und Stunden werden ab jetzt notiert.",
            "Quotas, sessions and hours are only recorded since {day}.":
                "Limits, Sitzungen und Stunden werden erst seit {day} notiert.",
            "--days takes a number of days, from 1 to {most}": "--days erwartet eine Anzahl Tage, von 1 bis {most}",
            "usage: ccbar stats [--days N] [--json] [--no-color]":
                "Aufruf: ccbar stats [--days N] [--json] [--no-color]",
            "No usage recorded yet: ccbar records it from now on, each time Claude Code renders the status line. Come "
            "back after a few sessions.":
                "Noch kein Verbrauch notiert: ccbar notiert ihn ab jetzt, wann immer Claude Code die Statuszeile "
                "rendert. Schau nach ein paar Sitzungen wieder vorbei.",

            # src/ccbar/style.py
            "Your terminal's own colors": "Die Farben deines Terminals",
            "Soft pastels on a dark background (Catppuccin Mocha)":
                "Sanfte Pastelltöne auf dunklem Grund (Catppuccin Mocha)",
            "Cool, muted arctic blues": "Kühle, gedämpfte arktische Blautöne",
            "Bright, vivid colors on a dark background": "Kräftige, leuchtende Farben auf dunklem Grund",
            "Warm, earthy retro colors": "Warme, erdige Retrofarben",
            "For light terminals: dark text, light backgrounds":
                "Für helle Terminals: dunkler Text, helle Hintergründe",
            "a theme is a JSON object": "ein Theme ist ein JSON-Objekt",
            "unknown base '{base}' (bases: {themes})": "unbekannte Basis „{base}“ (Basen: {themes})",
            '"colors" is not an object': '"colors" ist kein Objekt',
            "unknown color name '{key}'": "unbekannter Farbname „{key}“",
            "{key}: '{value}' is not a #rrggbb color": "{key}: „{value}“ ist keine #rrggbb-Farbe",
            "no theme named '{name}'": "kein Theme namens „{name}“",
            ("default", "color"): "Standard",
            ("black", "color"): "schwarz",
            ("red", "color"): "rot",
            ("green", "color"): "grün",
            ("yellow", "color"): "gelb",
            ("blue", "color"): "blau",
            ("magenta", "color"): "magenta",
            ("cyan", "color"): "cyan",
            ("white", "color"): "weiß",
            ("gray", "color"): "grau",
            ("darkgray", "color"): "dunkelgrau",
            ("orange", "color"): "orange",
            ("gold", "color"): "gold",
            ("lime", "color"): "hellgrün",
            ("teal", "color"): "petrol",
            ("sky", "color"): "himmelblau",
            ("navy", "color"): "marineblau",
            ("purple", "color"): "lila",
            ("pink", "color"): "rosa",
            ("normal", "style"): "normal",
            ("dim", "style"): "blass",
            ("bold", "style"): "fett",
            ("none", "theme"): "keins",

            # src/ccbar/themes.py
            "yours": "deins",
            "ccbar theme use NAME · ccbar theme new NAME [BASE] · ccbar theme add FILE|URL [NAME]":
                "ccbar theme use NAME · ccbar theme new NAME [BASIS] · ccbar theme add DATEI|URL [NAME]",
            "'{name}' is a built-in theme: pick another name":
                "„{name}“ ist ein eingebautes Theme: wähle einen anderen Namen",
            "you already have a theme named '{name}': add --force to replace it":
                "du hast schon ein Theme namens „{name}“: --force ersetzt es",
            "no theme named '{base}'": "kein Theme namens „{base}“",
            "usage: ccbar theme import FILE [--name NAME] [--format FORMAT] [--scheme NAME] [--use] [--exact] "
            "[--force]":
                "Aufruf: ccbar theme import DATEI [--name NAME] [--format FORMAT] [--scheme NAME] [--use] [--exact] "
                "[--force]",
            "name the theme: --name NAME": "gib dem Theme einen Namen: --name NAME",
            "a light scheme": "ein helles Schema",
            "a dark scheme": "ein dunkles Schema",
            "theme '{name}' imported: {format}, {kind}": "Theme „{name}“ importiert: {format}, {kind}",
            "hard to read on its background ({color}), kept as they are:":
                "auf seinem Hintergrund ({color}) schwer lesbar, unverändert gelassen:",
            "made easier to read on its background ({color}):":
                "auf seinem Hintergrund ({color}) besser lesbar gemacht:",
            "contrast {was}, {wanted} wanted": "Kontrast {was}, {wanted} gewünscht",
            "contrast {was} → {now}": "Kontrast {was} → {now}",
            "--exact keeps the scheme's colors as they are": "--exact lässt die Farben des Schemas, wie sie sind",
            "use it: ccbar theme use {name}": "zum Verwenden: ccbar theme use {name}",
            "theme: {name}": "Theme: {name}",
            "theme '{name}' created: edit {path}, then ccbar theme use {name}":
                "Theme „{name}“ erstellt: bearbeite {path}, dann ccbar theme use {name}",
            "{src} is not JSON: {error}": "{src} ist kein JSON: {error}",
            "{src} is not a ccbar theme:": "{src} ist kein ccbar-Theme:",
            "theme '{name}' added: ccbar theme use {name}": "Theme „{name}“ hinzugefügt: ccbar theme use {name}",
            "no theme named '{name}' (themes: {themes})": "kein Theme namens „{name}“ (Themes: {themes})",
            "you have no theme named '{name}'": "du hast kein Theme namens „{name}“",
            "  your config still names it: its colors are your terminal's until you pick another":
                "  deine Config nennt es noch: es gelten die Farben deines Terminals, bis du ein anderes wählst",
            "usage: ccbar theme [list | new NAME [BASE] | add FILE|URL|gallery/NAME [NAME] | import FILE | use NAME | "
            "delete NAME]":
                "Aufruf: ccbar theme [list | new NAME [BASIS] | add DATEI|URL|gallery/NAME [NAME] | import DATEI | "
                "use NAME | delete NAME]",

            # src/ccbar/update.py
            "no version in the latest release": "keine Version im neuesten Release",
            "this ccbar was installed with {manager}: update it with {command}":
                "dieses ccbar wurde mit {manager} installiert: aktualisiere es mit {command}",
            "{folder} is a git checkout: update it with git pull":
                "{folder} ist ein Git-Checkout: aktualisiere es mit git pull",
            "the downloaded file is not ccbar": "die heruntergeladene Datei ist nicht ccbar",
            "the downloaded file does not compile: {error}": "die heruntergeladene Datei kompiliert nicht: {error}",
            "ccbar {old} is up to date": "ccbar {old} ist aktuell",
            "update available: {old} → {new}   (ccbar update)": "Update verfügbar: {old} → {new}   (ccbar update)",
            "cannot write {file}: {error}": "{file} nicht schreibbar: {error}",
            "ccbar {old} → {new}": "ccbar {old} → {new}",
            "What's new in {version}:": "Neu in {version}:",
            "Run ccbar to see what's new": "Starte ccbar, um die Neuigkeiten zu sehen",

            # src/ccbar/usage.py
            ("today", "short"): "heute",
            "week": "Woche",
            "month": "Monat",
            "this week": "diese Woche",
            "7 days": "7 Tage",
            "project": "Projekt",
            "budget": "Budget",
            "model": "Modell",
            "No spending this month.": "Keine Ausgaben in diesem Monat.",
            "  … and {below} more": "  … und {below} weitere",

            # src/ccbar/watch.py
            "every {n} s · Ctrl-C to stop": "alle {n} s · Strg-C beendet",
            "sample data": "Beispieldaten",
            "Claude Code has not shown ccbar yet: the dashboard fills in from its next refresh (ccbar install, then "
            "start a session).":
                "Claude Code hat ccbar noch nicht gezeigt: das Dashboard füllt sich ab seiner nächsten Aktualisierung "
                "(ccbar install, dann eine Sitzung starten).",
            "{n} session active in the last 10 minutes": "{n} Sitzung aktiv in den letzten 10 Minuten",
            "{n} sessions active in the last 10 minutes": "{n} Sitzungen aktiv in den letzten 10 Minuten",
            "--interval takes a number of seconds, from 0.5": "--interval erwartet Sekunden, ab 0.5",
            "usage: ccbar watch [--interval SECONDS] [--sample] [--once]":
                "Aufruf: ccbar watch [--interval SEKUNDEN] [--sample] [--once]",

            # src/ccbar/whats_new.py
            "Claude at work, in the add dialog (a): Claude's task list, the tool it is running, its subagents and the "
            "compactions.":
                "Claude arbeitet, im Dialog zum Hinzufügen (a): Claudes Aufgabenliste, das Werkzeug, das es gerade "
                "nutzt, seine Subagenten und die Komprimierungen.",
            "The PR element can show the pull request's CI checks (CI checks, with gh), and the battery, processor "
            "and memory have elements too.":
                "Das PR-Element kann die CI-Checks des Pull Requests zeigen (CI-Checks, mit gh), und Akku, Prozessor "
                "und Speicher haben auch Elemente.",
            "A cmd element can keep its output a while (Run again after), and the py element shows an element of "
            "yours written in Python.":
                "Ein cmd-Element kann seine Ausgabe eine Weile behalten (Erneut nach), und das py-Element zeigt ein "
                "eigenes, in Python geschriebenes Element.",
            "ccbar render --format puts the status line in tmux, waybar or polybar, and ccbar watch is a live "
            "dashboard.":
                "ccbar render --format bringt die Statuszeile in tmux, waybar oder polybar, und ccbar watch ist ein "
                "Live-Dashboard.",
            "ccbar export line.svg makes a picture of your status line, to share it.":
                "ccbar export zeile.svg macht ein Bild deiner Statuszeile, um sie zu teilen.",
            "ccbar theme import FILE makes a theme of your terminal's colors (Alacritty, Kitty, iTerm2, Ghostty…); i "
            "in Themes (t) does the same.":
                "ccbar theme import DATEI macht ein Theme aus den Farben deines Terminals (Alacritty, Kitty, iTerm2, "
                "Ghostty…); i in Themes (t) tut dasselbe.",
            "The desktop alerts can say when a 5-hour or weekly quota is available again: Back after, in Settings (g).":
                "Die Desktop-Alarme können melden, wenn ein 5-Stunden- oder Wochenlimit wieder verfügbar ist: Zurück "
                "ab, in den Einstellungen (g).",
            "ccbar stats shows the last days at a glance: cost per day, quota peaks, busiest hours.":
                "ccbar stats zeigt die letzten Tage auf einen Blick: Kosten pro Tag, Spitzen der Limits, die "
                "aktivsten Stunden.",
            "More of what Claude Code sends: Added folders, cache misses, the spend limit in dollars, the folder from "
            "the project, the linked git worktree.":
                "Mehr von dem, was Claude Code sendet: Hinzugefügte Ordner, Cache-Fehlgriffe, das Ausgabenlimit in "
                "Dollar, der Ordner ab dem Projekt, der verknüpfte Git-Worktree.",
            "The status line starts faster, and ccbar doctor --time says what a render's time is made of.":
                "Die Statuszeile startet schneller, und ccbar doctor --time zeigt, woraus die Zeit eines Renderings "
                "besteht.",
            "The quota forecasts can follow your recent pace, so a sudden burst shows early: Pace, in a quota's "
            "options, and in Settings (g) for the alerts.":
                "Die Prognosen der Limits können deinem jüngsten Tempo folgen, damit ein plötzlicher Schub früh "
                "auffällt: Tempo, in den Optionen eines Limits, und in den Einstellungen (g) für die Alarme.",
            "ccbar demo --mine adds your own presets and themes to the tour, and ccbar demo --only-mine shows only "
            "yours.":
                "ccbar demo --mine nimmt deine eigenen Presets und Themes in die Tour auf, und ccbar demo --only-mine "
                "zeigt nur deine.",
            "On a narrow terminal, elements first take short forms that still read, such as Op5.5, hi and 25m, before "
            "anything is cut.":
                "In einem schmalen Terminal nehmen die Elemente zuerst kurze, noch lesbare Formen an, etwa Op5.5, "
                "hoch und 25m, bevor etwas abgeschnitten wird.",
            "The website's gallery shows every preset in every theme, live: ethanvertforest.fr/ccbar/gallery.html.":
                "Die Galerie der Website zeigt jedes Preset in jedem Theme, live: "
                "ethanvertforest.fr/ccbar/gallery.html.",
            "A preview no longer runs the shell commands of a layout whose lines are in the old format (a plain "
            "list): it shows them as ‹cmd›.":
                "Eine Vorschau führt die Shell-Befehle eines Layouts mit Zeilen im alten Format (eine einfache Liste) "
                "nicht mehr aus: Sie zeigt sie als ‹cmd›.",
            "It affected ccbar preview URL, ccbar demo and the gallery in the editor; loading a layout always asked "
            "first.":
                "Betroffen waren ccbar preview URL, ccbar demo und die Galerie im Editor; beim Laden eines Layouts "
                "wurde immer vorher gefragt.",
            "A narrow status line no longer goes past the edge: elements get shorter, then are cut with …, and a "
            "frame stays closed.":
                "Eine schmale Statuszeile ragt nicht mehr über den Rand: Elemente werden kürzer, dann mit … gekürzt, "
                "und ein Rahmen bleibt geschlossen.",
            "The docs are in French too, in docs/fr and on the website: ethanvertforest.fr/ccbar/fr.":
                "Die Doku gibt es jetzt auch auf Französisch, in docs/fr und auf der Website: "
                "ethanvertforest.fr/ccbar/fr.",
            "The desktop alerts also warn before a quota or the context runs out at your pace: Warn ahead, in "
            "Settings (g), says how many minutes ahead.":
                "Die Desktop-Alarme warnen jetzt auch, bevor ein Limit oder der Kontext bei deinem Tempo ausgeht: "
                "Vorwarnung, in den Einstellungen (g), legt fest, wie viele Minuten vorher.",
            "ccbar restore shows what it changes, setting by setting, and ccbar restore --undo takes a restore back.":
                "ccbar restore zeigt, was es ändert, Einstellung für Einstellung, und ccbar restore --undo macht eine "
                "Wiederherstellung rückgängig.",
            "ccbar backup lists the shell commands the file holds, so you can check them before you send it.":
                "ccbar backup listet die Shell-Befehle in der Datei auf, damit du sie prüfen kannst, bevor du sie "
                "verschickst.",
            "ccbar demo shows every preset and theme in your terminal, one after the other.":
                "ccbar demo zeigt jedes Preset und jedes Theme in deinem Terminal, eins nach dem anderen.",
            "ccbar has a website: the docs, the gallery and the changelog, at ethanvertforest.fr/ccbar.":
                "ccbar hat eine Website: die Doku, die Galerie und das Changelog, unter ethanvertforest.fr/ccbar.",
            "Type a color as the editor shows it in your language (rouge, rojo, rot), and none as aucun, ninguno or "
            "keins in ccbar theme use.":
                "Gib eine Farbe so ein, wie der Editor sie in deiner Sprache zeigt (rot, gelb), und das Theme keins "
                "in ccbar theme use.",
            "The commands' messages leave no English word in French, Spanish and German either.":
                "Auch die Meldungen der Befehle lassen kein englisches Wort mehr übrig.",
            "French, Spanish and German leave no English word in the status line and the editor: tokens, effort, "
            "colors, styles and the theme none.":
                "Deutsch, Französisch und Spanisch lassen kein englisches Wort mehr in Statuszeile und Editor: "
                "Tokens, Effort, Farben, Stile und das Theme keins.",
            "A wrapped text no longer leaves a short word alone on its last line, as on the welcome screen.":
                "Ein umbrochener Text lässt kein kurzes Wort mehr allein in seiner letzten Zeile, wie auf dem "
                "Willkommensbildschirm.",
            "Every element's name shows in your language in the editor, Prompt cache and Fast mode included.":
                "Der Name jedes Elements erscheint im Editor in deiner Sprache, auch Prompt-Cache und Fast Mode.",
            "This folder, in Settings (g): f gives the folder you are in a layout of its own, f again takes it away.":
                "Dieser Ordner, in den Einstellungen (g): f gibt deinem Ordner ein eigenes Layout, f noch einmal "
                "nimmt es weg.",
            "Plain ccbar in a folder that has its own layout edits that layout, and s saves it there.":
                "ccbar allein in einem Ordner mit eigenem Layout bearbeitet dieses Layout, und s speichert es dort.",
            "The gallery has six new presets and six new themes: see them in Presets (o) and Themes (t).":
                "Die Galerie hat sechs neue Presets und sechs neue Themes: zu sehen in Presets (o) und Themes (t).",
            "A row with a Spent element no longer goes past the edge of a narrow terminal.":
                "Eine Zeile mit einem Element Ausgaben ragt in einem schmalen Terminal nicht mehr über den Rand.",
            "ccbar speaks Spanish and German too, next to English and French.":
                "ccbar spricht jetzt auch Spanisch und Deutsch, neben Englisch und Französisch.",
            "The Language setting (g, under Look) picks one whatever your locale; auto follows it, as before.":
                "Die Einstellung Sprache (g, unter Aussehen) wählt eine, egal welche Locale; auto folgt ihr wie "
                "bisher.",
            "A click on w what's new in the About block of Settings opens this screen, as the key does.":
                "Ein Klick auf w Neuigkeiten im Block Über der Einstellungen öffnet diesen Bildschirm, wie die Taste.",
            "The share dialog never cuts its link: when it does not fit, the link goes to a file and the dialog says "
            "where.":
                "Der Teilen-Dialog kürzt seinen Link nie: passt er nicht, kommt er in eine Datei, und der Dialog "
                "sagt, wo.",
            "P in Presets and Themes proposes one of your presets, your layout or one of your themes to the gallery: "
            "a dialog checks it, then opens the GitHub issue for you.":
                "P in Presets und Themes schlägt eins deiner Presets, dein Layout oder eins deiner Themes für die "
                "Galerie vor: ein Dialog prüft es und öffnet dann das GitHub-Issue für dich.",
            "This screen: after an update, the editor shows what changed. w in Settings or in the key list (?) shows "
            "it again.":
                "Dieser Bildschirm: nach einem Update zeigt der Editor, was sich geändert hat. w in Einstellungen "
                "oder in der Tastenliste (?) zeigt ihn wieder.",
            "ccbar completion powershell --install turns on Tab completion in PowerShell in one command; --uninstall "
            "takes it out.":
                "ccbar completion powershell --install schaltet die Tab-Vervollständigung in PowerShell mit einem "
                "Befehl ein; --uninstall entfernt sie.",
            "ccbar update tells what the version it installed brings.":
                "ccbar update sagt, was die installierte Version bringt.",
            "e in Themes edits a theme's colors, live on your layout: darker, lighter, or a hex code you type.":
                "e in Themes bearbeitet die Farben eines Themes, live auf deinem Layout: dunkler, heller oder ein "
                "getippter Hex-Code.",
            "Tab completion in PowerShell: ccbar completion powershell, like bash, zsh and fish.":
                "Tab-Vervollständigung in PowerShell: ccbar completion powershell, wie bash, zsh und fish.",
            "Home and End go to the first and last row in the add dialog and the key list too.":
                "Pos1 und Ende gehen auch im Dialog Hinzufügen und in der Tastenliste zur ersten und letzten Zeile.",
            "Themes, Usage and Settings are full views, like Presets: tab goes from one to the next.":
                "Themes, Verbrauch und Einstellungen sind ganze Ansichten, wie Presets: Tab geht von einer zur "
                "nächsten.",
            "n in Themes makes a theme of yours from any theme, d deletes one of yours, and the gallery's themes "
            "preview on your layout.":
                "n in Themes macht aus jedem Theme ein eigenes, d löscht eins deiner Themes, und die Themes der "
                "Galerie lassen sich auf deinem Layout ansehen.",
            "g in Usage sets your budgets.": "g in Verbrauch setzt deine Budgets.",
            "In ASCII mode ⏎ reads Enter, and in French the dates have French day names.":
                "Im ASCII-Modus steht Enter für ⏎, und auf Französisch haben die Daten französische Tagesnamen.",
        }
