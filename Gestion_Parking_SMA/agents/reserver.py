
from mesa import Agent





class ReserverAgent(Agent):

    """Agent Réserver : s'occupe de la réservation des places.



    - reçoit du Gestionnaire une demande de réservation pour un véhicule,

    - choisit la place selon la stratégie ("proche" ou "premiere"),

    - demande à l'agent Place de se réserver (la Place refuse si elle n'est plus libre : R2-R4),

    - confirme le résultat au Gestionnaire, qui attribue alors la place au véhicule.



    Le Réserver ne décide ni de la file d'attente ni de l'attribution au véhicule :

    ces rôles restent ceux du Gestionnaire.

    """



    def __init__(self, model, strategie="proche"):

        super().__init__(model)

        self.nom = "Réserver"

        self.label = self.nom

        self.strategie = strategie

        self.case = None

        self.case_prec = None

        self.nb_reservations = 0      # réservations réussies



    # ---------------------------------------------------------------- choix d'une place

    def _places_candidates(self):

        libres = [p for p in self.model.places if p.est_libre()]

        if self.strategie == "premiere":

            libres.sort(key=lambda p: p.indice)

        else:  # "proche" : la plus proche de l'entrée

            libres.sort(key=lambda p: (p.case[0], p.indice))

        return libres



    # ---------------------------------------------------------------- réservation

    def demander_reservation(self, vehicule):

        """Appelé par le Gestionnaire. Retourne la place réservée, ou None si aucune n'est libre."""

        m = self.model

        candidates = self._places_candidates()

        if not candidates:

            return None

        gestionnaire = m.gestionnaire

        m.envoyer(gestionnaire, self, "RESERVATION", f"احجز موقفاً لـ {vehicule.label}")

        for place in candidates:

            m.envoyer(self, place, "RECHERCHE", f"هل {place.label} متاحة؟ احجزها لـ {vehicule.label}")

            if place.reserver(vehicule):          # la place refuse si elle n'est plus libre

                self.nb_reservations += 1

                m.envoyer(self, gestionnaire, "RESERVE_OK", f"{place.label} محجوزة لـ {vehicule.label}")

                return place

        return None



    def notifier_reservation(self, place, vehicule):

        """La Place confirme au Réserver qu'elle est maintenant réservée."""

        nom_v = vehicule.label if vehicule is not None else "?"

        self.model.envoyer(place, self, "CONFIRMATION", f"{place.label} محجوزة لـ {nom_v}")



    def step(self):

        pass




