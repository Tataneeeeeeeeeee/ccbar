"""Spanish (Español): ccbar's texts by their English template. See docs/development.md, "Translations"."""

from .en import English


class Spanish(English):
    name = "Español"  # the language's own name, in the settings

    # Day and month names as a Spanish locale writes them: when the UI is Spanish, dates use them whatever locale
    # the system has, so they match the words around them. The singular is for 1 only, as in English.
    dates = {
        "a": ("lun.", "mar.", "mié.", "jue.", "vie.", "sáb.", "dom."),
        "A": ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"),
        "b": ("ene.", "feb.", "mar.", "abr.", "may.", "jun.", "jul.", "ago.", "sept.", "oct.", "nov.", "dic."),
        "B": ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
              "noviembre", "diciembre"),
    }

    @staticmethod
    def ordinal(n):
        """1.º, 2.º, 3.º…"""
        return f"{n}.º"

    @staticmethod
    def strings():
        """{English template: Spanish template}, built only when ccbar runs in Spanish."""
        return {
            # src/ccbar/alerts.py
            "5h quota": "Cuota 5h",
            "Weekly quota": "Cuota semanal",
            "{name} full in ~{time} at this pace ({pct}% now)": "{name} agotada en ~{time} a este ritmo ({pct}% ahora)",
            "{name} full in ~{time} at the pace of the last {span} ({pct}% now)":
                "{name} agotada en ~{time} al ritmo del último tramo de {span} ({pct}% ahora)",
            "{name} at {pct}%": "{name} al {pct}%",
            ", resets {when}": ", se reinicia {when}",
            "Today's budget": "Presupuesto de hoy",
            "This week's budget": "Presupuesto de la semana",
            "This month's budget": "Presupuesto del mes",
            "{name} passed: ${value} of {budget}": "{name} superado: ${value} de {budget}",
            "Context full in ~{time} at this pace ({pct}% now)":
                "Contexto lleno en ~{time} a este ritmo ({pct}% ahora)",
            "{name} available again: it reset at {when}": "{name} disponible de nuevo: se reinició a las {when}",

            # src/ccbar/backup.py
            "preset '{name}'": "preset «{name}»",
            "theme '{name}'": "tema «{name}»",
            "cannot read {path}: {error}": "no se puede leer {path}: {error}",
            "{path} is not a ccbar backup (ccbar backup makes one)":
                "{path} no es una copia de seguridad de ccbar (ccbar backup crea una)",
            "config: not a ccbar config": "config: no es una config de ccbar",
            "not an object": "no es un objeto",
            "preset '{name}': not a preset name": "preset «{name}»: nombre no válido",
            "preset '{name}': not a layout": "preset «{name}»: no es un diseño",
            "theme '{name}': not a name for your own theme": "tema «{name}»: nombre no válido",
            "theme '{name}': ": "tema «{name}»: ",
            "history: not a usage history": "historial: no es un historial de uso",
            "undo: not what a restore added": "undo: no es lo que añadió una restauración",
            "{path} cannot be restored:": "{path} no se puede restaurar:",
            "{setting}: {yours} → {theirs}": "{setting}: {yours} → {theirs}",
            "usage: ccbar backup [FILE] [--history] [--force]": "uso: ccbar backup [ARCHIVO] [--history] [--force]",
            "{path} already exists: add --force to replace it": "{path} ya existe: añade --force para reemplazarlo",
            "config": "config",
            "{presets} presets": "{presets} presets",
            "{themes} themes": "{themes} temas",
            "usage of {days} days": "uso de {days} días",
            "on the other machine: ccbar restore {file}": "en la otra máquina: ccbar restore {file}",
            "left out, since a restore would refuse it: {names}":
                "se deja fuera, una restauración lo rechazaría: {names}",
            "it holds the shell commands of your layouts: check that none has a password, a token or a path of this "
            "machine before you send it":
                "contiene los comandos de shell de tus diseños: comprueba que ninguno tenga una contraseña, un token "
                "o una ruta de esta máquina antes de enviarlo",
            "new": "nuevo",
            "replaces yours (kept as .bak)": "reemplaza el tuyo (guardado como .bak)",
            "already the same": "ya es igual",
            "merged with yours": "combinado con el tuyo",
            "added by the restore: removed (kept as .bak)":
                "añadido por la restauración: se quita (guardado como .bak)",
            "added by the restore, changed since: kept":
                "añadido por la restauración, cambiado desde entonces: se queda",
            "the days the restore added are taken out": "se quitan los días que añadió la restauración",
            "Config": "Config",
            "Preset": "Preset",
            "Theme": "Tema",
            "Usage": "Uso",
            "Layout": "Diseño",
            "Settings": "Ajustes",
            "Budgets": "Presupuestos",
            "Alerts": "Alertas",
            "{n} is already the same": "{n} ya es igual",
            "{n} are already the same": "{n} ya son iguales",
            "replaces yours (kept as the autosave preset unless it is one of your presets)":
                "reemplaza el tuyo (guardado en el preset autosave si no es ya uno de tus presets)",
            "replaces yours": "reemplaza tus valores",
            "days": "días",
            "usage: ccbar restore FILE [--yes] [--allow-commands] · ccbar restore --undo":
                "uso: ccbar restore ARCHIVO [--yes] [--allow-commands] · ccbar restore --undo",
            "no restore to take back: each restore keeps how things were in {folder}":
                "ninguna restauración que deshacer: cada restauración guarda el estado anterior en {folder}",
            "Back to how things were before the restore of {created}:":
                "Vuelta al estado de antes de la restauración del {created}:",
            "Backup of ccbar {version}, {created}:": "Copia de seguridad de ccbar {version}, {created}:",
            "Nothing to change.": "Nada que cambiar.",
            "these layouts run shell commands at every render:":
                "estos diseños ejecutan comandos de shell en cada renderizado:",
            "add --yes to restore it": "añade --yes para restaurarla",
            "Restore? [y/N] ": "¿Restaurar? [s/N] ",
            "cancelled": "cancelado",
            "add --allow-commands if you trust these commands": "añade --allow-commands si confías en estos comandos",
            "restored: {n} changes": "restaurado: {n} cambios",
            "to take it back: ccbar restore --undo (how things were is in {path})":
                "para deshacerla: ccbar restore --undo (el estado anterior está en {path})",

            # src/ccbar/cli.py
            "unknown command '{cmd}'": "comando desconocido «{cmd}»",

            # src/ccbar/commands.py
            "no theme named '{theme}' (themes: {themes})": "no hay ningún tema llamado «{theme}» (temas: {themes})",
            "(commands are not run in a preview)": "(los comandos no se ejecutan en la vista previa)",
            "(project config: ": "(config del proyecto: ",
            "(sample data)": "(datos de ejemplo)",
            "watching · updated {stamp} · Ctrl-C to stop": "vigilando · actualizado a las {stamp} · Ctrl-C para parar",
            "ccbar installed in": "ccbar instalado en",
            "previous status line saved (ccbar uninstall restores it)":
                "status line anterior guardada (ccbar uninstall la restaura)",
            "Tab completion in your shell: ccbar completion bash|zsh|fish|powershell (see docs/commands.md)":
                "Completado con Tab en tu shell: ccbar completion bash|zsh|fish|powershell (ver docs/commands.md)",
            "ccbar is not installed.": "ccbar no está instalado.",
            "previous status line restored": "status line anterior restaurada",
            "status line removed": "status line quitada",
            "saved": "guardado",
            "built-in": "incluido",
            "loaded, then modified": "cargado y luego modificado",
            "saved presets live in {folder}": "los presets guardados están en {folder}",
            "usage: ccbar save NAME": "uso: ccbar save NOMBRE",
            "preset updated:": "preset actualizado:",
            "preset saved:": "preset guardado:",
            "usage: ccbar load NAME|FILE|URL": "uso: ccbar load NOMBRE|ARCHIVO|URL",
            "downloaded as preset": "descargado como preset",
            "loaded": "cargado",
            "the previous layout was kept as preset 'autosave' (ccbar load autosave)":
                "el diseño anterior se guardó como preset «autosave» (ccbar load autosave)",
            "usage: ccbar delete NAME": "uso: ccbar delete NOMBRE",
            "deleted": "borrado",
            "usage: ccbar export FILE": "uso: ccbar export ARCHIVO",
            "exported to": "exportado a",
            "Your Python elements (py, Plugin: the name):": "Tus elementos en Python (py, Plugin: el nombre):",

            # src/ccbar/completion.py
            "no PowerShell found (pwsh, or powershell on Windows). Or add this line to your PowerShell profile by "
            "hand: ccbar completion powershell | Out-String | Invoke-Expression":
                "no se encontró PowerShell (pwsh, o powershell en Windows). O añade a mano esta línea a tu perfil de "
                "PowerShell: ccbar completion powershell | Out-String | Invoke-Expression",
            "PowerShell completion added to": "completado de PowerShell añadido a",
            "PowerShell completion updated in": "completado de PowerShell actualizado en",
            "PowerShell completion already in": "completado de PowerShell ya presente en",
            "a line of yours loads the completion already in": "una línea tuya ya carga el completado en",
            "Open a new PowerShell session to use it.": "Abre una nueva sesión de PowerShell para usarlo.",
            "Your execution policy keeps PowerShell from running your profile; this allows it:":
                "Tu directiva de ejecución impide que PowerShell ejecute tu perfil; esto lo permite:",
            "PowerShell completion removed from": "completado de PowerShell quitado de",
            "The PowerShell completion is not in your profile.": "El completado de PowerShell no está en tu perfil.",
            "usage: ccbar completion bash|zsh|fish|powershell (powershell --install|--uninstall)":
                "uso: ccbar completion bash|zsh|fish|powershell (powershell --install|--uninstall)",

            # src/ccbar/config.py
            "Color": "Color",
            "Background": "Fondo",
            "Style": "Estilo",
            "Prefix": "Prefijo",
            "Frame": "Marco",
            "Link to previous element": "Unir al elemento anterior",
            "Left margin (spaces)": "Margen izquierdo (espacios)",
            "Right margin (spaces)": "Margen derecho (espacios)",
            "Hide order if too narrow": "Orden de ocultación si falta sitio",
            "Width (0 = none / full line)": "Ancho (0 = ninguno / toda la línea)",
            "Bar style": "Estilo de barra",
            "Show %": "Mostrar %",
            "Show tokens": "Mostrar tokens",
            "Reset time": "Hora de reinicio",
            "Time left": "Tiempo restante",
            "Forecast at the current pace": "Previsión al ritmo actual",
            "Pace of the forecast": "Ritmo de la previsión",
            "Period": "Período",
            "Sessions": "Sesiones",
            "Value": "Valor",
            "Points (characters)": "Puntos (caracteres)",
            "Show the name": "Mostrar el nombre",
            "Show the current value": "Mostrar el valor actual",
            "Show the command (ccbar update)": "Mostrar el comando (ccbar update)",
            "Show the period": "Mostrar el período",
            "Show from (0 = always)": "Mostrar desde (0 = siempre)",
            "Show only if (branch=main, model=*opus*…)": "Mostrar solo si (branch=main, model=*opus*…)",
            "Yellow from": "Amarillo desde",
            "Red from": "Rojo desde",
            "Changed files ●": "Archivos cambiados ●",
            "Ahead ↑ / behind ↓": "Adelante ↑ / atrás ↓",
            "Stash ⚑": "Stash ⚑",
            "Full path": "Ruta completa",
            "Path from the project folder": "Ruta desde la carpeta del proyecto",
            "Folder names": "Nombres de las carpetas",
            "Any git worktree": "Cualquier worktree de git",
            "Cache misses": "Fallos de caché",
            "Amount in dollars": "Importe en dólares",
            "Task in progress": "Tarea en curso",
            "Keep when all done": "Mantener al terminar todo",
            "What it works on": "Sobre qué trabaja",
            "Number of calls": "Número de llamadas",
            "What each one does": "Qué hace cada uno",
            "Time since the last one": "Tiempo desde la última",
            "CI checks (gh)": "Checks de CI (gh)",
            "↑ when charging": "↑ al cargar",
            "Only on battery": "Solo con batería",
            "Date format (strftime, empty = auto)": "Formato de fecha (strftime, vacío = auto)",
            "Text": "Texto",
            "Shell command": "Comando de shell",
            "Run again after (s, 0 = each refresh)": "Volver a ejecutar tras (s, 0 = en cada refresco)",
            "Plugin (a file of ~/.config/ccbar/elements)": "Plugin (un archivo de ~/.config/ccbar/elements)",
            "Argument": "Argumento",
            "Rule pattern": "Patrón del divisor",
            "Title in the rule": "Título en el divisor",
            "Title position": "Posición del título",
            "Title color": "Color del título",
            "Symbol (←→ pick · ⏎ type)": "Símbolo (←→ elegir · ⏎ escribir)",
            "Repeat": "Repeticiones",
            "Spaces around": "Espacios alrededor",
            "today": "hoy",
            "this week (from Monday)": "esta semana (desde el lunes)",
            "last 7 days": "últimos 7 días",
            "this month": "este mes",
            "all": "todas",
            "this project": "este proyecto",
            "this model": "este modelo",
            "context": "contexto",
            "cost rate": "costo por hora",
            ("5h quota", "metric"): "cuota 5h",
            "weekly quota": "cuota semanal",
            "whole window": "toda la ventana",
            "recent": "reciente",
            "sooner of the two": "el más pronto",
            "separator": "separador",
            "space": "espacio",
            "none": "ninguno",
            "left": "izquierda",
            "center": "centro",
            "right": "derecha",
            "thin": "fino",
            "thick": "grueso",
            "dotted": "punteado",
            "dashed": "discontinuo",
            "dots": "puntos",
            "bullets": "viñetas",
            "hyphen": "guion",
            "equals": "igual",
            "wave": "onda",
            "block": "bloque",
            "shade": "sombra",
            "Separator (←→ pick · ⏎ type)": "Separador (←→ elegir · ⏎ escribir)",
            "Separator color": "Color del separador",
            "Separator style": "Estilo del separador",
            "Color theme": "Tema de colores",
            "Yellow threshold (%)": "Umbral amarillo (%)",
            "Red threshold (%)": "Umbral rojo (%)",
            "Total width (0 = auto)": "Ancho total (0 = auto)",
            "Auto refresh (s, 0 = off)": "Refresco (s, 0 = nunca)",
            "Claude Code padding": "Padding de Claude Code",
            "Daily budget ($, 0 = none)": "Presupuesto diario ($, 0 = sin)",
            "Weekly budget ($, 0 = none)": "Presupuesto semanal ($, 0 = sin)",
            "Monthly budget ($, 0 = none)": "Presupuesto mensual ($, 0 = sin)",
            "Desktop alerts (quotas, budgets)": "Alertas de escritorio (cuotas, presupuestos)",
            "Alert when a quota reaches (%)": "Alertar cuando una cuota llega a (%)",
            "Warn ahead of time (min, 0 = off)": "Avisar con antelación (min, 0 = no)",
            "Pace for warning ahead": "Ritmo para avisar antes",
            "Alert when a quota is back after (%, 0 = off)": "Alertar cuando una cuota vuelve, si llegó a (%, 0 = no)",
            "ASCII only (terminals without Unicode)": "Solo ASCII (terminales sin Unicode)",
            "Language (auto: the system's)": "Idioma (auto: el del sistema)",
            "Separator": "Separador",
            ("Separator color", "short"): "Color sep.",
            ("Separator style", "short"): "Estilo sep.",
            "ASCII only": "Solo ASCII",
            "Language": "Idioma",
            ("Yellow from", "short"): "Amarillo desde",
            ("Red from", "short"): "Rojo desde",
            "Total width": "Ancho total",
            "Padding": "Padding",
            "Auto refresh": "Refresco",
            "Day": "Día",
            "Week": "Semana",
            "Month": "Mes",
            "Desktop alerts": "Alertas escritorio",
            "Alert at": "Alertar al",
            "Warn ahead": "Avisar antes",
            "Pace": "Ritmo",
            "Back after": "Vuelta tras",
            "on": "sí",
            "off": "no",
            "auto": "auto",
            "{value} cols": "{value} col.",

            # src/ccbar/demo.py
            "--delay takes a number of seconds, such as 2.5": "--delay toma un número de segundos, como 2.5",
            "usage: ccbar demo [--presets] [--themes] [--delay SECONDS] [--loop] [--no-gallery] [--mine | --only-mine]":
                "uso: ccbar demo [--presets] [--themes] [--delay SEGUNDOS] [--loop] [--no-gallery] [--mine | "
                "--only-mine]",
            "the gallery could not be downloaded: built-in presets and themes only":
                "no se pudo descargar la galería: solo los presets y temas incluidos",
            "the gallery could not be downloaded: it is left out": "no se pudo descargar la galería: se deja fuera",
            "you have no presets or themes of your own": "no tienes presets ni temas propios",
            "you have no presets of your own": "no tienes presets propios",
            "you have no themes of your own": "no tienes temas propios",
            "your preset {names} cannot be read: left out": "tu preset {names} no se puede leer: se deja fuera",
            "your presets {names} cannot be read: left out": "tus presets {names} no se pueden leer: se dejan fuera",
            "your theme {names} has mistakes: left out": "tu tema {names} tiene errores: se deja fuera",
            "your themes {names} have mistakes: left out": "tus temas {names} tienen errores: se dejan fuera",
            "built-in preset": "preset incluido",
            "gallery preset": "preset de la galería",
            "built-in theme": "tema incluido",
            "gallery theme": "tema de la galería",
            "your preset": "tu preset",
            "your theme": "tu tema",
            "to use a preset: ccbar load NAME, or gallery/NAME\n"
            "to use a theme: ccbar theme use NAME, or ccbar theme add gallery/NAME":
                "para usar un preset: ccbar load NOMBRE, o gallery/NOMBRE\n"
                "para usar un tema: ccbar theme use NOMBRE, o ccbar theme add gallery/NOMBRE",
            "{n}/{total} · sample data · Ctrl-C to stop": "{n}/{total} · datos de ejemplo · Ctrl-C para parar",

            # src/ccbar/doctor.py
            "{seconds} s ago": "hace {seconds} s",
            "{minutes} min ago": "hace {minutes} min",
            "{hours} h ago": "hace {hours} h",
            "{days} days ago": "hace {days} días",
            "{command}: it takes long each time it runs; make it faster":
                "{command}: tarda en cada ejecución; hazlo más rápido",
            "{command}: it runs at each refresh; give it a delay (Run again after, every) or make it faster":
                "{command}: se ejecuta en cada refresco; dale una espera (Volver a ejecutar tras, every) o hazlo más "
                "rápido",
            "git status is slow in this repository: git config core.untrackedCache true and core.fsmonitor true speed "
            "it up, or show the branch alone":
                "git status es lento en este repositorio: git config core.untrackedCache true y core.fsmonitor true "
                "lo aceleran, o muestra solo la rama",
            "git is slow in this repository": "git es lento en este repositorio",
            "{settings} is not valid JSON": "{settings} no es JSON válido",
            "Claude Code ignores it: fix it ({error})": "Claude Code lo ignora: corrígelo ({error})",
            "ccbar is not installed in Claude Code": "ccbar no está instalado en Claude Code",
            "no statusLine in {settings}: run ccbar install": "no hay statusLine en {settings}: ejecuta ccbar install",
            "Claude Code runs another status line": "Claude Code ejecuta otra status line",
            "the status line command points at a missing file: {missing}":
                "el comando de la status line apunta a un archivo que no existe: {missing}",
            "run ccbar install again from the copy you use": "vuelve a ejecutar ccbar install desde la copia que usas",
            "installed in ": "instalado en ",
            "Claude Code runs another copy of ccbar: {other}": "Claude Code ejecuta otra copia de ccbar: {other}",
            "this one is {file}; ccbar install makes Claude Code use it":
                "esta es {file}; ccbar install hace que Claude Code la use",
            "Claude Code runs ccbar.py directly: Python compiles it at every render":
                "Claude Code ejecuta ccbar.py directamente: Python lo compila en cada renderizado",
            "ccbar install makes each render about 70 ms faster":
                "ccbar install hace cada renderizado unos 70 ms más rápido",
            "disableAllHooks is on: Claude Code shows no custom status line":
                "disableAllHooks está activado: Claude Code no muestra ninguna status line propia",
            "remove it from {settings}": "quítalo de {settings}",
            "this project sets its own status line: {path}": "este proyecto define su propia status line: {path}",
            "it replaces yours here: remove its statusLine to see ccbar":
                "reemplaza la tuya aquí: quita su statusLine para ver ccbar",
            "the status line command fails (exit {code})": "el comando de la status line falla (código {code})",
            "the status line command prints nothing": "el comando de la status line no imprime nada",
            "check your layout: ccbar preview -s": "revisa tu diseño: ccbar preview -s",
            "ccbar fails while rendering": "ccbar falla al renderizar",
            "the command works: {n} line in {ms} ms": "el comando funciona: {n} línea en {ms} ms",
            "the command works: {n} lines in {ms} ms": "el comando funciona: {n} líneas en {ms} ms",
            "the status line is slow": "la status line es lenta",
            "Claude Code waits for it at each update: see the slow elements below":
                "Claude Code la espera en cada actualización: mira los elementos lentos más abajo",
            "the status line command takes more than 10 s": "el comando de la status line tarda más de 10 s",
            "a cmd element probably hangs": "probablemente un elemento cmd se bloquea",
            "the status line command cannot start": "el comando de la status line no arranca",
            "{config} is not valid JSON: the default layout is shown":
                "{config} no es JSON válido: se muestra el diseño por defecto",
            "no config yet: the default layout is shown (ccbar opens the editor)":
                "aún no hay config: se muestra el diseño por defecto (ccbar abre el editor)",
            "project config: ": "config del proyecto: ",
            "its commands are not trusted, so they are not run":
                "sus comandos no son de confianza, así que no se ejecutan",
            "ccbar project to read them, ccbar trust to allow them":
                "ccbar project para leerlos, ccbar trust para permitirlos",
            "{project} is ignored: {error}": "{project} se ignora: {error}",
            "unknown elements are skipped: ": "elementos desconocidos omitidos: ",
            "written by a newer ccbar? ccbar update": "¿escritos por un ccbar más nuevo? ccbar update",
            "no theme named '{theme}': your terminal's colors are used":
                "no hay ningún tema llamado «{theme}»: se usan los colores de tu terminal",
            "ccbar themes lists them": "ccbar themes los lista",
            "theme '{theme}': ": "tema «{theme}»: ",
            "{element}: its condition '{condition}' is ignored": "{element}: su condición «{condition}» se ignora",
            "{element} '{plugin}': it shows nothing": "{element} '{plugin}': no muestra nada",
            "the layout is empty": "el diseño está vacío",
            "ccbar to add elements": "ccbar para añadir elementos",
            "with sample data (no call from Claude Code yet)":
                "con los datos de ejemplo (aún sin llamadas de Claude Code)",
            "with Claude Code's last input": "con la última entrada de Claude Code",
            "the render takes {ms} {with_what}": "el renderizado tarda {ms} {with_what}",
            "Claude Code waits for it at each refresh; the heaviest: ":
                "Claude Code lo espera en cada refresco; los más pesados: ",
            "render: {ms} {with_what}": "renderizado: {ms} {with_what}",
            "the heaviest: ": "los más pesados: ",
            "slow element: {element} ({ms} ms)": "elemento lento: {element} ({ms} ms)",
            "{cols} columns": "{cols} columnas",
            "last call from Claude Code ": "última llamada de Claude Code ",
            "Claude Code has not run ccbar yet": "Claude Code aún no ha ejecutado ccbar",
            "restart Claude Code: it reads the status line setting when it starts":
                "reinicia Claude Code: lee el ajuste de la status line al arrancar",
            "NO_COLOR is set: no colors (a background shows as reverse video)":
                "NO_COLOR está definido: sin colores (un fondo se muestra en vídeo inverso)",
            "unset NO_COLOR to see them": "quita NO_COLOR para verlos",
            "ASCII mode is on: no Unicode in the status line":
                "el modo ASCII está activado: sin Unicode en la status line",
            "settings (g) or CCBAR_ASCII=0 to turn it off": "ajustes (g) o CCBAR_ASCII=0 para desactivarlo",
            "the locale is not UTF-8 ({encoding}): bars and symbols may show as '?'":
                "el locale no es UTF-8 ({encoding}): barras y símbolos pueden verse como «?»",
            "export LANG=en_US.UTF-8, or turn on ASCII mode in the settings (g)":
                "export LANG=es_ES.UTF-8, o activa el modo ASCII en los ajustes (g)",
            "hex colors or a theme are used, but this terminal does not say it shows 24-bit color":
                "se usan colores hex o un tema, pero este terminal no dice que muestre color de 24 bits",
            "if colors look wrong, use theme none and named colors":
                "si los colores se ven mal, usa el tema ninguno y colores con nombre",
            "the status line command": "el comando de la status line",
            "median of {n} runs": "mediana de {n} ejecuciones",
            "Python starts": "arranque de Python",
            "ccbar loads": "carga de ccbar",
            "the render": "el renderizado",
            "the rest: files, elements, git": "el resto: archivos, elementos, git",
            "the render, in this process": "el renderizado, en este proceso",
            "each element as in a new process": "cada elemento como en un proceso nuevo",
            "{n} other element": "{n} elemento más",
            "{n} other elements": "{n} elementos más",
            "{fails} problem(s) to fix": "{fails} problema(s) que corregir",
            "everything looks fine": "todo parece estar bien",
            " ({warns} warning(s))": " ({warns} aviso(s))",

            # src/ccbar/editor/add_dialog.py
            "it goes at the start of line {line}, {where} zone": "va al principio de la línea {line}, zona {where}",
            "it goes after {name} on line {line}, {where} zone":
                "va después de {name} en la línea {line}, zona {where}",
            "on line {line} marks where it goes · ⇧←→ moves it after adding":
                "en la línea {line} marca dónde va · ⇧←→ lo mueve tras añadirlo",
            "Add an element": "Añadir un elemento",
            "Search ": "Buscar ",
            "type to search all {n} elements": "escribe para buscar entre los {n} elementos",
            "{n} match": "{n} resultado",
            "{n} matches": "{n} resultados",
            "no element matches": "ningún elemento coincide",
            "nothing here": "nada aquí",
            "Looks like": "Aspecto",
            "On line {line}": "Línea {line}",
            "Options": "Opciones",
            "Needs": "Requiere",
            "what follows goes to the next line": "lo que sigue pasa a la línea siguiente",
            "(empty with this data)": "(vacío con estos datos)",

            # src/ccbar/editor/chrome.py
            "Themes": "Temas",
            "Presets": "Presets",
            "esc": "esc",
            "all keys": "teclas",
            "quit": "salir",
            "views": "vistas",
            "close": "cerrar",
            "type": "escribe",
            "select": "elegir",
            "move": "mover",
            "options": "opciones",
            "add": "añadir",
            ("delete", "short"): "borrar",
            "undo": "deshacer",
            "save": "guardar",
            "along the line and across zones": "en la línea y entre zonas",
            "to another line": "a otra línea",
            "done": "listo",
            "to search": "para buscar",
            "pick": "elegir",
            "category": "categoría",
            "add here": "añadir aquí",
            "cancel": "cancelar",
            "option": "opción",
            "change": "cambiar",
            "type a value": "escribir un valor",
            "reset": "por defecto",
            "next group": "grupo siguiente",
            "back to the line": "volver a la línea",
            "setting": "ajuste",
            "what's new": "novedades",
            "back": "volver",
            "preview": "vista previa",
            "load": "cargar",
            "keep": "conservar",
            "search": "buscar",
            "delete yours": "borrar los tuyos",
            "share": "compartir",
            "delete": "borrar",
            "save your layout as…": "guardar como…",
            "download the gallery": "descargar la galería",
            "to filter": "para filtrar",
            "clear · close": "borrar · cerrar",
            "days · projects · models": "días · proyectos · modelos",
            "pick a day": "elegir un día",
            "budgets": "presupuestos",
            "pick a project": "elegir un proyecto",
            "pick a model": "elegir un modelo",
            "apply": "aplicar",
            "new from this": "nuevo a partir de este",
            "edit": "editar",
            "import": "importar",
            "install and apply": "instalar y aplicar",
            "color": "color",
            "darker · lighter": "más oscuro · más claro",
            "type a hex": "escribir un hex",
            "discard": "descartar",
            "keep editing": "seguir editando",
            "scroll": "desplazar",
            "continue": "continuar",
            "look": "mirar",
            "choose": "elegir",
            "skip this step": "saltar este paso",
            "skip all": "saltar todo",
            "back to layouts": "volver a los diseños",
            ("choose", "install"): "aceptar",
            "back to colors": "volver a los colores",
            "not now": "ahora no",
            "next": "siguiente",
            "field": "campo",
            "clear": "borrar",
            "confirm": "confirmar",
            "y": "s",
            "yes": "sí",
            "no": "no",
            "save and quit": "guardar y salir",
            "quit without saving": "salir sin guardar",
            "drag an element with the mouse to move it; double-click opens its options.":
                "arrastra un elemento con el ratón para moverlo; un doble clic abre sus opciones.",
            "y duplicates an element: show its bar on one copy and its reset time on the other.":
                "y duplica un elemento: muestra su barra en una copia y su hora de reinicio en la otra.",
            "w previews the line at Claude Code's width, and lists what it hides.":
                "w muestra la línea al ancho de Claude Code, y lista lo que oculta.",
            "p shows your last real Claude Code session instead of the sample.":
                "p muestra tu última sesión real de Claude Code en lugar del ejemplo.",
            "t tries the themes on your layout; ⏎ keeps one, u undoes it.":
                "t prueba los temas en tu diseño; ⏎ conserva uno, u lo deshace.",
            "folder {name}": "carpeta {name}",
            ("global", "layout"): "global",
            " (modified)": " (modificado)",
            "unsaved": "sin guardar",
            "sample": "ejemplo",
            "real": "real",
            " · raw": " · en bruto",
            "installed": "instalado",
            "not installed": "no instalado",
            "MOVING ": "MOVIENDO ",
            "Tip: ": "Consejo: ",

            # src/ccbar/editor/core.py
            "nothing to undo": "nada que deshacer",
            "undone · U to redo": "deshecho · U para rehacer",
            "nothing to redo": "nada que rehacer",
            "redone": "rehecho",
            "preview at the editor's width": "vista previa al ancho del editor",
            "preview at": "vista previa a",
            "elements are shrunk and hidden as in Claude Code":
                "los elementos se reducen y ocultan como en Claude Code",
            "Claude Code's width ({cols})": "el ancho de Claude Code ({cols})",
            "Terminal too small for ccbar (min 60×16)": "Terminal demasiado pequeño para ccbar (mín. 60×16)",
            "(empty line · a to add an element)": "(línea vacía · a para añadir un elemento)",
            "{cols} cols": "{cols} col.",
            "… {n} rows (↑↓ to scroll)": "… {n} filas (↑↓ para desplazar)",
            "at {cols} columns, hidden: ": "a {cols} columnas, ocultos: ",
            "line": "línea",
            "nothing": "nada",
            " · wider than the editor: the end is cut here": " · más ancha que el editor: el final se corta aquí",
            " added · ⇧+arrows to place it · ⏎ for its options":
                " añadido · ⇧+flechas para colocarlo · ⏎ para sus opciones",
            "duplicated · pick which parts each copy shows (⏎) and place them anywhere":
                "duplicado · elige qué partes muestra cada copia (⏎) y colócalas donde quieras",
            "Delete line {line} and its {n} elements?": "¿Borrar la línea {line} y sus {n} elementos?",
            "saved to": "guardado en",
            "no real data yet: install (i), then send a message in Claude Code":
                "aún no hay datos reales: instala (i) y envía un mensaje en Claude Code",
            "installed in settings.json · shows up at Claude Code's next refresh":
                "instalado en settings.json · aparece en el próximo refresco de Claude Code",
            "Reset to the default layout?": "¿Volver al diseño por defecto?",
            "Unsaved changes: save them before quitting?": "Cambios sin guardar: ¿guardarlos antes de salir?",

            # src/ccbar/editor/editor.py
            "{path} runs commands you have not trusted: check them with ccbar project, then ccbar trust":
                "{path} ejecuta comandos que no has aprobado: revísalos con ccbar project, luego ccbar trust",
            "The editor needs curses, which Windows' Python lacks: pip install windows-curses (pipx and pip\n"
            "installs of ccbar-statusline bring it). ccbar preview, load and the other commands work without it.":
                "El editor necesita curses, que falta en el Python de Windows: pip install windows-curses (las "
                "instalaciones\n"
                "con pipx y pip de ccbar-statusline lo traen). ccbar preview, load y los demás comandos funcionan sin "
                "él.",
            "usage: ccbar edit FILE (no {project_file} here or in a parent folder)":
                "uso: ccbar edit ARCHIVO (no hay {project_file} aquí ni en una carpeta superior)",

            # src/ccbar/editor/input.py
            "{name} moved · u to undo": "{name} movido · u para deshacer",
            " (y/n)": " (s/n)",

            # src/ccbar/editor/inspector.py
            "· line {line} · {zone} zone · {ordinal} of {n}": "· línea {line} · zona {zone} · {ordinal} de {n}",
            "(not shown at this width)": "(no se muestra a este ancho)",
            "unknown element": "elemento desconocido",
            "Line {line}": "Línea {line}",
            "· empty": "· vacía",
            "Empty line · a adds an element · D deletes the line":
                "Línea vacía · a añade un elemento · D borra la línea",
            "always": "siempre",
            "global": "global",
            "Margins": "Márgenes",
            "… {more} more: ⏎": "… {more} más: ⏎",
            "all options": "todas las opciones",
            "background": "fondo",
            "{n} lines · {count} elements · ": "{n} líneas · {count} elementos · ",
            "theme  ": "tema   ",
            "none (terminal colors)": "ninguno (colores del terminal)",
            "render ": "render ",
            "· options · changes show above as you type": "· opciones · los cambios se ven arriba mientras escribes",
            "the canvas shows it with the sample": "el lienzo lo muestra con el ejemplo",
            "the canvas shows it with your last session": "el lienzo lo muestra con tu última sesión",
            "{label}: ": "{label}: ",
            "Color choices": "Colores",
            "auto  #hex  … {more} more with ←→": "auto  #hex  … {more} más con ←→",
            "Color: a name or #rrggbb": "Color: un nombre o #rrggbb",
            "not a color: {color}": "no es un color: {color}",
            "{label}: back to its default": "{label}: vuelve a su valor por defecto",

            # src/ccbar/editor/key_list.py
            "Select & move": "Elegir y mover",
            "select an element": "elegir un elemento",
            "the same": "igual",
            "⇧+arrows": "⇧+flechas",
            "move it": "moverlo",
            "move mode": "modo mover",
            "click": "clic",
            "drag": "arrastrar",
            "move with the mouse": "mover con el ratón",
            "double-click": "doble clic",
            "its options": "sus opciones",
            "wheel": "rueda",
            "line to line": "de línea en línea",
            "In the views": "En las vistas",
            "Themes: new from it": "Temas: nuevo a partir de él",
            "Themes: edit colors": "Temas: editar colores",
            "Themes: delete yours": "Temas: borrar los tuyos",
            "Themes: import colors": "Temas: importar colores",
            "share to the gallery": "compartir en la galería",
            "Usage: budgets": "Uso: presupuestos",
            "Settings: this folder": "Ajustes: esta carpeta",
            "Home End": "Inicio Fin",
            "first, last row": "primera, última fila",
            "Edit": "Editar",
            "add an element": "añadir un elemento",
            "duplicate": "duplicar",
            "redo": "rehacer",
            "Lines": "Líneas",
            "new line below": "nueva línea debajo",
            "delete the line": "borrar la línea",
            "Preview": "Vista previa",
            "real session / sample": "sesión real / ejemplo",
            "width": "ancho",
            "raw, as Claude Code shows it": "en bruto, como Claude Code",
            "Views": "Vistas",
            "next view": "vista siguiente",
            "previous view": "vista anterior",
            "presets": "presets",
            "themes": "temas",
            "usage": "uso",
            "settings": "ajustes",
            "search a list": "buscar en una lista",
            "this list": "esta lista",
            "save as a preset": "guardar como preset",
            "show it in Claude Code": "mostrarlo en Claude Code",
            "back to the default": "volver al diseño por defecto",
            "New in 2.9:": "Novedades de 2.9:",
            "a, then Claude at work: what Claude is doing.": "a, luego Claude trabajando: lo que hace Claude.",
            "All keys": "Todas las teclas",
            "· the line at the bottom shows the ones for what you are doing":
                "· la línea de abajo muestra las de lo que estás haciendo",

            # src/ccbar/editor/news_view.py
            "Nothing new to tell for this version.": "Nada nuevo que contar en esta versión.",
            "What's new in ccbar {version}": "Novedades de ccbar {version}",
            "· since your last update": "· desde tu última actualización",
            "· the last versions": "· las últimas versiones",

            # src/ccbar/editor/options.py
            "(empty)": "(vacío)",
            "never": "nunca",
            "each refresh": "cada refresco",
            ("Frame", "short"): "Marco",
            "Join previous": "Unir al anterior",
            "Left margin": "Margen izq.",
            "Right margin": "Margen der.",
            "Hide if narrow": "Ocultar sin sitio",
            "Show only if": "Solo si",
            "Width": "Ancho",
            "Forecast": "Previsión",
            "Tokens": "Tokens",
            "Points": "Puntos",
            "Current value": "Valor actual",
            "Show the command": "Mostrar el comando",
            "Period name": "Nombre del período",
            "Show from": "Mostrar desde",
            "Date format": "Formato de fecha",
            "Command": "Comando",
            "Run again after": "Repetir tras",
            "Plugin": "Plugin",
            "Pattern": "Patrón",
            "Title": "Título",
            "Symbol": "Símbolo",
            "Ahead / behind": "Adelante / atrás",
            "From the project": "Desde el proyecto",
            "Amount": "Importe",
            "In progress": "En curso",
            "When all done": "Todo hecho",
            "Target": "Objetivo",
            "Descriptions": "Descripciones",
            "Since": "Desde",
            "Charging": "Cargando",
            "On battery only": "Solo batería",
            "The text's color; auto follows the level: green, then yellow, then red.":
                "El color del texto; auto sigue el nivel: verde, luego amarillo, luego rojo.",
            "A background behind the element; none keeps the terminal's.":
                "Un fondo detrás del elemento; «ninguno» deja el del terminal.",
            "Normal, bold or dim text.": "Texto normal, negrita o atenuado.",
            "Brackets around the element: [ ] ( ) ⟨ ⟩…": "Corchetes alrededor del elemento: [ ] ( ) ⟨ ⟩…",
            "A text shown before the value, like 5h before a quota.":
                "Un texto que se muestra antes del valor, como 5h antes de una cuota.",
            "What links it to the element before: the separator, a space or nothing.":
                "Lo que lo une al elemento anterior: el separador, un espacio o nada.",
            "Spaces added on its left.": "Espacios añadidos a su izquierda.",
            "Spaces added on its right.": "Espacios añadidos a su derecha.",
            "When the line is too narrow, the highest numbers go first; never keeps it.":
                "Cuando la línea es demasiado estrecha, los números más altos se van primero; «nunca» lo mantiene.",
            "Show it only when this holds: branch=main, model=*opus*, !agent… Empty: always.":
                "Mostrarlo solo cuando se cumple: branch=main, model=*opus*, !agent… Vacío: siempre.",
            "Its width in characters; 0: no bar (a rule: the whole line).":
                "Su ancho en caracteres; 0: sin barra (un divisor: toda la línea).",
            "The look of the bar.": "El aspecto de la barra.",
            "Show the percentage.": "Mostrar el porcentaje.",
            "Show the tokens used, out of the window's size.":
                "Mostrar los tokens usados, sobre el tamaño de la ventana.",
            "Show when the window resets.": "Mostrar cuándo se reinicia la ventana.",
            "Show the time left until the reset.": "Mostrar el tiempo que queda hasta el reinicio.",
            "Where it will be at the end, at the current pace.": "Dónde estará al final, al ritmo actual.",
            "Which days it adds up.": "Qué días suma.",
            "All the sessions, or only this project's or this model's.":
                "Todas las sesiones, o solo las de este proyecto o este modelo.",
            "What the sparkline follows.": "Lo que sigue el minigráfico.",
            "How many points the sparkline keeps, one character each.":
                "Cuántos puntos guarda el minigráfico, un carácter cada uno.",
            "Show what it follows before the sparkline.": "Mostrar lo que sigue antes del minigráfico.",
            "Show the current value after the sparkline.": "Mostrar el valor actual después del minigráfico.",
            "Add the command that updates: ccbar update.": "Añadir el comando que actualiza: ccbar update.",
            "Show the period's name before the amount.": "Mostrar el nombre del período antes del importe.",
            "Show the number of changed files ●.": "Mostrar el número de archivos cambiados ●.",
            "Show the commits ahead ↑ and behind ↓ the remote.":
                "Mostrar los commits por delante ↑ y por detrás ↓ del remoto.",
            "Show the stashes ⚑.": "Mostrar los stashes ⚑.",
            "The whole path instead of the folder's name.": "La ruta completa en lugar del nombre de la carpeta.",
            "The path from the folder Claude Code started in: my-app/src.":
                "La ruta desde la carpeta donde arrancó Claude Code: my-app/src.",
            "The names of the folders instead of how many there are.":
                "Los nombres de las carpetas en vez de cuántas hay.",
            "Also a worktree made with git worktree add, outside a worktree session.":
                "También un worktree creado con git worktree add, fuera de una sesión worktree.",
            "Show how many requests missed the cache.": "Mostrar cuántas peticiones fallaron la caché.",
            "Show the amount spent and the limit, in dollars: $60/$500.":
                "Mostrar lo gastado y el límite, en dólares: $60/$500.",
            "Show the task Claude is working on.": "Mostrar la tarea en la que trabaja Claude.",
            "Keep the list once every task is done, in green.":
                "Mantener la lista cuando todas las tareas están hechas, en verde.",
            "Show what the tool works on: a file, a command, a search.":
                "Mostrar sobre qué trabaja la herramienta: un archivo, un comando, una búsqueda.",
            "Show how many tools Claude called in the session.":
                "Mostrar cuántas herramientas llamó Claude en la sesión.",
            "What each subagent does instead of how many there are.":
                "Qué hace cada subagente en lugar de cuántos hay.",
            "Show how long ago the context was last compacted.": "Mostrar hace cuánto se compactó el contexto.",
            "Show ↑ while the battery charges.": "Mostrar ↑ mientras la batería carga.",
            "Hide it while the computer is plugged in.": "Ocultarlo mientras el equipo está enchufado.",
            "Show the CI checks of the pull request: ✓ passed, ● running, ✗ failed. Needs gh.":
                "Mostrar los checks de CI de la pull request: ✓ pasados, ● en curso, ✗ fallidos. Necesita gh.",
            "A strftime format like %H:%M or %a %d; empty picks one.":
                "Un formato strftime como %H:%M o %a %d; vacío elige uno.",
            "The text it shows.": "El texto que muestra.",
            "A shell command; it gets the session's JSON on stdin, its first line shows.":
                "Un comando de shell; recibe el JSON de la sesión por stdin, y se muestra su primera línea.",
            "The name of a file of ~/.config/ccbar/elements, without .py; its render() says what shows.":
                "El nombre de un archivo de ~/.config/ccbar/elements, sin .py; su render() dice qué se muestra.",
            'A text given to render() as options["arg"]: one file, several uses.':
                'Un texto que render() recibe en options["arg"]: un archivo, varios usos.',
            "Keep its output this many seconds instead of running it at each refresh; 0: each refresh.":
                "Guardar su salida tantos segundos en lugar de ejecutarlo en cada refresco; 0: cada vez.",
            "The pattern the rule repeats.": "El patrón que repite el divisor.",
            "A title inside the rule; empty: none.": "Un título dentro del divisor; vacío: ninguno.",
            "Where the title sits in the rule.": "Dónde se coloca el título en el divisor.",
            "The title's color.": "El color del título.",
            "←→ picks one, ⏎ types any.": "←→ elige uno, ⏎ escribe cualquiera.",
            "How many times the symbol repeats.": "Cuántas veces se repite el símbolo.",
            "A space on each side of it.": "Un espacio a cada lado.",
            "Appearance": "Apariencia",
            "Spacing": "Espaciado",
            "Visibility": "Visibilidad",
            "From {yellow} the {name} turns yellow, from {red} red. ":
                "Desde {yellow}: {name} en amarillo, desde {red} en rojo. ",
            "From {yellow} the {name} turns yellow. ": "Desde {yellow}: {name} en amarillo. ",
            "From {red} the {name} turns red. ": "Desde {red}: {name} en rojo. ",
            "0 uses the global thresholds.": "0 usa los umbrales globales.",
            "0 turns that step off.": "0 desactiva ese paso.",
            "Hidden until the value reaches this ({unit}); 0 shows it always.":
                "Oculto hasta que el valor llega a esto ({unit}); 0 lo muestra siempre.",
            "The forecast's pace: since the window started, the recent one (the last {span}), or the sooner of the "
            "two, which sees a sudden burst early.":
                "El ritmo de la previsión: desde el inicio de la ventana, el reciente (el último tramo de {span}), o "
                "el que llegue antes, que ve pronto un pico de uso.",

            # src/ccbar/editor/presets_view.py
            "Save the layout as preset:": "Guardar el diseño como preset:",
            "Replace preset '{name}'?": "¿Reemplazar el preset «{name}»?",
            "Yours": "Tuyos",
            "Built-in": "Incluidos",
            "Gallery": "Galería",
            "preset '{name}' loaded · s to keep it · u to undo":
                "preset «{name}» cargado · s para conservarlo · u para deshacer",
            "downloading the gallery…": "descargando la galería…",
            "'{name}' runs commands: ccbar load gallery/{name} shows them first":
                "«{name}» ejecuta comandos: ccbar load gallery/{name} los muestra antes",
            "Replace your preset '{name}' with the gallery's?": "¿Reemplazar tu preset «{name}» por el de la galería?",
            "d deletes your own presets only": "d solo borra tus propios presets",
            "Delete preset '{name}'?": "¿Borrar el preset «{name}»?",
            "preset '{name}' deleted": "preset «{name}» borrado",
            "'{name}' is one of yours already": "«{name}» ya es tuyo",
            "'{name}' is one of your presets now · ⏎ loads it": "«{name}» ya está entre tus presets · ⏎ lo carga",
            "Keep a copy of '{name}' as:": "Guardar una copia de «{name}» como:",
            "Replace preset '{new}'?": "¿Reemplazar el preset «{new}»?",
            "kept as your preset '{new}' · ⏎ loads it": "guardado como tu preset «{new}» · ⏎ lo carga",
            "saved just now": "guardado hace un momento",
            "saved ": "guardado ",
            "No preset matches: this is your layout": "Ningún preset coincide: este es tu diseño",
            "Your layout as it is now": "Tu diseño tal como está",
            " — ⏎ saves it as one of your presets": " — ⏎ lo guarda entre tus presets",
            "gallery: ": "galería: ",
            "Your layout": "Tu diseño",
            " — ⏎ downloads the gallery: presets made by others": " — ⏎ descarga la galería: presets hechos por otros",
            " — this is your layout": " — este es tu diseño",
            "Previewing ": "Vista previa de ",
            ", your current layout": ", tu diseño actual",
            " — as saved, without your unsaved changes": " — tal como se guardó, sin tus cambios",
            " with your session — nothing changes until you load it":
                " con tu sesión — nada cambia hasta que lo cargues",
            "also yours": "también tuyo",
            "current · unsaved changes": "actual · cambios sin guardar",
            "current": "actual",
            "nothing matches '{query}'": "nada coincide con «{query}»",
            "+ save the current layout as…": "+ guardar el diseño actual como…",
            "↓ gallery: presets made by others": "↓ galería: presets de otros",
            "No match": "Sin resultados",
            "No preset has '{query}' in its name or description.":
                "Ningún preset tiene «{query}» en su nombre o descripción.",
            "clear the search": "borrar la búsqueda",
            "· presets made by others": "· presets hechos por otros",
            "Status lines that people made with ccbar and shared, from the ccbar repository on GitHub.":
                "Status lines que otros hicieron con ccbar y compartieron, desde el repositorio de ccbar en GitHub.",
            "try again": "reintentar",
            "download the list": "descargar la lista",
            "· as it is now": "· tal como está",
            "Keep it as a preset, to come back to it later or to share it.":
                "Guárdalo como preset, para retomarlo más tarde o compartirlo.",
            "· from the gallery": "· de la galería",
            "· built-in": "· incluido",
            "· yours": "· tuyo",
            "Your layout before the last preset you loaded": "Tu diseño antes del último preset que cargaste",
            "by ": "por ",
            "Your current layout, with unsaved changes": "Tu diseño actual, con cambios sin guardar",
            "Your current layout": "Tu diseño actual",
            "Elements": "Elementos",
            "Commands": "Comandos",
            ("none", "commands"): "ninguno",
            "{n}, removed until you load it with ccbar load gallery/{name}":
                "{n}, quitados hasta que lo cargues con ccbar load gallery/{name}",
            "keeps yours": "conserva el tuyo",
            " · made with {made}": " · hecho con {made}",
            "save it as one of your presets": "guardarlo entre tus presets",
            ("share it to the gallery", "layout"): "compartirlo en la galería",
            "load it (your layout goes to autosave)": "cargarlo (tu diseño va a autosave)",
            "share it to the gallery": "compartirlo en la galería",
            "delete it": "borrarlo",
            "keep a copy as one of your presets": "guardar una copia entre tus presets",
            "keep it as one of your presets": "guardarlo entre tus presets",

            # src/ccbar/editor/settings_view.py
            "Look": "Aspecto",
            "Thresholds": "Umbrales",
            "Size": "Tamaño",
            "This folder": "Esta carpeta",
            "Gives the named colors its own shades; hex colors stay as they are. t shows each theme on your layout "
            "before you pick one.":
                "Da sus propios tonos a los colores con nombre; los colores hex se quedan como están. t muestra cada "
                "tema en tu diseño antes de que elijas uno.",
            "Goes between the elements linked by the separator (an element's Link option). ⏎ types your own.":
                "Va entre los elementos unidos por el separador (la opción Unir de un elemento). ⏎ para escribir el "
                "tuyo.",
            "The separator's color; default is the terminal's text color.":
                "El color del separador; «estándar» es el color del texto del terminal.",
            "Normal, dim or bold: dim keeps the separators in the background.":
                "Normal, atenuado o negrita: atenuado deja los separadores en segundo plano.",
            "Draws everything with ASCII stand-ins of the same width, for terminals and fonts without Unicode.":
                "Dibuja todo con equivalentes ASCII del mismo ancho, para terminales y fuentes sin Unicode.",
            "The language of ccbar's texts; auto follows your system's (LANG), and CCBAR_LANG comes before both. It "
            "applies the next time ccbar starts: the status line at its next refresh, the editor when you open it "
            "again.":
                "El idioma de los textos de ccbar; auto sigue el de tu sistema (LANG), y CCBAR_LANG va antes que "
                "ambos. Se aplica la próxima vez que ccbar arranca: la status line en su próximo refresco, el editor "
                "cuando lo vuelvas a abrir.",
            "Percentages (context, quotas, budgets) turn yellow from here. An element can have its own threshold.":
                "Los porcentajes (contexto, cuotas, presupuestos) se ponen en amarillo desde aquí. Un elemento puede "
                "tener su propio umbral.",
            "Percentages turn red from here. An element can have its own threshold.":
                "Los porcentajes se ponen en rojo desde aquí. Un elemento puede tener su propio umbral.",
            "The width the status line fills, in columns; auto follows Claude Code's width.":
                "El ancho que ocupa la status line, en columnas; auto sigue el ancho de Claude Code.",
            "Blank columns Claude Code adds on the left of the status line; ccbar leaves room for them.":
                "Columnas vacías que Claude Code añade a la izquierda de la status line; ccbar les deja sitio.",
            "Claude Code draws the status line again every so many seconds, so times and quotas stay current; off "
            "draws it only as the session changes.":
                "Claude Code vuelve a dibujar la status line cada tantos segundos, para que las horas y las cuotas "
                "estén al día; con «no», solo la dibuja cuando cambia la sesión.",
            "The {spent} element and the Usage view compare today's cost with it; 0 means no budget.\n"
            "Alerts, when on, also warn you once a budget is passed.":
                "El elemento {spent} y la vista Uso comparan con él el costo de hoy; 0 significa sin presupuesto.\n"
                "Las alertas, si están activadas, también te avisan una vez superado un presupuesto.",
            "The same for the week, from Monday (the last 7 days use it too); 0 means no budget.":
                "Lo mismo para la semana, desde el lunes (los últimos 7 días también lo usan); 0 significa sin "
                "presupuesto.",
            "The same for the calendar month; 0 means no budget.":
                "Lo mismo para el mes natural; 0 significa sin presupuesto.",
            "A desktop notification when a quota reaches the alert level or a budget is passed, once per window, "
            "whatever the number of sessions.":
                "Una notificación de escritorio cuando una cuota llega al nivel de alerta o se supera un presupuesto, "
                "una vez por ventana, sea cual sea el número de sesiones.",
            "The quota percentage that sends an alert, when the alerts are on.":
                "El porcentaje de cuota que envía una alerta, cuando las alertas están activadas.",
            "An alert when a quota or the context will be full within so many minutes at the current pace, once per "
            "window, when the alerts are on; off sends none.":
                "Una alerta cuando una cuota o el contexto se llenará en tantos minutos al ritmo actual, una vez por "
                "ventana, cuando las alertas están activadas; con «no», ninguna.",
            "The quotas' pace for warning ahead: since the window started, the recent one (the last {span_5h} for 5h, "
            "{span_7d} for the week), or the sooner of the two, which warns early of a burst. A quota's Pace option "
            "chooses the same for its forecast.":
                "El ritmo de las cuotas para avisar antes: desde el inicio de la ventana, el reciente (el último "
                "tramo de {span_5h} para la de 5h, de {span_7d} para la semanal), o el que llegue antes de los dos, "
                "que avisa pronto de un uso intenso. La opción Ritmo de una cuota elige lo mismo para su previsión.",
            "An alert as a quota is available again: when its window resets after reaching this percentage, once per "
            "window, when the alerts are on; off sends none. A ccbar waits in the background for the reset.":
                "Una alerta cuando una cuota vuelve a estar disponible: cuando su ventana se reinicia tras llegar a "
                "este porcentaje, una vez por ventana, cuando las alertas están activadas; con «no», ninguna. Un "
                "ccbar espera el reinicio en segundo plano.",
            "this folder has its own layout: you edit {path}": "esta carpeta tiene su propio diseño: editas {path}",
            "{path} applies here, but has commands not trusted or an error: you edit the global layout":
                "{path} se aplica aquí, pero tiene comandos no aprobados o un error: editas el diseño global",
            "Claude Code shows your global layout in {folder}. f gives this folder its own: this layout, in a "
            ".ccbar.json there (as ccbar project init), which the editor then edits and saves.":
                "Claude Code muestra tu diseño global en {folder}. f le da a esta carpeta uno propio: este diseño, en "
                "un .ccbar.json (como ccbar project init), que el editor luego edita y guarda.",
            "Claude Code shows this folder's own layout in {folder}, from its .ccbar.json: the editor edits and saves "
            "it. f removes the file, after asking: back to the global layout.":
                "Claude Code muestra el diseño propio de esta carpeta en {folder}, desde su .ccbar.json: el editor lo "
                "edita y lo guarda. f borra el archivo, tras preguntar: vuelta al diseño global.",
            "{folder} has its own layout, which the editor does not edit (ccbar project tells why). f removes its "
            ".ccbar.json, after asking: back to the global layout.":
                "{folder} tiene su propio diseño, que el editor no edita (ccbar project dice por qué). f borra su "
                ".ccbar.json, tras preguntar: vuelta al diseño global.",
            "back to the global layout": "volver al diseño global",
            "use this layout here": "usar este diseño aquí",
            "this folder has its own layout now: {path}": "esta carpeta ya tiene su propio diseño: {path}",
            "Back to the global layout? It removes {path}": "¿Volver al diseño global? Se borra {path}",
            "removed {path}: back to the global layout": "{path} borrado: vuelta al diseño global",
            ("its own", "layout"): "propio",
            "installed in Claude Code": "instalado en Claude Code",
            "not installed in Claude Code": "no instalado en Claude Code",
            "not showing? ": "¿no se ve? ",
            "Your layout — settings apply to every line and show here as you change them":
                "Tu diseño — los ajustes valen para todas las líneas y se ven aquí mientras los cambias",
            "About": "Acerca de",
            "· for the whole status line": "· para toda la status line",

            # src/ccbar/editor/share_dialog.py
            "your preset {name}": "tu preset {name}",
            "your layout as it is now": "tu diseño tal como está",
            "'{name}' comes with ccbar: s keeps a copy of yours, which P then shares":
                "«{name}» viene con ccbar: s guarda una copia tuya, que luego P comparte",
            "'{name}' is in the gallery already": "«{name}» ya está en la galería",
            "P shares one of your presets, or your layout (its row is under yours)":
                "P comparte uno de tus presets, o tu diseño (su fila está bajo los tuyos)",
            "your theme {name}": "tu tema {name}",
            "'{name}' comes with ccbar: n makes a theme of yours from it, which P then shares":
                "«{name}» viene con ccbar: n crea a partir de él un tema tuyo, que luego P comparte",
            "P shares one of your themes: highlight one": "P comparte uno de tus temas: resalta uno",
            "not shared": "no compartido",
            "checking the gallery's names…": "comprobando los nombres de la galería…",
            "no answer": "sin respuesta",
            "opened in your browser: check it and press Submit": "abierto en tu navegador: revísalo y pulsa Submit",
            "copy the link into a browser, then press Submit": "copia el enlace en un navegador y pulsa Submit",
            "Sharing ": "Compartiendo ",
            " — the gallery shows it on its default layout, with sample data":
                " — la galería lo muestra sobre su diseño por defecto, con datos de ejemplo",
            " — the gallery shows it with sample data": " — la galería lo muestra con datos de ejemplo",
            "Shared": "Compartido",
            "No browser opened: open this link in one, check it and press Submit:":
                "No se abrió ningún navegador: abre este enlace en uno, revísalo y pulsa Submit:",
            "Opened in your browser: check it and press Submit.": "Abierto en tu navegador: revísalo y pulsa Submit.",
            "No browser opened: open the link in one, check it and press Submit.":
                "No se abrió ningún navegador: abre el enlace en uno, revísalo y pulsa Submit.",
            "The link, too long to show here, is in:": "El enlace, demasiado largo para mostrarlo aquí, está en:",
            "Cannot share": "No se puede compartir",
            "This theme": "Este tema",
            "This layout": "Este diseño",
            "{what} cannot go into the gallery:": "{what} no puede ir a la galería:",
            "Change it, then P again. esc closes.": "Cámbialo y vuelve a pulsar P. esc cierra.",
            "Share to the gallery": "Compartir en la galería",
            "Name": "Nombre",
            "Description": "Descripción",
            "you can share anyway · ": "puedes compartirlo igualmente · ",
            "no such name in the gallery yet": "ese nombre aún no está en la galería",
            "Only its colors are shared.": "Solo se comparten sus colores.",
            "Only the layout and its look are shared: not your theme, budgets or alerts.":
                "Solo se comparten el diseño y su aspecto: no tu tema, ni tus presupuestos ni tus alertas.",
            "opens a prefilled GitHub issue in your browser; it becomes public once you submit it":
                "abre una issue de GitHub prerrellenada en tu navegador; se hace pública cuando la envías",

            # src/ccbar/editor/theme_editor.py
            "Base": "Base",
            "Colors": "Colores",
            "Accents": "Acentos",
            "e edits a theme: highlight one first": "e edita un tema: resalta uno primero",
            "{made}: a copy of {name}, yours to edit": "{made}: una copia de {name}, tuya para editar",
            "{name} saved · {n} of 19 colors its own": "{name} guardado · {n} de 19 colores propios",
            " · your status line follows": " · tu status line lo sigue",
            " · ⏎ in Themes applies it": " · ⏎ en Temas lo aplica",
            "Unsaved colors: save them?": "Colores sin guardar: ¿guardarlos?",
            "colors of {theme} left as they were": "colores de {theme} sin cambios",
            "as light as it goes": "no puede ser más claro",
            "as dark as it goes": "no puede ser más oscuro",
            "{name}: a hex color, #rgb or #rrggbb": "{name}: un color hex, #rgb o #rrggbb",
            "not a hex color: {typed} (#rgb or #rrggbb, e.g. #d97757)":
                "no es un color hex: {typed} (#rgb o #rrggbb, p. ej. #d97757)",
            "{name}: back to the terminal's {color}": "{name}: vuelve al {color} del terminal",
            "{name}: back to {base}'s {color}": "{name}: vuelve al {color} de {base}",
            "Editing ": "Editando ",
            ", your current theme — s saves it, and your status line follows":
                ", tu tema actual — s lo guarda, y tu status line lo sigue",
            " on your layout — s saves it, ⏎ in Themes applies it": " en tu diseño — s lo guarda, ⏎ en Temas lo aplica",
            "· from none": "· sin tema base",
            "· from {base}": "· a partir de {base}",
            "Colors of {theme}": "Colores de {theme}",
            "from none": "del terminal",
            "from {base}": "de {base}",
            "From none: the terminal's own {name}, shown here with its usual shade. ←→ makes it darker or lighter, ⏎ "
            "types a hex.":
                "Sin tema: el {name} propio del terminal, mostrado aquí con su tono habitual. ←→ lo oscurece o lo "
                "aclara, ⏎ para escribir un hex.",
            "As in {base}. ←→ makes it darker or lighter keeping its hue, ⏎ types a hex.":
                "Como en {base}. ←→ lo oscurece o lo aclara manteniendo su tono, ⏎ para escribir un hex.",
            "Yours: the terminal has {color}, r goes back to it.": "Tuyo: el terminal tiene {color}, r vuelve a él.",
            "Yours: {base} has {color}, r goes back to it.": "Tuyo: {base} tiene {color}, r vuelve a él.",

            # src/ccbar/editor/themes_view.py
            "theme {picked}: already yours": "tema {picked}: ya es el tuyo",
            "theme {picked} · s to save · u to undo": "tema {picked} · s para guardar · u para deshacer",
            "downloading the theme gallery…": "descargando la galería de temas…",
            "Replace your theme '{name}' with the gallery's?": "¿Reemplazar tu tema «{name}» por el de la galería?",
            "{base} is not yours: edit a copy of it, named:": "{base} no es tuyo: edita una copia, llamada:",
            "A new theme of yours, from {base}, named:": "Un tema nuevo tuyo, a partir de {base}, llamado:",
            "Replace your theme '{name}'?": "¿Reemplazar tu tema «{name}»?",
            "theme '{name}' made from {base} · e edits its colors · ⏎ applies it":
                "tema «{name}» creado a partir de {base} · e edita sus colores · ⏎ lo aplica",
            "Import a scheme, file:": "Importar un esquema, archivo:",
            "Name of the theme:": "Nombre del tema:",
            "theme '{name}' imported · ⏎ applies it": "tema «{name}» importado · ⏎ lo aplica",
            "{n} color made easier to read": "{n} color más legible",
            "{n} colors made easier to read": "{n} colores más legibles",
            "d deletes your own themes only": "d solo borra tus propios temas",
            "Delete theme '{name}'?": "¿Borrar el tema «{name}»?",
            "theme '{name}' deleted": "tema «{name}» borrado",
            " · your layout still names it: the terminal's colors until you pick another":
                " · tu diseño aún lo nombra: colores del terminal hasta que elijas otro",
            "n starts from a theme: highlight one first": "n parte de un tema: resalta uno primero",
            "No theme matches: this is your layout": "Ningún tema coincide: este es tu diseño",
            " — ⏎ downloads the gallery: themes made by others": " — ⏎ descarga la galería: temas hechos por otros",
            ("Previewing ", "none"): "Vista previa: ",
            ", your current theme": ", tu tema actual",
            " on your layout — nothing changes until you apply it": " en tu diseño — nada cambia hasta que lo apliques",
            "none yet: n makes one from a theme": "ninguno: n crea uno desde un tema",
            "↓ gallery: themes made by others": "↓ galería: temas de otros",
            "No theme has '{query}' in its name.": "Ningún tema tiene «{query}» en su nombre.",
            "· themes made by others": "· temas hechos por otros",
            "Themes that people made with ccbar and shared, from the ccbar repository on GitHub.":
                "Temas que otros hicieron con ccbar y compartieron, desde el repositorio de ccbar en GitHub.",
            "Palette": "Paleta",
            "none: your terminal's own colors": "ninguna: los colores de tu terminal",
            "{n} named colors; your elements keep theirs": "{n} colores con nombre; tus elementos conservan los suyos",
            "File": "Archivo",
            "install it, then apply it (one step to undo)": "instalar y aplicar (u deshace)",
            "keep it (it is your theme)": "conservarlo (es tu tema)",
            "apply it (one step to undo)": "aplicarlo (u lo deshace)",
            "a new theme of yours, starting from this one": "tu propio tema, a partir de este",
            "edit its colors": "editar sus colores",
            "edit its colors in a copy of yours": "editar sus colores en tu copia",
            "delete (yours only)": "borrar (los tuyos)",

            # src/ccbar/editor/usage_view.py
            "Today": "Hoy",
            "This week": "Esta semana",
            "This month": "Este mes",
            " of {budget}": " de {budget}",
            "Days": "Días",
            "Projects": "Proyectos",
            "Models": "Modelos",
            "last {days} days · ${total}": "últimos {days} días · ${total}",
            " · ${per_day} a working day": " · ${per_day} por día laborable",
            "No spending in the last 28 days.": "Sin gastos en los últimos 28 días.",
            "No usage yet: ccbar notes what your sessions spend each time Claude Code renders the status line.":
                "Aún no hay uso: ccbar anota lo que gastan tus sesiones cada vez que Claude Code renderiza la status "
                "line.",
            "{first}-{last} of {n}": "{first}-{last} de {n}",
            "budget {budget}": "presupuesto {budget}",
            " · {pct}% of the day's budget": " · {pct}% del presupuesto del día",
            " over {days} days · {pct}% of all": " en {days} días · {pct}% del total",
            "Nothing spent that day.": "Nada gastado ese día.",
            "No split by project or model recorded for that day.":
                "No hay reparto por proyecto o modelo registrado para ese día.",
            "… {hidden} more": "… {hidden} más",
            "set the budgets": "fijar los presupuestos",
            "exports it all": "lo exporta todo",

            # src/ccbar/editor/welcome.py
            "installed: Claude Code shows it at its next refresh":
                "instalado: Claude Code lo muestra en su próximo refresco",
            "saved · i installs it in Claude Code": "guardado · i lo instala en Claude Code",
            " · now change anything: ⏎ options, a add, ? all keys":
                " · ahora cambia lo que quieras: ⏎ opciones, a añadir, ? teclas",
            ("default", "layout"): "por defecto",
            "Pick a layout": "Elige un diseño",
            "· the line above shows the one you are on": "· la línea de arriba muestra en el que estás",
            "Built-in layouts, or more from the gallery.": "Diseños incluidos, o más de la galería.",
            "Next": "Después",
            "Colors, then Claude Code.": "Los colores, luego Claude Code.",
            "Everything can be changed in the editor.": "Todo se puede cambiar en el editor.",
            "↓ more in the gallery…": "↓ más en la galería…",
            "gallery · ": "galería · ",
            "your terminal's own colors": "los colores de tu terminal",
            ("yours", "welcome"): "el tuyo",
            "Pick colors": "Elige los colores",
            "· the line above follows the one you are on": "· la línea de arriba sigue en el que estás",
            "Only the status line changes color:": "Solo la status line cambia de color:",
            "your terminal and Claude Code keep theirs.": "tu terminal y Claude Code conservan los suyos.",
            "Show it in Claude Code now, or later with i.": "Muéstralo en Claude Code ahora, o más tarde con i.",
            "Show it in Claude Code now": "Mostrarlo en Claude Code ahora",
            "Not now": "Ahora no",
            "i installs it later": "i lo instala más tarde",
            "Show it in Claude Code": "Mostrarlo en Claude Code",
            "· at its next refresh": "· en su próximo refresco",
            "Install sets the statusLine in ~/.claude/settings.json.":
                "Install pone el statusLine en ~/.claude/settings.json.",
            "The one you had is kept: ccbar uninstall puts it back.":
                "El que tenías se guarda: ccbar uninstall lo restaura.",
            "The editor: ⏎ options, a add, ? all keys.": "El editor: ⏎ opciones, a añadir, ? teclas.",
            "Everything can be changed there.": "Allí se puede cambiar todo.",
            "Welcome — three steps, then the editor": "Bienvenida — tres pasos, luego el editor",
            "… {hidden} more rows": "… {hidden} filas más",

            # src/ccbar/elements.py
            "full": "tope",
            "in {input} out {output}": "ent. {input} sal. {output}",
            ("low", "effort"): "bajo",
            ("medium", "effort"): "medio",
            ("high", "effort"): "alto",
            ("xhigh", "effort"): "alto+",
            ("max", "effort"): "máx",
            ("lo", "effort, short"): "bajo",
            ("med", "effort, short"): "med",
            ("hi", "effort, short"): "alto",
            ("xhi", "effort, short"): "alto+",
            "warm": "caliente",
            "cold": "fría",
            "cache": "caché",
            "{n} miss": "{n} fallo",
            "{n} misses": "{n} fallos",
            "+{n} folder": "+{n} carpeta",
            "+{n} folders": "+{n} carpetas",
            "{n} call": "{n} llamada",
            "{n} calls": "{n} llamadas",
            "{n} agent": "{n} agente",
            "{n} agents": "{n} agentes",
            "{n} compaction": "{n} compactación",
            "{n} compactions": "{n} compactaciones",
            "{time} ago": "hace {time}",
            "draft": "borrador",
            "in": "en",
            "Model": "Modelo",
            "Model name (Opus 5.5…)": "Nombre del modelo (Opus 5.5…)",
            "Effort": "Esfuerzo",
            "Reasoning effort (low → max)": "Nivel de esfuerzo (bajo → máx)",
            "Thinking": "Pensamiento",
            "Shown when extended thinking is on": "Se muestra cuando el pensamiento extendido está activado",
            "thinking": "pensando",
            "think": "pens.",
            "Fast mode": "Modo rápido",
            "Shown when fast mode is on": "Se muestra cuando el modo rápido está activado",
            "fast": "rápido",
            "Output style": "Estilo de salida",
            "Active output style (hidden when default)": "Estilo de salida activo (oculto si es default)",
            "Session name": "Nombre de sesión",
            "Name from /rename, else the generated title": "Nombre de /rename, si no el título generado",
            "Agent": "Agente",
            "Active agent (--agent)": "Agente activo (--agent)",
            "Vim mode": "Modo vim",
            "NORMAL / INSERT / VISUAL": "NORMAL / INSERT / VISUAL",
            "Update": "Actualización",
            "A newer ccbar exists (checked once a day)": "Hay un ccbar más nuevo (se comprueba una vez al día)",
            "Version": "Versión",
            "Claude Code version": "Versión de Claude Code",
            "Context": "Contexto",
            "Context window usage": "Uso de la ventana de contexto",
            "200k warning": "Aviso 200k",
            "Shown when the context exceeds 200k tokens": "Se muestra cuando el contexto supera 200k tokens",
            "Tokens in/out": "Tokens ent./sal.",
            "Session token totals": "Total de tokens de la sesión",
            "Prompt cache": "Caché de prompt",
            "Warm/cold, hit ratio, expiry": "Caliente/fría, hit ratio, caducidad",
            "Cost": "Costo",
            "Estimated session cost": "Costo estimado de la sesión",
            "Cost rate": "Costo por hora",
            "Session cost per hour ($/h)": "Costo de la sesión por hora ($/h)",
            "Spent": "Gastado",
            "All sessions, this project or this model: today, this week, 7 days or this month":
                "Todas las sesiones, este proyecto o este modelo: hoy, esta semana, 7 días o este mes",
            "Trend": "Tendencia",
            "Sparkline ▁▂▅▇ of context, cost rate or a quota over the session":
                "Minigráfico ▁▂▅▇ del contexto, el costo por hora o una cuota durante la sesión",
            "Duration": "Duración",
            "Session duration": "Duración de la sesión",
            "API time": "Tiempo de API",
            "Time spent waiting for the API": "Tiempo esperando a la API",
            "Lines +/-": "Líneas +/-",
            "Lines added / removed": "Líneas añadidas / quitadas",
            "Tasks": "Tareas",
            "Claude's task list: done / total, the task in progress":
                "La lista de tareas de Claude: hechas / total, la tarea en curso",
            "Activity": "Actividad",
            "The tool Claude is running: ▸ Edit render.py": "La herramienta que ejecuta Claude: ▸ Edit render.py",
            "Subagents": "Subagentes",
            "Subagents at work": "Subagentes trabajando",
            "Compactions": "Compactaciones",
            "Times the context was compacted": "Veces que se compactó el contexto",
            "Folder": "Carpeta",
            "Current folder": "Carpeta actual",
            "Git branch": "Rama git",
            "Current git branch": "Rama git actual",
            "Git status": "Estado git",
            "Changed files ●, ahead ↑ / behind ↓, stash ⚑": "Archivos cambiados ●, adelante ↑ / atrás ↓, stash ⚑",
            "Repository": "Repositorio",
            "owner/name of the origin remote": "owner/nombre del remoto origin",
            "Worktree": "Worktree",
            "Worktree of the session or the folder": "Worktree de la sesión o de la carpeta",
            "Added folders": "Carpetas añadidas",
            "Folders added with /add-dir": "Carpetas añadidas con /add-dir",
            "PR": "PR",
            "Open PR + review state (clickable)": "PR abierta + estado de la review (clicable)",
            "5-hour window usage + reset": "Uso de la ventana de 5h + reinicio",
            "Weekly usage + reset": "Uso semanal + reinicio",
            "7d": "7d",
            "Spend": "Gasto",
            "Spend vs limit (Claude apps gateway)": "Gasto frente al límite (gateway de Claude apps)",
            "spend": "gasto",
            "Battery": "Batería",
            "Battery level, ↑ when charging": "Nivel de batería, ↑ al cargar",
            "bat": "bat",
            "Processor": "Procesador",
            "Processor load (load average on Linux and macOS)": "Carga del procesador (load average en Linux y macOS)",
            "Memory": "Memoria",
            "Memory in use": "Memoria en uso",
            "mem": "mem",
            "Clock": "Reloj",
            "Current time": "Hora actual",
            ("Text", "element"): "Texto libre",
            "Any fixed text": "Cualquier texto fijo",
            "Output of a shell command (gets the JSON on stdin)":
                "Salida de un comando de shell (recibe el JSON por stdin)",
            "Python": "Python",
            "An element of your own: render() of ~/.config/ccbar/elements/NAME.py":
                "Un elemento tuyo: render() de ~/.config/ccbar/elements/NOMBRE.py",
            "Spacer": "Espaciador",
            "Blank of a given width": "Un hueco del ancho que quieras",
            "Line break": "Salto de línea",
            "Breaks the line here · alone or doubled: blank line": "Corta la línea aquí · solo o doble: línea vacía",
            "Rule": "Divisor",
            "Horizontal line ─── filling the width, optional title":
                "Línea horizontal ─── que llena el ancho, título opcional",
            "A separator you place yourself: │ ┃ · • / ❯ »…": "Un separador que colocas tú: │ ┃ · • / ❯ »…",
            "Ornament": "Adorno",
            "A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓…": "Un símbolo decorativo: ✻ ✦ ◆ ● ▸ ★ ░▒▓…",
            "Model & session": "Modelo y sesión",
            "Context & tokens": "Contexto y tokens",
            "Cost & time": "Costo y tiempo",
            "Project & git": "Proyecto y git",
            "Claude at work": "Claude trabajando",
            "Limits": "Límites",
            "This machine": "Esta máquina",
            "Text & layout": "Texto y diseño",
            "a git repository; hidden elsewhere": "un repositorio git; oculto en otro sitio",
            "a session started with --agent": "una sesión iniciada con --agent",
            "vim mode on in Claude Code": "el modo vim activado en Claude Code",
            "extended thinking on": "el pensamiento extendido activado",
            "fast mode on": "el modo rápido activado",
            "a ccbar installed by hand (not by a package manager or git)":
                "un ccbar instalado a mano (no con un gestor de paquetes ni git)",
            "a context over 200k tokens": "un contexto de más de 200k tokens",
            "a few refreshes of the session": "unos cuantos refrescos de la sesión",
            "a git repository with a remote": "un repositorio git con un remoto",
            "a git worktree (a worktree session, git worktree add)":
                "un worktree de git (sesión worktree, git worktree add)",
            "folders added with /add-dir or --add-dir": "carpetas añadidas con /add-dir o --add-dir",
            "an open pull request for the branch": "una pull request abierta para la rama",
            "a claude.ai subscription, from the first response":
                "una suscripción a claude.ai, desde la primera respuesta",
            "a gateway with a spend limit": "una gateway con límite de gasto",
            "a task list Claude wrote in the session": "una lista de tareas que Claude escribió en la sesión",
            "a tool Claude runs; hidden between two turns":
                "una herramienta que ejecuta Claude; oculto entre dos turnos",
            "subagents at work": "subagentes trabajando",
            "a compacted context": "un contexto compactado",
            "a battery": "una batería",
            "a file of yours in ~/.config/ccbar/elements (Plugin: its name)":
                "un archivo tuyo en ~/.config/ccbar/elements (Plugin: su nombre)",
            "k tokens": "k tokens",
            "lines": "líneas",
            "cannot read '{part}'": "no se puede leer «{part}»",
            "unknown field '{field}' (fields: {fields})": "campo desconocido «{field}» (campos: {fields})",
            "one = is enough in '{part}'": "basta con un = en «{part}»",
            "empty value in '{part}'": "valor vacío en «{part}»",

            # src/ccbar/formats.py
            "{option} needs a value": "{option} necesita un valor",
            "unknown option '{option}'": "opción desconocida «{option}»",
            "--format: one of {formats}": "--format: uno de {formats}",
            "{option} needs a number from 1": "{option} necesita un número desde 1",
            "the layout has {n} line": "el diseño tiene {n} línea",
            "the layout has {n} lines": "el diseño tiene {n} líneas",
            "usage: ccbar export FILE.svg [PRESET|FILE] [--theme NAME] [--width N] [--live]":
                "uso: ccbar export ARCHIVO.svg [PRESET|ARCHIVO] [--theme NOMBRE] [--width N] [--live]",
            "--width takes a number of columns, from 20 to 400": "--width toma un número de columnas, de 20 a 400",
            "picture of the status line written to {path}": "imagen de la línea de estado escrita en {path}",

            # src/ccbar/gallery.py
            "not a web address: {url}": "no es una dirección web: {url}",
            "cannot download {url}: {error}": "no se puede descargar {url}: {error}",
            "{url} is too big": "{url} es demasiado grande",
            "{url} is not text": "{url} no es texto",
            "the gallery index is not JSON": "el índice de la galería no es JSON",
            "{url} is not JSON": "{url} no es JSON",
            "ccbar preview gallery/NAME -s to look · ccbar load gallery/NAME to use":
                "ccbar preview gallery/NOMBRE -s para verlo · ccbar load gallery/NOMBRE para usarlo",
            "ccbar theme add gallery/NAME to install one": "ccbar theme add gallery/NOMBRE para instalar uno",

            # src/ccbar/helpers.py
            "d": "d",

            # src/ccbar/plugins.py
            "'{name}' is not a plugin name (letters, digits, - and _)":
                "'{name}' no es un nombre de plugin (letras, dígitos, - y _)",
            "no file {path}": "no hay archivo {path}",
            "{path} has no function render(session, options)": "{path} no tiene función render(session, options)",

            # src/ccbar/presets.py
            "A line each for the session, the context, the spend and the two quotas":
                "Una línea para cada cosa: la sesión, el contexto, el gasto y las dos cuotas",
            "Everything in a frame, the quotas under a titled rule":
                "Todo dentro de un marco, las cuotas bajo un divisor con título",
            "One calm line: model and folder, then context and the 5h quota":
                "Una sola línea tranquila: modelo y carpeta, luego contexto y la cuota 5h",
            "Titled rules split the session from the usage": "Divisores con título separan la sesión del uso",
            "no preset or file named '{ref}'": "no hay ningún preset ni archivo llamado «{ref}»",
            '{source} is not a ccbar layout (no "lines")': '{source} no es un diseño de ccbar (no tiene "lines")',
            "preset names use letters, digits, '.', '-' and '_'":
                "los nombres de preset usan letras, cifras, «.», «-» y «_»",
            "no saved preset named '{name}'": "no hay ningún preset guardado llamado «{name}»",

            # src/ccbar/project.py
            "{path} is not a JSON object": "{path} no es un objeto JSON",
            '{path}: "lines" must be a list': '{path}: "lines" debe ser una lista',
            "‹cmd: ccbar trust›": "‹cmd: ccbar trust›",
            "No {project_file} here or in a parent folder: your config applies ({config}).":
                "No hay {project_file} aquí ni en una carpeta superior: se aplica tu config ({config}).",
            "ccbar project init [PRESET] creates one": "ccbar project init [PRESET] crea uno",
            "Project config: ": "Config del proyecto: ",
            "starts from preset ": "parte del preset ",
            "its own layout ({n} line)": "su propio diseño ({n} línea)",
            "its own layout ({n} lines)": "su propio diseño ({n} líneas)",
            "settings: ": "ajustes: ",
            "trusted: they run": "aprobados: se ejecutan",
            "not trusted: shown as text (ccbar trust)": "no aprobados: se muestran como texto (ccbar trust)",
            "commands ({state}):": "comandos ({state}):",
            "{path} already exists (--force to replace it)": "{path} ya existe (--force para reemplazarlo)",
            "created": "creado",
            "ccbar edit .ccbar.json to change it; commit it to share it":
                "ccbar edit .ccbar.json para cambiarlo; haz commit para compartirlo",
            "no {project_file} here or in a parent folder": "no hay {project_file} aquí ni en una carpeta superior",
            "trusted": "aprobado",
            "a change to the file withdraws the trust": "un cambio en el archivo retira la aprobación",

            # src/ccbar/render.py
            "if": "si",

            # src/ccbar/schemes.py
            "line {n}: an inline table ends on its line": "línea {n}: una tabla en línea termina en su línea",
            "line {n}: a string is not closed": "línea {n}: una cadena no está cerrada",
            "line {n}: empty key": "línea {n}: clave vacía",
            "line {n}: '{key}' is not a table": "línea {n}: «{key}» no es una tabla",
            "line {n}: expected key = value": "línea {n}: se esperaba clave = valor",
            "line {n}: a table header ends with ]": "línea {n}: un encabezado de tabla termina con ]",
            "no scheme named '{name}' (schemes: {names})": "no hay ningún esquema llamado «{name}» (esquemas: {names})",
            "{n} schemes: pick one with --scheme NAME ({names})":
                "{n} esquemas: elige uno con --scheme NOMBRE ({names})",
            "unknown format '{format}' (formats: {formats})": "formato desconocido «{format}» (formatos: {formats})",
            "it is not text (UTF-8)": "no es texto (UTF-8)",
            "cannot tell which terminal it is for: add --format ({formats})":
                "no se sabe para qué terminal es: añade --format ({formats})",
            "not a color: {colors}": "no es un color: {colors}",
            "not a {format} color scheme: it has no {names}":
                "no es un esquema de colores de {format}: le falta {names}",

            # src/ccbar/settings.py
            "your AUR helper, e.g. yay -Syu ccbar": "tu helper de AUR, p. ej. yay -Syu ccbar",

            # src/ccbar/share.py
            'it is not a ccbar layout (no "lines")': 'no es un diseño de ccbar (no tiene "lines")',
            "it is empty": "está vacío",
            "it has Command elements: they run shell commands, which the gallery does not take":
                "tiene elementos Comando: ejecutan comandos de shell, que la galería no acepta",
            "unknown element: {type}": "elemento desconocido: {type}",
            "{element}: unknown options {unknown}": "{element}: opciones desconocidas {unknown}",
            "it is too big (over {max_kb} KB)": "es demasiado grande (más de {max_kb} KB)",
            "it does not render: {error}": "no se renderiza: {error}",
            "it shows nothing with sample data": "no muestra nada con los datos de ejemplo",
            "you have no theme named '{name}' (ccbar themes)": "no tienes ningún tema llamado «{name}» (ccbar themes)",
            "the gallery already has a theme named '{name}': pick another name":
                "la galería ya tiene un tema llamado «{name}»: elige otro nombre",
            "the gallery already has a preset named '{name}': pick another name":
                "la galería ya tiene un preset llamado «{name}»: elige otro nombre",
            "could not check the gallery's names: {error}":
                "no se pudieron comprobar los nombres de la galería: {error}",
            "the description takes one line of at most 100 characters, without < > ` [ ]":
                "la descripción ocupa una línea de 100 caracteres como máximo, sin < > ` [ ]",
            "Opened in your browser: check it and press Submit. The link, in case:":
                "Abierto en tu navegador: revísalo y pulsa Submit. El enlace, por si acaso:",
            "Everything you shared is public once you submit the issue. A maintainer then adds it to the gallery.":
                "Todo lo que compartes es público cuando envías la issue. Después, un mantenedor lo añade a la "
                "galería.",
            "It is too long for a link: paste the content of {path} into the issue's Theme field.":
                "Es demasiado largo para un enlace: pega el contenido de {path} en el campo Theme de la issue.",
            "It is too long for a link: paste the content of {path} into the issue's Layout field.":
                "Es demasiado largo para un enlace: pega el contenido de {path} en el campo Layout de la issue.",
            "-d needs a description": "-d necesita una descripción",
            "usage: ccbar share NAME [PRESET|FILE] [-d DESCRIPTION] [--print] · ccbar share --theme NAME":
                "uso: ccbar share NOMBRE [PRESET|ARCHIVO] [-d DESCRIPCIÓN] [--print] · ccbar share --theme NOMBRE",
            "this theme": "este tema",
            "this layout": "este diseño",
            "(sample data: this is how the gallery will show it)": "(datos de ejemplo: así lo mostrará la galería)",
            'add a description: -d "…"': 'añade una descripción: -d "…"',
            "One-line description: ": "Descripción en una línea: ",
            "you already have a different preset named '{name}': add --force to replace it":
                "ya tienes otro preset llamado «{name}»: añade --force para reemplazarlo",
            "this preset runs shell commands at every render:\n{listing}":
                "este preset ejecuta comandos de shell en cada renderizado:\n{listing}",
            "load it with --allow-commands if you trust them": "cárgalo con --allow-commands si confías en ellos",
            "Load it anyway? [y/N] ": "¿Cargarlo de todos modos? [s/N] ",

            # src/ccbar/stats.py
            "last {n} day": "último {n} día",
            "last {n} days": "últimos {n} días",
            "cost": "costo",
            "active": "activo",
            "total": "total",
            "activity": "actividad",
            "hours": "horas",
            "{amount} a day": "{amount} al día",
            "{n} active day": "{n} día activo",
            "{n} active days": "{n} días activos",
            "{amount} an active day": "{amount} por día activo",
            "none recorded (quotas come with a claude.ai subscription)":
                "ninguna anotada (las cuotas vienen con una suscripción a claude.ai)",
            "peak {pct} on {day}": "pico de {pct} el {day}",
            "limit reached {n} time": "límite alcanzado {n} vez",
            "limit reached {n} times": "límite alcanzado {n} veces",
            "limit never reached": "límite nunca alcanzado",
            "{n} session": "{n} sesión",
            "{n} sessions": "{n} sesiones",
            "{time} active": "{time} de actividad",
            "busiest: {start}–{end}": "hora más intensa: {start}–{end}",
            "Quotas, sessions and hours are recorded from now on.":
                "Las cuotas, sesiones y horas se anotan a partir de ahora.",
            "Quotas, sessions and hours are only recorded since {day}.":
                "Las cuotas, sesiones y horas solo se anotan desde el {day}.",
            "--days takes a number of days, from 1 to {most}": "--days toma un número de días, de 1 a {most}",
            "usage: ccbar stats [--days N] [--json] [--no-color]": "uso: ccbar stats [--days N] [--json] [--no-color]",
            "No usage recorded yet: ccbar records it from now on, each time Claude Code renders the status line. Come "
            "back after a few sessions.":
                "Aún no hay uso anotado: ccbar lo anota a partir de ahora, cada vez que Claude Code renderiza la "
                "status line. Vuelve tras unas cuantas sesiones.",

            # src/ccbar/style.py
            "Your terminal's own colors": "Los colores de tu terminal",
            "Soft pastels on a dark background (Catppuccin Mocha)":
                "Pasteles suaves sobre fondo oscuro (Catppuccin Mocha)",
            "Cool, muted arctic blues": "Azules árticos, fríos y apagados",
            "Bright, vivid colors on a dark background": "Colores vivos y brillantes sobre fondo oscuro",
            "Warm, earthy retro colors": "Colores retro, cálidos y terrosos",
            "For light terminals: dark text, light backgrounds": "Para terminales claras: texto oscuro, fondos claros",
            "a theme is a JSON object": "un tema es un objeto JSON",
            "unknown base '{base}' (bases: {themes})": "base desconocida «{base}» (bases: {themes})",
            '"colors" is not an object': '"colors" no es un objeto',
            "unknown color name '{key}'": "nombre de color desconocido «{key}»",
            "{key}: '{value}' is not a #rrggbb color": "{key}: «{value}» no es un color #rrggbb",
            "no theme named '{name}'": "no hay ningún tema llamado «{name}»",
            ("default", "color"): "estándar",
            ("black", "color"): "negro",
            ("red", "color"): "rojo",
            ("green", "color"): "verde",
            ("yellow", "color"): "amarillo",
            ("blue", "color"): "azul",
            ("magenta", "color"): "magenta",
            ("cyan", "color"): "cian",
            ("white", "color"): "blanco",
            ("gray", "color"): "gris",
            ("darkgray", "color"): "gris oscuro",
            ("orange", "color"): "naranja",
            ("gold", "color"): "dorado",
            ("lime", "color"): "lima",
            ("teal", "color"): "turquesa",
            ("sky", "color"): "celeste",
            ("navy", "color"): "marino",
            ("purple", "color"): "morado",
            ("pink", "color"): "rosa",
            ("normal", "style"): "normal",
            ("dim", "style"): "atenuado",
            ("bold", "style"): "negrita",
            ("none", "theme"): "ninguno",

            # src/ccbar/themes.py
            "yours": "tuyo",
            "ccbar theme use NAME · ccbar theme new NAME [BASE] · ccbar theme add FILE|URL [NAME]":
                "ccbar theme use NOMBRE · ccbar theme new NOMBRE [BASE] · ccbar theme add ARCHIVO|URL [NOMBRE]",
            "'{name}' is a built-in theme: pick another name": "«{name}» es un tema incluido: elige otro nombre",
            "you already have a theme named '{name}': add --force to replace it":
                "ya tienes un tema llamado «{name}»: añade --force para reemplazarlo",
            "no theme named '{base}'": "no hay ningún tema llamado «{base}»",
            "usage: ccbar theme import FILE [--name NAME] [--format FORMAT] [--scheme NAME] [--use] [--exact] "
            "[--force]":
                "uso: ccbar theme import ARCHIVO [--name NOMBRE] [--format FORMATO] [--scheme NOMBRE] [--use] "
                "[--exact] [--force]",
            "name the theme: --name NAME": "ponle nombre al tema: --name NOMBRE",
            "a light scheme": "un esquema claro",
            "a dark scheme": "un esquema oscuro",
            "theme '{name}' imported: {format}, {kind}": "tema «{name}» importado: {format}, {kind}",
            "hard to read on its background ({color}), kept as they are:":
                "difíciles de leer sobre su fondo ({color}), se quedan como están:",
            "made easier to read on its background ({color}):": "más legibles sobre su fondo ({color}):",
            "contrast {was}, {wanted} wanted": "contraste {was}, se quiere {wanted}",
            "contrast {was} → {now}": "contraste {was} → {now}",
            "--exact keeps the scheme's colors as they are": "--exact deja los colores del esquema como están",
            "use it: ccbar theme use {name}": "para usarlo: ccbar theme use {name}",
            "theme: {name}": "tema: {name}",
            "theme '{name}' created: edit {path}, then ccbar theme use {name}":
                "tema «{name}» creado: edita {path}, luego ccbar theme use {name}",
            "{src} is not JSON: {error}": "{src} no es JSON: {error}",
            "{src} is not a ccbar theme:": "{src} no es un tema de ccbar:",
            "theme '{name}' added: ccbar theme use {name}": "tema «{name}» añadido: ccbar theme use {name}",
            "no theme named '{name}' (themes: {themes})": "no hay ningún tema llamado «{name}» (temas: {themes})",
            "you have no theme named '{name}'": "no tienes ningún tema llamado «{name}»",
            "  your config still names it: its colors are your terminal's until you pick another":
                "  tu config aún lo nombra: sus colores son los de tu terminal hasta que elijas otro",
            "usage: ccbar theme [list | new NAME [BASE] | add FILE|URL|gallery/NAME [NAME] | import FILE | use NAME | "
            "delete NAME]":
                "uso: ccbar theme [list | new NOMBRE [BASE] | add ARCHIVO|URL|gallery/NOMBRE [NOMBRE] | import "
                "ARCHIVO | use NOMBRE | delete NOMBRE]",

            # src/ccbar/update.py
            "no version in the latest release": "no hay versión en la última release",
            "this ccbar was installed with {manager}: update it with {command}":
                "este ccbar se instaló con {manager}: actualízalo con {command}",
            "{folder} is a git checkout: update it with git pull":
                "{folder} es un checkout de git: actualízalo con git pull",
            "the downloaded file is not ccbar": "el archivo descargado no es ccbar",
            "the downloaded file does not compile: {error}": "el archivo descargado no compila: {error}",
            "ccbar {old} is up to date": "ccbar {old} está al día",
            "update available: {old} → {new}   (ccbar update)":
                "actualización disponible: {old} → {new}   (ccbar update)",
            "cannot write {file}: {error}": "no se puede escribir {file}: {error}",
            "ccbar {old} → {new}": "ccbar {old} → {new}",
            "What's new in {version}:": "Novedades de la {version}:",
            "Run ccbar to see what's new": "Ejecuta ccbar para ver las novedades",

            # src/ccbar/usage.py
            ("today", "short"): "hoy",
            "week": "semana",
            "month": "mes",
            "this week": "esta semana",
            "7 days": "7 días",
            "project": "proyecto",
            "budget": "presupuesto",
            "model": "modelo",
            "No spending this month.": "Sin gastos este mes.",
            "  … and {below} more": "  … y {below} más",

            # src/ccbar/watch.py
            "every {n} s · Ctrl-C to stop": "cada {n} s · Ctrl-C para parar",
            "sample data": "datos de ejemplo",
            "Claude Code has not shown ccbar yet: the dashboard fills in from its next refresh (ccbar install, then "
            "start a session).":
                "Claude Code aún no ha mostrado ccbar: el panel se llena desde su próximo refresco (ccbar install, "
                "luego inicia una sesión).",
            "{n} session active in the last 10 minutes": "{n} sesión activa en los últimos 10 minutos",
            "{n} sessions active in the last 10 minutes": "{n} sesiones activas en los últimos 10 minutos",
            "--interval takes a number of seconds, from 0.5": "--interval toma un número de segundos, desde 0.5",
            "usage: ccbar watch [--interval SECONDS] [--sample] [--once]":
                "uso: ccbar watch [--interval SEGUNDOS] [--sample] [--once]",

            # src/ccbar/whats_new.py
            "Claude at work, in the add dialog (a): Claude's task list, the tool it is running, its subagents and the "
            "compactions.":
                "Claude trabajando, en el diálogo para añadir (a): la lista de tareas de Claude, la herramienta que "
                "usa, sus subagentes y las compactaciones.",
            "The PR element can show the pull request's CI checks (CI checks, with gh), and the battery, processor "
            "and memory have elements too.":
                "El elemento PR puede mostrar los checks de CI de la pull request (Checks de CI, con gh), y la "
                "batería, el procesador y la memoria también tienen elementos.",
            "A cmd element can keep its output a while (Run again after), and the py element shows an element of "
            "yours written in Python.":
                "Un elemento cmd puede guardar su salida un rato (Volver a ejecutar tras), y el elemento py muestra "
                "un elemento tuyo escrito en Python.",
            "ccbar render --format puts the status line in tmux, waybar or polybar, and ccbar watch is a live "
            "dashboard.":
                "ccbar render --format pone la línea de estado en tmux, waybar o polybar, y ccbar watch es un panel "
                "en directo.",
            "ccbar export line.svg makes a picture of your status line, to share it.":
                "ccbar export linea.svg hace una imagen de tu línea de estado, para compartirla.",
            "ccbar theme import FILE makes a theme of your terminal's colors (Alacritty, Kitty, iTerm2, Ghostty…); i "
            "in Themes (t) does the same.":
                "ccbar theme import ARCHIVO hace un tema con los colores de tu terminal (Alacritty, Kitty, iTerm2, "
                "Ghostty…); i en Temas (t) hace lo mismo.",
            "The desktop alerts can say when a 5-hour or weekly quota is available again: Back after, in Settings (g).":
                "Las alertas de escritorio pueden avisar cuando una cuota de 5 h o semanal vuelve a estar disponible: "
                "Vuelta tras, en Ajustes (g).",
            "ccbar stats shows the last days at a glance: cost per day, quota peaks, busiest hours.":
                "ccbar stats muestra los últimos días de un vistazo: coste por día, picos de las cuotas, horas de más "
                "actividad.",
            "More of what Claude Code sends: Added folders, cache misses, the spend limit in dollars, the folder from "
            "the project, the linked git worktree.":
                "Más de lo que envía Claude Code: Carpetas añadidas, fallos de caché, el límite de gasto en dólares, "
                "la carpeta desde el proyecto, el worktree de git enlazado.",
            "The status line starts faster, and ccbar doctor --time says what a render's time is made of.":
                "La línea de estado arranca más rápido, y ccbar doctor --time dice de qué se compone el tiempo de un "
                "renderizado.",
            "The quota forecasts can follow your recent pace, so a sudden burst shows early: Pace, in a quota's "
            "options, and in Settings (g) for the alerts.":
                "Las previsiones de las cuotas pueden seguir tu ritmo reciente, para ver pronto un pico repentino: "
                "Ritmo, en las opciones de una cuota, y en Ajustes (g) para las alertas.",
            "ccbar demo --mine adds your own presets and themes to the tour, and ccbar demo --only-mine shows only "
            "yours.":
                "ccbar demo --mine añade tus propios presets y temas al recorrido, y ccbar demo --only-mine muestra "
                "solo los tuyos.",
            "On a narrow terminal, elements first take short forms that still read, such as Op5.5, hi and 25m, before "
            "anything is cut.":
                "En un terminal estrecho, los elementos toman primero formas cortas que se siguen leyendo, como "
                "Op5.5, alto y 25m, antes de cortar nada.",
            "The website's gallery shows every preset in every theme, live: ethanvertforest.fr/ccbar/gallery.html.":
                "La galería del sitio web muestra cada preset en cada tema, en vivo: "
                "ethanvertforest.fr/ccbar/gallery.html.",
            "A preview no longer runs the shell commands of a layout whose lines are in the old format (a plain "
            "list): it shows them as ‹cmd›.":
                "Una vista previa ya no ejecuta los comandos de shell de un diseño cuyas líneas usan el formato "
                "antiguo (una lista simple): los muestra como ‹cmd›.",
            "It affected ccbar preview URL, ccbar demo and the gallery in the editor; loading a layout always asked "
            "first.":
                "Afectaba a ccbar preview URL, ccbar demo y la galería del editor; cargar un diseño siempre "
                "preguntaba antes.",
            "A narrow status line no longer goes past the edge: elements get shorter, then are cut with …, and a "
            "frame stays closed.":
                "Una status line estrecha ya no se sale del borde: los elementos se acortan, luego se cortan con …, y "
                "un marco queda cerrado.",
            "The docs are in French too, in docs/fr and on the website: ethanvertforest.fr/ccbar/fr.":
                "La documentación también está en francés, en docs/fr y en el sitio web: ethanvertforest.fr/ccbar/fr.",
            "The desktop alerts also warn before a quota or the context runs out at your pace: Warn ahead, in "
            "Settings (g), says how many minutes ahead.":
                "Las alertas de escritorio también avisan antes de que una cuota o el contexto se agoten a tu ritmo: "
                "Avisar antes, en Ajustes (g), dice con cuántos minutos de antelación.",
            "ccbar restore shows what it changes, setting by setting, and ccbar restore --undo takes a restore back.":
                "ccbar restore muestra lo que cambia, ajuste por ajuste, y ccbar restore --undo deshace una "
                "restauración.",
            "ccbar backup lists the shell commands the file holds, so you can check them before you send it.":
                "ccbar backup lista los comandos de shell que contiene el archivo, para revisarlos antes de enviarlo.",
            "ccbar demo shows every preset and theme in your terminal, one after the other.":
                "ccbar demo muestra cada preset y cada tema en tu terminal, uno tras otro.",
            "ccbar has a website: the docs, the gallery and the changelog, at ethanvertforest.fr/ccbar.":
                "ccbar tiene sitio web: la documentación, la galería y el changelog, en ethanvertforest.fr/ccbar.",
            "Type a color as the editor shows it in your language (rouge, rojo, rot), and none as aucun, ninguno or "
            "keins in ccbar theme use.":
                "Escribe un color como lo muestra el editor en tu idioma (rojo, amarillo), y el tema ninguno en ccbar "
                "theme use.",
            "The commands' messages leave no English word in French, Spanish and German either.":
                "Los mensajes de los comandos tampoco dejan ya palabras en inglés.",
            "French, Spanish and German leave no English word in the status line and the editor: tokens, effort, "
            "colors, styles and the theme none.":
                "El español, el francés y el alemán ya no dejan palabras en inglés en la status line ni en el editor: "
                "tokens, esfuerzo, colores, estilos y el tema ninguno.",
            "A wrapped text no longer leaves a short word alone on its last line, as on the welcome screen.":
                "Un texto de varias líneas ya no deja una palabra corta sola en su última línea, como en la pantalla "
                "de bienvenida.",
            "Every element's name shows in your language in the editor, Prompt cache and Fast mode included.":
                "El nombre de cada elemento se ve en tu idioma en el editor, Caché de prompt y Modo rápido incluidos.",
            "This folder, in Settings (g): f gives the folder you are in a layout of its own, f again takes it away.":
                "Esta carpeta, en Ajustes (g): f da a la carpeta en la que estás su propio diseño, f otra vez lo "
                "quita.",
            "Plain ccbar in a folder that has its own layout edits that layout, and s saves it there.":
                "ccbar a secas, en una carpeta con su propio diseño, edita ese diseño, y s lo guarda allí.",
            "The gallery has six new presets and six new themes: see them in Presets (o) and Themes (t).":
                "La galería tiene seis presets y seis temas nuevos: míralos en Presets (o) y Temas (t).",
            "A row with a Spent element no longer goes past the edge of a narrow terminal.":
                "Una fila con un elemento Gastado ya no se sale del borde de un terminal estrecho.",
            "ccbar speaks Spanish and German too, next to English and French.":
                "ccbar también habla español y alemán, además de inglés y francés.",
            "The Language setting (g, under Look) picks one whatever your locale; auto follows it, as before.":
                "El ajuste Idioma (g, en Aspecto) elige uno sea cual sea tu locale; auto lo sigue, como antes.",
            "A click on w what's new in the About block of Settings opens this screen, as the key does.":
                "Un clic en w novedades del bloque Acerca de de Ajustes abre esta pantalla, como la tecla.",
            "The share dialog never cuts its link: when it does not fit, the link goes to a file and the dialog says "
            "where.":
                "El diálogo de compartir nunca corta su enlace: si no cabe, el enlace va a un archivo y el diálogo "
                "dice dónde.",
            "P in Presets and Themes proposes one of your presets, your layout or one of your themes to the gallery: "
            "a dialog checks it, then opens the GitHub issue for you.":
                "P en Presets y Temas propone a la galería uno de tus presets, tu diseño o uno de tus temas: un "
                "diálogo lo revisa y luego te abre la issue de GitHub.",
            "This screen: after an update, the editor shows what changed. w in Settings or in the key list (?) shows "
            "it again.":
                "Esta pantalla: tras una actualización, el editor muestra lo que cambió. w en Ajustes o en la lista "
                "de teclas (?) la vuelve a mostrar.",
            "ccbar completion powershell --install turns on Tab completion in PowerShell in one command; --uninstall "
            "takes it out.":
                "ccbar completion powershell --install activa el completado con Tab en PowerShell en un comando; "
                "--uninstall lo quita.",
            "ccbar update tells what the version it installed brings.":
                "ccbar update cuenta lo que trae la versión que instala.",
            "e in Themes edits a theme's colors, live on your layout: darker, lighter, or a hex code you type.":
                "e en Temas edita los colores de un tema, en vivo sobre tu diseño: más oscuro, más claro o un código "
                "hex que escribes.",
            "Tab completion in PowerShell: ccbar completion powershell, like bash, zsh and fish.":
                "Completado con Tab en PowerShell: ccbar completion powershell, como bash, zsh y fish.",
            "Home and End go to the first and last row in the add dialog and the key list too.":
                "Inicio y Fin van a la primera y la última fila también en el diálogo de añadir y en la lista de "
                "teclas.",
            "Themes, Usage and Settings are full views, like Presets: tab goes from one to the next.":
                "Temas, Uso y Ajustes son vistas completas, como Presets: tab pasa de una a la siguiente.",
            "n in Themes makes a theme of yours from any theme, d deletes one of yours, and the gallery's themes "
            "preview on your layout.":
                "n en Temas crea un tema tuyo a partir de cualquier tema, d borra uno de los tuyos, y los temas de la "
                "galería se prueban en tu diseño.",
            "g in Usage sets your budgets.": "g en Uso fija tus presupuestos.",
            "In ASCII mode ⏎ reads Enter, and in French the dates have French day names.":
                "En modo ASCII ⏎ se lee Enter, y en francés las fechas tienen nombres de días en francés.",
        }
