"""Mise en page commune aux figures des notebooks 02 et 03."""
import matplotlib.pyplot as plt
from .collecte import ROOT, SOURCES

EDA = ROOT / "reports" / "eda"
PALETTE = ['#007970', '#C35533', '#536BA8', '#BC831B']


def panneaux(titre, largeur=12, hauteur=7):
    fig, grid = plt.subplots(2, 2, figsize=(largeur, hauteur), layout='constrained')
    fig.suptitle(titre, fontsize=16, color='#193E49', weight='bold')
    for ax, z in zip(grid.flat, SOURCES):
        ax.set_title(z, loc='left', color='#193E49', weight='bold')
    return fig, list(grid.flat)


def publier(fig, nom, dossier=EDA):
    dossier.mkdir(exist_ok=True, parents=True)
    fig.savefig(dossier / (nom + '.png'), dpi=150, bbox_inches='tight', facecolor='white')
    plt.show()
    plt.close(fig)
