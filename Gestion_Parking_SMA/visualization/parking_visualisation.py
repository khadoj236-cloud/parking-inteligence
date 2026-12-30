"""Visualisation Mesa/Solara du parking intelligent.

Lancer avec :   solara run visualization/parking_visualisation.py
"""
import os
import sys

# permet d'importer agents/, model/ et visualization/ depuis la racine du projet
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import solara
from mesa.visualization import SolaraViz
from mesa.visualization.utils import update_counter
from model.parking_model import ParkingModel
from visualization.rendu import construire_html


@solara.component
def ParkingSpatialCanvas(model):
    """Carte du parking : voitures animées, agents, messages et tableau de bord."""
    update_counter.get()
    m = model.value if hasattr(model, "value") else model
    #solara.HTML(tag="div", unsafe_innerHTML=construire_html(m))
    solara.HTML(tag="div", unsafe_innerHTML=f'<div style="zoom:0.55">{construire_html(m)}</div>')


model_params = {
    "num_places": 20,
    "arrival_rate": {
        "type": "SliderFloat", "value": 0.6, "label": "Taux d'arrivée",
        "min": 0.1, "max": 1.0, "step": 0.05,
    },
    "total_vehicules": {
        "type": "SliderInt", "value": 50, "label": "Nombre de véhicules",
        "min": 10, "max": 200, "step": 5,
    },
    "duree_moyenne": {
        "type": "SliderInt", "value": 24, "label": "Durée de stationnement",
        "min": 8, "max": 60, "step": 2,
    },
}

page = SolaraViz(
    ParkingModel(num_places=20),
    model_params=model_params,
    components=[ParkingSpatialCanvas],
    name="Gestion Intelligente du Parking (SMA)",
    play_interval=450,
)
