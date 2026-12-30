# Bases d'un code Python professionnel

- **Une fonction, une tâche**, avec un nom qui dit ce qu'elle rend. Découpe quand une partie a un sens seule, pas pour raccourcir.
- **Réutilise avant d'écrire.** Cherche dans le projet une fonction qui fait déjà le travail. Une même règle ne s'écrit qu'à un endroit.
- **Corrige la cause, pas le symptôme.** Si une fonction partagée est fausse, corrige-la, pas chacun de ses appels.
- **Reste dans le périmètre.** Pas d'option, de couche ou de paramètre que le ticket ne demande pas.
- **Choisis la bonne structure.** `dict` ou `set` pour retrouver un élément, `deque` pour retirer au début. Pas de boucle dans une boucle sur les mêmes données si un regroupement ou un tri suffit.
- **Refuse les données invalides à l'entrée**, avec l'erreur prévue par le ticket. N'attrape que les exceptions que tu sais traiter.
- **Ne modifie pas les arguments reçus.** Préfère une `dataclass(frozen=True)` à un dictionnaire pour des données de forme fixe.
- **Commente le pourquoi**, quand il ne se voit pas dans le code. Jamais ce que fait la ligne.
- **Teste les limites** : vide, zéro, première et dernière valeur, juste avant et juste après le seuil.
