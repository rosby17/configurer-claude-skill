#!/usr/bin/env python3
"""Installe les briques de configurer-claude sans rien effacer de ce qui existe.

  installer.py --regles FICHIER --suivi DOSSIER [--simulation]
  options : --sans-suivi  --sans-limite  --sans-protections
  installer.py --retirer [--simulation]

Dossier de Claude : $CLAUDE_CONFIG_DIR, sinon ~/.claude. Bibliothèque standard seulement, aucun accès au réseau.
"""
import argparse, json, os, shutil, sys
from datetime import datetime

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELE = os.path.join(ICI, "modele")
CLAUDE = os.path.abspath(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude"))
DEBUT, FIN = "<!-- configurer-claude : début -->", "<!-- configurer-claude : fin -->"
FICHIERS_HOOKS = ("limite.sh", "surveillance-limite.py")
MESURE = "mcp__ccd_session_mgmt__get_usage"
# Règles « deny » : ce que Claude n'a pas le droit de lire ou de lancer
PROTECTIONS = [
    "Read(**/.env)", "Read(**/.env.local)", "Read(**/.env.production)",
    "Read(~/.ssh/**)", "Read(~/.aws/**)", "Read(~/.config/gcloud/**)",
    "Bash(sudo *)", "Bash(rm -rf /*)", "Bash(rm -rf ~*)", "Bash(git push --force*)",
]
simulation = False
DATE = datetime.now().strftime("%Y-%m-%d-%Hh%Mm%S")


def dire(texte):
    print(("[simulation] " if simulation else "") + texte)


def arret(texte):
    sys.exit("Arrêt, rien n'a été modifié : " + texte)


def texte_de(chemin):
    if not os.path.exists(chemin):
        return ""
    with open(chemin, encoding="utf-8") as f:
        return f.read()


def ecrire(chemin, texte):
    """Écrit seulement si le contenu change, après une copie datée. Suit les liens symboliques."""
    chemin = os.path.realpath(chemin)
    if os.path.exists(chemin):
        if texte_de(chemin) == texte:
            return dire("inchangé : " + chemin)
        dire("copie de sécurité : %s.avant-%s" % (chemin, DATE))
        if not simulation:
            shutil.copy2(chemin, "%s.avant-%s" % (chemin, DATE))
    dire("écrit : " + chemin)
    if simulation:
        return
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(texte)
    if os.path.exists(chemin):
        shutil.copymode(chemin, tmp)
    os.replace(tmp, chemin)


def lire_json(chemin):
    t = texte_de(chemin)
    if not t.strip():
        return {}
    try:
        d = json.loads(t)
    except ValueError as e:
        arret("%s n'est pas un JSON valide (%s)." % (chemin, e))
    if not isinstance(d, dict):
        arret("%s ne contient pas un objet JSON." % chemin)
    return d


def en_json(d):
    return json.dumps(d, indent=2, ensure_ascii=False) + "\n"


def sans_bloc(t):
    if t.count(DEBUT) != t.count(FIN) or t.count(DEBUT) > 1:
        arret("les repères de configurer-claude sont abîmés dans CLAUDE.md, à corriger à la main.")
    if DEBUT not in t:
        return t
    i, j = t.index(DEBUT), t.index(FIN)
    if j < i:
        arret("les repères de configurer-claude sont inversés dans CLAUDE.md.")
    avant, apres = t[:i].rstrip("\n"), t[j + len(FIN):].strip("\n")
    reste = "\n\n".join(x for x in (avant, apres) if x)
    return reste + "\n" if reste else ""


def commande(argument=""):
    defaut = os.path.abspath(os.path.expanduser("~/.claude"))
    base = "$HOME/.claude" if CLAUDE == defaut else CLAUDE.replace("\\", "/")
    return ('"%s/hooks/limite.sh" %s' % (base, argument)).strip()


def est_a_nous(c):
    return isinstance(c, dict) and "/hooks/limite.sh" in str(c.get("command", ""))


def retirer_hooks(s):
    hooks = s.get("hooks")
    if isinstance(hooks, dict):
        for ev in list(hooks):
            groupes = []
            for g in hooks[ev]:
                restants = [h for h in g.get("hooks", []) if not est_a_nous(h)]
                if restants or not g.get("hooks"):
                    groupes.append(dict(g, hooks=restants))
            if groupes:
                hooks[ev] = groupes
            else:
                del hooks[ev]
        if not hooks:
            del s["hooks"]
    if est_a_nous(s.get("statusLine")):
        del s["statusLine"]


def ajouter_hooks(s):
    retirer_hooks(s)
    hooks = s.setdefault("hooks", {})

    def brancher(ev, argument, matcher=None):
        g = {"hooks": [{"type": "command", "command": commande(argument), "timeout": 15}]}
        if matcher:
            g = dict(matcher=matcher, **g)
        hooks.setdefault(ev, []).append(g)

    brancher("UserPromptSubmit", "toujours")
    brancher("PostToolUse", "toujours", MESURE)
    brancher("PostToolUse", "", "^(?!%s$).*$" % MESURE)
    brancher("StopFailure", "toujours", "rate_limit")
    if s.get("statusLine"):
        dire("barre d'état personnelle gardée : au terminal, la limite ne sera pas mesurée")
    else:
        s["statusLine"] = {"type": "command", "command": commande("barre")}


def main():
    global simulation
    p = argparse.ArgumentParser(description="Installe un environnement Claude, brique par brique.")
    p.add_argument("--regles")
    p.add_argument("--suivi")
    for o in ("sans-suivi", "sans-limite", "sans-protections", "simulation", "retirer"):
        p.add_argument("--" + o, action="store_true")
    a = p.parse_args()
    simulation = a.simulation

    f_regles, f_settings = os.path.join(CLAUDE, "CLAUDE.md"), os.path.join(CLAUDE, "settings.json")
    f_etat = os.path.join(CLAUDE, "configurer-claude.json")
    # tout est lu et vérifié avant la première écriture
    s, etat, regles = lire_json(f_settings), lire_json(f_etat), texte_de(f_regles)
    base = sans_bloc(regles)
    perm = s.get("permissions", {})
    if not isinstance(perm, dict) or not isinstance(perm.get("deny", []), list) or not isinstance(s.get("hooks", {}), dict):
        arret("la forme de settings.json est inattendue (permissions ou hooks).")

    if a.retirer:
        if DEBUT in regles:
            ecrire(f_regles, base)
        retirer_hooks(s)
        notres = etat.get("protections") or []
        if notres and "deny" in perm:
            perm["deny"] = [r for r in perm["deny"] if r not in notres]
            if not perm["deny"]:
                del perm["deny"]
            if not perm:
                s.pop("permissions", None)
        if os.path.exists(f_settings):
            ecrire(f_settings, en_json(s))
        for f in [os.path.join(CLAUDE, "hooks", n) for n in FICHIERS_HOOKS] + [f_etat]:
            if os.path.exists(f):
                dire("retiré : " + f)
                if not simulation:
                    os.remove(f)
        return dire("terminé. Le suivi des projets et les copies de sécurité sont gardés.")

    suivi = os.path.abspath(os.path.expanduser(a.suivi or etat.get("suivi") or "~/Documents/claude-suivi")).replace("\\", "/")
    if a.regles:
        bloc = texte_de(os.path.expanduser(a.regles)).strip()
        if not bloc:
            arret("le fichier de règles est vide ou introuvable : " + a.regles)
        if DEBUT in bloc or FIN in bloc:
            arret("le fichier de règles contient déjà nos repères.")
        bloc = "%s\n%s\n%s\n" % (DEBUT, bloc.replace("{{SUIVI}}", suivi), FIN)
        ecrire(f_regles, (base.rstrip("\n") + "\n\n" if base.strip() else "") + bloc)
    if not a.sans_suivi:
        etat["suivi"] = suivi
        for nom in ("INDEX.md", "MODELE-FICHE.md"):
            c = os.path.join(suivi, nom)
            if os.path.exists(c):
                dire("déjà là, gardé : " + c)
            else:
                ecrire(c, texte_de(os.path.join(MODELE, nom)))
        if not simulation:
            os.makedirs(os.path.join(suivi, "projets"), exist_ok=True)
    if not a.sans_limite:
        etat.setdefault("seuils", {"5h": [80, 90], "semaine": [90, 96]})
        for n in FICHIERS_HOOKS:
            c = os.path.join(CLAUDE, "hooks", n)
            ecrire(c, texte_de(os.path.join(MODELE, "hooks", n)))
            if not simulation:
                os.chmod(c, 0o755)
        ajouter_hooks(s)
    if not a.sans_protections:
        deny = s.setdefault("permissions", {}).setdefault("deny", [])
        nouvelles = [r for r in PROTECTIONS if r not in deny]
        deny.extend(nouvelles)
        etat["protections"] = (etat.get("protections") or []) + nouvelles
        dire("protections ajoutées : %d" % len(nouvelles))
    if not (a.sans_limite and a.sans_protections):
        ecrire(f_settings, en_json(s))
    ecrire(f_etat, en_json(etat))
    dire("terminé. Ouvrir une session neuve pour que tout soit pris en compte.")


if __name__ == "__main__":
    main()
