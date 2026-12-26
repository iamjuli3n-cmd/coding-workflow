use panier::ligne::ErreurLigne::{Depassement, QuantiteNulle};
use panier::ligne::{ErreurLigne, Ligne, total_ligne};

fn total(prix_unitaire: u64, quantite: u32) -> Result<u64, ErreurLigne> {
    total_ligne(&Ligne {
        prix_unitaire,
        quantite,
    })
}

#[test]
fn cas_courants() {
    assert_eq!(total(1250, 3), Ok(3750));
    assert_eq!(total(1250, 1), Ok(1250));
    assert_eq!(total(10_000_000_000, 7), Ok(70_000_000_000));
}

#[test]
fn prix_nul_accepte() {
    assert_eq!(total(0, 5), Ok(0));
}

#[test]
fn quantite_nulle_refusee_quel_que_soit_le_prix() {
    for prix in [0, 1250, u64::MAX] {
        assert_eq!(total(prix, 0), Err(QuantiteNulle));
    }
}

#[test]
fn limite_et_depassement() {
    assert_eq!(total(u64::MAX, 1), Ok(u64::MAX));
    assert_eq!(total(u64::MAX / 5, 5), Ok(u64::MAX));
    assert_eq!(total(u64::MAX / 5 + 1, 5), Err(Depassement));
    assert_eq!(total(u64::MAX, 2), Err(Depassement));
    assert_eq!(total(u64::MAX, u32::MAX), Err(Depassement));
}
