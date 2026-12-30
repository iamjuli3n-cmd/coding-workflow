# coding-workflow

Exécute des tickets dans l'ordre de leurs dépendances. Avec un vrai agent, OpenCode, ou un **faux agent** qui rejoue un scénario. Conception : `docs/CONCEPTION.md`. Raisons de chaque choix : [`docs/decisions/`](docs/decisions/README.md).

## Où on en est (2026-12-30)

- **Fait** : l'orchestrateur, son interface, le mini-repo d'essai en Rust et en Python, et le branchement d'OpenCode. DeepSeek gratuit réussit les 5 tickets de l'examen Rust ([résultats](essais/RESULTATS.md)).
- **Faisable sans la tour** :
  1. vérifier que le relecteur trouve de vraies erreurs, avec les versions fausses du mini-repo ;
  2. passer l'examen Python avec DeepSeek (prêt, pas encore passé) ;
  3. écrire `python.md`, puis `rust.md`, les règles de code (§ 7) ;
  4. ajouter la seconde méthode de correction (09), les tickets « à relire » (12) et la surveillance (11).
- **Avec la tour** : installer Ubuntu en dual-boot (fiche 04), puis l'essai réel de Qwen4 (étape 3), et Docker (05).
- **Décisions ouvertes** : [`docs/QUESTIONS.md`](docs/QUESTIONS.md).

## Essayer l'interface

Dans PowerShell, depuis le dossier du projet :

```powershell
cd ~\Desktop\LABO\coding_workflow
uv run --system-certs orchestrateur interface --tickets demo/tickets --scenario demo/echecs.toml
```

Flèches : choisir un ticket. `t` : tout lancer. `p` : pause. `q` : quitter. Un ticket bloqué affiche ses propres touches.

## Coder pour de vrai

Les 5 tickets d'examen, avec un modèle gratuit, en Python :

```powershell
uv run --system-certs orchestrateur interface --tickets mini-repo/python/tickets --projet mini-repo/python/projet.toml --etat .essais/examen-python
```

- Il faut OpenCode (l'application suffit).
- Le modèle, les contrôles et les fichiers protégés se règlent dans `projet.toml`.
- Le code validé arrive dans `.essais/examen-python/atelier/valide`, les journaux de l'agent dans `.essais/examen-python/agent`. `mini-repo/` n'est pas modifié.
- **Sans conteneur** : les tests exécutent du code écrit par l'agent directement sur ton PC. À réserver à l'examen ([fiche 17](docs/decisions/17-brancher-opencode.md)).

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
| `projet.py` | Lit `projet.toml` |
| `atelier.py` | Dossier Git par ticket, vrais contrôles, code validé |
| `opencode.py` | Le vrai agent : consignes, droits, lancement d'OpenCode |
| `cli.py` | La commande |

## Vérifier

```powershell
uv run --system-certs pytest
uv run --system-certs ruff check
uv run --system-certs python mini-repo/python/verifier.py
```
