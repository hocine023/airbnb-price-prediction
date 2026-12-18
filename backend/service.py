"""Chargement unique du modèle, calcul et choix d’un marché de comparaison."""
import hashlib
import json
from threading import Lock
import joblib
import pandas as pd
from threadpoolctl import threadpool_limits
from .schemas import Logement
from src.collecte import ROOT, MODELS, EQUIPEMENTS
from src.apprentissage import predire


def lire(path):
    return json.loads(path.read_text(encoding="utf-8"))


def compacter(brut):
    """Convertit le catalogue de l’EDA au format compact attendu par l’interface."""
    lignes = []
    for s in brut["selections"]:
        q = s["quartiles"]
        c = s["classes"]
        ligne = {"zone": s["zone"]}
        if s.get("quartier") is not None:
            ligne["quartier"] = s["quartier"]
        if s.get("room_type") is not None:
            ligne["room_type"] = s["room_type"]
        ligne.update(n=s["effectif"], moyenne=s["moyenne"], q1=q["q25"], mediane=q["mediane"], q3=q["q75"],
                     bornes=[c[0]["borne_inf"]] + [x["borne_sup"] for x in c],
                     hist=[x["effectif"] for x in c],
                     capacites={k.rstrip("+"): [v["effectif"], v["quartiles"]["mediane"]]
                                for k, v in s["capacites"].items()})
        lignes.append(ligne)
    fin = max(z["fin"] for z in brut["zones"].values())
    return {"periode": fin[:7], "seuil": brut["seuil"], "lignes": lignes}


class Service:
    def __init__(self):
        self.meta = lire(MODELS / "meta.json")
        chemin = MODELS / "nuitee.joblib"
        if self.meta["version"] != 2 or hashlib.sha256(chemin.read_bytes()).hexdigest() != self.meta["empreinte"]:
            raise ValueError("Version ou empreinte incompatible. Reconstituer les modèles.")
        self.modele = joblib.load(chemin)
        if (self.modele["champs"] != self.meta["champs"] or self.modele["nom"] != self.meta["nom"]
                or not set(self.modele["champs"]) <= set(Logement.model_fields)):
            raise ValueError("Le schéma du modèle ne correspond pas au formulaire.")
        self.marche = compacter(lire(ROOT / "reports/eda/marche.json"))
        self.zones = self.meta["zones"]
        self.index = {(r["zone"], r.get("quartier"), r.get("room_type")):r for r in self.marche["lignes"]}
        if not all((z,None,None) in self.index for z in self.zones):
            raise ValueError("Territoire absent des agrégats.")
        self.lock = Lock()

    def estimer(self, bien):
        z, q, t = bien.zone, bien.quartier, bien.room_type
        if z not in self.zones:
            raise ValueError("Territoire inconnu.")
        info = self.zones[z]
        if q not in info['quartiers']:
            raise ValueError("Le secteur ne correspond pas au territoire choisi.")
        if t not in info['types'] or bien.famille not in info['familles']:
            raise ValueError("Ce type de logement est inconnu sur ce territoire.")
        entree = bien.model_dump()
        for nom in EQUIPEMENTS:
            entree[nom] = int(entree[nom])
        with self.lock, threadpool_limits(limits=1):
            montant = float(predire(self.modele, pd.DataFrame([entree])).iloc[0])
        if not 0 < montant < float('inf'):
            raise RuntimeError("Estimation indisponible pour ce profil.")
        for cle, libelle in [((z,q,t),f"{q} · {t}"), ((z,None,t),f"{z} · {t}"),
                             ((z,None,None),f"{z} · tous types")]:
            ref = self.index.get(cle)
            if ref and ref['n'] >= 30:
                break
        prudence = []
        if 'quartier' not in ref:
            prudence.append("Moins de 30 annonces comparables dans ce secteur. La référence couvre le territoire.")
        if info['quartiers'][q]<30 or bien.accommodates>10 or bien.bedrooms>5 or bien.bathrooms>4:
            prudence.append("Ce secteur ou ce profil est peu représenté. Vérifiez le tarif avec des offres proches.")
        return dict(prix=round(montant,2),devise='EUR',perimetre=libelle,reference=ref,
                    medae_zone=info['medae'],avertissement=" ".join(prudence) or None,
                    importance=self.meta['importance'])
