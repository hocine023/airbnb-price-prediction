from fastapi import APIRouter, HTTPException, Request, Query
from .schemas import Logement, Estimation

router = APIRouter(prefix="/api")


@router.get("/health")
def sante(request: Request):
    """Vérifier le chargement du modèle et des agrégats."""
    s = request.app.state.service
    return {"etat":"ok","version":s.meta['version'],"modele":s.meta['nom'],"periode":{"debut":min(v["debut"] for v in s.marche["zones"].values()),
                                                                                "fin":max(v["fin"] for v in s.marche["zones"].values())}}


@router.get("/zones")
def territoires(request: Request):
    """Lister les secteurs et catégories effectivement vus à l’entraînement."""
    return {z:{"quartiers":list(v["quartiers"]),"types":v["types"],"familles":v["familles"]}
            for z,v in request.app.state.service.zones.items()}


@router.get("/market")
def marche(request: Request, zone: str | None = Query(None, max_length=100),
           quartier: str | None = Query(None,max_length=100),
           room_type: str | None = Query(None,max_length=100)):
    """Obtenir les agrégats disponibles ou une combinaison unique avec le territoire."""
    s = request.app.state.service
    if zone is None:
        if quartier or room_type:
            raise HTTPException(422,"Précisez le territoire.")
        return s.marche
    ligne = s.index.get((zone,quartier,room_type))
    if not ligne:
        raise HTTPException(404,"Sélection inconnue ou effectif inférieur au seuil de diffusion.")
    return ligne


@router.post("/predict",response_model=Estimation)
def estimation(bien: Logement, request: Request):
    """Estimer un prix affiché en euros par nuit et le situer parmi les annonces de référence."""
    try:
        return request.app.state.service.estimer(bien)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503,"Estimation indisponible.") from exc
