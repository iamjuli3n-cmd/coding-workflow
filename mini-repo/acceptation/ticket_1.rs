use panier::prix::ErreurPrix::{Format, TropGrand, Vide};
use panier::prix::lire_prix;

#[test]
fn zero_un_ou_deux_chiffres_apres_la_virgule() {
    assert_eq!(lire_prix("12"), Ok(1200));
    assert_eq!(lire_prix("12,5"), Ok(1250));
    assert_eq!(lire_prix("12,50"), Ok(1250));
    assert_eq!(lire_prix("12,05"), Ok(1205));
    assert_eq!(lire_prix("0"), Ok(0));
}

#[test]
fn zeros_en_tete_acceptes() {
    assert_eq!(lire_prix("007"), Ok(700));
    assert_eq!(lire_prix("00000000000000000000000001,20"), Ok(120));
}

#[test]
fn blancs_autour_ignores() {
    assert_eq!(lire_prix(" 007 "), Ok(700));
    assert_eq!(lire_prix("\t3,20\n"), Ok(320));
}

#[test]
fn blancs_ailleurs_refuses() {
    for texte in ["1 000", "12 ,50", "12, 50", "12,5 0"] {
        assert_eq!(lire_prix(texte), Err(Format), "{texte:?}");
    }
}

#[test]
fn texte_vide() {
    for texte in ["", " ", "\t\n"] {
        assert_eq!(lire_prix(texte), Err(Vide), "{texte:?}");
    }
}

#[test]
fn formes_refusees() {
    for texte in [
        "12.50", "12,", ",50", ",", "1,234", "1,2,3", "-3", "+3", "3,-5", "5 €", "abc", "1a", "1,a",
    ] {
        assert_eq!(lire_prix(texte), Err(Format), "{texte:?}");
    }
}

#[test]
fn chiffres_d_un_autre_alphabet_refuses() {
    // « 12 » en chiffres arabes orientaux, puis après la virgule.
    for texte in ["\u{0661}\u{0662}", "1,\u{0665}"] {
        assert_eq!(lire_prix(texte), Err(Format), "{texte:?}");
    }
}

#[test]
fn plus_grand_prix() {
    assert_eq!(lire_prix("184467440737095516,15"), Ok(u64::MAX));
    assert_eq!(lire_prix("184467440737095516,16"), Err(TropGrand));
    assert_eq!(lire_prix("184467440737095517"), Err(TropGrand));
    assert_eq!(lire_prix("99999999999999999999999999"), Err(TropGrand));
}

#[test]
fn mal_forme_passe_avant_trop_grand() {
    for texte in [
        "99999999999999999999999999,",
        "99999999999999999999999999,123",
    ] {
        assert_eq!(lire_prix(texte), Err(Format), "{texte:?}");
    }
}
