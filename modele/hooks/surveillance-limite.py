#!/usr/bin/env python3
"""Surveille la limite d'usage Claude (5 heures et semaine) pour s'arrêter à temps.

Branché dans settings.json par le skill configurer-claude :
  UserPromptSubmit, PostToolUse : rappelle à Claude de mesurer, puis donne la consigne selon le niveau
  StopFailure (rate_limit)      : filet de sécurité, note de reprise + notification
  statusLine (argument « barre »): terminal, affiche et enregistre les pourcentages
Mesure : outil get_usage de l'application (application) ou rate_limits de la barre d'état (terminal).
Une erreur ici ne doit jamais bloquer Claude : tout échec est silencieux.
"""
import hashlib, json, os, subprocess, sys, time
from datetime import datetime

NOMS = {"5h": "limite de 5 heures", "semaine": "limite de la semaine"}
CONFIG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # ~/.claude
ETAT = os.environ.get("LIMITE_ETAT") or os.path.join(CONFIG, "state", "limite")
SEUILS = {"5h": (80, 90), "semaine": (90, 96)}  # (attention, arrêt) en %, modifiables dans configurer-claude.json


def lire(chemin):
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


REGLAGES = lire(os.path.join(CONFIG, "configurer-claude.json"))
for _k, _v in (REGLAGES.get("seuils") or {}).items():
    if _k in SEUILS and isinstance(_v, list) and len(_v) == 2:
        SEUILS[_k] = tuple(_v)
NOTES = os.environ.get("LIMITE_NOTES") or os.path.join(REGLAGES.get("suivi") or os.path.join(CONFIG, "state"), "coupures")


def ecrire(chemin, donnees):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = "%s.%d" % (chemin, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(donnees, f)
    os.replace(tmp, chemin)


def fichier_compte():
    # l'application donne l'identifiant du compte connecté ; au terminal, un dossier par compte
    compte = os.environ.get("CLAUDE_CODE_ACCOUNT_UUID") or os.path.basename(os.environ.get("CLAUDE_CONFIG_DIR", "").rstrip("/")) or "principal"
    return os.path.join(ETAT, compte + ".json")


def reveil(quand):
    """Heure avant laquelle limite.sh n'a pas besoin de lancer ce script (0 = à chaque outil)."""
    chemin = fichier_compte()[:-5] + ".reveil"
    tmp = "%s.%d" % (chemin, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("%d\n" % quand)
    os.replace(tmp, chemin)


def fichier_session(sid):
    return os.path.join(ETAT, "sessions", hashlib.sha1(sid.encode()).hexdigest()[:16] + ".json")


def trouver_plan(x):
    """Cherche le bloc « plan » dans la réponse de l'outil, quelle que soit son enveloppe."""
    if isinstance(x, str):
        try:
            return trouver_plan(json.loads(x))
        except ValueError:
            return None
    if isinstance(x, dict):
        if isinstance(x.get("plan"), dict) and "windows" in x["plan"]:
            return x["plan"]
        x = list(x.values())
    if isinstance(x, list):
        for v in x:
            p = trouver_plan(v)
            if p:
                return p
    return None


def fenetres_du_plan(plan):
    res = {}
    for w in plan.get("windows") or []:
        nom = str(w.get("label", "")).lower()
        cle = "5h" if "5-hour" in nom else "semaine" if "week" in nom else None
        if not cle or w.get("percentUsed") is None:
            continue
        fin = 0
        if w.get("resetsAt"):
            iso = w["resetsAt"].split(".")[0].rstrip("Z") + "+0000"
            fin = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%S%z").timestamp()
        # plusieurs limites de semaine possibles (par modèle) : on garde la plus remplie
        if cle not in res or w["percentUsed"] > res[cle]["pct"]:
            res[cle] = {"pct": w["percentUsed"], "fin": fin}
    return res


def valides(mesure):
    now = time.time()
    return {k: f for k, f in (mesure.get("fenetres") or {}).items() if not f["fin"] or f["fin"] > now}


def niveau(fen):
    n = 0
    for k, f in fen.items():
        attention, arret = SEUILS[k]
        n = max(n, 2 if f["pct"] >= arret else 1 if f["pct"] >= attention else 0)
    return n


def intervalle(fen):
    """Plus on approche, plus on mesure souvent (secondes)."""
    p = max([f["pct"] for f in fen.values()] or [0])
    return 120 if p >= 80 else 300 if p >= 60 else 600


def resume(fen):
    out = []
    for k in ("5h", "semaine"):
        if k in fen:
            f = fen[k]
            q = datetime.fromtimestamp(f["fin"]).strftime("%d/%m à %H:%M") if f["fin"] else "heure inconnue"
            out.append("%s à %d %% (retour le %s)" % (NOMS[k], round(f["pct"]), q))
    return ", ".join(out)


def consigne(n, fen):
    if n == 2:
        return ("LIMITE PRESQUE ATTEINTE : %s. Applique la section « Limite d'usage » de CLAUDE.md : termine seulement le geste "
                "en cours, écris de quoi reprendre dans la fiche de suivi, donne l'heure de retour à l'utilisateur, puis arrête-toi. "
                "S'il demande de continuer quand même, continue." % resume(fen))
    return ("Limite à surveiller : %s. Préviens l'utilisateur en une ligne, ne lance pas de gros travail ni de sous-agents, "
            "avance par petites étapes et tiens la fiche de suivi à jour." % resume(fen))


def notifier(texte):
    if os.environ.get("LIMITE_ETAT"):
        return  # essais
    if sys.platform == "win32":
        ps = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $n=New-Object System.Windows.Forms.NotifyIcon; "
              "$n.Icon=[System.Drawing.SystemIcons]::Warning; $n.Visible=$true; "
              "$n.ShowBalloonTip(9000,'Limite Claude','%s','Warning'); Start-Sleep 10; $n.Dispose()" % texte.replace("'", "''"))
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    if sys.platform != "darwin":
        return
    subprocess.run(["osascript", "-e", "on run a\ndisplay notification (item 1 of a) with title \"Limite Claude\" sound name \"Glass\"\nend run",
                    texte], timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def barre(d):
    rl, fen = d.get("rate_limits") or {}, {}
    for src, cle in (("five_hour", "5h"), ("seven_day", "semaine")):
        w = rl.get(src) or {}
        if w.get("used_percentage") is not None:
            fen[cle] = {"pct": w["used_percentage"], "fin": w.get("resets_at") or 0}
    if fen:
        ecrire(fichier_compte(), {"quand": time.time(), "fenetres": fen})
    modele = (d.get("model") or {}).get("display_name", "Claude")
    print(" | ".join([modele] + (["5 h : %d %%" % round(fen["5h"]["pct"])] if "5h" in fen else [])
                     + (["semaine : %d %%" % round(fen["semaine"]["pct"])] if "semaine" in fen else [])))


def echec_limite(d):
    os.makedirs(NOTES, exist_ok=True)
    sid = d.get("session_id", "inconnue")
    fen = valides(lire(fichier_compte()))
    with open(os.path.join(NOTES, "%s-%s.md" % (datetime.now().strftime("%Y-%m-%d-%Hh%M"), sid[:8])), "w", encoding="utf-8") as f:
        f.write("# Discussion coupée par la limite\n\n- Quand : %s\n- Dossier : %s\n- Session : %s\n- Historique : %s\n- Dernière mesure : %s\n\n"
                "Pour reprendre : ouvrir une discussion neuve et écrire « on reprend ». Elle lit cette note, la fiche de suivi et, au besoin, la fin de l'historique.\n"
                % (datetime.now().strftime("%d/%m/%Y %H:%M"), d.get("cwd"), sid, d.get("transcript_path"), resume(fen) or "aucune"))
    notifier("Discussion coupée par la limite. Note de reprise enregistrée.")


def main():
    d = json.load(sys.stdin)
    if sys.argv[1:] == ["barre"]:
        return barre(d)
    ev = d.get("hook_event_name")
    if ev == "StopFailure":
        return echec_limite(d)
    if d.get("agent_id"):
        return  # sous-agent : c'est la discussion principale qui surveille
    now, sid = time.time(), d.get("session_id") or "x"
    outil = str(d.get("tool_name") or "")
    vient_de_mesurer = outil.endswith("__get_usage")
    if vient_de_mesurer:
        plan = trouver_plan(d.get("tool_response"))
        fen = fenetres_du_plan(plan) if plan else {}
        if fen:
            ecrire(fichier_compte(), {"quand": now, "fenetres": fen})
    mesure = lire(fichier_compte())
    fen = valides(mesure)
    age = now - mesure.get("quand", 0)
    fs = fichier_session(sid)
    s = lire(fs)
    message = None
    n = niveau(fen)
    fraiche = bool(fen) and age < intervalle(fen)
    if fraiche and n:
        # à chaque message de l'utilisateur, après chaque mesure, et dès que le niveau monte
        if ev == "UserPromptSubmit" or vient_de_mesurer or n > s.get("niveau", 0):
            message = consigne(n, fen)
            if n == 2 and now - s.get("notif", 0) > 1800:
                notifier("%s. Claude range le travail et s'arrête." % resume(fen))
                s["notif"] = now
        s["niveau"] = n
    elif fraiche:
        s["niveau"] = 0
    elif not vient_de_mesurer and os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("claude-desktop") \
            and now - s.get("rappel", 0) > intervalle(fen):
        # l'outil de mesure n'existe que dans l'application
        message = ("Surveillance de la limite d'usage : appelle mcp__ccd_session_mgmt__get_usage avec ton prochain appel d'outil "
                   "(à charger par ToolSearch si besoin), sans en parler si tout va bien. Pour une simple réponse sans outil, ignore ce rappel.")
        s["rappel"] = now
    ecrire(fs, s)
    reveil(0 if fraiche and n else mesure["quand"] + intervalle(fen) if fraiche else now + 60)
    if message:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": ev, "additionalContext": message}}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
