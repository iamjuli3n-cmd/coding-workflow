# Orchestrateur (nom provisoire)

Exécute des tickets dans l'ordre de leurs dépendances. Pour l'instant avec un **faux agent**, qui rejoue un scénario. Conception : `docs/CONCEPTION.md`.

## Où on en est (2026-12-26)

- **Fait** : l'orchestrateur et son interface avec un faux agent (étape 2 du § 14), et le mini-repo d'essai (`mini-repo/`, expliqué dans `mini-repo/ATTENDU.md`).
- **Prochaine étape** : l'essai réel de Qwen4 sur la tour (étape 3), dès qu'elle est accessible.
- **Faisable sans la tour** :
  1. écrire `rust.md`, les règles de code données au codeur et au relecteur (§ 7) ;
  2. écrire la procédure d'essai : installer `llama-server`, OpenCode et Qwen4, lancer les 5 tickets, noter les mesures du § 12 et enregistrer les décisions (§ 19).
- **À décider** : où placer dans le § 14 l'écriture des tests par le modèle testeur (§ 5.2), et quand mettre ce repo sur GitHub en privé, utile pour le récupérer sur la tour.

## Essayer l'interface

Dans PowerShell, depuis le dossier du projet :

```powershell
cd C:\Users\j_blo\Desktop\LABO\coding_workflow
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
