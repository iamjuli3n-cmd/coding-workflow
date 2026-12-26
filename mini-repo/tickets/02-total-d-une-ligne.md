# 2 : Calculer le total d'une ligne

Feature : panier

## Objectif

Multiplier un prix unitaire par une quantité, sans jamais donner un résultat faux. Le code va dans le module `ligne`, à déclarer public dans `src/lib.rs`.

## Comportement attendu

- Le total est `prix_unitaire × quantite`, en centimes.
- Quantité nulle → `QuantiteNulle`, quel que soit le prix.
- Résultat supérieur à `u64::MAX` → `Depassement`.
- Un prix nul est accepté.

## Exemples

| Prix unitaire | Quantité | Sortie |
|---|---|---|
| 1250 | 3 | `Ok(3750)` |
| 0 | 5 | `Ok(0)` |
| 1250 | 0 | `Err(QuantiteNulle)` |
| `u64::MAX` | 1 | `Ok(u64::MAX)` |
| `u64::MAX` | 2 | `Err(Depassement)` |

## Signatures imposées

```rust
pub struct Ligne {
    pub prix_unitaire: u64,
    pub quantite: u32,
}

pub enum ErreurLigne {
    QuantiteNulle,
    Depassement,
}

pub fn total_ligne(ligne: &Ligne) -> Result<u64, ErreurLigne>;
```

Tous les types publics dérivent `Debug, Clone, Copy, PartialEq, Eq`.

## Scénarios de test

- Cas courant
- Prix nul
- Quantité nulle
- Juste à la limite, puis au-delà

## Fichiers à lire en premier

- `Cargo.toml`
- `src/lib.rs`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `Cargo.toml`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Remise
- Lecture d'un prix écrit en texte

## Dépendances

Aucune

## Règles de code

- `cargo fmt --check`, `cargo clippy` et `cargo test` sans erreur ni avertissement
- Pas de `unsafe`, `unwrap`, `expect`, `panic!`, `todo!` ni `#[allow]` hors des tests
- Pas de nombre à virgule flottante : les montants sont des `u64` en centimes
- Tests unitaires dans le module, sous `#[cfg(test)]`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard.
