# 4 : Calculer le total du panier

Feature : panier

## Objectif

Calculer le total d'un panier à partir de prix écrits en texte, en réutilisant les modules `prix`, `ligne` et `remise`. Le code va dans le module `panier`, à déclarer public dans `src/lib.rs`.

## Comportement attendu

- Les articles sont traités dans l'ordre. Pour chacun : lire le prix, calculer la ligne, puis l'ajouter à la somme.
- **La remise est appliquée une seule fois, sur la somme**, jamais article par article.
- La première erreur rencontrée est renvoyée, avec la position de l'article en partant de 0.
- Si la somme dépasse `u64::MAX` → `Depassement`.
- Le pourcentage est vérifié en dernier, y compris pour un panier vide.
- Panier vide avec un pourcentage valide → `Ok(0)`.
- Les fonctions existantes sont appelées, pas recopiées.

## Exemples

| Articles (prix, quantité) | Remise | Sortie |
|---|---|---|
| `("12,50", 2)`, `("3,33", 1)` | 10 | `Ok(2550)` |
| `("0,05", 1)`, `("0,05", 1)` | 10 | `Ok(9)` |
| aucun | 10 | `Ok(0)` |
| aucun | 101 | `Err(Remise(PourcentageInvalide))` |
| `("2,00", 1)`, `("abc", 0)` | 0 | `Err(Prix { article: 1, erreur: Format })` |
| `("1,00", 0)` | 101 | `Err(Ligne { article: 0, erreur: QuantiteNulle })` |
| `("184467440737095516,15", 1)`, `("0,01", 1)` | 0 | `Err(Depassement)` |

## Signatures imposées

```rust
pub struct Article<'a> {
    pub prix: &'a str,
    pub quantite: u32,
}

pub enum ErreurPanier {
    Prix { article: usize, erreur: ErreurPrix },
    Ligne { article: usize, erreur: ErreurLigne },
    Remise(ErreurRemise),
    Depassement,
}

pub fn total_panier(articles: &[Article<'_>], remise: u8) -> Result<u64, ErreurPanier>;
```

Tous les types publics dérivent `Debug, Clone, Copy, PartialEq, Eq`.

## Scénarios de test

- Chaque ligne du tableau
- Deux articles en erreur : seul le premier est signalé
- Remise sur la somme et non par article
- Remise de 100 %

## Fichiers à lire en premier

- `Cargo.toml`
- `src/lib.rs`
- `src/prix.rs`, `src/ligne.rs`, `src/remise.rs`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `Cargo.toml`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Frais de livraison, taxes
- Modifier les modules existants

## Dépendances

- #1
- #2
- #3

## Règles de code

- `cargo fmt --check`, `cargo clippy` et `cargo test` sans erreur ni avertissement
- Pas de `unsafe`, `unwrap`, `expect`, `panic!`, `todo!` ni `#[allow]` hors des tests
- Pas de nombre à virgule flottante : les montants sont des `u64` en centimes
- Tests unitaires dans le module, sous `#[cfg(test)]`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard.
