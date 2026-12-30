"""Choix des opérations selon leur date."""

from calendar import monthrange
from collections.abc import Iterable
from datetime import date

from depenses.operation import Operation


def bornes_du_mois(annee: int, mois: int) -> tuple[date, date]:
    """Premier et dernier jour du mois."""
    return date(annee, mois, 1), date(annee, mois, monthrange(annee, mois)[1])


def operations_entre(operations: Iterable[Operation], debut: date, fin: date) -> list[Operation]:
    return [o for o in operations if debut <= o.jour <= fin]
