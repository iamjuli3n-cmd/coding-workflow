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

## 2026-12-30 : un test, sinon le relecteur ne bloque pas

**Origine** : recommandation acceptée. L'arbitre est ton idée.

| Option | Pour | Contre |
|---|---|---|
| Son avis suffit (codé aujourd'hui) | Simple. | Une fausse alerte bloque du code correct. C'est arrivé dès le premier essai. |
| **Il doit fournir un test qui échoue** | Un fait vérifiable, pas une opinion. | Ne couvre pas ce qui se teste mal, comme la clarté. |
| Son avis n'est qu'indicatif | Ne bloque jamais. | De vraies erreurs passent. |

**Choix** :

1. Le relecteur cite la phrase du ticket et propose un test. L'orchestrateur le lance.
2. S'il échoue, le codeur a une correction. Une remarque sans test va dans le bilan.
3. Si seul ce test échoue encore, un **arbitre**, dans une session neuve, tranche. Il passe à la fin du lot, ou tout de suite si d'autres tickets attendent.
4. Test faux : il est écarté et le ticket est validé. Code faux : le codeur a une dernière correction, avec l'explication de l'arbitre. Si elle échoue, le ticket est bloqué.

L'arbitre ne touche jamais aux tests d'acceptation. Sa décision figure dans le bilan.

Source, lue en résumé : [Are LLMs Reliable Code Reviewers?](https://arxiv.org/abs/2603.00539) Les modèles refusent souvent du code correct, et une consigne plus détaillée aggrave le problème.

## Codé le 2026-12-30

- Le test du relecteur est lancé, puis effacé. Il n'entre jamais dans le code validé.
- Un test qui ne se lance pas ne prouve rien : la remarque va au bilan.
- L'arbitre passe en fin de lot, ou tout de suite si un ticket attend. Les contrôles repassent après sa décision, car d'autres tickets ont pu être validés entre-temps.
- Si le relecteur ou l'arbitre ne rend aucun verdict, le ticket passe, puisque ses tests d'acceptation réussissent, et le bilan le signale.

**Leçon du premier essai** : un ticket qui attend l'arbitre est ajouté plus tard au code validé. Si un autre ticket en a besoin sans le dire, il échoue. Toute dépendance doit être déclarée. L'examen difficile en avait oublié une (le ticket 4 dépend du 1).
