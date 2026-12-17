"""Where ccbar keeps its files, and where Claude Code keeps its settings."""

import os


REPO = "Tataneeeeeeeeeee/ccbar"

HOME = os.path.expanduser("~")
WINDOWS = os.name == "nt"
# A fixed path (not XDG_CONFIG_HOME): the editor and Claude Code must read the same file.
CONF_DIR = os.environ.get("CCBAR_HOME") or os.path.join(HOME, ".config", "ccbar")
CONF_PATH = os.path.join(CONF_DIR, "config.json")
LAST_INPUT = os.path.join(CONF_DIR, "last-input.json")
LAST_COLUMNS = os.path.join(CONF_DIR, "last-columns")  # Claude Code's terminal width at the last render
PRESETS_DIR = os.path.join(CONF_DIR, "presets")
TRUST_PATH = os.path.join(CONF_DIR, "trusted.json")  # project files allowed to run commands: path -> sha256
HISTORY = os.path.join(CONF_DIR, "history.json")  # cost per day, last cost and trend points per session
THEMES_DIR = os.path.join(CONF_DIR, "themes")  # your own themes, NAME.json
PLUGINS_DIR = os.path.join(CONF_DIR, "elements")  # your own elements in Python, NAME.py (the py element)
UPDATE_CHECK = os.path.join(CONF_DIR, "update-check.json")  # the update element's last check: when, what it found
CMD_CACHE = os.path.join(CONF_DIR, "commands.json")  # what the cmd elements with a delay (every) printed, and when
SYSTEM_CACHE = os.path.join(CONF_DIR, "system.json")  # what a command said of the battery or memory (macOS), cpu times
PR_CHECKS = os.path.join(CONF_DIR, "pr-checks.json")  # the CI checks of the pull requests shown, and when they were read
TRANSCRIPTS = os.path.join(CONF_DIR, "transcripts.json")  # how far each session's transcript was read, what it said
GIT_BRANCHES = os.path.join(CONF_DIR, "git-branches.json")  # the branch of each folder, while its HEAD file is unchanged
STATE_PATH = os.path.join(CONF_DIR, "state.json")  # what the editor remembers: the last version whose news you saw
BACKUPS_DIR = os.path.join(CONF_DIR, "backups")  # what ccbar restore replaced, to undo it (ccbar restore --undo)
PROJECT_FILE = ".ccbar.json"
SETTINGS = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(HOME, ".claude"), "settings.json")
SELF = os.path.realpath(__file__)
if __name__.endswith(".paths"):  # src/ccbar/ imported as a package, in development: this copy is its folder, which
    SELF = os.path.dirname(SELF)  # python3 runs (__main__.py) and next to which the launcher can import it
