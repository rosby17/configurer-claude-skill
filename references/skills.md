# Créer ses skills

Un skill est un dossier avec un fichier `SKILL.md`. Claude voit sa description en permanence et ne lit le reste que quand le sujet arrive.

En créer un quand la même marche à suivre a été expliquée trois fois. Le meilleur moment est juste après une session réussie : « transforme ce qu'on vient de faire en skill ».

```
~/.claude/skills/<nom>/
  SKILL.md        quand l'utiliser, étapes, contrôles
  references/     détails, lus au besoin
  scripts/        ce qui doit être exact à chaque fois
```

```markdown
---
name: compte-rendu
description: Transforme des notes de réunion en compte rendu d'une page. À utiliser quand on dit « compte rendu », « résume la réunion » ou qu'on donne des notes brutes.
---

1. Relever les décisions, les tâches, les responsables et les dates.
2. Signaler ce qui manque au lieu de l'inventer.
3. Rendre une page : décisions, tâches, points ouverts.
```

- La description décide de tout : y mettre les mots que la personne emploie vraiment.
- Un skill qui envoie, publie ou supprime : ajouter `disable-model-invocation: true`, il ne part alors que sur demande avec `/nom`.
- Essayer dans une session neuve, avec une phrase naturelle, sans nommer le skill.
- Avant de partager un skill, chercher les noms, adresses, chemins personnels et clés.
