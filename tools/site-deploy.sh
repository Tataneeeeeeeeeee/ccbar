#!/bin/sh
# Upload the built site (python3 tools/site.py --build DIR) by SFTP with lftp, into the ccbar folder of the server.
#
#   tools/site-deploy.sh DIR
#
# Reads everything from the environment, so nothing secret is on a command line:
#   SFTP_HOST, SFTP_USER          the server and the account
#   SFTP_KEY or SFTP_PASSWORD     a private SSH key (preferred when both are set), or the password
#   SFTP_DIR                      the site's folder on the server; its last part must be ccbar (www/ccbar)
#   SFTP_PORT                     optional, 22 by default
#   SFTP_KNOWN_HOSTS              the server's host key line(s), as ssh-keyscan prints them; without it the key
#                                 is fetched with ssh-keyscan, which trusts whatever answers this time
#
# The upload is a mirror: files the site no longer has are deleted, but only inside SFTP_DIR, which
# tools/site.py --deploy-dir checks first (nothing runs unless its last part is exactly ccbar).
set -eu

src=${1:?usage: tools/site-deploy.sh DIR}
here=$(cd "$(dirname "$0")" && pwd)

fail() { echo "::error::$1" >&2; exit 1; }

[ -f "$src/index.html" ] && [ -f "$src/assets/site.css" ] || fail "$src is not a built site: python3 tools/site.py --build $src"
[ -n "${SFTP_HOST:-}" ] || fail "the secret SFTP_HOST is not set"
[ -n "${SFTP_USER:-}" ] || fail "the secret SFTP_USER is not set"
[ -n "${SFTP_KEY:-}" ] || [ -n "${SFTP_PASSWORD:-}" ] || fail "set the secret SFTP_KEY (an SSH private key) or SFTP_PASSWORD"
dir=$(python3 "$here/site.py" --deploy-dir "${SFTP_DIR:-}") || fail "refusing to upload: see the error above"
port=${SFTP_PORT:-22}
case "$port" in ''|*[!0-9]*) fail "SFTP_PORT must be a number" ;; esac
case "$SFTP_HOST" in *[!A-Za-z0-9.:-]*) fail "SFTP_HOST must be a host name or an address, nothing else" ;; esac
case "$SFTP_USER" in *[!A-Za-z0-9._@-]*) fail "SFTP_USER holds a character this script does not pass on" ;; esac

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
umask 077

if [ -n "${SFTP_KNOWN_HOSTS:-}" ]; then
  printf '%s\n' "$SFTP_KNOWN_HOSTS" > "$work/known_hosts"
else
  echo "::warning::SFTP_KNOWN_HOSTS is not set: trusting the host key ssh-keyscan gets now. Set it to the line(s) of ssh-keyscan -p PORT HOST, checked once, so a server that is not yours is refused."
  ssh-keyscan -p "$port" -T 20 "$SFTP_HOST" > "$work/known_hosts" 2>/dev/null || true
  [ -s "$work/known_hosts" ] || fail "ssh-keyscan got no host key from the server"
fi

ssh="ssh -a -x -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$work/known_hosts -o ConnectTimeout=20"
if [ -n "${SFTP_KEY:-}" ]; then
  printf '%s\n' "$SFTP_KEY" > "$work/key"
  chmod 600 "$work/key"
  ssh="$ssh -o IdentitiesOnly=yes -o PasswordAuthentication=no -i $work/key"
  login="-u $SFTP_USER,"   # an empty password: lftp then never asks for one
else
  ssh="$ssh -o PubkeyAuthentication=no"
  login="-u $SFTP_USER --env-password"
  LFTP_PASSWORD=$SFTP_PASSWORD
  export LFTP_PASSWORD   # lftp --env-password reads it from here, not from its command line
fi

# The commands go through a file: nothing of them shows in the process list. $dir is checked above (letters,
# digits, . _ - / only), and mirror only ever deletes inside it.
cat > "$work/commands" <<EOF
set cmd:fail-exit yes
set net:max-retries 2
set net:timeout 30
set sftp:auto-confirm no
set sftp:connect-program "$ssh"
open $login -p $port sftp://$SFTP_HOST
mkdir -p -f "$dir"
mirror --reverse --delete --no-perms --parallel=4 --verbose=1 "$src" "$dir"
bye
EOF

echo "uploading $(find "$src" -type f | wc -l | tr -d ' ') files to the site's ccbar folder"
lftp -f "$work/commands"
echo "done"
