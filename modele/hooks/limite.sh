#!/bin/sh
# Porte d'entrée de la surveillance (Mac, Linux, Windows avec Git Bash). Ne démarre Python que si c'est utile.
#   limite.sh            après chaque outil : rien tant que la mesure est récente et que tout va bien
#   limite.sh toujours   à chaque message, après une mesure, après une coupure
#   limite.sh barre      barre d'état du terminal
ici="$(cd "$(dirname "$0")" && pwd)"
d="${LIMITE_ETAT:-$ici/../state/limite}"
if [ $# -eq 0 ]; then
  c="${CLAUDE_CODE_ACCOUNT_UUID:-}"
  [ -n "$c" ] || { c="${CLAUDE_CONFIG_DIR:-principal}"; c="${c%/}"; c="${c##*/}"; }
  q=0; [ -r "$d/$c.reveil" ] && read -r q < "$d/$c.reveil"
  [ "$(date +%s)" -lt "${q:-0}" ] 2>/dev/null && exit 0
fi
[ "$1" = toujours ] && shift
s="$ici/surveillance-limite.py"
export PYTHONUTF8=1
# Sous Windows, « python3 » peut n'être qu'un raccourci vers le Store : on essaie avant de choisir
for p in python3 python py; do "$p" -c 0 >/dev/null 2>&1 && exec "$p" "$s" "$@"; done
exit 0
