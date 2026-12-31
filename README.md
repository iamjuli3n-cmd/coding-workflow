# coding-workflow

Exécute des tickets dans l'ordre de leurs dépendances. Avec un vrai agent, OpenCode, ou un **faux agent** qui rejoue un scénario. Conception : `docs/CONCEPTION.md`. Raisons de chaque choix : [`docs/decisions/`](docs/decisions/README.md).

## Où on en est (2026-12-30)

- **Fait** : l'orchestrateur, son interface, le mini-repo d'essai en Rust et en Python, et le branchement d'OpenCode. DeepSeek gratuit réussit les 5 tickets de l'examen Rust ([résultats](essais/RESULTATS.md)).
- **Second examen**, plus difficile (`mini-repo/difficile/`) : prêt, pas encore passé.
- **Schéma** : [`docs/architecture.html`](docs/architecture.html), à ouvrir dans un navigateur.
- **Codé, sans essai avec un vrai modèle** : la note à chaque boucle et l'essai de zéro (09), le relecteur qui prouve par un test et l'arbitre (08), le bilan et la copie sur GitHub (06, 20), les règles de code (19), le bouton Claude (18), une PR par feature avec sa CI (21), la vérification des tickets (22), le diagnostic (23), l'observation de l'agent (11).
- **À faire** : passer les deux examens Python avec un vrai modèle (`orchestrateur mesurer`, ancienne et nouvelle version) et ne garder que ce qui aide. Relire `regles/python.md`.
- **Avec la tour**, à partir du 3 ou 4 janvier 2027 : Ubuntu en dual-boot (04), Qwen4 à la place de DeepSeek (étape 3 de la conception), Docker (05).

## Concevoir un projet

Deux skills pour Claude Code, dans `skills/` : `/nouveau-projet` et `/nouvelle-feature`. Ils vont de l'idée aux tickets ([fiche 24](docs/decisions/24-conception-guidee.md)). Pour les installer, relier les deux dossiers à `~/.claude/skills`. Ils appellent aussi `grilling` et `codebase-design`, de [Matt Pocock](https://github.com/mattpocock/skills).

## Essayer l'interface

Dans PowerShell, depuis le dossier du projet :

```powershell
cd ~\Desktop\LABO\coding_workflow
uv run --system-certs orchestrateur interface --tickets demo/tickets --scenario demo/echecs.toml
```

Flèches : choisir un ticket. `t` : tout lancer. `p` : pause. `q` : quitter. `v` : vérifier les tickets avant de coder. `b` : bilan. Un ticket bloqué affiche ses propres touches, dont `g` pour l'ouvrir dans Claude Code.

## Coder pour de vrai

Les 5 tickets d'examen, avec un modèle gratuit, en Python :

```powershell
uv run --system-certs orchestrateur interface --tickets mini-repo/python/tickets --projet mini-repo/python/projet.toml --etat .essais/examen-python
```

- Il faut OpenCode (l'application suffit).
- Le modèle, les contrôles et les fichiers protégés se règlent dans `projet.toml`.
- Le code validé arrive dans `.essais/examen-python/atelier/valide`, les journaux de l'agent dans `.essais/examen-python/agent`. `mini-repo/` n'est pas modifié.
- Ajouter `--github nom/repo` pour copier le suivi en issues : une par ticket, plus une pour le bilan. Il faut `gh`, déjà connecté. Si le repo est public, les tickets le deviennent aussi.
- Ajouter `--livrer nom/repo` pour ouvrir une PR par feature terminée. Le repo doit contenir le même code de départ que `depot`, et la CI de `modeles/ci-python.yml`.
- **Sans conteneur** : les tests exécutent du code écrit par l'agent directement sur ton PC. À réserver à l'examen ([fiche 17](docs/decisions/17-brancher-opencode.md)).

## Sans interface

```powershell
uv run --system-certs orchestrateur lancer --tickets demo/tickets --scenario demo/succes.toml
```

- Autres scénarios : `demo/echecs.toml`, `demo/coupure.toml` (puis relancer avec `succes.toml`).
- Vérifier les tickets sans coder : `orchestrateur verifier`, avec les mêmes options.
- Choisir : `--ticket 1`, `--nombre 2` ou `--feature demo`. Sans option : tout ce qui est débloqué.
- **Ctrl+C** met en pause à la fin de l'étape. Relancer la même commande pour reprendre.
- L'état, les logs et `bilan.md` sont dans `.orchestrateur/` : supprimer ce dossier remet la démo à zéro.

## Comparer deux versions

```powershell
uv run --system-certs orchestrateur mesurer mini-repo/difficile/mesure.toml --etat .essais/mesure-difficile
```

Passe l'examen cinq fois avec l'ancienne version et cinq fois avec la nouvelle, puis affiche un tableau. `--passages 1` pour un essai rapide. Après un arrêt, relancer la même commande ([fiche 14](docs/decisions/14-mesures.md)).

## Code

| Fichier | Rôle |
|---|---|
| `modele.py` | Vocabulaire et contrats de l'agent et des contrôles |
| `lecture.py` | Lit les tickets, refuse les incomplets |
| `lot.py` | Dépendances et choix du prochain ticket |
| `boucle.py` | Codage, contrôles, relecture, arbitre, corrections, diagnostic |
| `etat.py` | Enregistrement après chaque étape |
| `interface.py` | L'interface : affiche et transmet, ne décide rien |
| `deblocage.py` | Actions sur un ticket bloqué |
| `bilan.py` | Le bilan de fin de lot |
| `relecture_tickets.py` | Questions sur les tickets avant de coder |
| `observation.py` | Repère un agent qui tourne en rond |
| `github.py` | Copie du suivi en issues |
| `livraison.py` | Une PR par feature, et le résultat de sa CI |
| `mesure.py` | Compare des configurations sur un examen |
| `claude.py` | Ouvre Claude Code sur un ticket bloqué |
| `faux.py` | Faux agent et faux contrôles |
| `projet.py` | Lit `projet.toml` |
| `atelier.py` | Dossier Git par ticket, vrais contrôles, code validé |
| `opencode.py` | Le vrai agent : consignes, droits, lancement d'OpenCode |
| `cli.py` | La commande |

## Vérifier

```powershell
uv run --system-certs pytest
uv run --system-certs ruff check
uv run --system-certs python mini-repo/verifier_python.py python
```
