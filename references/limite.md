# Surveillance de la limite d'usage

Les abonnements ont une limite sur 5 heures et une autre sur la semaine. Être coupé au milieu d'un travail fait perdre le fil. Cette brique prévient Claude avant.

| | 5 heures | Semaine | Ce que fait Claude |
|---|---|---|---|
| Attention | 80 % | 90 % | prévient, avance par petites étapes |
| Arrêt | 90 % | 96 % | finit le geste en cours, note la reprise, s'arrête |

Les seuils se changent dans `~/.claude/configurer-claude.json`.

## D'où vient la mesure
- Dans l'application : le script rappelle à Claude d'appeler l'outil de mesure `get_usage`. Si cet outil n'est pas proposé dans la session, la surveillance reste muette.
- Dans le terminal : la barre d'état reçoit les pourcentages après la première réponse, pour les abonnements. Si la personne a déjà une barre d'état, l'installateur la garde. La surveillance n'a alors aucune mesure au terminal : le lui dire, et proposer de faire passer sa barre par la nôtre.

Si la coupure arrive malgré tout, une note est écrite dans `<suivi>/coupures/`. Dans une session neuve, « on reprend » : lire la note et la fiche, puis effacer la note traitée.

## À savoir
- La section « Limite d'usage » du modèle `CLAUDE.md` va avec cette brique : sans elle, Claude reçoit l'alerte mais pas la conduite à tenir.
- Le script n'envoie rien sur Internet. Une erreur du script ne bloque jamais Claude.
- Avec une clé API, il n'y a pas de limite de 5 heures : installer avec `--sans-limite`.

## Consommer moins
Sessions courtes, `CLAUDE.md` court, un modèle plus léger pour les tâches simples, peu de serveurs MCP actifs, et des demandes précises. `/usage` montre ce qui consomme.
