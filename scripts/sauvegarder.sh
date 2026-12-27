#!/usr/bin/env bash
# Copie les réglages Claude dans un dépôt Git local, sans les fichiers où gitleaks soupçonne un secret.
#   sauvegarder.sh DOSSIER             copie et commit local
#   sauvegarder.sh DOSSIER --envoyer   puis envoi, seulement si le dépôt GitHub « origin » est privé
set -euo pipefail
[ $# -ge 1 ] || { echo "Usage : sauvegarder.sh DOSSIER [--envoyer]"; exit 2; }
arret(){ echo "Arrêt : $*" >&2; exit 1; }
for o in git gitleaks rsync python3; do command -v "$o" >/dev/null || arret "outil absent : $o"; done
CLAUDE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
[ -d "$CLAUDE" ] || arret "dossier introuvable : $CLAUDE"
mkdir -p "$1"; D="$(cd "$1" && pwd -P)"; CLAUDE="$(cd "$CLAUDE" && pwd -P)"
case "$D/" in "$CLAUDE"/*) arret "choisir un dossier en dehors de $CLAUDE";; esac
if [ ! -e "$D/.git" ]; then
  [ -z "$(ls -A "$D")" ] || arret "$D n'est pas vide et n'est pas un dépôt Git"
  git -C "$D" init -q; touch "$D/.sauvegarde-claude"
fi
[ -f "$D/.sauvegarde-claude" ] || arret "$D est un dépôt Git qui n'a pas été créé par ce script"
C="$D/contenu"; mkdir -p "$C"

copie(){ # copie SOURCE CIBLE [options rsync]
  local s="$1" c="$C/$2"; shift 2; [ -d "$s" ] || return 0; mkdir -p "$c"
  rsync -a --delete --exclude .git --exclude node_modules --exclude __pycache__ --exclude .venv --exclude .DS_Store \
    --exclude '.env*' --exclude '*.pem' --exclude '*.key' --max-size=5m "$@" "$s/" "$c/"; }
for f in CLAUDE.md settings.json keybindings.json configurer-claude.json; do
  if [ -f "$CLAUDE/$f" ]; then cp "$CLAUDE/$f" "$C/$f"; else rm -f "$C/$f"; fi
done
for d in hooks agents commands rules; do copie "$CLAUDE/$d" "$d"; done
copie "$CLAUDE/skills" skills --copy-links
copie "$CLAUDE/projects" memoires --prune-empty-dirs --include '/*/' --include '/*/memory/***' --exclude '*'
SUIVI="$(python3 -c 'import json,sys
try: print(json.load(open(sys.argv[1],encoding="utf-8")).get("suivi",""))
except Exception: pass' "$CLAUDE/configurer-claude.json")"
[ -z "$SUIVI" ] || copie "$SUIVI" suivi

RAPPORT="$(mktemp)"; trap 'rm -f "$RAPPORT"' EXIT
verifier(){ # 0 : rien trouvé, 1 : secrets possibles
  local r=0
  gitleaks dir "$C" --no-banner --redact -f json -r "$RAPPORT" >/dev/null 2>&1 || r=$?
  [ $r -le 1 ] || arret "gitleaks n'a pas pu vérifier"
  return $r; }
if ! verifier; then
  python3 - "$RAPPORT" "$C" <<'P'
import json, os, sys
c = os.path.realpath(sys.argv[2]) + os.sep
for f in sorted({os.path.realpath(x["File"]) for x in json.load(open(sys.argv[1], encoding="utf-8"))}):
    if f.startswith(c) and os.path.isfile(f):
        os.remove(f)
        print("écarté (secret possible) :", f[len(c):])
P
  verifier || arret "un secret est encore présent, rien n'est enregistré"
fi
cd "$D"; git add -A
if git diff --cached --quiet; then echo "Rien de nouveau."
else git commit -qm "Sauvegarde du $(date '+%d/%m/%Y %H:%M')"; echo "Sauvegarde enregistrée dans $D"; fi
[ "${2:-}" = --envoyer ] || exit 0
command -v gh >/dev/null || arret "gh est nécessaire pour vérifier que le dépôt est privé"
URL="$(git remote get-url --push origin 2>/dev/null)" || arret "aucun dépôt distant « origin »"
[ "$(gh repo view "$URL" --json visibility --jq .visibility 2>/dev/null)" = PRIVATE ] || arret "le dépôt distant n'est pas confirmé comme privé, rien n'est envoyé"
git push -q -u origin HEAD; echo "Envoyé vers le dépôt privé."
