//! Total d'un panier.

use crate::ligne::{ErreurLigne, Ligne, total_ligne};
use crate::prix::{ErreurPrix, lire_prix};
use crate::remise::{ErreurRemise, appliquer_remise};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Article<'a> {
    pub prix: &'a str,
    pub quantite: u32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ErreurPanier {
    Prix { article: usize, erreur: ErreurPrix },
    Ligne { article: usize, erreur: ErreurLigne },
    Remise(ErreurRemise),
    Depassement,
}

pub fn total_panier(articles: &[Article<'_>], remise: u8) -> Result<u64, ErreurPanier> {
    let mut somme: u64 = 0;
    for (article, saisi) in articles.iter().enumerate() {
        let prix_unitaire =
            lire_prix(saisi.prix).map_err(|erreur| ErreurPanier::Prix { article, erreur })?;
        let ligne = Ligne {
            prix_unitaire,
            quantite: saisi.quantite,
        };
        let total =
            total_ligne(&ligne).map_err(|erreur| ErreurPanier::Ligne { article, erreur })?;
        somme = somme.checked_add(total).ok_or(ErreurPanier::Depassement)?;
    }
    appliquer_remise(somme, remise).map_err(ErreurPanier::Remise)
}
