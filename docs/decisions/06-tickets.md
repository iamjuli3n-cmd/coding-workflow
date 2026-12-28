# 06. Le fichier fait foi, l'issue GitHub est identique

**Origine** : recommandation acceptée le 2026-12-28. Le texte identique aux deux endroits est ton exigence.

## Problème

Tu conçois sur le portable avec Opus, Qwen4 travaille sur la tour, et tu veux un suivi clair partout.

## Options

| Option | Pour | Contre |
|---|---|---|
| Issues GitHub seules | Visibles partout. | Il faut Internet, et rien n'impose le format. |
| Fichiers seuls | Format vérifiable, historique complet. | Pas de vue de suivi. |
| **Fichiers, copiés en issues** | Les deux avantages. | Il faut écrire la copie. |
| Les deux modifiables | Le plus souple. | Deux versions à réconcilier. |

## Choix

1. Opus rédige le ticket **complet** avec toi, sur n'importe quel PC.
2. Un script vérifie son format et refuse un ticket incomplet.
3. Le fichier va dans le repo, et le même texte dans une issue.
4. La tour récupère le repo et travaille à partir du fichier.
5. L'orchestrateur met à jour l'état de l'issue.

Il n'y a pas de version courte. Une modification faite directement sur l'issue est signalée, puis remplacée par le fichier.

On commence avec les fichiers seuls. La copie vers GitHub vient ensuite, à l'étape 4.

## Taille

Une issue accepte environ 65 000 caractères. Nos onze tickets actuels en font 1 600 à 3 000.

## Mini-cours

Quand une information existe à deux endroits, il faut décider lequel a raison : la « source de vérité ». Ici, tout va dans un seul sens, du fichier vers GitHub. Sans cette règle, il faudrait gérer le cas où les deux ont changé.

Source : [limites de GitHub](https://github.com/dead-claudia/github-limits) (liste tenue par un utilisateur)
