# 17. Brancher OpenCode sur l'orchestrateur

**Origine** : le branchement est ton choix, le 2026-12-30. Les choix techniques ci-dessous sont des recommandations acceptées le même jour.

## Problème

L'orchestrateur sait enchaîner les tickets, mais avec un faux agent. Il faut remplacer celui-ci par OpenCode, sans donner à un modèle le pouvoir de décider que le travail est fini.

## Comment parler à OpenCode

| Option | Pour | Contre |
|---|---|---|
| **Une commande par étape** (`opencode run`) | Simple. Chaque étape a un début, une fin et un journal. | On ne peut pas encore discuter avec l'agent en cours de route. |
| Son serveur, par le réseau | Permet la surveillance prévue ([fiche 11](11-surveillance.md)). | Plus de code, et une interface encore expérimentale. |

**Choix** : une commande par étape. Le serveur viendra avec la surveillance. En attendant, seule la limite de 30 minutes arrête un agent bloqué.

## Où l'agent travaille

| Option | Pour | Contre |
|---|---|---|
| Directement dans le projet | Rien à préparer. | Un ticket raté salit le code des suivants. |
| **Un dépôt Git à part, un dossier par ticket** | Seul le code validé sert de base aux suivants. | Une fusion à faire quand deux tickets touchent la même ligne. |

**Choix** : le dépôt à part, dans le dossier d'état (`.orchestrateur/atelier/` par défaut). Le projet d'origine n'est jamais modifié, et rien n'est envoyé sur GitHub. Un conflit de fusion est rendu à l'agent comme un contrôle raté.

## Ce que l'agent peut faire

| Rôle | Droits |
|---|---|
| Codeur | Lire et modifier son dossier, lancer les commandes de contrôle **exactes** |
| Relecteur | Lire, rien d'autre |

Internet, les autres dossiers et les autres commandes sont refusés par OpenCode. Les tests sont comparés à l'original avant chaque contrôle : une modification est annulée et compte comme un échec.

**Ces droits ne suffisent pas.** Pendant le premier essai, DeepSeek n'avait pas le droit de supprimer un fichier de tests. Il a écrit du code Rust qui le supprimait, puis lancé `cargo test`. La comparaison l'a détecté à chaque fois. D'où deux barrières : les droits d'OpenCode empêchent, la comparaison vérifie.

## Limite connue : pas de conteneur

La limite gratuite d'OpenCode bloque nos conteneurs, donc l'agent tourne pour l'instant directement sous Windows. **Lancer les tests exécute du code écrit par l'agent**, avec tes droits. C'est acceptable pour l'examen, pas pour un vrai projet laissé sans surveillance. Docker reste prévu sur la tour ([fiche 05](05-docker.md)).

## Panne ou échec

Une limite gratuite atteinte ou une coupure réseau n'est pas une faute du modèle. L'orchestrateur s'arrête sans compter de correction, et la même commande reprend à l'étape interrompue.

## Mini-cours

Un **worktree** Git est un second dossier de travail relié au même historique. Chaque ticket a le sien : l'agent peut tout y casser sans toucher au code validé. Quand le ticket est validé, ses changements sont ajoutés en un seul commit propre.

Une **session** OpenCode est une conversation. Après un contrôle raté, on continue la même, pour que l'agent se souvienne de ses choix. Pour relire, on en ouvre une neuve, pour que le relecteur ne soit pas influencé.
