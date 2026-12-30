# 21. Une PR par feature, vérifiée par GitHub Actions

**Origine** : ton choix, le 2026-12-30. Tu as aussi proposé de garder les tests du relecteur sur GitHub plutôt que sur ton PC.

## Problème

Le code validé restait dans un dossier local. Et des tests qui passent chez toi peuvent échouer ailleurs, par exemple si une bibliothèque n'est pas déclarée.

## Options

| Où lancer les tests | Pour | Contre |
|---|---|---|
| Sur ton PC seulement | Réponse immédiate. | Ne prouve rien pour une autre machine. |
| Sur GitHub seulement | Machine neuve. | L'agent attendrait GitHub à chaque essai. |
| **Les deux, à des moments différents** | L'agent sait tout de suite, et la PR est vérifiée ailleurs. | Deux réglages à garder identiques. |

## Choix

- **Chez toi, à chaque essai** : les contrôles habituels.
- **Sur GitHub, une fois par PR** : les mêmes, sur une machine neuve. L'IA n'y tourne pas.
- **Tests du relecteur** : gardés s'ils ont révélé un vrai bug, corrigé depuis. Ils restent en local pendant le ticket, puis rejoignent les tests du projet et partent avec la PR. L'issue en garde une copie. Un test qui ne passe pas les contrôles du projet n'est pas ajouté.
- **Les dossiers de travail** des tickets livrés sont supprimés.
- **CI en échec** : tu es prévenu dans le bilan, et l'agent n'est pas relancé. Toi seul acceptes une PR.
- **Une feature qui dépend d'une autre** attend que la PR de l'autre soit acceptée.

Rien n'est envoyé si le code contient ton nom de session ou un dossier de ton PC, ni si une branche du même nom existe déjà sans venir du workflow.

## Codé le 2026-12-30

Option `--livrer nom/repo`. Modèle de CI à copier dans un projet : `modeles/ci-python.yml`. Ce repo a la sienne, sous Ubuntu et Windows.

**Pas encore codé** : l'arrêt « à relire avant de continuer » de la [fiche 12](12-pr-par-feature.md).

## Mini-cours

- **CI** (intégration continue) : les contrôles se relancent tout seuls à chaque proposition de code.
- **CD** (déploiement continu) : la mise en ligne automatique qui suit. Inutile tant que rien n'est à mettre en ligne.
- **Test de non-régression** : un test écrit après un bug, pour qu'il ne revienne pas sans être vu.

La CI a seulement le droit de lire le repo, et ses outils sont fixés à une version exacte : si l'un d'eux est piraté plus tard, la version utilisée ne change pas. Source : [sécurité de GitHub Actions](https://docs.github.com/en/actions/reference/security/secure-use)
