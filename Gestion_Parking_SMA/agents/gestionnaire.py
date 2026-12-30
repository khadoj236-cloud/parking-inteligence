# from mesa import Agent


# class GestionnaireAgent(Agent):
#     """Agent Gestionnaire : coordonne les demandes et les attributions.

#     - reçoit les demandes des véhicules,
#     - consulte les agents Place, choisit une place (stratégie "proche" ou "premiere"),
#     - demande la réservation, confirme l'attribution au véhicule,
#     - gère la file d'attente quand le parking est complet (R5).
#     """

#     def __init__(self, model, strategie="proche"):
#         super().__init__(model)
#         self.nom = "Gestionnaire"
#         self.label = self.nom
#         self.strategie = strategie
#         self.case = None
#         self.case_prec = None
#         self.nb_servis = 0        # véhicules ayant obtenu une place
#         self.nb_refus = 0         # véhicules n'ayant pas pu stationner
#         self.attentes = []        # temps d'attente de chaque véhicule servi
#         self.nb_changements = 0   # notifications reçues des places (R7)

#     # ---------------------------------------------------------------- R7
#     def notifier_changement(self, place, ancien, nouveau, vehicule):
#         self.nb_changements += 1
#         nom_v = vehicule.label if vehicule is not None else "?"
#         if nouveau == "réservée":
#             self.model.envoyer(place, self, "CONFIRMATION", f"{place.label} reservee pour {nom_v}")
#         elif nouveau == "occupée":
#             self.model.envoyer(place, self, "OCCUPEE", f"{place.label} est devenue occupee ({nom_v})")
#         else:
#             self.model.envoyer(place, self, "LIBERE", f"{place.label} est devenue libre")

#     # ---------------------------------------------------------------- choix d'une place
#     def _choisir_place(self, vehicule):
#         libres = [p for p in self.model.places if p.est_libre()]
#         if not libres:
#             return None
#         if self.strategie == "premiere":
#             libres.sort(key=lambda p: p.indice)
#         else:  # "proche" : la plus proche de l'entrée
#             libres.sort(key=lambda p: (p.case[0], p.indice))
#         for place in libres:
#             self.model.envoyer(self, place, "RECHERCHE",
#                                f"{place.label} est-elle libre ? Reservation pour {vehicule.label}")
#             if place.reserver(vehicule):      # la place refuse si elle n'est plus libre
#                 return place
#         return None

#     def _attribuer(self, vehicule, place):
#         self.nb_servis += 1
#         self.attentes.append(vehicule.attente)
#         self.model.envoyer(self, vehicule, "ATTRIBUTION",
#                            f"{place.label} attribuee au vehicule {vehicule.label}")
#         vehicule.accepter_place(place)

#     # ---------------------------------------------------------------- demandes
#     def traiter_demande(self, vehicule):
#         """Retourne "attribuee", "attente" ou "refus"."""
#         m = self.model
#         m.envoyer(vehicule, self, "DEMANDE", f"{vehicule.label} demande une place")
#         if not m.vehicules_en_attente:          # on respecte l'ordre d'arrivée
#             place = self._choisir_place(vehicule)
#             if place is not None:
#                 self._attribuer(vehicule, place)
#                 return "attribuee"
#         if len(m.vehicules_en_attente) < m.CAPACITE_ATTENTE:
#             m.envoyer(self, vehicule, "ATTENTE", "Parking complet ← zone d'attente")
#             vehicule.mettre_en_attente()
#             m.vehicules_en_attente.append(vehicule)
#             self.replacer_file()
#             return "attente"
#         m.envoyer(self, vehicule, "COMPLET", f"{vehicule.label} refusee — ni place ni file d'attente")
#         self.nb_refus += 1
#         vehicule.refuser()
#         return "refus"

#     def replacer_file(self):
#         """Chaque véhicule de la file se dirige vers son emplacement d'attente."""
#         for i, v in enumerate(self.model.vehicules_en_attente):
#             slot = (1 + i, self.model.Y_ATTENTE)
#             if v.case != slot:
#                 v.aller_vers(slot, "vers_attente")

#     # ---------------------------------------------------------------- cycle
#     def step(self):
#         m = self.model
#         # 1. patience des véhicules en file
#         for v in list(m.vehicules_en_attente):
#             v.attente += 1
#             if v.attente > v.patience:
#                 m.vehicules_en_attente.remove(v)
#                 self.nb_refus += 1
#                 m.envoyer(self, v, "COMPLET", f"{v.label} a perdu patience et a quitte la file")
#                 v.abandonner()
#         # 2. servir la file dans l'ordre (FIFO) dès qu'une place se libère
#         while m.vehicules_en_attente:
#             v = m.vehicules_en_attente[0]
#             place = self._choisir_place(v)
#             if place is None:
#                 break
#             m.vehicules_en_attente.pop(0)
#             self._attribuer(v, place)
#         self.replacer_file()

from mesa import Agent





class GestionnaireAgent(Agent):

    """Agent Gestionnaire : coordonne les demandes et les attributions.



    - reçoit les demandes des véhicules,

    - demande la réservation d'une place à l'agent Réserver,

    - attribue la place réservée au véhicule,

    - gère la file d'attente quand le parking est complet (R5).

    La réservation elle-même (choix de la place + demande à l'agent Place) est faite par ReserverAgent.

    """



    def __init__(self, model):

        super().__init__(model)

        self.nom = "Gestionnaire"

        self.label = self.nom

        self.case = None

        self.case_prec = None

        self.nb_servis = 0        # véhicules ayant obtenu une place

        self.nb_refus = 0         # véhicules n'ayant pas pu stationner

        self.attentes = []        # temps d'attente de chaque véhicule servi

        self.nb_changements = 0   # notifications reçues des places (R7)



    # ---------------------------------------------------------------- R7

    def notifier_changement(self, place, ancien, nouveau, vehicule):

        self.nb_changements += 1

        nom_v = vehicule.label if vehicule is not None else "?"

        if nouveau == "occupée":

            self.model.envoyer(place, self, "OCCUPEE", f"{place.label} أصبحت مشغولة ({nom_v})")

        else:

            self.model.envoyer(place, self, "LIBERE", f"{place.label} أصبحت متاحة")



    def _attribuer(self, vehicule, place):

        self.nb_servis += 1

        self.attentes.append(vehicule.attente)

        self.model.envoyer(self, vehicule, "ATTRIBUTION",

                           f"خُصّصت {place.label} للسيارة {vehicule.label}")

        vehicule.accepter_place(place)



    # ---------------------------------------------------------------- demandes

    def traiter_demande(self, vehicule):

        """Retourne "attribuee", "attente" ou "refus"."""

        m = self.model

        m.envoyer(vehicule, self, "DEMANDE", f"{vehicule.label} تطلب موقفاً")

        if not m.vehicules_en_attente:          # on respecte l'ordre d'arrivée

            place = self.model.reserver.demander_reservation(vehicule)

            if place is not None:

                self._attribuer(vehicule, place)

                return "attribuee"

        if len(m.vehicules_en_attente) < m.CAPACITE_ATTENTE:

            m.envoyer(self, vehicule, "ATTENTE", "الموقف ممتلئ ← منطقة الانتظار")

            vehicule.mettre_en_attente()

            m.vehicules_en_attente.append(vehicule)

            self.replacer_file()

            return "attente"

        m.envoyer(self, vehicule, "COMPLET", f"لا مكان ولا انتظار — رُفضت {vehicule.label}")

        self.nb_refus += 1

        vehicule.refuser()

        return "refus"



    def replacer_file(self):

        """Chaque véhicule de la file se dirige vers son emplacement d'attente."""

        for i, v in enumerate(self.model.vehicules_en_attente):

            slot = (1 + i, self.model.Y_ATTENTE)

            if v.case != slot:

                v.aller_vers(slot, "vers_attente")



    # ---------------------------------------------------------------- cycle

    def step(self):

        m = self.model

        # 1. patience des véhicules en file

        for v in list(m.vehicules_en_attente):

            v.attente += 1

            if v.attente > v.patience:

                m.vehicules_en_attente.remove(v)

                self.nb_refus += 1

                m.envoyer(self, v, "COMPLET", f"{v.label} ملّت الانتظار وغادرت")

                v.abandonner()

        # 2. servir la file dans l'ordre (FIFO) dès qu'une place se libère

        while m.vehicules_en_attente:

            v = m.vehicules_en_attente[0]

            place = self.model.reserver.demander_reservation(v)

            if place is None:

                break

            m.vehicules_en_attente.pop(0)

            self._attribuer(v, place)

        self.replacer_file()




