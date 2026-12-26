//! Frais de livraison. Une des deux lectures possibles du ticket 5, volontairement ambigu.

const FRAIS: u64 = 490;
const SEUIL_OFFERT: u64 = 5000;

pub fn total_avec_livraison(total_avant_remise: u64, total_apres_remise: u64) -> u64 {
    if total_avant_remise >= SEUIL_OFFERT {
        total_apres_remise
    } else {
        total_apres_remise + FRAIS
    }
}
