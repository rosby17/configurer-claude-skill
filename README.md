# configurer-claude

Un skill pour Claude Code qui vous aide à construire votre propre environnement et à apprendre à vous en servir. Claude vous pose quelques questions, vous montre ce qu'il propose, puis installe seulement ce que vous acceptez.

## Ce qu'il met en place

- **Vos règles générales** : votre façon de travailler, le ton des réponses, ce que Claude ne doit jamais faire sans votre accord.
- **Un suivi entre les sessions** : une fiche par projet. Vous ouvrez une session neuve, vous dites « on reprend », et Claude sait où vous en étiez.
- **Une surveillance de la limite d'usage** : Claude est prévenu avant la coupure et note de quoi reprendre.
- **Des protections** pour vos fichiers sensibles et contre quelques commandes destructrices.
- **Une sauvegarde** de vos réglages dans un dépôt privé à vous.

Il contient aussi huit leçons courtes et un bilan de votre configuration actuelle.

## Installation

Il faut Claude Code, Git et Python 3.8 ou plus récent.

```bash
git clone https://github.com/rosby17/configurer-claude-skill.git ~/.claude/skills/configurer-claude
```

Ouvrez ensuite une session et écrivez :

> Configure mon environnement Claude

Ou bien « apprends-moi à utiliser Claude Code », « vérifie ma configuration », « Claude oublie tout d'une session à l'autre ».

## Ce qui arrive à vos fichiers

Vos règles et réglages existants sont gardés, avec une copie datée avant chaque modification. Les scripts n'envoient rien sur Internet, sauf la sauvegarde si vous le demandez, et seulement vers un dépôt GitHub privé.

Pour tout retirer, dites « retire configurer-claude » ou lancez :

```bash
python3 ~/.claude/skills/configurer-claude/scripts/installer.py --retirer
```

Vos fiches de suivi restent en place.

## Compatibilité

Essayé sur Mac. Les scripts sont écrits aussi pour Linux et Windows (avec Git Bash), où ils n'ont pas encore été essayés. La sauvegarde ne fonctionne pas sous Windows.

Pour vérifier chez vous, dans un dossier jetable :

```bash
python3 ~/.claude/skills/configurer-claude/scripts/essais.py
```

Créé par Roosevelt Mogo, [gokamo.com](https://gokamo.com/?utm_source=github&utm_medium=readme&utm_campaign=gokamo-configurer-claude)
