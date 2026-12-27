# Sessions et suivi

Une session neuve ne connaît pas la conversation précédente. Le suivi règle ce problème avec de simples fichiers texte.

```
claude-suivi/
  INDEX.md            tous les projets, deux lignes chacun
  MODELE-FICHE.md
  projets/<nom>.md    une fiche par projet
```

Claude lit l'index, puis une seule fiche. Il charge ainsi peu de texte, même avec trente projets.

## Une bonne « prochaine étape »
Mauvais : « continuer le site ». Bon : « brancher le formulaire de `contact.html` sur l'adresse de l'association, puis tester un envoi ».
Le test : une session neuve doit pouvoir commencer sans poser de question.

## Une session par sujet
Une conversation longue coûte plus cher, car son historique est relu à chaque message, et les vieux sujets gênent les nouveaux.
- Sujet nouveau : session neuve (dans le terminal, `/clear`).
- Même sujet mais conversation longue : mettre la fiche à jour, puis session neuve et « on reprend ».
- Petite question en passant : une discussion annexe dans l'application (Cmd+; sur Mac, Ctrl+; sur Windows).
- Travail fini et noté : archiver la session. Archiver ne supprime pas.

## Travailler en parallèle
Plusieurs sessions peuvent tourner ensemble si elles ne touchent pas aux mêmes fichiers. Dans un projet Git, l'option « Worktree », à activer avant de démarrer la session, lui donne sa propre copie du projet.
Commencer par deux sessions. Au-delà, relire ce qu'elles produisent devient le vrai travail, et la limite d'usage fond plus vite.

## Donner une tâche
Quatre éléments suffisent : le but, les fichiers ou exemples utiles, ce qu'il ne faut pas toucher, et comment on saura que c'est réussi.
