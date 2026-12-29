#!/usr/bin/env python3
"""Actualise donnees.json avec les événements des offices de tourisme.

Source : DATAtourisme, région Provence-Alpes-Côte d'Azur (data.gouv.fr),
Licence Ouverte 2.0, fichier remplacé chaque jour à la même adresse.
Aucune clé, aucun compte, aucune bibliothèque à installer.
Essai hors ligne : python actualiser.py fichier.csv
"""
import csv, datetime as dt, hashlib, io, json, re, sys, unicodedata, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

URL = "https://www.data.gouv.fr/fr/datasets/r/83a1f131-9e23-4c3b-b1c6-e58f33fe7b80"
ICI = Path(__file__).resolve().parent
JOURS = 21          # on garde trois semaines d'avance
DUREE_MAX = 150     # au-delà, ce n'est plus un événement mais une activité à l'année

# Pour suivre une autre commune : ajoutez-la ici ET dans la liste R de index.html
COMMUNES = """Peypin|Fuveau|Auriol|La Destrousse|Roquevaire|Aix-en-Provence|Cassis|La Ciotat
Saint-Cyr-sur-Mer|La Bouilladisse|Aubagne|Gémenos|Sanary-sur-Mer|Bandol|Cadolive|Mimet
Allauch|Arles|Bouc-Bel-Air|Cabriès|Six-Fours|La Cadière-d'Azur|Vitrolles|La Barben|Peynier
Les Baux-de-Provence|Salon-de-Provence|Les Pennes-Mirabeau"""

# Titres écartés : dîners et soirées qui ne conviennent pas à un enfant
EXCLUS = re.compile(r"\b(reveillon|saint sylvestre|st sylvestre|diner|speed dating|clubbing|afterwork|"
                    r"don du sang|conseil municipal|annulee?s?)\b")

# (type affiché, mots du titre, classes DATAtourisme) : la première règle qui convient l'emporte
TYPES = [
    ("Gospel", r"gospel|negro spiritual", ""),
    ("Crèches et traditions", r"creche|santon|pastorale|rois mages|marche des rois|calendal", "TraditionalCelebration"),
    ("Patinoire et manèges", r"patinoire|manege|fete foraine|carrousel", "FunFair"),
    ("Illuminations", r"illumination|parcours lumineux", ""),
    ("Ateliers", r"\bateliers?\b|\bstage\b", ""),
    ("Nature", r"balade|randonnee|sentier|sortie nature", "Rambling|Hike"),
    ("Marchés", r"\bmarches?\b|brocante|vide grenier|puces|\bfoire\b", "SaleEvent|Market|GarageSale|BricABrac|FairOrShow"),
    ("Expos et musées", r"exposition|\bexpo\b|musee|visite guidee", "Exhibition|VisualArtsEvent"),
    ("Bouger", r"\btrail\b|\bcourse\b|tournoi|\bvelo\b|marathon", "Sport"),
    ("Spectacle", r"concert|spectacle|theatre|cinema|\bfilm\b|cirque|magie|conte|danse",
     "ShowEvent|Concert|Theater|CulturalEvent|ScreeningEvent|CircusEvent|Festival|Dance|Recital|Opera"),
]


def simple(t):
    t = unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


NOMS = {simple(c): c for ligne in COMMUNES.splitlines() for c in ligne.split("|")}
NOMS["six fours les plages"] = "Six-Fours"


def telecharger():
    req = urllib.request.Request(URL, headers={"User-Agent": "sorties-peypin/1.0"})
    with urllib.request.urlopen(req, timeout=180) as rep:
        return rep.read()


def lire(octets):
    texte = octets.decode("utf-8-sig", "replace")
    csv.field_size_limit(10_000_000)
    entete = texte.split("\n", 1)[0]
    sep = ";" if entete.count(";") > entete.count(",") else ","
    lecteur = csv.DictReader(io.StringIO(texte), delimiter=sep)
    manque = {"Nom_du_POI", "Categories_de_POI", "Code_postal_et_commune", "Periodes_regroupees"} - set(lecteur.fieldnames or [])
    if manque:
        raise SystemExit(f"Le format du fichier a changé, colonnes absentes : {sorted(manque)}")
    return lecteur


def periodes(champ):
    res = []
    for a, b in re.findall(r"(\d{4}-\d\d-\d\d)[^<|]*<->\s*(\d{4}-\d\d-\d\d)", champ or ""):
        try:
            if dt.date.fromisoformat(a) <= dt.date.fromisoformat(b):
                res.append((a, b))
        except ValueError:
            pass
    return sorted(set(res))


def type_de(titre, classes):
    for nom, mots, cl in TYPES:
        if re.search(mots, titre):
            return nom
    for nom, mots, cl in TYPES:
        if cl and re.search(cl, classes):
            return nom
    return "Fêtes"


def court(t, n=170):
    t = re.sub(r"<[^>]+>", " ", t or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"


def contact(champ):
    url = re.search(r"https?://[^\s#|<>\"]+", champ or "")
    tel = re.search(r"(?:\+33\s?|0)[1-9](?:[\s.]?\d\d){4}", re.sub(r"https?://\S+", " ", champ or ""))
    num = ""
    if tel:
        n = re.sub(r"\D", "", tel[0])
        n = "0" + n[2:] if n.startswith("33") else n
        num = " ".join(n[i:i + 2] for i in range(0, 10, 2))
    return (url[0] if url else ""), num


VIDES = set("le la les l de du des d en au aux a et un une sur pour par avec dans noel spectacle concert exposition expo film".split())


def mots(t):
    return {m for m in simple(t).split() if m not in VIDES and len(m) > 2 and not m.isdigit()}


def doublon(titre, commune, connus):
    a = mots(titre)
    for c, b in connus:
        if c == commune and a and b and len(a & b) / min(len(a), len(b)) >= 0.6:
            return True
    return False


def main():
    octets = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else telecharger()
    ici = dt.datetime.now(ZoneInfo("Europe/Paris"))
    debut, fin = ici.date().isoformat(), (ici.date() + dt.timedelta(days=JOURS)).isoformat()
    choix = json.loads((ICI / "selection.json").read_text("utf-8"))
    actifs = [(e["c"], mots(e["t"])) for e in choix["sorties"]
              if e.get("toujours") or e.get("sem") or max(e.get("d") or [""]) >= debut]
    gconnus = {(x["d"], m) for x in choix["gospel"] for m in mots(x["g"] + " " + x["n"])}
    sorties, gospel, vus, lignes = [], [], set(), 0

    for l in lire(octets):
        lignes += 1
        classes = l["Categories_de_POI"] or ""
        if "Event" not in classes:
            continue
        titre = court(l["Nom_du_POI"], 110)
        s = simple(titre)
        cp, _, com = (l["Code_postal_et_commune"] or "").partition("#")
        per = [(a, b) for a, b in periodes(l["Periodes_regroupees"]) if b >= debut]
        if not titre or not per or re.search(r"\bannule", s):
            continue
        url, tel = contact(l.get("Contacts_du_POI"))
        fiche = url or l.get("URI_ID_du_POI") or ""
        com = com.strip()

        # Gospel : tout concert à venir dans les Bouches-du-Rhône et le Var
        if re.search(r"gospel|negro spiritual", s) and cp[:2] in ("13", "83"):
            for a, b in per:
                cle = ("g", s, a)
                memes = {m for d, m in gconnus if d == a}
                if cle not in vus and len(memes & mots(titre + " " + com)) < 2:
                    vus.add(cle)
                    gospel.append({"d": max(a, debut), **({"fin": b} if b > a else {}), "g": titre,
                                   "n": f"{com}. Horaire et tarif sur la fiche.", "u": fiche})

        nom = NOMS.get(simple(com))
        if not nom or EXCLUS.search(s):
            continue
        utiles = [(a, b) for a, b in per if a <= fin
                  and (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days <= DUREE_MAX]
        if not utiles or doublon(titre, nom, actifs) or (s, nom) in vus:
            continue
        vus.add((s, nom))
        longue = any((dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days > 6 for a, b in utiles)
        note = court(l.get("Description"))
        if longue:
            note = (note + " " if note else "") + "Jours d'ouverture à vérifier."
        if tel:
            note = (note + " " if note else "") + f"Tél. {tel}."
        ident = "a" + hashlib.sha1((l.get("URI_ID_du_POI") or nom + s).encode()).hexdigest()[:10]
        sorties.append({"i": ident, "auto": 1, "t": titre, "c": nom, "k": type_de(s, classes),
                        "per": utiles[:40], "p": "Tarif à vérifier",
                        "l": court(l.get("Adresse_postale"), 80) or nom, "n": note, "u": fiche})

    print(f"{lignes} lignes lues, {len(sorties)} sorties et {len(gospel)} concerts de gospel retenus")
    if lignes < 1000 and len(sys.argv) < 2:
        raise SystemExit("Fichier trop court : les anciennes données sont conservées.")
    sorties.sort(key=lambda e: (e["c"], e["per"][0], e["t"]))
    (ICI / "donnees.json").write_text(json.dumps(
        {"maj": ici.isoformat(timespec="minutes"), "source": "DATAtourisme", "sorties": sorties, "gospel": gospel},
        ensure_ascii=False, indent=0) + "\n", "utf-8")


if __name__ == "__main__":
    main()
