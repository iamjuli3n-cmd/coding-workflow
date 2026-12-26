//! Lecture d'un prix écrit à la française.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ErreurPrix {
    Vide,
    Format,
    TropGrand,
}

pub fn lire_prix(texte: &str) -> Result<u64, ErreurPrix> {
    let texte = texte.trim();
    if texte.is_empty() {
        return Err(ErreurPrix::Vide);
    }
    let (euros, centimes) = match texte.split_once(',') {
        None => (texte, 0),
        Some((euros, centimes)) => (euros, lire_centimes(centimes)?),
    };
    if euros.is_empty() || !euros.bytes().all(|c| c.is_ascii_digit()) {
        return Err(ErreurPrix::Format);
    }
    let euros: u64 = euros.parse().map_err(|_| ErreurPrix::TropGrand)?;
    euros
        .checked_mul(100)
        .and_then(|total| total.checked_add(centimes))
        .ok_or(ErreurPrix::TropGrand)
}

fn lire_centimes(texte: &str) -> Result<u64, ErreurPrix> {
    match texte.as_bytes() {
        [d @ b'0'..=b'9'] => Ok(u64::from(d - b'0') * 10),
        [d @ b'0'..=b'9', u @ b'0'..=b'9'] => Ok(u64::from(d - b'0') * 10 + u64::from(u - b'0')),
        _ => Err(ErreurPrix::Format),
    }
}
