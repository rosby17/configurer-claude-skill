#!/usr/bin/env python3
"""Essaie l'installation et la surveillance dans un dossier jetable. Ne touche pas à la vraie configuration."""
import glob, json, os, subprocess, sys, tempfile, time

ICI = os.path.dirname(os.path.abspath(__file__))
echecs = 0


def verifier(nom, ok, detail=""):
    global echecs
    echecs += not ok
    print("%-5s %s%s" % ("OK" if ok else "ECHEC", nom, "" if ok else " : " + str(detail)[:300]))


with tempfile.TemporaryDirectory() as maison:
    c, suivi = os.path.join(maison, ".claude"), os.path.join(maison, "mon suivi")
    os.makedirs(c)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "LIMITE"))}
    env.update(HOME=maison, USERPROFILE=maison, CLAUDE_CODE_ENTRYPOINT="claude-desktop", PYTHONUTF8="1")
    chemins = {n: os.path.join(c, n) for n in ("CLAUDE.md", "settings.json")}

    def lire(n):
        with open(chemins[n], encoding="utf-8") as f:
            return f.read()

    def poser(n, texte):
        with open(chemins[n], "w", encoding="utf-8") as f:
            f.write(texte)

    def lancer(*args):
        return subprocess.run([sys.executable, os.path.join(ICI, args[0])] + list(args[1:]), env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")

    def hook(d, *args):
        return subprocess.run(["sh", os.path.join(c, "hooks", "limite.sh")] + list(args), input=json.dumps(d), env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8").stdout

    depart = {"model": "sonnet", "permissions": {"allow": ["Bash(ls *)"], "deny": ["Bash(sudo *)"]},
              "hooks": {"PostToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "echo moi"}]}]}}
    regles = "# À moi\nNe pas toucher.\n"
    poser("settings.json", json.dumps(depart))
    poser("CLAUDE.md", regles)

    # Installation
    options = ["installer.py", "--regles", os.path.join(ICI, "..", "modele", "CLAUDE.md"), "--suivi", suivi]
    r = lancer(*(options + ["--simulation"]))
    verifier("simulation sans écriture", r.returncode == 0 and os.listdir(maison) == [".claude"] and len(os.listdir(c)) == 2, r.stderr)
    r = lancer(*options)
    s = json.loads(lire("settings.json"))
    verifier("installation", r.returncode == 0, r.stderr)
    verifier("règles existantes gardées", lire("CLAUDE.md").startswith(regles.strip()) and "{{SUIVI}}" not in lire("CLAUDE.md"))
    verifier("réglages existants gardés", s["model"] == "sonnet" and "echo moi" in json.dumps(s) and s["permissions"]["allow"] == ["Bash(ls *)"])
    verifier("suivi créé", os.path.isfile(os.path.join(suivi, "INDEX.md")) and os.path.isdir(os.path.join(suivi, "projets")))
    avant = lire("settings.json"), lire("CLAUDE.md")
    lancer(*options)
    verifier("deuxième installation sans doublon", avant == (lire("settings.json"), lire("CLAUDE.md")))

    # Surveillance de la limite (LIMITE_ETAT coupe les notifications pendant les essais)
    env["LIMITE_ETAT"] = os.path.join(maison, "etat")
    fin = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() + 7200))

    def mesure(cinq_heures, semaine):
        plan = {"plan": {"windows": [{"label": "5-hour limit", "percentUsed": cinq_heures, "resetsAt": fin},
                                     {"label": "Weekly", "percentUsed": semaine, "resetsAt": fin}]}}
        return hook({"hook_event_name": "PostToolUse", "session_id": "a", "tool_name": "mcp__ccd_session_mgmt__get_usage",
                     "tool_response": [{"type": "text", "text": json.dumps(plan)}]}, "toujours")

    def message():
        return hook({"hook_event_name": "UserPromptSubmit", "session_id": "a"}, "toujours")

    verifier("rappel de mesurer", "get_usage" in message())
    verifier("13 % : silence", mesure(13, 30) == "" and hook({"hook_event_name": "PostToolUse", "session_id": "a", "tool_name": "Bash"}) == "")
    verifier("82 % : attention", "Limite à surveiller" in mesure(82, 30))
    verifier("91 % : arrêt", "PRESQUE ATTEINTE" in mesure(91, 30) and "PRESQUE ATTEINTE" in message())
    verifier("semaine à 97 % : arrêt", "PRESQUE ATTEINTE" in mesure(5, 97))
    b = hook({"rate_limits": {"five_hour": {"used_percentage": 42.3, "resets_at": time.time() + 3600}}}, "barre")
    verifier("barre du terminal", "5 h : 42 %" in b, b)
    hook({"hook_event_name": "StopFailure", "session_id": "a", "cwd": "/x"}, "toujours")
    verifier("note après une coupure", len(glob.glob(os.path.join(suivi, "coupures", "*.md"))) == 1)

    # Bilan
    r = lancer("bilan.py")
    verifier("bilan", r.returncode == 0 and "surveillance de la limite branchée" in r.stdout, r.stderr or r.stdout)
    faux = "sk-" + "a1B2" * 8  # fausse clé
    propre = lire("settings.json")
    s = json.loads(propre)
    s["permissions"]["allow"].append("Bash(curl -H 'Authorization: Bearer %s')" % faux)
    poser("settings.json", json.dumps(s))
    r = lancer("bilan.py")
    verifier("secret signalé mais jamais affiché", "secret possible" in r.stdout and faux not in r.stdout)
    poser("settings.json", propre)

    # Retrait
    r = lancer("installer.py", "--retirer")
    verifier("retrait : retour à l'état de départ", json.loads(lire("settings.json")) == depart and lire("CLAUDE.md") == regles, r.stderr or lire("settings.json"))
    verifier("retrait : suivi gardé", os.path.isfile(os.path.join(suivi, "INDEX.md")))
    poser("settings.json", "{cassé")
    r = lancer(*options)
    verifier("réglages illisibles : rien n'est touché", r.returncode != 0 and lire("settings.json") == "{cassé" and lire("CLAUDE.md") == regles)

print("\n%s" % ("Tout est bon." if not echecs else "%d échec(s)." % echecs))
sys.exit(1 if echecs else 0)
