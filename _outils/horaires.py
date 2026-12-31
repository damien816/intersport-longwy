"""Horaires exceptionnels du magasin (décision de Damien du 21/12/2026).

Chaque ligne disparaît d'elle-même des fichiers du stock une fois la date passée. À tenir à jour en même temps
que index.html (JSON-LD specialOpeningHoursSpecification, tableau des horaires, FAQ) et llms.txt.
"""
EXCEPTIONS = [  # (date, texte)
    ('2026-12-24', 'jeudi 24 décembre 2026 : 9 h – 17 h 30'),
    ('2026-12-25', 'vendredi 25 décembre 2026 : fermé'),
    ('2026-12-31', 'jeudi 31 décembre 2026 : 9 h – 17 h 30'),
    ('2027-01-01', 'vendredi 1er janvier 2027 : fermé'),
]


def fin_validite(aujourdhui):
    """Jour du prochain relevé attendu (lundi au samedi, hors fermeture exceptionnelle)."""
    import datetime
    fermes = {d for d, t in EXCEPTIONS if 'fermé' in t}
    j = datetime.date.fromisoformat(aujourdhui)
    while True:
        j += datetime.timedelta(days=1)
        if j.weekday() != 6 and j.isoformat() not in fermes:
            return j.isoformat()


def exceptions(aujourdhui):
    """« jeudi 24 décembre 2026 : 9 h – 17 h 30 ; … » pour les dates à venir, ou chaîne vide."""
    return ' ; '.join(t for d, t in EXCEPTIONS if d >= aujourdhui)
