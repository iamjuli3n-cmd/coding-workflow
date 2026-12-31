# Idées pour plus tard

Pense-bête. Rien ici n'est décidé ni codé.

## Contrôle d'architecture (« Architecture Check »)

**Noté le** : 2026-12-31.

**L'idée** : un contrôle automatique, sans modèle, qui échoue dans deux cas :

1. un fichier importe un élément **privé** d'un autre (nom qui commence par `_`) ;
2. des fichiers dépendent les uns des autres **en boucle**.

**Pourquoi, alors que les tickets sont détaillés** : le ticket donne la consigne, le contrôle vérifie qu'elle est suivie. Une seule ligne d'import, dans un fichier autorisé, suffit à créer une boucle. C'est la même logique que la comparaison des tests protégés ([fiche 17](decisions/17-brancher-opencode.md)).

**Où le mettre** :

- dans la CI de ce repo ;
- dans les contrôles lancés après chaque ticket, pour que l'agent corrige lui-même.

**Déjà trouvé** : ce repo contient une boucle, `bilan → livraison → github → bilan`. La couper en retirant l'import de `bilan` dans `github.py`.

**Outil essayé en Python** : `tach` détecte les deux cas. Attention, il répond « OK » tant que `tach sync` n'a pas rempli les dépendances : toujours le voir échouer une fois avant de lui faire confiance. En Rust, le compilateur et Cargo le font déjà entre les crates.

**À réfléchir** : quelles frontières veut-on vraiment entre les fichiers ? Le contrôle ne dit pas si l'architecture est bonne, seulement si ces deux règles sont respectées.

## Améliorer la conception d'une application avec Opus

**Noté le** : 2026-12-31. **Codé le jour même**, pas encore essayé : [fiche 24](decisions/24-conception-guidee.md).

**L'idée** : rendre Opus plus ouvert et plus expert au début d'un projet, pendant les questions-réponses, puis pour l'architecture et la spec. Aujourd'hui, le skill `grilling` creuse bien une idée, mais il part de celle qu'on lui donne : rien ne l'oblige à chercher ce qui existe ni à proposer d'autres directions.

**Pistes** :

- chercher avant de questionner : produits existants, avis d'utilisateurs, contraintes du domaine ;
- proposer plusieurs directions vraiment différentes avant d'en creuser une ;
- faire chercher les oublis par une session neuve, qui n'a pas suivi la discussion ;
- comparer deux ou trois architectures avant d'en choisir une ;
- montrer une maquette jetable quand une question est difficile à trancher avec des mots.

## Utiliser les skills de Matt Pocock dans la boucle d'un ticket

**Noté le** : 2026-12-31. À évaluer.

**L'idée** : reprendre ce qui est utile dans `implement`, `tdd` et `code-review`, pour que chaque agent travaille mieux. Chaque agent aurait son propre contexte : `tdd` pour le codeur, `code-review` pour le relecteur. `to-spec` et `to-tickets` servent avant, à la conception ([fiche 24](decisions/24-conception-guidee.md)).

**Attention** : ces skills sont écrits pour un agent qui gère tout lui-même. `implement` fait par exemple son commit et lance sa propre relecture. Ici, c'est l'orchestrateur qui s'en charge. Il faudrait donc reprendre leurs consignes, pas les lancer tels quels.

**Comment décider** : ajouter une seule consigne à la fois, et comparer avec `orchestrateur mesurer`.
