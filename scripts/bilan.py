#!/usr/bin/env python3
"""Bilan en lecture seule de la configuration Claude. N'affiche jamais la valeur d'un secret, n'écrit rien."""
import glob, json, os, re

CLAUDE = os.path.abspath(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude"))
SECRET = re.compile(r"sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|xox[abp]-[\w-]{10,}|AKIA[0-9A-Z]{16}"
                    r"|AIza[\w-]{30,}|sbp_[a-f0-9]{20,}|PRIVATE KEY-----|Bearer\s+(?!\$)[\w|./+=-]{16,}"
                    r"|(?:api[_-]?key|token|secret|password)[\"']?\s*[:=]\s*[\"']?(?![\"'$<{])[\w|./+=-]{16,}", re.I)
LARGES = ("Bash", "Bash(*)", "Bash(sudo *)", "Bash(rm *)", "Bash(curl *)", "Bash(ssh *)")
points = {"A CORRIGER": 0, "A REGARDER": 0, "OK": 0}


def note(niveau, texte):
    points[niveau] += 1
    print("%-10s  %s" % (niveau, texte))


def lire(chemin):
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def objet(x):
    return x if isinstance(x, dict) else {}


def charger(chemin):
    t = lire(chemin)
    if t is None or not t.strip():
        return {}
    try:
        return objet(json.loads(t))
    except ValueError:
        note("A CORRIGER", "%s n'est pas un JSON valide" % chemin)
        return {}


def secrets(chemin, t):
    lignes = [str(i) for i, l in enumerate(t.splitlines(), 1) if SECRET.search(l)]
    if lignes:
        note("A CORRIGER", "secret possible dans %s, ligne(s) %s" % (chemin, ", ".join(lignes[:8])))
    return bool(lignes)


def regles_generales():
    chemin = os.path.join(CLAUDE, "CLAUDE.md")
    t = lire(chemin)
    if not t or not t.strip():
        return note("A REGARDER", "pas de règles générales (CLAUDE.md)")
    n = len(t.splitlines())
    note("A REGARDER" if n > 200 else "OK", "CLAUDE.md : %d lignes%s" % (n, ", viser moins de 200" if n > 200 else ""))
    secrets(chemin, t)


def reglages(nom):
    chemin = os.path.join(CLAUDE, nom)
    t = lire(chemin)
    if t is None:
        return
    s = charger(chemin)
    if not secrets(chemin, t):
        note("OK", "%s : aucun secret reconnu" % nom)
    p = objet(s.get("permissions"))
    if p.get("defaultMode") == "bypassPermissions":
        note("A CORRIGER", "%s : Claude agit sans presque rien demander (bypassPermissions)" % nom)
    larges = [r for r in p.get("allow") or [] if r in LARGES]
    if larges:
        note("A CORRIGER", "%s : permissions trop larges : %s" % (nom, ", ".join(larges)))
    if nom != "settings.json":
        return
    if any(str(r).startswith("Read(") for r in p.get("deny") or []):
        note("OK", "fichiers sensibles protégés par une règle deny")
    else:
        note("A REGARDER", "aucune règle deny pour les fichiers sensibles")
    if "/hooks/limite.sh" in json.dumps(s.get("hooks", {})):
        note("OK", "surveillance de la limite branchée")
    else:
        note("A REGARDER", "surveillance de la limite absente")


def serveurs_mcp():
    # avec CLAUDE_CONFIG_DIR, .claude.json est dans ce dossier ; sinon il est à côté de ~/.claude
    chemin = os.path.join(CLAUDE, ".claude.json") if os.environ.get("CLAUDE_CONFIG_DIR") else os.path.expanduser("~/.claude.json")
    tout = charger(chemin)
    serveurs = dict(objet(tout.get("mcpServers")))
    for projet in objet(tout.get("projects")).values():
        serveurs.update(objet(objet(projet).get("mcpServers")))
    for nom, m in sorted(serveurs.items()):
        m = objet(m)
        args = [str(x) for x in m.get("args") or []]
        if os.path.basename(str(m.get("command", ""))) in ("npx", "bunx", "uvx"):
            paquet = next((x for x in args if not x.startswith("-")), "")
            if not re.search(r"(?<!^)(@|==)\d", paquet):
                note("A REGARDER", "serveur MCP « %s » : version non fixée, son code peut changer sans prévenir" % nom)
        if SECRET.search(json.dumps([m.get("env"), m.get("headers"), args])):
            note("A REGARDER", "serveur MCP « %s » : clé écrite dans sa configuration, ne pas partager ce fichier" % nom)


def skills():
    dossier = os.path.join(CLAUDE, "skills")
    noms = sorted(os.listdir(dossier)) if os.path.isdir(dossier) else []
    noms = [n for n in noms if not n.startswith(".") and n != "synced"
            and (os.path.isdir(os.path.join(dossier, n)) or os.path.islink(os.path.join(dossier, n)))]
    casses = [n for n in noms if not os.path.isfile(os.path.join(dossier, n, "SKILL.md"))]
    if casses:
        note("A CORRIGER", "skills sans SKILL.md ou lien cassé : " + ", ".join(casses))
    note("OK", "%d skill(s) personnel(s)" % (len(noms) - len(casses)))


print("Dossier de Claude : %s\n" % CLAUDE)
regles_generales()
reglages("settings.json")
reglages("settings.local.json")
serveurs_mcp()
skills()
for m in sorted(glob.glob(os.path.join(CLAUDE, "projects", "*", "memory", "*.md"))):
    secrets(m, lire(m) or "")
print("\n%d à corriger, %d à regarder, %d bons." % (points["A CORRIGER"], points["A REGARDER"], points["OK"]))
