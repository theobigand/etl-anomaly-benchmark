#!/usr/bin/env bash
# Encrypted copy of one evidence directory, verified without unpacking or reading its content.
# Usage: sealed_backup.sh ROOT DIRECTORY EXISTING_DESTINATION
# gpg asks for the passphrase (twice when writing, again when reading back). It is never an
# argument, a file or a log line. Nothing existing is overwritten or deleted.
# SEALED_GPG_OPTS exists for the test only.
set -euo pipefail
umask 077
[ $# -eq 3 ] || { grep '^# ' "$0" >&2; exit 2; }
root=$1 name=$2 dest=$3
[ -d "$root/$name" ] && [ -d "$dest" ] || { echo "missing source or destination" >&2; exit 2; }
stem="$dest/$(echo "$name" | tr / _)-$(date -u +%Y-%m-%dT%H%M%SZ).tar.zst.gpg"
[ ! -e "$stem.part000" ] && [ ! -e "$stem.sha256" ] || { echo "refusing to overwrite" >&2; exit 2; }
# shellcheck disable=SC2086
gpg_() { gpg --quiet --no-symkey-cache ${SEALED_GPG_OPTS:-} "$@"; }
hash_() { shasum -a 256 | cut -d' ' -f1; }
clear=$(mktemp)
trap 'rm -f "$clear"' EXIT
export COPYFILE_DISABLE=1
tar -C "$root" -cf - "$name" | zstd -q -3 -T0 | tee >(hash_ >"$clear") |
  gpg_ --symmetric --cipher-algo AES256 --compress-algo none -o - |
  split -b 2000m -d -a 3 - "$stem.part"
while [ ! -s "$clear" ]; do sleep 1; done
back=$(cat "$stem".part* | gpg_ --decrypt | hash_)
[ "$back" = "$(cat "$clear")" ] || { echo "VERIFICATION FAILED: keep the older archives" >&2; exit 1; }
echo "$back  plaintext tar.zst stream of $name" >"$stem.sha256"
echo "VERIFIED $stem ($(ls "$stem".part* | wc -l | tr -d ' ') parts)"
