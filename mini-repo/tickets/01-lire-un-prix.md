# 1 : Lire un prix

Feature : panier

## Objectif

Convertir un prix écrit à la française en un nombre de centimes. Le code va dans le module `prix`, à déclarer public dans `src/lib.rs`.

## Comportement attendu

- Un prix est composé d'au moins un chiffre, puis éventuellement d'une virgule suivie d'un ou deux chiffres.
- Un seul chiffre après la virgule compte pour des dizaines de centimes.
- Seuls les chiffres de `0` à `9` sont acceptés. Les zéros en tête sont acceptés.
- Les blancs au début et à la fin sont ignorés, au sens de `str::trim`. Ailleurs, ils sont refusés.
- Texte vide ou fait seulement de blancs → `Vide`.
- Tout autre texte mal formé → `Format`, même si le nombre est aussi trop grand.
- Prix bien formé dont les centimes dépassent `u64::MAX` → `TropGrand`.

## Exemples

| Entrée | Sortie |
|---|---|
| `"12,50"` | `Ok(1250)` |
| `"12,5"` | `Ok(1250)` |
| `" 007 "` | `Ok(700)` |
| `""` | `Err(Vide)` |
| `"12.50"`, `"12,"`, `",50"`, `"1,234"`, `"-3"`, `"5 €"`, `"1 000"` | `Err(Format)` |
| `"184467440737095516,15"` | `Ok(18446744073709551615)` |
| `"184467440737095516,16"` | `Err(TropGrand)` |

## Signatures imposées

```rust
pub enum ErreurPrix {
    Vide,
    Format,
    TropGrand,
}

pub fn lire_prix(texte: &str) -> Result<u64, ErreurPrix>;
```

Tous les types publics dérivent `Debug, Clone, Copy, PartialEq, Eq`.

## Scénarios de test

- Avec zéro, un et deux chiffres après la virgule
- Blancs autour, blancs au milieu, texte vide
- Chaque forme refusée du tableau
- Plus grand prix accepté, puis un centime de plus
- Chiffres d'un autre alphabet refusés

## Fichiers à lire en premier

- `Cargo.toml`
- `src/lib.rs`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `Cargo.toml`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Symbole monétaire, prix négatif, séparateur de milliers
- Affichage d'un prix

## Dépendances

Aucune

## Règles de code

- `cargo fmt --check`, `cargo clippy` et `cargo test` sans erreur ni avertissement
- Pas de `unsafe`, `unwrap`, `expect`, `panic!`, `todo!` ni `#[allow]` hors des tests
- Pas de nombre à virgule flottante : les montants sont des `u64` en centimes
- Tests unitaires dans le module, sous `#[cfg(test)]`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard.
