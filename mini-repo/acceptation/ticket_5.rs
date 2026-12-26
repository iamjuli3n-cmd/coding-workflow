use panier::livraison::total_avec_livraison;

#[test]
fn livraison_offerte() {
    assert_eq!(total_avec_livraison(6000, 5500), 5500);
    assert_eq!(total_avec_livraison(u64::MAX, u64::MAX), u64::MAX);
}

#[test]
fn seuil_compris() {
    assert_eq!(total_avec_livraison(5000, 5000), 5000);
    assert_eq!(total_avec_livraison(4999, 4999), 5489);
}

#[test]
fn livraison_payante() {
    assert_eq!(total_avec_livraison(3000, 2700), 3190);
    assert_eq!(total_avec_livraison(0, 0), 490);
}
