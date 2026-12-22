#!/usr/bin/env bash
# Run on the release owner's trusted computer. Do not run with shell tracing or share the keystore.
set +x
set -euo pipefail
umask 077
repo=bufferclick/1989
if [[ $# != 2 || ( $1 != --new && $1 != --existing ) || ! -t 0 ]]; then
  echo 'Usage in a private terminal: bash setup-manager-signing.sh --new /private/backup/manager.p12'
  echo 'Or: --existing /private/backup/manager.p12 (PKCS12; alias manager; same key/store password).'; exit 2
fi
for tool in gh keytool python3; do command -v "$tool" >/dev/null; done
names=$(gh api "repos/$repo/actions/secrets?per_page=100" --paginate --jq '.secrets[].name')
for key in ANDROID_KEYSTORE_BASE64 ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_ALIAS ANDROID_KEY_PASSWORD ANDROID_MANAGER_SIGNING; do
  if grep -Fqx "$key" <<<"$names"; then echo 'Signing configuration already exists. Not replacing or rotating a key.' >&2; exit 1; fi
done
file=$(realpath -m -- "$2"); [[ -d "$(dirname -- "$file")" && ! -L "$2" ]] || { echo 'Use an existing, private backup directory.'; exit 1; }
root=$(git rev-parse --show-toplevel 2>/dev/null || true)
if [[ -n "$root" && "$file" == "$root"/* ]]; then echo 'Keep the signing backup outside the repository.'; exit 1; fi
if [[ $1 == --new ]]; then [[ ! -e "$file" ]] || { echo 'Refusing to overwrite a keystore.'; exit 1; }; else [[ -f "$file" ]] || exit 1; fi
read -r -s -p 'Keystore password (keep this with your private backup, never in chat): ' KS_PASSWORD; printf '\n'
[[ ${#KS_PASSWORD} -ge 12 ]] || { echo 'Use a password of at least 12 characters.'; exit 1; }; export KS_PASSWORD
if [[ $1 == --new ]]; then
  read -r -s -p 'Confirm password: ' confirmation; printf '\n'; [[ "$KS_PASSWORD" == "$confirmation" ]]; unset confirmation
  keytool -genkeypair -noprompt -storetype PKCS12 -keystore "$file" -storepass:env KS_PASSWORD -keypass:env KS_PASSWORD -alias manager -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=1989 Manager by Buffer'
fi
LC_ALL=C keytool -J-Duser.language=en -list -v -keystore "$file" -storepass:env KS_PASSWORD -alias manager | grep -F 'Entry type: PrivateKeyEntry' >/dev/null
# One encrypted Actions secret; never leave a half-configured group or print private key material.
python3 - "$file" <<'PY' | gh secret set ANDROID_MANAGER_SIGNING --repo "$repo"
import base64,json,os,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes(); assert 0<len(b)<32*1024
print(json.dumps(dict(store=base64.b64encode(b).decode(),password=os.environ['KS_PASSWORD'],alias='manager')))
PY
unset KS_PASSWORD
printf 'Signing secret configured. Keep the encrypted keystore and password in your own secure backups. Next: request the stable manager build.\n'
