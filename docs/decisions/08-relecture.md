# 08. Qwen4 relit, et on mesure si c'est utile

**Origine** : recommandation acceptée le 2026-12-28.

## Problème

Un code peut passer tous les tests sans respecter le ticket. Quelqu'un doit comparer les deux avant toi.

## Options

| Option | Pour | Contre |
|---|---|---|
| **Qwen4, dans une session neuve** | Simple, sans changement de modèle. | Peut rater les erreurs qu'il fait lui-même. |
| Le modèle testeur | Autre regard. | Un chargement de modèle à chaque relecture. |
| Aucun modèle | Le plus rapide. | Tu découvres tout dans la PR. |

## Choix

Qwen4, dans une session neuve et sans droit de modifier le code. Seul un critère du ticket non respecté bloque.

Pour chaque remarque, on note si elle était justifiée. Si la relecture ne trouve presque rien de vrai, on passe à une autre option.

## Mini-cours

« Session neuve » veut dire que le relecteur ne voit pas la conversation du codeur, seulement le ticket et le code. Sinon, il hérite de ses justifications et a tendance à les accepter.

Anthropic conseille de retirer les éléments d'un workflow un par un, pour garder ceux qui servent vraiment. La relecture est la première que l'on testera ainsi.

Source : [Harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps)
