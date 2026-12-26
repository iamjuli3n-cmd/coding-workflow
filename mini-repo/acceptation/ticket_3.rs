use panier::remise::ErreurRemise::PourcentageInvalide;
use panier::remise::appliquer_remise;

#[test]
fn remise_exacte() {
    assert_eq!(appliquer_remise(1000, 10), Ok(900));
    assert_eq!(appliquer_remise(2000, 25), Ok(1500));
}

#[test]
fn remise_arrondie_au_plus_proche() {
    assert_eq!(appliquer_remise(999, 10), Ok(899)); // remise de 99,9
    assert_eq!(appliquer_remise(1, 49), Ok(1)); // remise de 0,49
    assert_eq!(appliquer_remise(101, 1), Ok(100)); // remise de 1,01
}

#[test]
fn demi_centime_de_remise_arrondi_vers_le_haut() {
    assert_eq!(appliquer_remise(333, 50), Ok(166)); // remise de 166,5
    assert_eq!(appliquer_remise(1, 50), Ok(0)); // remise de 0,5
    assert_eq!(appliquer_remise(50, 1), Ok(49)); // remise de 0,5
}

#[test]
fn zero_et_cent_pour_cent() {
    for montant in [0, 1, 999, u64::MAX] {
        assert_eq!(appliquer_remise(montant, 0), Ok(montant));
        assert_eq!(appliquer_remise(montant, 100), Ok(0));
    }
}

#[test]
fn tres_grand_montant() {
    assert_eq!(
        appliquer_remise(u64::MAX, 50),
        Ok(9_223_372_036_854_775_807)
    );
    // Un nombre à virgule flottante perdrait les derniers chiffres.
    assert_eq!(appliquer_remise(9_007_199_254_740_993, 100), Ok(0));
    assert_eq!(
        appliquer_remise(9_007_199_254_740_993, 0),
        Ok(9_007_199_254_740_993)
    );
    assert_eq!(
        appliquer_remise(1_000_000_000_000_000_001, 10),
        Ok(900_000_000_000_000_001)
    );
}

#[test]
fn pourcentage_invalide() {
    for (montant, pourcentage) in [(1000, 101), (1000, 255), (0, 101)] {
        assert_eq!(
            appliquer_remise(montant, pourcentage),
            Err(PourcentageInvalide)
        );
    }
}
