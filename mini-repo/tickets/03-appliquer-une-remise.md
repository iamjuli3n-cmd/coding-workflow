# 3 : Appliquer une remise

Feature : panier

## Objectif

Retirer un pourcentage à un montant, avec un arrondi précis. Le code va dans le module `remise`, à déclarer public dans `src/lib.rs`.

## Comportement attendu

- On calcule d'abord la remise : `montant × pourcentage / 100`.
- **C'est la remise qui est arrondie**, au centime le plus proche. Un demi-centime exact est arrondi vers le haut.
- Le résultat est `montant - remise arrondie`.
- Pourcentage supérieur à 100 → `PourcentageInvalide`.
- Tout montant `u64` est accepté : aucun calcul intermédiaire ne doit déborder.

## Exemples

| Montant | Pourcentage | Remise exacte | Sortie |
|---|---|---|---|
| 1000 | 10 | 100 | `Ok(900)` |
| 999 | 10 | 99,9 | `Ok(899)` |
| 333 | 50 | 166,5 | `Ok(166)` |
| 1 | 49 | 0,49 | `Ok(1)` |
| 1 | 50 | 0,5 | `Ok(0)` |
| `u64::MAX` | 100 | `u64::MAX` | `Ok(0)` |
| 1000 | 101 | - | `Err(PourcentageInvalide)` |

## Signatures imposées

```rust
pub enum ErreurRemise {
    PourcentageInvalide,
}

pub fn appliquer_remise(montant: u64, pourcentage: u8) -> Result<u64, ErreurRemise>;
```

Tous les types publics dérivent `Debug, Clone, Copy, PartialEq, Eq`.

## Scénarios de test

- Chaque ligne du tableau
- 0 % et 100 %
- Montant nul
- `u64::MAX` avec 0, 50 et 100 %

## Fichiers à lire en premier

- `Cargo.toml`
- `src/lib.rs`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `Cargo.toml`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Remise en euros, plusieurs remises cumulées

## Dépendances

Aucune

## Règles de code

- `cargo fmt --check`, `cargo clippy` et `cargo test` sans erreur ni avertissement
- Pas de `unsafe`, `unwrap`, `expect`, `panic!`, `todo!` ni `#[allow]` hors des tests
- Pas de nombre à virgule flottante : les montants sont des `u64` en centimes
- Tests unitaires dans le module, sous `#[cfg(test)]`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard.
