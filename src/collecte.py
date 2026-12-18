"""Lecture et nettoyage déterministe des exports détaillés Inside Airbnb."""
from pathlib import Path
import hashlib
import json
import re
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
REPORTS = ROOT / "reports" / "data"
DATA = ROOT / "data" / "processed"
MODELS = ROOT / "models"
FIELDS = """id host_id last_scraped price price_quote_raw price_quote_price_per_night amenities latitude longitude neighbourhood_cleansed
room_type property_type accommodates bedrooms beds bathrooms bathrooms_text
review_scores_rating reviews_per_month has_availability availability_365 minimum_nights""".split()
ROOMS = {"Entire home/apt": "Logement entier", "Private room": "Chambre privée",
         "Shared room": "Chambre partagée", "Hotel room": "Chambre d’hôtel"}


def montant(col):
    # Le format des exports est américain. Un tarif de $1,204.50 vaut 1204.50 unités.
    s = col.astype("string").str.strip().str.replace(r"^[$€]\s*", "", regex=True)
    s = s.where(s.str.fullmatch(r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"))
    return pd.to_numeric(s.str.replace(",", "", regex=False), errors="coerce").astype(float)


def bains(col):
    s = col.astype("string").str.lower().str.replace(",", ".", regex=False)
    n = pd.to_numeric(s.str.extract(r"(\d+(?:\.\d+)?)", expand=False), errors="coerce")
    return n.mask(s.str.contains("half", na=False), 0.5).astype(float)


def devis(raw):
    try:
        q = json.loads(raw)["quote"]
        return q["currency"], q["is_monthly_priced"]
    except (ValueError, KeyError, TypeError):
        return None, None


def libelle(s):
    if not isinstance(s, str):
        return s
    if "Ã" in s:
        try:
            s = s.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
    return re.sub(r"\s+", " ", s.strip())


def extraire(path, zone, repere):
    d = pd.read_csv(path, compression="infer", usecols=FIELDS,
                    dtype={"id": "string", "host_id": "string"}, low_memory=False)
    if repere not in d.neighbourhood_cleansed.values:
        raise ValueError(f"{path.name} ne correspond pas à {zone}. Vérifier sources.json.")
    raw_types = pd.DataFrame({"type": d.dtypes.astype(str), "absences": d.isna().sum()})
    raw_types["zone"] = zone
    d["zone"] = zone
    d["last_scraped"] = pd.to_datetime(d.last_scraped, errors="raise")
    d = d.sort_values("last_scraped", kind="stable")
    initial = len(d)
    if d.id.isna().any() or d.host_id.isna().any():
        raise ValueError(f"Identifiant manquant pour {zone}.")
    d = d.drop_duplicates(["zone", "id"], keep="last").copy()
    d["price"] = montant(d.price)
    d[["currency", "monthly"]] = pd.DataFrame(d.pop("price_quote_raw").map(devis).tolist(),
                                                index=d.index)
    d["quartier"] = d.pop("neighbourhood_cleansed").map(libelle)
    d["bathrooms"] = pd.to_numeric(d.bathrooms, errors="coerce").fillna(bains(d.pop("bathrooms_text")))
    for name in ["accommodates", "bedrooms", "beds", "bathrooms", "minimum_nights",
                 "review_scores_rating", "reviews_per_month", "availability_365"]:
        x = pd.to_numeric(d[name], errors="coerce").astype(float)
        d[name] = x.where(np.isfinite(x) & x.ge(0))
    d["review_scores_rating"] = d.review_scores_rating.where(d.review_scores_rating.between(0, 5))
    d["dispo"] = d.pop("has_availability").map({"t": "Oui", "f": "Non"}).fillna("Inconnue")
    d["room_type"] = d.room_type.map(ROOMS)
    d["motif"] = np.select(
        [d.price.isna() | d.price.le(0), ~d.currency.eq("EUR"),
         ~d.monthly.eq(False), ~d.accommodates.between(1, 16)],
        ["prix_absent_ou_invalide", "devise_non_confirmee", "mensuel_ou_inconnu",
         "capacite_invalide"], default="retenu")
    bilan = {"zone": zone, "fichier": path.name, "debut": str(d.last_scraped.min().date()),
             "fin": str(d.last_scraped.max().date()), "brut": initial, "doublons": initial-len(d)}
    for label in ["prix_absent_ou_invalide", "devise_non_confirmee", "mensuel_ou_inconnu",
                  "capacite_invalide", "retenu"]:
        bilan[label] = int(d.motif.eq(label).sum())
    bilan["colonnes"] = len(pd.read_csv(path, nrows=0).columns)
    with path.open("rb") as f:
        bilan["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    controle = pd.to_numeric(d.pop("price_quote_price_per_night"), errors="coerce")
    bilan["prix_non_concordants"] = int((d.motif.eq("retenu") &
        ~np.isclose(d.price, controle, atol=.011, rtol=0)).sum())
    return d.drop(columns=["currency", "monthly"]), bilan, raw_types


EQUIPEMENTS = {
    "wifi": r"\bwi-?fi\b", "cuisine": r"^kitchen$",
    "ascenseur": r"^elevator$", "climatisation": r"air conditioning|\bac\s+unit\b",
    "parking": r"free parking on premises|free carport|free residential garage",
    "piscine": r"\bpool\b(?! table)", "balcon": r"patio|balcony",
    "travail": r"dedicated workspace",
}
REGLES = [re.compile(p, re.I | re.M) for p in EQUIPEMENTS.values()]


def equiper(raw):
    """Une liste vide ne signale aucun équipement. Une liste invalide reste inconnue."""
    try:
        items = json.loads(raw)
        if isinstance(items, list) and all(isinstance(s, str) for s in items):
            texte = "\n".join(items)
            return [int(bool(p.search(texte))) for p in REGLES]
    except (TypeError, ValueError):
        pass
    return [np.nan] * len(REGLES)


def famille(label):
    lib = str(label).lower()
    for nom, exp in [("Villa", "villa"), ("Loft", "loft"), ("Maison", "home|townhouse|cottage"),
                     ("Hôtellerie", "hotel|hostel|bed and breakfast"),
                     ("Appartement", "rental unit|condo|apartment")]:
        if re.search(exp, lib):
            return nom
    return "Autre"


def consolider(raw):
    tables, audit, qualite = [], [], []
    for zone, (name, repere) in SOURCES.items():
        d, row, types = extraire(raw / name, zone, repere)
        tables.append(d)
        audit.append(row)
        qualite.append(types.rename_axis("colonne").reset_index())
    all_rows = pd.concat(tables, ignore_index=True)
    if all_rows.id.duplicated().any():
        raise ValueError("Identifiants partagés entre plusieurs zones. Vérifier les fichiers.")
    df = all_rows[all_rows.motif == "retenu"].drop(columns="motif").copy()
    assert len(df) == sum(r["retenu"] for r in audit)
    REPORTS.mkdir(exist_ok=True, parents=True)
    bilan = pd.DataFrame(audit).set_index("zone")
    types = pd.concat(qualite, ignore_index=True)
    bilan.to_csv(REPORTS / "nettoyage.csv")
    types.to_csv(REPORTS / "qualite.csv", index=False)
    counts = all_rows.groupby(["zone", "dispo"]).size().unstack(fill_value=0)
    counts.to_csv(REPORTS / "disponibilite.csv")
    df[list(EQUIPEMENTS)] = pd.DataFrame(df.pop("amenities").map(equiper).tolist(), index=df.index)
    df["famille"] = df.property_type.map(famille)
    df["groupe"] = pd.factorize(df.pop("host_id"), sort=True)[0]
    df = df.drop(columns="id").reset_index(drop=True)
    df["availability_365"] = df.availability_365.where(df.availability_365.between(0, 365))
    df["minimum_nights"] = df.minimum_nights.where(df.minimum_nights >= 1)
    df.drop(columns="zone").isna().groupby(df.zone).sum().to_csv(REPORTS / "manquants.csv")
    return df, bilan, types
