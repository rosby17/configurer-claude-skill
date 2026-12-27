# Sauvegarder ses réglages

`scripts/sauvegarder.sh` copie les règles, réglages, hooks, agents, commandes, skills, mémoires et le suivi dans un dépôt Git local. Il faut `git` et `gitleaks` (sur Mac : `brew install gitleaks`), sous Mac ou Linux.

```bash
bash "$SKILL/scripts/sauvegarder.sh" ~/Documents/ma-config-claude
```

Les conversations ne sont pas copiées. Tout fichier où `gitleaks` soupçonne un secret est écarté et son nom affiché. Aucun outil ne voit tout : relire la première sauvegarde avec la personne.

## En ligne, si elle le veut
Créer un dépôt **privé** vide, l'ajouter comme `origin`, puis relancer avec `--envoyer`. Le script demande à GitHub si le dépôt est bien privé (il faut `gh` connecté) et refuse d'envoyer dans le cas contraire.

Ce dépôt ne se partage pas : même sans mot de passe, il contient des projets, des habitudes et des noms. Pour aider quelqu'un, lui donner ce skill.

## Nouvelle machine
Installer Claude Code et se connecter, cloner le dépôt, puis demander à Claude de remettre les fichiers en place en montrant chaque différence. Les chemins peuvent changer d'une machine à l'autre. Les clés des serveurs MCP se remettent à la main.
