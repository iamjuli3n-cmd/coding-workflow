//! Remise en pourcentage.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ErreurRemise {
    PourcentageInvalide,
}

pub fn appliquer_remise(montant: u64, pourcentage: u8) -> Result<u64, ErreurRemise> {
    if pourcentage > 100 {
        return Err(ErreurRemise::PourcentageInvalide);
    }
    let p = u64::from(pourcentage);
    // Calcul en deux parties pour ne jamais dépasser `montant`, donc jamais `u64::MAX`.
    let remise = montant / 100 * p + (montant % 100 * p + 50) / 100;
    Ok(montant - remise)
}
