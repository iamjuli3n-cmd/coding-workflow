"""Une ligne de relevé bancaire."""

from dataclasses import dataclass
from datetime import date

COMPTE_PRINCIPAL = "principal"


@dataclass(frozen=True)
class Operation:
    jour: date
    libelle: str
    categorie: str
    montant: int
    compte: str = COMPTE_PRINCIPAL
