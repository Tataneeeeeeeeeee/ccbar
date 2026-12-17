"""The command line: main() and its dispatch."""

import sys

from . import USAGE, __version__
from .alerts import cmd_reset_wait
from .backup import cmd_backup, cmd_restore
from .commands import (cmd_delete, cmd_export, cmd_install, cmd_load, cmd_modules, cmd_presets, cmd_preview, cmd_render,
    cmd_save, cmd_uninstall)
from .checks import cmd_check_pr
from .completion import cmd_complete, cmd_completion
from .demo import cmd_demo
from .doctor import cmd_doctor
from .formats import cmd_render_format
from .gallery import cmd_gallery
from .i18n import _
from .paths import CONF_PATH, WINDOWS
from .project import cmd_project, cmd_trust
from .render import Uncolored, no_color
from .share import cmd_share
from .stats import cmd_stats
from .themes import cmd_theme, cmd_themes
from .update import cmd_check_update, cmd_update, move_to_launcher
from .usage import cmd_usage
from .watch import cmd_watch
from .whats_new import cmd_whats_new
from .editor.editor import cmd_edit, cmd_editor


def main():
    if WINDOWS:  # the console and pipes default to the ANSI code page there: █, ✻ and ● need UTF-8
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, ValueError):
                pass
    if no_color():
        sys.stdout = Uncolored(sys.stdout)
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    if cmd == "render" and len(args) > 1:  # for another bar: ccbar render --format tmux
        try:
            cmd_render_format(args[1:])
        except ValueError as e:
            print(f"ccbar: {e}", file=sys.stderr)
            sys.exit(1)
    elif cmd == "render":
        try:
            cmd_render()
        except Exception as e:  # never break the status line
            print(f"ccbar: {e}")
        if __name__ == "__main__":  # run as a script, not through the launcher or a package's command
            sys.stdout.flush()
            move_to_launcher()
    elif cmd in ("preview", "presets", "save", "load", "delete", "export", "update", "gallery", "project", "trust",
                 "edit", "doctor", "usage", "stats", "share", "theme", "themes", "backup", "restore", "check-update",
                 "complete", "completion", "whats-new", "demo", "reset-wait", "check-pr", "watch"):
        commands = {"preview": cmd_preview, "save": cmd_save, "load": cmd_load, "delete": cmd_delete,
                    "export": cmd_export, "update": cmd_update, "presets": lambda _args: cmd_presets(),
                    "gallery": lambda _args: cmd_gallery(), "project": cmd_project, "trust": cmd_trust,
                    "edit": cmd_edit, "doctor": cmd_doctor, "usage": cmd_usage, "stats": cmd_stats,
                    "share": cmd_share, "theme": cmd_theme, "themes": cmd_themes, "backup": cmd_backup,
                    "restore": cmd_restore, "check-update": cmd_check_update, "complete": cmd_complete,
                    "completion": cmd_completion, "whats-new": cmd_whats_new, "demo": cmd_demo,
                    "reset-wait": cmd_reset_wait, "check-pr": cmd_check_pr, "watch": cmd_watch}
        try:
            commands[cmd](args[1:])
        except ValueError as e:
            print(f"ccbar: {e}", file=sys.stderr)
            sys.exit(1)
    elif cmd == "install":
        cmd_install()
    elif cmd == "uninstall":
        cmd_uninstall()
    elif cmd == "modules":
        cmd_modules()
    elif cmd == "path":
        print(CONF_PATH)
    elif cmd in ("-V", "--version", "version"):
        print(f"ccbar {__version__}")
    elif cmd in ("-h", "--help", "help"):
        print(USAGE)
    elif cmd == "":
        cmd_editor()
    else:
        print("ccbar: " + _("unknown command '{cmd}'", cmd=cmd) + f"\n{USAGE}", file=sys.stderr)  # the usage: English
        sys.exit(1)
