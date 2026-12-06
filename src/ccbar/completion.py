"""Shell completion: ccbar complete and ccbar completion SHELL."""

import sys

from .i18n import _
from .presets import list_presets, saved_presets
from .style import all_themes, custom_themes


# The shells' scripts are small: at each Tab they ask `ccbar complete WORD...` (the words before the one being
# typed) and offer what it prints. FILES in its output means: file names too, which the shell completes itself.

FILES = "@files"
THEME_OPT = ["--theme"]
COMPLETE = {  # command: (its options, what its arguments are)
    "render": ([], None), "install": ([], None), "uninstall": ([], None), "presets": ([], None),
    "gallery": ([], None), "themes": ([], None), "doctor": ([], None), "modules": ([], None), "path": ([], None),
    "preview": (["-s", "--sample", "-w", "--watch"] + THEME_OPT, "layouts"),
    "load": (["--force", "--allow-commands"], "layouts"),
    "save": ([], "saved"), "delete": ([], "saved"), "export": ([], "files"),
    "share": (["--print"] + THEME_OPT, "presets"),
    "theme": (["--force"], "theme"), "project": ([], "project"),
    "trust": ([], "files"), "edit": ([], "files"),
    "usage": (["--projects", "--models", "--csv"], None),
    "backup": (["--history", "--force"], "files"), "restore": (["--yes", "--allow-commands"], "files"),
    "update": (["--check", "--ref", "--force"], None),
    "completion": ([], "shells"),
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
    if rest and rest[-1] == "--ref":
        return []
    options, kind = COMPLETE[cmd]
    args = [w for w in rest if not w.startswith("-")]
    if kind == "theme":
        if not args:
            kind = "subcommands"
            names = ["new", "add", "use", "delete"]
        else:
            names = custom_themes() if args[0] == "delete" else ([FILES, "gallery/"] if args[0] == "add" else all_themes())
            if args[0] == "new" and len(args) > 2 or args[0] in ("use", "delete", "add") and len(args) > 1:
                names = []
        return options + names
    if kind == "project":
        return ["init"] if not args else ([n for n, _k in list_presets()] if args == ["init"] else [])
    if kind == "shells":
        return [] if args else ["bash", "zsh", "fish", "powershell"]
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
    "powershell": r"""# ccbar completion for PowerShell (5.1 and 7+): add this line to your $PROFILE
#   ccbar completion powershell | Out-String | Invoke-Expression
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


def cmd_completion(args):
    shell = {"pwsh": "powershell"}.get(args[0], args[0]) if len(args) == 1 else None
    if shell not in COMPLETION_SCRIPTS:
        raise ValueError(_("usage: ccbar completion bash|zsh|fish|powershell",
                           "usage : ccbar completion bash|zsh|fish|powershell"))
    sys.stdout.write(COMPLETION_SCRIPTS[shell])
