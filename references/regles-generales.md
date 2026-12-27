# Écrire de bonnes règles générales

Le fichier `~/.claude/CLAUDE.md` est lu au début de chaque session, dans tous les projets. Un projet peut avoir le sien, à sa racine.

**Rester court.** La documentation officielle conseille moins de 200 lignes par fichier. Un texte trop long coûte à chaque session et il est moins bien suivi.

**Écrire des consignes vérifiables.** « Lance `npm test` avant de dire que c'est fini » fonctionne mieux que « fais attention à la qualité ».

**Donner la raison** quand elle n'est pas évidente. Claude applique mieux une règle dont il comprend le but.

**Ajouter une règle après la deuxième erreur identique**, pas avant. Une règle imaginée d'avance sert rarement.

## Où ranger quoi

| Contenu | Endroit |
|---|---|
| Vrai partout, tout le temps | `~/.claude/CLAUDE.md` |
| Vrai pour un projet | `CLAUDE.md` à la racine du projet |
| Vrai pour certains fichiers du projet | `.claude/rules/` |
| Marche à suivre en plusieurs étapes | un skill |
| Où en est un travail | la fiche de suivi |
| Corrections et préférences que Claude retient seul | la mémoire automatique, visible avec `/memory` |
| Interdiction qui doit tenir à tous les coups | une règle `deny` ou un hook |

Le dernier point compte : `CLAUDE.md` est un contexte, Claude peut s'en écarter. Une règle `deny` est appliquée par le logiciel.

## Relire de temps en temps
Chercher les règles qui se contredisent, les projets finis, les fichiers disparus. Dans le terminal, `/context all` montre les fichiers chargés.
