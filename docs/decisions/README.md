# Décisions sur le workflow

Une fiche par choix d'architecture : le problème, les options, le choix, sa raison et un mini-cours. Elles concernent le **workflow**, pas les projets qu'il code.

La ligne **Origine** dit qui a choisi :

- **Ton choix** : tu as tranché, parfois contre ma recommandation.
- **Recommandation acceptée** : je l'ai proposée, tu as dit oui.
- **À valider** : je l'ai proposée, tu n'as pas encore répondu.

| N° | Décision | Origine |
|---|---|---|
| [01](01-orchestrateur-python.md) | Un script Python décide, pas un modèle | Ton choix |
| [02](02-harness.md) | OpenCode d'abord, Claude Code pour comparer | Ton choix |
| [03](03-moteur.md) | Basalt d'abord, puis `a3b-engine` | Recommandation acceptée |
| [04](04-ubuntu.md) | Tout tourne sous Ubuntu, en dual-boot | Ton choix |
| [05](05-docker.md) | Un conteneur par ticket, sans Internet | Ton choix |
| [06](06-tickets.md) | Le fichier fait foi, l'issue GitHub est identique | Recommandation acceptée |
| [07](07-tests-acceptation.md) | Un autre modèle écrit les tests | Ton choix |
| [08](08-relecture.md) | Qwen4 relit, et doit prouver ses remarques par un test | Recommandation acceptée |
| [09](09-corrections.md) | Quatre chances, avec un essai de zéro au milieu | Recommandation acceptée |
| [10](10-signalement.md) | L'agent signale un problème et continue | Ton choix |
| [11](11-surveillance.md) | Observer l'agent, sans le couper pour l'instant | Ton choix |
| [12](12-pr-par-feature.md) | Une PR par feature, avec des arrêts choisis | Recommandation acceptée |
| [13](13-langages-et-examen.md) | Python puis Rust, avec un examen d'entrée | Recommandation acceptée |
| [14](14-mesures.md) | Cinq passages, un seul changement à la fois | Recommandation acceptée |
| [15](15-projets-avec-api.md) | Coder avec des réponses d'API enregistrées | Recommandation acceptée |
| [16](16-interface-textual.md) | Une interface dans le terminal, avec Textual | Recommandation acceptée |
| [17](17-brancher-opencode.md) | Une commande OpenCode par étape, un dossier Git par ticket | Recommandation acceptée |
| [18](18-opus-a-la-demande.md) | Opus prend un ticket quand tu le demandes | Ton choix |
| [19](19-regles-de-code.md) | Deux fichiers de règles : bases et erreurs fréquentes | Ton choix |
| [20](20-bilan-et-github.md) | Le même suivi dans le terminal et sur GitHub | Ton choix |
| [21](21-pr-et-ci.md) | Une PR par feature, vérifiée par GitHub Actions | Ton choix |
| [22](22-relecture-des-tickets.md) | Un autre modèle vérifie les tickets avant de coder | Ton choix |
| [23](23-diagnostic.md) | Un diagnostic quand un ticket bloque | Ton choix |
| [24](24-conception-guidee.md) | Deux skills guident la conception, du besoin aux tickets | Ton choix |

Une décision qui change n'est pas effacée : on ajoute la date, le nouveau choix et la raison.
