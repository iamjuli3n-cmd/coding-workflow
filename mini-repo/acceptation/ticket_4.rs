use panier::ligne::ErreurLigne;
use panier::panier::{Article, ErreurPanier, total_panier};
use panier::prix::ErreurPrix;
use panier::remise::ErreurRemise;

const MAXIMUM: &str = "184467440737095516,15";

fn total(articles: &[(&str, u32)], remise: u8) -> Result<u64, ErreurPanier> {
    let articles: Vec<Article<'_>> = articles
        .iter()
        .map(|&(prix, quantite)| Article { prix, quantite })
        .collect();
    total_panier(&articles, remise)
}

#[test]
fn somme_des_articles() {
    assert_eq!(total(&[("12,50", 2), ("3,33", 1)], 0), Ok(2833));
    assert_eq!(total(&[("12,50", 2), ("3,33", 1)], 10), Ok(2550));
    assert_eq!(total(&[("12,50", 2), ("3,33", 1)], 100), Ok(0));
}

#[test]
fn remise_appliquee_une_seule_fois_sur_la_somme() {
    assert_eq!(total(&[("0,05", 1), ("0,05", 1)], 10), Ok(9));
}

#[test]
fn panier_vide() {
    assert_eq!(total(&[], 10), Ok(0));
    assert_eq!(
        total(&[], 101),
        Err(ErreurPanier::Remise(ErreurRemise::PourcentageInvalide))
    );
}

#[test]
fn erreur_de_prix_avant_erreur_de_quantite() {
    assert_eq!(
        total(&[("2,00", 1), ("abc", 0)], 0),
        Err(ErreurPanier::Prix {
            article: 1,
            erreur: ErreurPrix::Format
        })
    );
}

#[test]
fn seule_la_premiere_erreur_est_signalee() {
    assert_eq!(
        total(&[("1,00", 0), ("abc", 1)], 0),
        Err(ErreurPanier::Ligne {
            article: 0,
            erreur: ErreurLigne::QuantiteNulle
        })
    );
    assert_eq!(
        total(&[("1,00", 1), ("", 1), ("abc", 1)], 0),
        Err(ErreurPanier::Prix {
            article: 1,
            erreur: ErreurPrix::Vide
        })
    );
}

#[test]
fn pourcentage_verifie_en_dernier() {
    assert_eq!(
        total(&[("1,00", 0)], 101),
        Err(ErreurPanier::Ligne {
            article: 0,
            erreur: ErreurLigne::QuantiteNulle
        })
    );
    assert_eq!(
        total(&[(MAXIMUM, 1), ("0,01", 1)], 101),
        Err(ErreurPanier::Depassement)
    );
}

#[test]
fn depassement() {
    assert_eq!(total(&[(MAXIMUM, 1)], 0), Ok(u64::MAX));
    assert_eq!(
        total(&[(MAXIMUM, 1), ("0,01", 1)], 0),
        Err(ErreurPanier::Depassement)
    );
    // Le dépassement d'une ligne garde sa position.
    assert_eq!(
        total(&[("1", 1), (MAXIMUM, 2)], 0),
        Err(ErreurPanier::Ligne {
            article: 1,
            erreur: ErreurLigne::Depassement
        })
    );
    // Il est rencontré avant l'erreur de l'article suivant.
    assert_eq!(
        total(&[(MAXIMUM, 1), ("0,01", 1), ("abc", 1)], 0),
        Err(ErreurPanier::Depassement)
    );
}
