# 18. Opus prend un ticket quand tu le demandes

**Origine** : ton choix, le 2026-12-30. Je proposais un appel automatique sur les tickets critiques.

## Problème

Un ticket raté peut en bloquer plusieurs autres. Opus saurait peut-être le finir, mais il consomme ton quota Claude.

## Options

| Option | Pour | Contre |
|---|---|---|
| Appel automatique | Le lot avance sans toi. | Ton quota part sans que tu le saches. |
| **Un bouton dans l'interface** | Tu décides à chaque fois. | Le ticket attend ton passage. |
| Jamais Opus | Aucun quota. | Tu corriges toi-même. |

## Choix

1. Sur un ticket bloqué, tu choisis « Claude ». Claude Code s'ouvre dans le dossier du ticket, avec un résumé prêt.
2. Ensuite viennent les mêmes contrôles, puis le relecteur.
3. Si ça échoue, **un seul** nouvel essai, dans une session neuve, avec la note du relecteur ou des contrôles. Pas de correction dans la même session.
4. Au second échec, le ticket reste bloqué.

Opus corrige le code, jamais le ticket ni les tests.

## À vérifier avant de coder

La façon d'ouvrir Claude Code avec un résumé depuis l'interface, et les règles de ton abonnement.

## Mini-cours

Passer d'un petit modèle à un plus fort seulement en cas d'échec s'appelle une **escalade**. Le petit modèle fait presque tout, et le modèle cher ne sert que là où il change quelque chose.

## Codé le 2026-12-30

Touche `g` sur un ticket bloqué. L'interface laisse la place à Claude Code, dans le même terminal. Tu fermes Claude avec `/exit`, et l'interface revient et lance les contrôles.

- Donner un indice ou corriger toi-même remet le compteur d'essais de Claude à zéro.
- **Abonnement** : les [règles](https://code.claude.com/docs/en/legal-and-compliance) interdisent de récupérer la clé de connexion ou de modifier Claude Code. Ici, on ouvre le programme officiel et c'est toi qui l'utilises. Elles ne parlent pas exactement de ce cas : c'est mon interprétation.
