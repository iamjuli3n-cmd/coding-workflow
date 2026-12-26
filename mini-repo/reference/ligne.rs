//! Total d'une ligne du panier.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Ligne {
    pub prix_unitaire: u64,
    pub quantite: u32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ErreurLigne {
    QuantiteNulle,
    Depassement,
}

pub fn total_ligne(ligne: &Ligne) -> Result<u64, ErreurLigne> {
    if ligne.quantite == 0 {
        return Err(ErreurLigne::QuantiteNulle);
    }
    ligne
        .prix_unitaire
        .checked_mul(u64::from(ligne.quantite))
        .ok_or(ErreurLigne::Depassement)
}
