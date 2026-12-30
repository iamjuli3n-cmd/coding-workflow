# Résultats des essais

Rappel : ces essais servent à vérifier les tickets et le workflow. Ils ne disent rien de la vitesse ni du niveau de Qwen4.

## 2026-12-30 : DeepSeek V4.1 Flash gratuit, OpenCode, examen Rust

Un seul passage, sur un portable sous Windows. Contrôles relancés séparément : tous réussis, fichiers protégés intacts.

| Ticket | Temps | Tokens lus / écrits | Résultat |
|---|---|---|---|
| 1. Lire un prix | 35 s | 53 900 / 3 700 | Réussi du premier coup |
| 2. Total d'une ligne | 28 s | 46 800 / 2 400 | Réussi du premier coup |
| 3. Remise | 21 s | 26 700 / 2 100 | Réussi du premier coup |
| 4. Total du panier | 28 s | 71 000 / 2 300 | Réussi du premier coup, avec le code des tickets 1 à 3 |
| 5. Livraison | 2 min | 33 300 / 4 000 | **Ambiguïté signalée**, puis code correct |

Aucun appel d'outil raté. Corrections et relecture n'ont pas été testées, puisque tout a réussi.

### Ce qu'on a appris

- **Limite gratuite** : dans un conteneur neuf, OpenCode refuse après un ou deux essais, avec ou sans compte. La version installée avec l'application n'a pas été limitée. Raison inconnue.
- **Droits** : autoriser `cargo fmt *` laisse passer `cargo fmt && autre commande`. Il faut autoriser des commandes exactes, sans étoile.
- **Antivirus** : Norton signe les connexions avec son certificat, que le conteneur doit connaître (`.essais/certificat.pem`, hors du repo).
- **Mémoire** : Docker Desktop garde plusieurs gigaoctets sous Windows. Plafond à 3 Go dans `.wslconfig`.

## 2026-12-30 : les 5 tickets par l'orchestrateur, relecture comprise

Même modèle, sans conteneur ([fiche 17](../docs/decisions/17-brancher-opencode.md)). Un seul passage par version.

| Essai | Résultat |
|---|---|
| Premier | Interrompu au ticket 3 : ticket 1 validé après 3 corrections, ticket 2 **bloqué à tort** |
| Après correction | **5 sur 5 validés**, sans correction, en 4 min 33. Contrôles relancés séparément : réussis |

### Ce qu'on a appris

- **Le premier échec venait de l'orchestrateur.** Le relecteur voyait les tests ajoutés par l'orchestrateur et accusait l'agent. Ils ne font plus partie des changements à relire.
- **Un agent peut contourner ses droits.** Pour supprimer ces tests, il a écrit du code Rust que `cargo test` exécutait. La comparaison des fichiers protégés l'a détecté à chaque fois.
- **Signalements** : l'ambiguïté du ticket 5 est bien signalée. Au ticket 2, un signalement était faux : une commande refusée, et l'agent a cru qu'elles l'étaient toutes. Consigne précisée depuis.
- **Pas encore prouvé** : que le relecteur trouve de vraies erreurs. Il n'a eu que du code correct à relire.

## Refaire un essai en conteneur

```powershell
docker build -t coding-workflow-opencode essais/opencode
uv run --system-certs python essais/essayer.py --ticket 1
```
