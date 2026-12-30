# 20. Le même suivi dans le terminal et sur GitHub

**Origine** : ton choix, le 2026-12-30.

## Problème

Tu lances le lot, tu fais autre chose, puis tu reviens. Il faut comprendre vite ce qui s'est passé, dans le terminal ou sur GitHub, que tu trouves plus lisible.

## Options

| Option | Pour | Contre |
|---|---|---|
| Terminal seul | Rien à synchroniser. | Moins agréable à lire. |
| GitHub seul | Lisible partout. | Le lot dépend d'Internet. |
| **Les deux, avec le PC comme référence** | Tu choisis. Une panne d'Internet n'arrête rien. | Une copie à tenir à jour. |

## Choix

- **Règle** : toute information ajoutée au suivi apparaît aux deux endroits.
- **Une issue par ticket**, identique au fichier ([fiche 06](06-tickets.md)), avec une étiquette : à faire, en cours, validé, bloqué, à vérifier.
- **Un commentaire** sur l'issue pour chaque échec, signalement ou décision de l'arbitre.
- **Le bilan** : ce que tu dois décider d'abord, puis les doutes, les tickets validés et la durée.
- GitHub affiche, il ne commande pas. Un commentaire n'est jamais lu comme une consigne : le repo est public, donc n'importe qui pourrait en écrire.

Pas de notification pour l'instant. Elle viendra avec le pilotage à distance.

## Mini-cours

Quand une information existe à deux endroits, il faut décider lequel fait foi. Sinon, en cas de différence, personne ne sait lequel croire. Ici, c'est toujours le PC.

## Codé le 2026-12-30

Option `--github nom/repo`. Sans elle, rien n'est envoyé.

- Une issue de ticket se ferme quand il est validé. Le bilan a sa propre issue.
- Dans la liste des dépendances, « #2 » devient le numéro de l'issue du ticket 2. C'est la seule différence avec le fichier.
- Les dossiers et le nom de session Windows sont retirés des commentaires et du bilan.
- Essayé sur le vrai repo avec un ticket d'essai (issues 1 et 2, fermées) : création, étiquettes, commentaire et fermeture fonctionnent.
