"""Données de recherche ajoutées au stock publié (demande de Damien du 15/12/2026) :
modèle courant, type d'article en clair, couleur en clair, système de pointure et
correspondance EU (seulement depuis le tableau officiel de la marque).

Aucune de ces fonctions ne touche aux prix ni aux quantités."""
import re

# ---------------------------------------------------------------- chaussures

def reparer_accents(s):
    """Libellés de rayon mal encodés par l'export (« Ã€ AIR » -> « À AIR »)."""
    for a, b in (('Ã€', 'À'), ('Ãˆ', 'È'), ('Ã‰', 'É'), ('Ã¨', 'è'), ('Ã©', 'é'), ('ÃŠ', 'Ê')):
        s = s.replace(a, b)
    return s


FAMILLES_ACCESSOIRES = {'ENTRETIEN', 'LACETS', 'SEMELLES', 'CHAUSSETTES', 'COUVRE-CHAUSSURES', 'BAGAGERIE',
                        'CRAMPONS/LACETS', 'LACETS/CRAMPONS'}
RAYONS_CHAUSSURES = [
    (r'^CHAUSSURES LOISIRS / (RETRO-BASKET|RETRO-TENNIS|RETRO/EVO-RUNNING|TOILE|SKATE)', 'baskets'),
    (r'^CHAUSSURES LOISIRS / MULTI-ACTIVITE', 'chaussures multi-activités'),
    (r'^CHAUSSURES LOISIRS / BRUN', 'chaussures de ville et boots'),
    (r'^CHAUSSURES LOISIRS / BEBE', 'chaussures bébé'),
    (r'^CHAUSSURES LOISIRS / CLAQUETTES', 'claquettes'),
    (r'^CHAUSSURES LOISIRS / SANDALES', 'sandales'),
    (r'^RUNNING / [^/]+ / ROUTE', 'chaussures de running'),
    (r'^RUNNING / [^/]+ / TRAIL', 'chaussures de trail'),
    (r'^RUNNING / [^/]+ / ATHLETISME', "pointes d'athlétisme"),
    (r'^FOOTBALL / [^/]+ / (MOULEES|STABILISEES|VISSEES)', 'chaussures de football à crampons'),
    (r'^FOOTBALL / [^/]+ / INDOOR', 'chaussures de football en salle'),
    (r'^SKI ET SNOW MATERIEL / CHAUSSURES', 'chaussures de ski'),
    (r'^(NATATION|PISCINE PLAGE) / CLAQUETTES', 'claquettes'),
    (r"^(NATATION|SPORTS D'EAU|SPORTS D EAU) / CHAUSSONS", "chaussons d'eau"),
    (r'^PLAGE / [^/]+ / TONGUES', 'tongs'),
    (r'^RANDONNEE / [^/]+ / TIGE', 'chaussures de randonnée'),
    (r'^RANDONNEE / [^/]+ / SANDALES', 'sandales'),
    (r'^RANDONNEE / [^/]+ / BOTTES', 'bottes de pluie'),
]
# rayons où il y a des chaussures et autre chose : on regarde la grille de tailles
RAYONS_MIXTES = {
    'BASKETBALL': 'chaussures de basketball', 'TENNIS': 'chaussures de tennis',
    'HANDBALL': 'chaussures de handball', 'VOLLEYBALL': 'chaussures de volleyball',
    'TRAINING': 'chaussures de training', 'AUTRES SPORTS DE RAQUETTES': 'chaussures de sport en salle',
    'SPORT DE RAQUETTE': 'chaussures de sport en salle', 'CHAUSSURES': 'chaussures',
    'RANDONNEE': 'chaussures', '': 'chaussures',
}
MOTS_TEXTILE = re.compile(r'JEAN|PANT|SHORT|\bTEE\b|T-SHIRT|SHIRT|SWEAT|VESTE|JACKET|LEGGING|TIGHT|CHAUSSETTE|SOCK|'
                          r'\bGANTS?\b|GLOVE|BONNET|MAILLOT|JERSEY|BRA\b|BRASSIERE|ROBE|JUPE|COLLANT|POLO|HOODIE|'
                          r'\bTOP\b|BOXER|SLIP|CALECON|CASQUETTE|\bCAP\b|\bSAC\b|\bBAG\b|DOUDOUNE|PARKA|BLOUSON|'
                          r'MANCHON|GENOUILL|PROTEGE|PROTECTION|TAPIS|BALLON|\bBALL\b|RAQUETTE')
TAILLE_PIED = re.compile(r'^(\d{1,2})(?:[,.](\d))?(?: (\d)/(\d))?([CY+]?)$')


def valeur_pointure(lab):
    m = TAILLE_PIED.match(lab.strip())
    if not m:
        return None, None
    v = int(m.group(1)) + (int(m.group(2)) / 10 if m.group(2) else 0)
    if m.group(3):
        v += int(m.group(3)) / int(m.group(4))
    return v, m.group(5)


def grille_chaussure(grille):
    labs = [x for x in grille if x and x not in ('TU', '***')]
    if len(labs) < 2:
        return False
    vals = [valeur_pointure(x) for x in labs]
    if any(v is None for v, _ in vals):
        return False
    if any(s in ('C', 'Y') for _, s in vals):
        return True
    if any(re.search(r' \d/\d', x) for x in labs):
        return True
    nombres = [v for v, _ in vals]
    demis = [v for v in nombres if abs(v - round(v)) > 0.01]
    if demis and (all(3 <= v <= 22 for v in nombres) or all(16 <= v <= 56 for v in nombres)):
        return True
    entiers = [int(v) for v in nombres]
    if all(17 <= v <= 50 for v in entiers) and any(v % 2 for v in entiers) and len(entiers) >= 3 \
            and max(entiers) - min(entiers) == len(set(entiers)) - 1 and min(entiers) >= 19:
        return True  # pointures consécutives (36, 37, 38…) : pas des tailles de vêtement (34, 36, 38…)
    return False


def chaussure(rayon, article, grille):
    """Renvoie le type de chaussure en clair, ou None si l'article n'est pas une paire de chaussures."""
    r, a = (rayon or '').upper(), (article or '').upper()
    parts = r.split(' / ')
    if any(p in FAMILLES_ACCESSOIRES for p in parts[1:]) or re.search(r'HOUSSE|SEMELLE|LACETS? ', a + ' '):
        return None
    if r == 'CHAUSSURES':  # univers seul : tout est chaussure sauf les produits d'entretien (taille unique)
        if not [x for x in (grille or []) if x not in ('TU', '***')]:
            return None
    for motif, nom in RAYONS_CHAUSSURES:
        if re.search(motif, r):
            return nom
    univers = r.split(' / ')[0]
    generique = univers in RAYONS_MIXTES and (r.count(' / ') == 0 or r.split(' / ')[1] in (
        'HOMME', 'FEMME', 'GARCON', 'FILLE', 'JUNIOR', 'ADULTE', 'CHAUSSURES', 'STABILITE'))
    if not generique:
        return None
    if r.count(' / ') == 2 and r.split(' / ')[2] not in ('HOMME', 'FEMME', 'GARCON', 'FILLE', 'JUNIOR',
                                                         'ADULTE', 'STABILITE'):
        return None  # ex. BASKETBALL / HOMME / MAILLOT
    if r != 'CHAUSSURES' and not grille_chaussure(grille or []) and not re.search(r'CHAUSSURE', a):
        return None
    if MOTS_TEXTILE.search(a):
        return None
    if RAYONS_MIXTES.get(univers) != 'chaussures':
        return RAYONS_MIXTES[univers]
    vals = [valeur_pointure(x)[0] for x in (grille or []) if valeur_pointure(x)[0] is not None]
    if vals and all(20 <= v <= 33 for v in vals) and any(abs(v - round(v)) > 0.01 for v in vals) \
            and re.search(r'BOA|SKI|\bX\d|ALLTRACK|PREMIO|MACH|SUPRA|PEARL|\b\d{2,3}\b', a):
        return 'chaussures de ski'  # pointures Mondopoint (24,5 ; 25,5…)
    if re.search(r'\bTRAIL\b|GTX|TERREX|AGRAVIC', a):
        return 'chaussures de trail ou de randonnée'
    if re.search(r'RUNNING|\bRUN\b', a):
        return 'chaussures de running'
    if re.search(r'\b(FG|MG|AG|SG)\b', a):
        return 'chaussures de football à crampons'
    if re.search(r'\bIC\b|INDOOR|\bIN\b', a):
        return 'chaussures de football en salle'
    if re.search(r'SLIDE|CLAQUETTE', a):
        return 'claquettes'
    if re.search(r'TONG|FLIP', a):
        return 'tongs'
    if re.search(r'CLOG|SABOT|CROCS|CLASSIC', a) and re.search(r'CROCS', a + ' ' + r):
        return 'sabots'
    if 'CHAUSSON' in a:
        return "chaussons d'escalade"
    return 'chaussures de sport ou baskets'


# ---------------------------------------------------------------- type d'article en clair

REMPLACEMENTS = [
    (r'\bTEE SHIRT\b', 't-shirt'), (r'\bMC\b', 'manches courtes'), (r'\bML\b', 'manches longues'),
    (r'SWEAT ENFILLABLE CAPUCHE', 'sweat à capuche'), (r'SWEAT ZIPPE CAPUCHE', 'sweat zippé à capuche'),
    (r'SWEAT ENFILLABLE COL ROND', 'sweat col rond'), (r'SWEAT ZIPPE', 'sweat zippé'),
    (r'SHORT/BERMUDA', 'short ou bermuda'),
]


def type_article(rayon, article, nom_chaussure, blouson):
    if nom_chaussure:
        return nom_chaussure
    a = (article or '').upper()
    if blouson:
        if 'DOUDOUNE' in a or 'PUFFER' in a or 'DOWN' in a or 'PADDED' in a:
            return 'doudoune'
        if 'PARKA' in a:
            return 'parka'
        return 'blouson, doudoune ou parka'
    parts = [p for p in (rayon or '').split(' / ') if p]
    if len(parts) < 2:
        return None
    t = parts[-1] if parts[-1] not in ('HOMME', 'FEMME', 'GARCON', 'FILLE', 'JUNIOR', 'ADULTE') else parts[-2]
    for motif, rep in REMPLACEMENTS:
        t = re.sub(motif, rep, t)
    return t.lower()


# ---------------------------------------------------------------- modèle

GARDER_MAJ = {'ACG', 'GTX', 'FG', 'MG', 'AG', 'TF', 'IC', 'SG', 'GT', 'LE', 'SE', 'PRM', 'NN', 'OG', 'II', 'III',
              'IV', 'VI', 'VII', 'TR', 'CL', 'XT', 'RS', 'XR', 'GS', 'PS', 'TD', 'LTD', 'SL', 'UA', 'TNF', 'NMD',
              'ZX', 'RBD', 'NB', 'DRI-FIT', 'AC', 'LO', 'HI', 'EVO', 'SC', 'MX', 'GX', 'XL', 'EL'}
SEXE = r"(MEN'S|WOMEN'S|WMNS|MENS|WOMENS|BOYS'|GIRLS'|KIDS'|BIG KIDS'|LITTLE KIDS'|BABY/TODDLER|BABY|TODDLER)"


def modele(marque, article, est_chaussure):
    a = ' '.join((article or '').upper().split())
    a = re.sub(r'^\d{5,7}\s+', '', a)  # code style fournisseur en tête (ex. 687977)
    a = re.sub(r"\bNK\b", 'NIKE', a)
    a = ' '.join(re.sub(r'\b' + SEXE + r'(?=\s|$)', ' ', a).split())
    a = re.sub(r'^(?:[UMWBGKJY]|JR)\s+', '', a)  # U, M, W, JR… en tête
    m = (marque or '').upper()
    for b in {m, m.replace(' ', ''), 'NIKE'} if m == 'NIKE' else {m}:
        if b:
            a = re.sub(r'^' + re.escape(b) + r'\s+', '', a)
    if est_chaussure:
        a = re.sub(r'\s+((ROAD|TRAIL|TRACK)\s+)?(RUNNING|WORKOUT|TRAINING|TENNIS|BASKETBALL|RUN|RU|R)?\s*'
                   r'(SHOES?|SHO|SH|S)?$', '', a)
        a = re.sub(r'\s+(ROAD|TRAIL)\s+RU\w*$', '', a)
    a = re.sub(r'\s+(W|M|U|K|J|JR)$', '', a).strip()
    if not a:
        return None

    def mot(t):
        if t in GARDER_MAJ or re.search(r'\d', t) or not re.search(r'[AEIOUY]', t):
            return t
        return t.capitalize()
    return ' '.join(re.sub(r"[A-Z0-9'.]+", lambda m: mot(m.group(0)), t) for t in a.split())


# ---------------------------------------------------------------- couleur

COULEURS = [  # (motif, couleur en clair) : le motif le plus tôt dans le segment l'emporte
    (r'OFF WHITE|OWHITE|OFF-WHITE|\bSAIL\b|CWHITE|CLOUD WHITE', 'blanc cassé'),
    (r'ECRU', 'écru'), (r'CREAM|CREME|CRWHT|CREWHT', 'crème'), (r'IVORY|IVOIRE', 'ivoire'),
    (r'NAVY|MARINE|\bNAV\b|\bNVY\b|CONAVY|SHANAV|COLLEGIATE NAVY', 'bleu marine'),
    (r'ANTHRACITE|CHARCOAL', 'gris anthracite'),
    (r'WHITE|BLANC|FTWWHT|\bWHT\b|\bWHI\b|WHIT|FTWR WHITE|01WHI', 'blanc'),
    (r'BLACK|NOIR|\bBLK\b|CBLACK|\bBLA\b|01BLA|BLAC\b', 'noir'),
    (r'GREY|GRAY|GRIS|GRETWO|GRY\b|GREONE|GRETHR|GREFOU|GREFIV|GRESIX|IRONMT|\bGRE\b|GRAPHITE', 'gris'),
    (r'SILVER|ARGENT|SILVMT|\bSILV|REFSIL|MSILVE|HALSIL|ALU\b|CHROME|INOX', 'argent'),
    (r'GOLD|\bOR\b|GOLDMT|DORE', 'doré'),
    (r'ROYAL|ROYBLU|ROY\b', 'bleu roi'),
    (r'DENIM|JEAN', 'bleu jean'),
    (r'TURQUOISE|SOLTUR|SEMTUR|\bTUR\b', 'turquoise'),
    (r'BLUE|BLEU|\bBLU\b|DKBLUE|LUCBLU|ICEBLU|GLOBLU|CLESKY|INDIGO|NINDIG|AZUR', 'bleu'),
    (r'KHAKI|KAKI|KHASIX|KHATHR', 'kaki'),
    (r'OLIVE', 'vert olive'),
    (r'LIME|VOLT|LUCLEM|FLUO', 'jaune ou vert fluo'),
    (r'MINT|MENTHE', 'vert menthe'),
    (r'GREEN|VERT|CGREEN|TENGRN', 'vert'),
    (r'BURGUNDY|BORDEAUX|MAROON|\bVIN\b|RED WINE', 'bordeaux'),
    (r'FUCHSIA|FUSHIA', 'fuchsia'),
    (r'CORAIL|CORAL', 'corail'),
    (r'CRIMSON|\bCRIM|\bRED\b|ROUGE|LUCRED|SOLRED|SCARLET|GLOWING RE', 'rouge'),
    (r'PINK|ROSE|CLPINK|BLIPNK|LUCPNK', 'rose'),
    (r'ORANGE', 'orange'),
    (r'YELLOW|JAUNE|SYELLO', 'jaune'),
    (r'PURPLE|VIOLET|PURPUR|SOLPUR|MAUVE|LILAC|LAVEND|LILAS|PRLOIN', 'violet'),
    (r'BROWN|MARRON|DBROWN|CHOCOLATE|COGNAC|WALNUT|TRABRN', 'marron'),
    (r'CAMEL', 'camel'), (r'TAUPE', 'taupe'),
    (r'BEIGE|\bSAND\b|LINEN|NATUREL|NATURAL|BIRCH', 'beige'),
    (r'MULTI|MULTICOLOR|MULTCO|MULTICO', 'multicolore'),
    (r'TRANSPARENT|INCOLORE', 'transparent'),
]
FONCE = re.compile(r'\bDARK\b|\bDK|\bDSH|\bDEEP\b|\bFONCE\b')
CLAIR = re.compile(r'\bLIGHT\b|\bLT\b|\bPALE\b|\bCLAIR\b')
SANS_COULEUR = re.compile(r'^(NS|NON SIGNIFICATIF|UNI|UNICOLOR|ONECOLOR|-|\*+|\* \*|ASSORTIS?|SANS COULEUR|COLOR)$')


def couleur_fr(libelle):
    """Couleurs en clair, dans l'ordre du libellé du fournisseur.
    Renvoie (couleur principale ou None, [autres couleurs]). La principale (premier segment du libellé)
    n'est donnée que si ce segment est reconnu : sinon on ne sait pas de quelle couleur est l'article."""
    s = ' '.join((libelle or '').upper().split())
    s = re.sub(r'^[0-9A-Z]{0,6}\d[0-9A-Z]{0,5}\s+', '', s)  # code couleur en tête (001, 095A, JK3…)
    s = re.sub(r'\bOFF-WHITE\b', 'OFF WHITE', s)
    principale, autres, premier = None, [], True
    for seg in re.split(r'[/,+&-]| ET ', s):
        seg = re.sub(r'^(PUMA|TNF)\s+', '', seg.strip())
        if not seg or SANS_COULEUR.match(seg):
            continue
        best = None
        for motif, nom in COULEURS:
            m = re.search(motif, seg)
            if m and (best is None or m.start() < best[0]):
                best = (m.start(), nom)
        if best:
            nom = best[1]
            if nom in ('bleu', 'gris', 'vert', 'rouge', 'rose', 'marron', 'violet', 'orange', 'jaune'):
                if FONCE.search(seg):
                    nom += ' foncé'
                elif CLAIR.search(seg):
                    nom += ' clair'
            if premier:
                principale = nom
            elif nom != principale and nom not in autres:
                autres.append(nom)
        premier = False
    return principale, autres


# ---------------------------------------------------------------- pointures

# Tableaux officiels Nike (nike.com/size-fit, relevés le 15/12/2026) : homme, femme, enfant.
_US_H = [3.5 + 0.5 * i for i in range(38)]
_EU_H = [35.5, 36, 36.5, 37.5, 38, 38.5, 39, 40, 40.5, 41, 42, 42.5, 43, 44, 44.5, 45, 45.5, 46, 47, 47.5,
         48, 48.5, 49, 49.5, 50, 50.5, 51, 51.5, 52, 52.5, 53, 53.5, 54, 54.5, 55, 55.5, 56, 56.5]
NIKE_HOMME = dict(zip(_US_H, _EU_H))
NIKE_FEMME = {us + 1.5: eu for us, eu in NIKE_HOMME.items()}
_C = [1 + 0.5 * i for i in range(19)]  # 1C … 10C
_EU_C = [16, 16.5, 17, 18, 18.5, 19, 19.5, 20, 21, 21.5, 22, 22.5, 23.5, 24, 25, 25.5, 26, 26.5, 27]
NIKE_C = dict(zip(_C, _EU_C))
NIKE_C.update({10.5: 27.5, 11: 28, 11.5: 28.5, 12: 29.5, 12.5: 30, 13: 31, 13.5: 31.5})
NIKE_Y = {1: 32, 1.5: 33, 2: 33.5, 2.5: 34, 3: 35, 3.5: 35.5, 4: 36, 4.5: 36.5, 5: 37.5, 5.5: 38, 6: 38.5,
          6.5: 39, 7: 40}
SOURCE_NIKE = 'tableau des tailles officiel Nike (nike.com/size-fit)'


def _eu(v):
    return (str(int(v)) if v == int(v) else str(v).replace('.', ','))


def pointure(marque, genre, grille, tailles):
    """Renvoie (systeme, {taille d'origine: pointure EU}, source) pour une paire de chaussures."""
    labs = [x for x in (grille or []) if x and x != 'TU'] or list(tailles)
    vals = [(x,) + valeur_pointure(x) for x in labs]
    if not labs or any(v is None for _, v, _ in vals):
        return None, None, None
    suff = {s for _, _, s in vals}
    if suff & {'C', 'Y'}:
        systeme = 'US enfant'
    elif all(v >= 16 for _, v, _ in vals):
        return 'EU', None, None
    elif all(v <= 22 for _, v, _ in vals):
        systeme = None
    else:
        return 'non précisé', None, None
    m = (marque or '').upper()
    if m != 'NIKE':
        return (systeme or 'US ou UK selon la marque (non précisé)'), None, None
    table, systeme_nike = None, systeme
    if systeme == 'US enfant':
        table = None
    elif genre == 'Homme':
        table, systeme_nike = NIKE_HOMME, 'US homme'
    elif genre == 'Femme':
        table, systeme_nike = NIKE_FEMME, 'US femme'
    else:
        return 'US (homme ou femme non précisé)', None, None
    conv = {}
    for lab, v, s in vals:
        if lab not in tailles:
            continue
        if s == 'C':
            eu = NIKE_C.get(v)
        elif s == 'Y':
            eu = NIKE_Y.get(v)
        else:
            eu = table.get(v) if table else None
        if eu is not None:
            conv[lab] = _eu(eu)
    return systeme_nike, (conv or None), (SOURCE_NIKE if conv else None)
