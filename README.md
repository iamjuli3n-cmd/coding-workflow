# coding-workflow

Exécute des tickets dans l'ordre de leurs dépendances. Pour l'instant avec un **faux agent**, qui rejoue un scénario. Conception : `docs/CONCEPTION.md`. Raisons de chaque choix : [`docs/decisions/`](docs/decisions/README.md).

## Où on en est (2026-12-28)

- **Fait** : l'orchestrateur et son interface avec un faux agent (étape 2 du § 14), le mini-repo d'essai en Rust (`mini-repo/`, expliqué dans `mini-repo/ATTENDU.md`), le repo GitHub et les fiches de décision.
- **Prochaine session** : discuter de toutes les possibilités d'architecture, au-delà de ce qui est prévu et sans rien coder. Questions de départ : [`docs/QUESTIONS.md`](docs/QUESTIONS.md).
- **Ensuite, faisable sans la tour** :
  1. créer la version Python du mini-repo ;
  2. écrire `python.md`, puis `rust.md`, les règles de code (§ 7) ;
  3. adapter le code aux nouvelles décisions : signalement au lieu du blocage immédiat (fiche 10, et ticket 5 du mini-repo), seconde méthode de correction (09), tickets « à relire » (12) ;
  4. écrire la procédure d'essai : moteur, OpenCode, Qwen4, mesures (14).
- **Avec la tour** : installer Ubuntu en dual-boot (fiche 04, avant de fixer la taille de la partition), puis l'essai réel de Qwen4 (étape 3).

## Essayer l'interface

Dans PowerShell, depuis le dossier du projet :

```powershell
cd ~\Desktop\LABO\coding_workflow
uv run --system-certs orchestrateur interface --tickets demo/tickets --scenario demo/echecs.toml
```

Flèches : choisir un ticket. `t` : tout lancer. `p` : pause. `q` : quitter. Un ticket bloqué affiche ses propres touches.

## Sans interface

```powershell
uv run --system-certs orchestrateur lancer --tickets demo/tickets --scenario demo/succes.toml
```

- Autres scénarios : `demo/echecs.toml`, `demo/coupure.toml` (puis relancer avec `succes.toml`).
- Choisir : `--ticket 1`, `--nombre 2` ou `--feature demo`. Sans option : tout ce qui est débloqué.
- **Ctrl+C** met en pause à la fin de l'étape. Relancer la même commande pour reprendre.
- L'état et les logs sont dans `.orchestrateur/` : supprimer ce dossier remet la démo à zéro.

## Code

| Fichier | Rôle |
|---|---|
| `modele.py` | Vocabulaire et contrats de l'agent et des contrôles |
| `lecture.py` | Lit les tickets, refuse les incomplets |
| `lot.py` | Dépendances et choix du prochain ticket |
| `boucle.py` | Codage, contrôles, relecture, corrections |
| `etat.py` | Enregistrement après chaque étape |
| `interface.py` | L'interface : affiche et transmet, ne décide rien |
| `deblocage.py` | Actions sur un ticket bloqué |
| `faux.py` | Faux agent et faux contrôles |
| `cli.py` | La commande |

## Vérifier

```powershell
uv run --system-certs pytest
uv run --system-certs ruff check
uv run --system-certs python mini-repo/verifier.py
```
