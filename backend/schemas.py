"""Contrat public. Les champs d’historique et ceux du devis sont refusés."""
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field

Texte = Annotated[str, Field(min_length=1, max_length=100)]


class Logement(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    zone: Texte
    quartier: Texte
    room_type: Texte
    famille: Texte
    accommodates: int = Field(ge=1, le=16)
    bedrooms: int = Field(ge=0, le=33)
    beds: int = Field(ge=0, le=32)
    bathrooms: float = Field(ge=0, le=42, multiple_of=0.5)
    minimum_nights: int = Field(ge=1, le=30)
    wifi: bool
    cuisine: bool
    ascenseur: bool
    climatisation: bool
    parking: bool
    piscine: bool
    balcon: bool
    travail: bool


class Estimation(BaseModel):
    prix: float = Field(gt=0)
    devise: str
    perimetre: str
    reference: dict
    avertissement: str | None
    medae_zone: float
    importance: dict[str, float]
