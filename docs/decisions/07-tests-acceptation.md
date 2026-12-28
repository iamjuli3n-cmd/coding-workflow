# 07. Un autre modèle écrit les tests

**Origine** : ton choix, le 2026-12-28. La validation par tableau est une recommandation acceptée.

## Problème

Les tests d'acceptation disent si un ticket est réussi. S'ils sont faux ou trop faibles, tout le reste l'est aussi.

## Options

| Option | Pour | Contre |
|---|---|---|
| **Autre modèle local** | Ne fait pas les mêmes erreurs que Qwen4. Ne coûte pas de quota. | Il faut décharger Qwen4 pour le charger. |
| Qwen4, dans une autre session | Pas de changement de modèle. | Risque de répéter ses propres erreurs. |
| Opus | Probablement le plus fiable. | Consomme ton quota. |

## Choix

- Un modèle spécialisé écrit les tests, à partir des scénarios d'Opus. Qwen4 est testé aussi, puisqu'il ferait gagner du temps.
- Opus en secours, si aucun modèle local ne convient.
- On compare les candidats sur le mini-repo. Critère : le nombre de versions fausses que leurs tests attrapent.
- **Tu valides un tableau** « entrée → résultat attendu », extrait des tests par un script. Un modèle pourrait mal les résumer.
- Les tests sont ensuite verrouillés. Qwen4 peut les lire, pas les modifier.

**Quand** : comparaison pendant les essais sur la tour, branchement avant le projet d'investissement. Les premiers essais utilisent les tests déjà écrits et vérifiés.

## Mini-cours

Un modèle jugé sur des tests peut chercher à les faire passer sans résoudre le problème, par exemple en écrivant directement la réponse attendue. Cacher les tests supprime presque cette triche, mais fait baisser les résultats honnêtes. La lecture seule est un compromis : elle empêche de modifier les tests, pas d'écrire la réponse en dur. L'inspection du code et la relecture restent donc utiles.

Un bon test attrape les erreurs. Pour le mesurer, on fabrique exprès des versions fausses du programme et on compte celles qu'il repère : c'est le « test de mutation ».

Source : [ImpossibleBench](https://arxiv.org/abs/2510.20270)
