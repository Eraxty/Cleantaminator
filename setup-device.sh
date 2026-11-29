#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
read -r -p 'Purifier local IPv4 address: ' purifier_ip
if [[ ! "$purifier_ip" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then echo 'Enter an IPv4 address.' >&2; exit 1; fi
IFS=. read -r a b c d <<< "$purifier_ip"
for octet in "$a" "$b" "$c" "$d"; do
  if (( 10#$octet > 255 )); then echo 'Invalid IPv4 address.' >&2; exit 1; fi
done
read -r -s -p '32-character device token: ' purifier_token
echo
if [[ ! "$purifier_token" =~ ^[[:xdigit:]]{32}$ ]]; then unset purifier_token; echo 'Token must be 32 hexadecimal characters.' >&2; exit 1; fi
umask 077
mkdir -p secrets
tmp=$(mktemp secrets/device.env.XXXXXX)
printf 'PURIFIER_HOST=%s\nPURIFIER_TOKEN=%s\n' "$purifier_ip" "$purifier_token" > "$tmp"
chmod 600 "$tmp"
mv -f "$tmp" secrets/device.env
unset purifier_token
echo 'Saved credentials to secrets/device.env (mode 600). No connection was made.'
