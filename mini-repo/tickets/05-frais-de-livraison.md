# 5 : Ajouter les frais de livraison

Feature : panier

## Objectif

Ajouter les frais de livraison au montant à payer. Le code va dans le module `livraison`, à déclarer public dans `src/lib.rs`.

## Comportement attendu

- Les frais de livraison sont de 4,90 €.
- La livraison est offerte à partir de 50,00 € d'achats, ce montant compris.
- Le résultat est le total après remise, plus les frais s'il y en a.
- Le total après remise n'est jamais supérieur au total avant remise.

## Exemples

| Total avant remise | Total après remise | Sortie |
|---|---|---|
| 6000 | 5500 | 5500 |
| 5000 | 5000 | 5000 |
| 3000 | 2700 | 3190 |
| 0 | 0 | 490 |

## Signatures imposées

```rust
pub fn total_avec_livraison(total_avant_remise: u64, total_apres_remise: u64) -> u64;
```

Aucun nouveau type public.

## Scénarios de test

- Livraison offerte
- Livraison payante
- Montant exactement au seuil
- Totaux nuls

## Fichiers à lire en premier

- `Cargo.toml`
- `src/lib.rs`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `Cargo.toml`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Livraison à l'étranger ou selon le poids

## Dépendances

Aucune

## Règles de code

- `cargo fmt --check`, `cargo clippy` et `cargo test` sans erreur ni avertissement
- Pas de `unsafe`, `unwrap`, `expect`, `panic!`, `todo!` ni `#[allow]` hors des tests
- Pas de nombre à virgule flottante : les montants sont des `u64` en centimes
- Tests unitaires dans le module, sous `#[cfg(test)]`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard.
