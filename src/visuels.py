"""Tableaux, figures et export JSON de l’analyse descriptive (notebook 02)."""
import json
import numpy as np
import pandas as pd
from .collecte import DATA, ROOT, SOURCES

EDA = ROOT / "reports" / "eda"
SEUIL = 10        # une sélection du tableau de bord exige au moins dix annonces
CLASSES = 10      # dix classes de prix par sélection
CAPACITES = ["1", "2", "3", "4", "5", "6+"]  # six personnes et plus sont réunies


def charger():
    """Table locale nettoyée produite par le notebook 01."""
    return pd.read_csv(DATA / "annonces.csv.gz")


def groupe_capacite(valeur):
    """Regroupe les capacités de six personnes et plus dans « 6+ »."""
    n = int(valeur)
    return str(n) if n < 6 else "6+"


def stats_prix(prix, classes=True):
    """Effectif, moyenne, quartiles et éventuellement dix classes de prix."""
    p = pd.Series(prix, dtype=float).dropna()
    q = p.quantile([.25, .5, .75])
    stats = {
        "effectif": int(p.size),
        "moyenne": round(float(p.mean()), 2),
        "quartiles": {"q25": round(float(q.loc[.25]), 2),
                      "mediane": round(float(q.loc[.5]), 2),
                      "q75": round(float(q.loc[.75]), 2)},
    }
    if classes:
        effectifs, bords = np.histogram(p.to_numpy(), bins=CLASSES)
        stats["classes"] = [
            {"borne_inf": round(float(bords[i]), 2),
             "borne_sup": round(float(bords[i + 1]), 2),
             "effectif": int(effectifs[i])}
            for i in range(CLASSES)
        ]
    return stats


def selection(df, zone, quartier=None, room_type=None):
    """Une sélection du tableau de bord : territoire, secteur et type facultatifs.

    Chaque sélection détaille les groupes de capacité de 1 à 5 voyageurs et
    le groupe réuni « 6+ ». Les groupes de filtres se recouvrent.
    """
    d = df[df.zone == zone]
    if quartier is not None:
        d = d[d.quartier == quartier]
    if room_type is not None:
        d = d[d.room_type == room_type]
    sel = {"zone": zone, "quartier": quartier, "room_type": room_type}
    sel.update(stats_prix(d.price))
    capacites = d.assign(capacite=d.accommodates.map(groupe_capacite))
    sel["capacites"] = {c: stats_prix(g.price, classes=False)
                        for c, g in capacites.groupby("capacite")}
    return sel


def marche(df, seuil=SEUIL):
    """Catalogue agrégé du marché calculé sur les données retenues.

    Quatre niveaux de sélection sont conservés dès que le seuil est atteint :
    territoire seul, territoire et type, territoire et secteur, territoire,
    secteur et type. Seules les sélections par territoire seul sont
    additives et totalisent les annonces retenues.
    """
    selections = []
    for zone in SOURCES:
        d_zone = df[df.zone == zone]
        if len(d_zone) >= seuil:
            selections.append(selection(df, zone))
        for room_type, d_rt in d_zone.groupby("room_type"):
            if len(d_rt) >= seuil:
                selections.append(selection(df, zone, room_type=room_type))
        for quartier, d_q in d_zone.groupby("quartier"):
            if len(d_q) >= seuil:
                selections.append(selection(df, zone, quartier=quartier))
            for room_type, d_qr in d_q.groupby("room_type"):
                if len(d_qr) >= seuil:
                    selections.append(selection(df, zone, quartier=quartier,
                                                room_type=room_type))
    ordre = {z: i for i, z in enumerate(SOURCES)}
    selections.sort(key=lambda s: (ordre[s["zone"]], s["quartier"] or "",
                                   s["room_type"] or ""))
    periodes = df.assign(last_scraped=pd.to_datetime(df.last_scraped)) \
                 .groupby("zone").last_scraped.agg(["min", "max"])
    return {
        "seuil": seuil,
        "zones": {z: {"debut": str(periodes.loc[z, "min"].date()),
                      "fin": str(periodes.loc[z, "max"].date()),
                      "annonces": int((df.zone == z).sum())} for z in SOURCES},
        "selections": selections,
    }


def exporter_marche(df, chemin=EDA / "marche.json"):
    """Écrit le catalogue agrégé en JSON et le retourne."""
    catalogue = marche(df)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(catalogue, ensure_ascii=False, indent=1) + "\n",
                      encoding="utf-8")
    return catalogue


def decrire(df):
    """Tableau descriptif des prix par territoire, avec la borne haute interquartile."""
    g = df.groupby("zone").price
    t = pd.DataFrame({
        "annonces": g.size(),
        "moyenne": g.mean(),
        "mediane": g.median(),
        "q25": g.quantile(.25),
        "q75": g.quantile(.75),
        "min": g.min(),
        "max": g.max(),
        "ecart_type": g.std(),
    })
    t["borne_haute"] = t.q75 + 1.5 * (t.q75 - t.q25)
    t["au_dessus"] = [int((df.loc[df.zone == z, "price"] > b).sum())
                      for z, b in t.borne_haute.items()]
    return t.round(2)


def taux_equipements(df, equipements):
    """Part déclarée de chaque équipement par territoire, en pourcentage."""
    return (100 * df.groupby("zone")[list(equipements)].mean()).round(1)
