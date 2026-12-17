"""Shell completion: ccbar complete and ccbar completion SHELL."""

import os
import sys

from .i18n import _
from .paths import HOME, WINDOWS
from .formats import BAR_FORMATS
from .presets import list_presets, saved_presets
from .schemes import FORMATS
from .style import all_themes, custom_themes


# The shells' scripts are small: at each Tab they ask `ccbar complete WORD...` (the words before the one being
# typed) and offer what it prints. FILES in its output means: file names too, which the shell completes itself.

FILES = "@files"
THEME_OPT = ["--theme"]
IMPORT_OPTIONS = ["--name", "--format", "--scheme", "--use", "--exact", "--force"]
COMPLETE = {  # command: (its options, what its arguments are)
    "render": (["--format", "--preset", "--line", "--width", "--join", "-s", "--sample"], None),
    "watch": (["--interval", "--once", "-s", "--sample"], None),
    "install": ([], None), "uninstall": ([], None), "presets": ([], None),
    "gallery": ([], None), "themes": ([], None), "doctor": (["--time"], None), "modules": ([], None), "path": ([], None),
    "preview": (["-s", "--sample", "-w", "--watch"] + THEME_OPT, "layouts"),
    "load": (["--force", "--allow-commands"], "layouts"),
    "save": ([], "saved"), "delete": ([], "saved"), "export": (THEME_OPT + ["--width", "--live"], "files"),
    "share": (["--print"] + THEME_OPT, "presets"),
    "theme": (["--force"], "theme"), "project": ([], "project"),
    "trust": ([], "files"), "edit": ([], "files"),
    "usage": (["--projects", "--models", "--csv"], None),
    "stats": (["--days", "--json", "--no-color"], None),
    "backup": (["--history", "--force"], "files"), "restore": (["--yes", "--allow-commands", "--undo"], "files"),
    "update": (["--check", "--ref", "--force"], None),
    "completion": ([], "shells"),
    "demo": (["--presets", "--themes", "--delay", "--loop", "--no-gallery", "--mine", "--only-mine"], None),
}


def completions(words):
    """What can come after `ccbar WORD...`: commands, options, names; FILES for file names."""
    if not words:
        return sorted(COMPLETE)
    cmd, rest = words[0], words[1:]
    if cmd not in COMPLETE:
        return []
    if rest and rest[-1] == "--theme":
        return all_themes()
    if rest and rest[-1] in ("--ref", "--delay", "--name", "--scheme", "--days", "--line", "--width", "--join",
                             "--interval"):
        return []
    if cmd == "render" and rest and rest[-1] == "--format":
        return list(BAR_FORMATS)
    if cmd == "render" and rest and rest[-1] == "--preset":
        return [n for n, _k in list_presets()]
    if cmd == "theme" and rest and rest[-1] == "--format":
        return list(FORMATS)
    options, kind = COMPLETE[cmd]
    args = [w for w in rest if not w.startswith("-") or w == "-"]
    if kind == "theme":
        if not args:
            kind = "subcommands"
            names = ["new", "add", "import", "use", "delete"]
        elif args[0] == "import":  # one file, then options (the values of --name, --format, --scheme are not files)
            given = [w for i, w in enumerate(rest) if not w.startswith("-") or w == "-"
                     if i == 0 or rest[i - 1] not in ("--name", "--format", "--scheme")]
            return IMPORT_OPTIONS + ([FILES] if len(given) < 2 else [])
        else:
            names = custom_themes() if args[0] == "delete" else ([FILES, "gallery/"] if args[0] == "add" else all_themes())
            if args[0] == "new" and len(args) > 2 or args[0] in ("use", "delete", "add") and len(args) > 1:
                names = []
        return options + names
    if kind == "project":
        return ["init"] if not args else ([n for n, _k in list_presets()] if args == ["init"] else [])
    if kind == "shells":
        if not args:
            return ["bash", "zsh", "fish", "powershell"]
        given = [w for w in rest if w.startswith("-")]
        return list(PROFILE_OPTIONS) if args in (["powershell"], ["pwsh"]) and not given else []
    if args and kind not in ("layouts",) or len(args) > 1:
        return options
    names = {"layouts": lambda: [n for n, _k in list_presets()] + ["gallery/", FILES],
             "presets": lambda: [n for n, _k in list_presets()],
             "saved": saved_presets, "files": lambda: [FILES]}.get(kind, list)()
    return options + names


def cmd_complete(args):
    try:
        print("\n".join(completions(list(args))))
    except Exception:  # a Tab never shows an error
        pass


COMPLETION_SCRIPTS = {
    "bash": r"""# ccbar completion for bash: ccbar completion bash > ~/.local/share/bash-completion/completions/ccbar
_ccbar() {
    local cur=${COMP_WORDS[COMP_CWORD]} items
    items=$(ccbar complete "${COMP_WORDS[@]:1:COMP_CWORD-1}" 2>/dev/null)
    local IFS=$'\n'  # only now: bash 3.2 joins the slice above into one word when IFS is changed
    COMPREPLY=($(compgen -W "${items//@files/}" -- "$cur"))
    if [[ $items == *@files* ]]; then
        COMPREPLY+=($(compgen -f -- "$cur"))
    fi
    [[ ${COMPREPLY[0]} == */ ]] && compopt -o nospace 2>/dev/null
    return 0
}
complete -o filenames -F _ccbar ccbar
""",
    "zsh": r"""#compdef ccbar
# ccbar completion for zsh: eval "$(ccbar completion zsh)" in ~/.zshrc (after compinit)
_ccbar() {
    local -a items
    items=("${(@f)$(ccbar complete "${(@)words[2,CURRENT-1]}" 2>/dev/null)}")
    if (( ${items[(I)@files]} )); then
        items=("${(@)items:#@files}")
        _files
    fi
    items=("${(@)items:#}")
    compadd -S '' -- ${(M)items:#*/}
    compadd -- ${items:#*/}
}
if [ "$funcstack[1]" = "_ccbar" ]; then
    _ccbar "$@"
else
    compdef _ccbar ccbar
fi
""",
    "fish": r"""# ccbar completion for fish: ccbar completion fish > ~/.config/fish/completions/ccbar.fish
function __ccbar_complete
    ccbar complete (commandline -opc)[2..-1] 2>/dev/null
end
complete -c ccbar -f -a '(__ccbar_complete | string match -v @files)'
complete -c ccbar -F -n '__ccbar_complete | string match -q @files'
""",
    "powershell": r"""# ccbar completion for PowerShell (5.1 and 7+): ccbar completion powershell --install, or add this line to
# your $PROFILE:  ccbar completion powershell | Out-String | Invoke-Expression
Register-ArgumentCompleter -Native -CommandName ccbar, ccbar.exe -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)
    $words = @()  # the words before the one being typed, unquoted
    $elements = $commandAst.CommandElements
    for ($i = 1; $i -lt $elements.Count -and $elements[$i].Extent.EndOffset -lt $cursorPosition; $i++) {
        if ($elements[$i] -is [System.Management.Automation.Language.StringConstantExpressionAst]) {
            $words += $elements[$i].Value
        } else {
            $words += $elements[$i].Extent.Text
        }
    }
    $word = "$wordToComplete" -replace '^[''"]|[''"]$', ''
    $quote = { param($s) if ($s -match '[\s''"`$&|;,(){}<>@#]') { "'" + ($s -replace "'", "''") + "'" } else { $s } }
    $items = @(& ccbar complete @words 2>$null)
    foreach ($item in $items) {
        if ($item -and $item -ne '@files' -and $item.StartsWith($word, [StringComparison]::OrdinalIgnoreCase)) {
            # a container (gallery/) gets no space after it, so that the name can follow
            $type = if ($item.StartsWith('-')) { 'ParameterName' } elseif ($item.EndsWith('/')) { 'ProviderContainer' } else { 'ParameterValue' }
            [System.Management.Automation.CompletionResult]::new((& $quote $item), $item, $type, $item)
        }
    }
    if ($items -contains '@files') {
        $cut = $word.LastIndexOfAny([char[]]'/\') + 1
        $dir = $word.Substring(0, $cut)
        $leaf = $word.Substring($cut)
        $base = if ($dir) { $dir } else { '.' }
        Get-ChildItem -LiteralPath $base -Force:($leaf.StartsWith('.')) -ErrorAction SilentlyContinue |
            Where-Object { $_.Name.StartsWith($leaf, [StringComparison]::OrdinalIgnoreCase) } |
            ForEach-Object {
                $path = $dir + $_.Name
                $type = 'ProviderItem'
                if ($_.PSIsContainer) { $path += [IO.Path]::DirectorySeparatorChar; $type = 'ProviderContainer' }
                [System.Management.Automation.CompletionResult]::new((& $quote $path), $_.Name, $type, $path)
            }
    }
}
""",
}


# `ccbar completion powershell --install` writes this block into the PowerShell profile(s): the markers let
# --uninstall and `ccbar uninstall` find it again, and Get-Command keeps a session quiet once ccbar is gone.
PROFILE_OPTIONS = ("--install", "--uninstall")
PROFILE_BEGIN = "# >>> ccbar completion >>>"
PROFILE_END = "# <<< ccbar completion <<<"
PROFILE_BLOCK = [
    PROFILE_BEGIN,
    "# Tab completion for ccbar: ccbar completion powershell --uninstall removes this block",
    "if (Get-Command ccbar -ErrorAction SilentlyContinue) { ccbar completion powershell | Out-String | Invoke-Expression }",
    PROFILE_END,
]
# What PowerShell is asked: its profile (base64, so that any name survives the console's code page) and its policy.
# Its own security module, by path: Windows PowerShell 5.1 started from PowerShell 7 finds 7's first, and fails.
PROFILE_QUERY = ("[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($PROFILE.CurrentUserAllHosts))\n"
                 "try {\n"
                 "  Import-Module (Join-Path (Join-Path $PSHOME Modules) Microsoft.PowerShell.Security) -ErrorAction Stop\n"
                 "  [string](Get-ExecutionPolicy)\n"
                 "} catch { '' }\n")
POWERSHELL_NAMES = {"pwsh": "PowerShell", "powershell": "Windows PowerShell"}


class Profile:
    def __init__(self, path, shell, policy=""):
        self.path, self.shell, self.policy = path, shell, policy


def ask_powershell(exe):
    """(profile path, execution policy) as this PowerShell sees them, or None when it does not answer."""
    import base64
    import subprocess
    encoded = base64.b64encode(PROFILE_QUERY.encode("utf-16-le")).decode()
    env = dict(os.environ)
    if exe == "powershell":  # nor 7's module folders for 5.1
        env.pop("PSModulePath", None)
    try:
        r = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded], capture_output=True,
                           text=True, timeout=60, env=env)
        lines = r.stdout.split()
        path = base64.b64decode(lines[0], validate=True).decode("utf-8") if lines else ""
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return (path, lines[1] if len(lines) > 1 else "") if os.path.isabs(path) else None


def powershell_profiles():
    """The profiles (CurrentUserAllHosts) of the PowerShells here: PowerShell 7, and Windows PowerShell 5.1 on Windows,
    which keep theirs in different folders. A PowerShell that is gone, but whose folder is there, gets its usual path."""
    import shutil
    override = os.environ.get("CCBAR_TEST_POWERSHELL_PROFILES")  # for the tests only: never the real profile
    if override:
        return [Profile(p, "PowerShell") for p in override.split(os.pathsep) if p]
    found, documents = [], None
    for exe in ("pwsh", "powershell") if WINDOWS else ("pwsh",):
        answer = ask_powershell(exe) if shutil.which(exe) else None
        if answer:
            found.append(Profile(answer[0], POWERSHELL_NAMES[exe], answer[1]))
            documents = os.path.dirname(os.path.dirname(answer[0]))  # OneDrive may have moved Documents
    names = [p.shell for p in found]
    if WINDOWS:
        documents = documents or os.path.join(HOME, "Documents")
        usual = [("PowerShell", os.path.join(documents, "PowerShell")),
                 ("Windows PowerShell", os.path.join(documents, "WindowsPowerShell"))]
    else:
        usual = [("PowerShell", os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config"),
                                             "powershell"))]
    found += [Profile(os.path.join(folder, "profile.ps1"), shell) for shell, folder in usual
              if shell not in names and os.path.isdir(folder)]
    seen, out = set(), []
    for p in found:
        key = os.path.normcase(os.path.abspath(p.path))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def _encoding(data):
    """How a profile is written, to add to it in kind: (codec, BOM length). Without a BOM, UTF-8 or the ANSI code page
    of Windows PowerShell 5.1: the block is ASCII, which both write the same way."""
    if data.startswith(b"\xff\xfe"):
        return "utf-16-le", 2
    if data.startswith(b"\xfe\xff"):
        return "utf-16-be", 2
    return "utf-8", 3 if data.startswith(b"\xef\xbb\xbf") else 0


def _block_span(data, codec):
    """Where the block is in the file (its end includes the line break after it), or None."""
    begin, end = PROFILE_BEGIN.encode(codec), PROFILE_END.encode(codec)
    start = data.find(begin)
    stop = data.find(end, start + 1) if start >= 0 else -1
    if stop < 0:
        return None
    stop += len(end)
    for newline in ("\r\n", "\n"):
        if data.startswith(newline.encode(codec), stop):
            return start, stop + len(newline.encode(codec))
    return start, stop


def _read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return b""


def _write(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def _own_line(text):
    """A line of the user's own that already loads the completion (the one the docs give), outside the block."""
    for line in text.splitlines():
        line = line.strip().lower()
        if not line.startswith("#") and ("ccbar completion powershell" in line or "ccbar completion pwsh" in line):
            return True
    return False


def add_to_profile(path):
    """Write the block into a profile: 'added', 'updated', 'present' (nothing to do) or 'own' (a line of the user's
    loads it already). The rest of the file and its encoding stay as they are."""
    data = _read(path)
    codec, bom = _encoding(data)
    span = _block_span(data, codec)
    newline = "\r\n" if "\r\n".encode(codec) in data or (not data and WINDOWS) else "\n"
    block = newline.join(PROFILE_BLOCK).encode(codec) + newline.encode(codec)
    if span:
        if data[span[0]:span[1]].replace(b"\r", b"") == block.replace(b"\r", b""):
            return "present"
        _write(path, data[:span[0]] + block + data[span[1]:])
        return "updated"
    if _own_line(data[bom:].decode(codec, "replace")):
        return "own"
    if data[bom:] and not data.endswith(newline[-1].encode(codec)):
        block = newline.encode(codec) + block
    _write(path, data + block)
    return "added"


def remove_from_profile(path):
    """Take the block out of a profile; True when it was there."""
    data = _read(path)
    span = _block_span(data, _encoding(data)[0])
    if not span:
        return False
    _write(path, data[:span[0]] + data[span[1]:])
    return True


def no_powershell():
    return ValueError(_("no PowerShell found (pwsh, or powershell on Windows). Or add this line to your PowerShell "
                        "profile by hand: ccbar completion powershell | Out-String | Invoke-Expression"))


def install_powershell_completion():
    profiles = powershell_profiles()
    if not profiles:
        raise no_powershell()
    changed = False
    for p in profiles:
        try:
            state = add_to_profile(p.path)
        except OSError as e:
            raise ValueError(f"{p.path}: {e.strerror or e}")
        changed = changed or state in ("added", "updated")
        print({"added": "✓ " + _("PowerShell completion added to"),
               "updated": "✓ " + _("PowerShell completion updated in"),
               "present": "✓ " + _("PowerShell completion already in"),
               "own": "✓ " + _("a line of yours loads the completion already in")}[state]
              + f" {p.path} ({p.shell})")
    if changed:
        print("  " + _("Open a new PowerShell session to use it."))
    if any(p.policy in ("Restricted", "AllSigned") for p in profiles):
        print("  " + _("Your execution policy keeps PowerShell from running your profile; this allows it:")
              + " Set-ExecutionPolicy -Scope CurrentUser RemoteSigned")


def uninstall_powershell_completion(quiet=False):
    """Take the block out of every profile that has it; with quiet, say nothing when there is none (ccbar uninstall)."""
    profiles = powershell_profiles()
    if not profiles and not quiet:
        raise no_powershell()
    try:
        removed = [p for p in profiles if remove_from_profile(p.path)]
    except OSError as e:
        raise ValueError(f"{e.filename}: {e.strerror or e}")
    for p in removed:
        print("✓ " + _("PowerShell completion removed from") + f" {p.path}")
    if not removed and not quiet:
        print(_("The PowerShell completion is not in your profile."))
    return removed


def cmd_completion(args):
    options = [a for a in args if a.startswith("-")]
    names = [a for a in args if not a.startswith("-")]
    shell = {"pwsh": "powershell"}.get(names[0], names[0]) if len(names) == 1 else None
    if shell not in COMPLETION_SCRIPTS or len(options) > 1 or options and (
            options[0] not in PROFILE_OPTIONS or shell != "powershell"):
        raise ValueError(_("usage: ccbar completion bash|zsh|fish|powershell (powershell --install|--uninstall)"))
    if options == ["--install"]:
        install_powershell_completion()
    elif options == ["--uninstall"]:
        uninstall_powershell_completion()
    else:
        sys.stdout.write(COMPLETION_SCRIPTS[shell])
