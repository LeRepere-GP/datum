"""
CSA O86:19: Règles de calcul des charpentes en bois.

5 Conception générale.
----------------------------------------------------

5.3 Conditions et coefficients influant sur la résistance.

    5.3.2 Coefficient de durée d'application de la charge, Kd.

    5.3.8 Réduction de la section transversale.

5.4 Exigences relatives à la tenue en service.

    5.4.5 Vibration.

5.6 Résistance au feu.

Déjà dans le nouveau moteur (moteur/normes/csa_o86_19/ch_5_conception_generale/) et retirés d'ici :
5.4.1 à 5.4.4 (module d'élasticité, flèche élastique, déformation permanente, accumulation d'eau),
5.5 (effort de contreventement latéral).
5.4.6 : dans l'annexe A (A.5.4.6), moteur/normes/csa_o86_19/annexe_A_renseignements_supplementaires_et_autres_methodes/
art_A_5_conception_generale/art_A_5_4_6_mouvements_du_batiment_attribuables_au_changement_de_la_teneur_en_humidite.py.

____________________________________________________________________________________________________

    auteur: GabPoulin
    email: poulin33@me.com

"""

# IMPORTS
from moteur.normes.csa_o86_19.ch_5_conception_generale import (
    art_5_3_conditions_et_coefficients_influant_sur_la_resistance as _art_5_3,
)
from dataclasses import dataclass
from sqlalchemy import orm, create_engine, Column, TEXT, REAL, INTEGER
from moteur.normes.csa_o86_19.base_de_donnees import CHEMIN as _CHEMIN_BD


# DB CONNECTION
@dataclass
class SubfloorProperties(orm.declarative_base()):
    """
    Se connecte à la table subfloor_properties de csa_o86_19.db.

    """

    __tablename__ = "subfloor_properties"
    panel: str = Column("panel", TEXT, primary_key=True)  # type: ignore
    ts: float = Column("ts", REAL)  # type: ignore
    eis_par: int = Column("EIs_par", INTEGER)  # type: ignore
    eis_perp: int = Column("EIs_perp", INTEGER)  # type: ignore
    eas_par: float = Column("EAs_par", REAL)  # type: ignore
    eas_perp: float = Column("Eas_perp", REAL)  # type: ignore
    rho_s: int = Column("rho_s", INTEGER)  # type: ignore
    engine = create_engine(f"sqlite:///{_CHEMIN_BD}")
    Session = orm.sessionmaker(engine)
    session = Session()


# CODE
def limit_states_design(load: float | None, resistance: float) -> str:
    """
    5.1.2 États limites ultimes.

    L'effet de charge pondéré ne doit pas dépasser la résistance pondérée correspondante
    (5.1.2 b)). Le ratio charge/résistance est comparé à 1,00 avant d'être arrondi : un ratio
    exactement égal à 1,00 respecte l'état limite.

    Args:
        load (float|None): Effet de charge pondéré. None si aucune charge n'est spécifiée.
        resistance (float): Résistance pondérée correspondante.

    Returns:
        str: Message de validation de la résistance (ratio en %, 2 décimales).

    """
    if load is None:
        return "Spécifiez une charge pour vérifier l'état limite"

    if resistance <= 0:
        return "État limite dépassé: résistance pondérée nulle ou négative"

    ratio = load / resistance
    if ratio <= 1:
        return f"État limite respecté: {ratio * 100:.2f}%"

    return f"État limite dépassé: {ratio * 100:.2f}%"


def load_duration(
    duration: str, dead: float = 0, live: float = 0, snow: float = 0
) -> float:
    """
    5.3.2 Coefficient de durée d'application de la charge, Kd. Déplacé dans le nouveau moteur
    (art_5_3 : K_D, K_D_charge_continue). Comportement conservé : P_s = max(S, L, S + 0.5L, 0.5S + L) ;
    « continue » avec P_L <= P_s donne 1.00 (issue #58).

    Raises:
        ValueError: Si la durée d'application de la charge n'est pas reconnue.
    """
    kd = _art_5_3.K_D(duration)
    if duration == "continue":
        ps = _art_5_3.P_s(snow, live)
        if ps > 0:
            kd = _art_5_3.K_D_charge_continue(dead, ps) if dead > ps else 1
    return kd


def cross_section(net: float, gross: float) -> str:
    """
    5.3.8 Réduction de la section transversale.

    Args:
        net (float): Section nette. (voir 5.3.8.1)
        gross (float): Section brute.

    Returns:
        str: Message de validation de la section nette.

    """
    if net < 0.75 * gross:
        message = (
            f"Section nette non-valide: {net} < {0.75*gross} (75% de la section brute)."
        )
    else:
        message = (
            f"Section nette valide: {net} > {0.75*gross} (75% de la section brute)."
        )

    return message


@dataclass
class Vibration:
    """
    5.4.5 Vibration.

    Args:
        span (float): Portée du plancher, m.
        bracing (bool, optional): Contreventement latéraux. Defaults to False.
        clt_bending_stiffness (float, optional): (EI)eff,f, N*mm2 (voir 8.4.3.2). Defaults to 0.
        clt_mass (float, optional): Masse linéaire du clt, kg/m. Defaults to 0.
        glued (bool, optional): Sous-plancher collé. Defaults to False.
        gypsum (bool, optional): Panneau de gypse directement sous les solives. Defaults to False.
        joist_axial_stiffness (float, optional): EAjoist, N. Defaults to 0.
        joist_bending_stiffness (float, optional): EIjoist, N*m2. Defaults to 0.
        joist_depth (float, optional): Hauteur de solive, m. Defaults to 0.
        joist_mass (float, optional): Masse par unité de longueur de solive, kg/m. Defaults to 0.
        joist_spacing (float, optional): Espacement des solives, m. Defaults to 0.4064.
        multiple_span (bool, optional): Portée multiple. Defaults to False.
        subfloor (str, optional): Sous-plancher. Tableau A.1. Defaults to "CSP 5/8".
        topping (str, optional): Revêtement. "béton" ou Tableau A.1. Defaults to "aucun/autre".
        topping_thickness (float, optional): Épaisseur du revêtement, m. Defaults to 0.

    """

    span: float
    bracing: bool = False
    clt_bending_stiffness: float = 0
    clt_mass: float = 0
    glued: bool = False
    gypsum: bool = False
    joist_axial_stiffness: float = 0
    joist_bending_stiffness: float = 0
    joist_depth: float = 0
    joist_mass: float = 0
    joist_spacing: float = 0.4064
    multiple_span: bool = False
    subfloor: str = "CSP 5/8"
    topping: str = "aucun/autre"
    topping_thickness: float = 0

    def floor_vibration(self) -> str:
        """
        5.4.5.2 Vibration des planchers.

        Args:
            self (Vibration): Attributs de la classe Vibration.

        Returns:
            str: Validation du critère de vibration.

        """
        span = self.span

        if self.clt_mass > 0 or self.clt_bending_stiffness > 0:
            max_span = self._clt_vibration()
        else:
            max_span = self._joist_vibration()

        if span <= max_span:
            message = (
                "Critère de vibration satisfait:\n"
                f"\tPortée maximale\t->\t{max_span} m.\n"
                f"\tPortée actuelle\t->\t{span} m."
            )
        else:
            message = (
                "Critère de vibration non-satisfait:\n"
                f"\tPortée maximale\t->\t{max_span} m.\n"
                f"\tPortée actuelle\t->\t{span} m."
            )

        return message

    def _joist_vibration(self) -> float:
        """
        A.5.4.5 Tenue aux vibrations des planchers en solives en bois.
            A.5.4.5.1 Portée pour le contrôle des vibrations : méthode générale.

        Args:
            self (Vibration): Attributs de la classe Vibration.

        Returns:
            float: lv = portée pour le contrôle des vibrations, m.

        """
        ei_eff = self._bending_stiffness()
        if self.multiple_span and not self.topping == "béton":
            ei_eff *= 1.2
        ktss = self._stiffness_factor()
        ml = self._linear_mass()

        lv = (0.122 * ei_eff**0.284) / (ktss**0.14 * ml**0.15)
        lv_increase = 1.05 * lv
        if self.bracing and not self.topping == "béton":
            lv = lv_increase
        if self.gypsum and self.topping == "aucun/autre":
            lv = lv_increase

        return lv

    def _bending_stiffness(self) -> float:
        """
        A.5.4.5.1.1 Rigidité composite en flexion du système de plancher dans la direction de
        la portée des solives.

        Args:
            self (Vibration): Attributs de la classe Vibration.

        Returns:
            float: EIeff = Rigidité composite en flexion du système de plancher, N*m2.

        """
        ei_joist = self.joist_bending_stiffness
        eis_perp = self._table_a1().eis_perp  # type: ignore
        tc, ec, _, eac = self._table_a2()
        eic = (ec * tc**3) / 12
        b1 = self.joist_spacing
        eiu = ei_joist + b1 * (eis_perp + eic)

        eas_perp = self._table_a1().eas_perp  # type: ignore
        ea1 = eas_perp + eac
        s1 = 5e6
        if self.glued and self.topping == "aucun/autre":
            s1 = 1e8
        l1 = self.span
        if self.topping == "aucun/autre":
            l1 = 1.2192  # Les panneaux de sous-plancher sont considérés ayant une largeur de 4'
        ea1_barre = (b1 * ea1) / (1 + 10 * ((b1 * ea1) / (s1 * l1**2)))

        ea_joist = self.joist_axial_stiffness
        a_barre = ea_joist + ea1_barre

        d = self.joist_depth
        ts = self._table_a1().ts / 1000  # type: ignore
        h1 = (d / 2) + (
            (eas_perp * (ts / 2) + eac * (ts + (tc / 2))) / (eas_perp + eac)
        )
        y_barre = (h1 * ea1_barre) / a_barre

        ei_eff = eiu + ea1_barre * h1**2 - a_barre * y_barre**2

        return ei_eff

    def _linear_mass(self) -> float:
        """
        A.5.4.5.1.2 Masse linéaire du plancher dans la direction de la portée des solives.

        Args:
            self (Vibration): Attributs de la classe Vibration.

        Returns:
            float: ml = Masse linéaire de la section transversale composite du plancher, kg/m.

        """
        mj = self.joist_mass
        rho_s = self._table_a1().rho_s  # type: ignore
        tc, _, rho_c, _ = self._table_a2()
        ts = self._table_a1().ts / 1000  # type: ignore
        b1 = self.joist_spacing

        ml = mj + (rho_s * ts * b1) + (rho_c * tc * b1)

        return ml

    def _stiffness_factor(self) -> float:
        """
        A.5.4.5.1.3 Coefficient de rigidité transversale du système.

        Args:
            self (Vibration): Attributs de la classe Vibration.

        Returns:
            float: Ktss = Coefficient de rigidité transversale.

        """
        span = self.span
        eis_par = self._table_a1().eis_par  # type: ignore
        b1 = self.joist_spacing
        if self.topping == "aucun/autre":
            kl = (0.585 * span * eis_par) / b1**3
        else:
            eas_par = self._table_a1().eas_par  # type: ignore
            tc, ec, _, eac = self._table_a2()
            eic = (ec * tc**3) / 12
            ts = self._table_a1().ts / 1000  # type: ignore
            h3 = (ts + tc) / 2
            kl = (
                0.585
                * span
                * (eis_par + eic + ((eac * eas_par) / (eac + eas_par)) * h3**2)
            ) / b1**3

        ei_eff = self._bending_stiffness()
        kj = ei_eff / span**3
        k1 = kj / (kj + kl)

        ktss = 0.0294 + (0.536 * k1**0.25) + (0.516 * k1**0.5) + (0.31 * k1**0.75)

        return ktss

    def _table_a1(self):
        """
        Tableau A.1 Propriétés des panneaux de sous-plancher.

        """
        return (
            SubfloorProperties.session.query(SubfloorProperties)
            .filter(SubfloorProperties.panel == self.subfloor)  # type: ignore
            .first()
        )

    def _table_a2(self) -> tuple[float, float, float, float]:
        """
        Tableau A.2 Propriétés des matériaux de revêtement.

        Args:
            self (Vibration): Attributs de la classe Vibration.

        Returns:
            float: tc = Épaisseur du revêtement, m.
            float: Ec = Module d'élasticité du revêtement, N/m2.
            float: Pc = Densité du revêtement, kg/m3.
            float: EAc = Rigidité axiale d'un panneau de revêtement de 1 m de largeur, N/m.

        """
        if self.topping == "aucun/autre":
            tc = 0
            ec = 0
            pc = 0
            eac = 0
        elif self.topping == "béton":
            tc = self.topping_thickness
            ec = 22e9
            pc = 2300
            eac = ec * self.topping_thickness
        else:
            table_a1 = (
                SubfloorProperties.session.query(SubfloorProperties)
                .filter(SubfloorProperties.panel == self.topping)  # type: ignore
                .first()
            )
            eisc_perp = table_a1.eis_perp  # type: ignore
            tc = table_a1.ts / 1000  # type: ignore
            ec = (12 * eisc_perp) / tc**3
            pc = table_a1.rho_s  # type: ignore
            eac = table_a1.eas_perp  # type: ignore

        return tc, ec, pc, eac

    def _clt_vibration(self) -> float:
        """
        A.8.5.3 Tenue aux vibrations des planchers faits de bois lamellé-croisé.

        Args:
            self (Vibration): Attributs de la classe Vibration.

        Returns:
            float: lv = Limite de la portée pour le contrôle des vibrations, m.

        """
        ei_eff_f = self.clt_bending_stiffness
        m = self.clt_mass
        if self.topping == "béton":
            concrete = self._table_a2()[2] * self.topping_thickness
            if not concrete > 2 * m:
                m += concrete
        lv = 0.11 * (((ei_eff_f / 10**6) ** 0.29) / (m**0.12))

        if self.multiple_span and lv < 8:
            lv = min(1.2 * lv, 8)

        return lv


@dataclass
class FireResistance:
    """
    5.6 Résistance au feu.

    Args:
        duration (float): Durée d'exposition au feu, min.
        width (float): Largeur de l'élément, mm.
        depth (float): Hauteur de l'élément, mm.
        sides (str, optional): Protection des faces larges. "aucune", "1_face" ou "2_faces".
        top_bottom (str, optional): Protection des faces étroites. "aucune", "1_face" ou "2_faces".
        product (str, optional): Produit. "autre", "sciage", "glt", "clt_v1_v2" ou "clt_e1_e2_e3".

    """

    duration: float
    width: float
    depth: float
    sides: str = "aucune"
    top_bottom: str = "aucune"
    product: str = "autre"

    def _factors(self) -> tuple[float, float, float]:
        """
        B.3 Coefficients influant sur la résistance.

        Args:
            self (FireResistance): Attributs de la classe FireResistance.

        Returns:
            int: phi = Coefficient de résistance.
            int: Kh = Coefficient de système.
            float: Kfi = Coefficient de correction pour le calcul de la résistance au feu.

        """
        phi = 1
        kh = 1

        if self.product == "sciage":
            kfi = 1.5
        elif self.product == "glt":
            kfi = 1.35
        elif self.product == "clt_v1_v2":
            kfi = 1.5
        elif self.product == "clt_e1_e2_e3":
            kfi = 1.25
        else:
            kfi = 1.25

        return phi, kh, kfi

    def _char_layer(self) -> tuple[float, float]:
        """
        B.4 Profondeur de la couche carbonisée.

        Args:
            self (FireResistance): Attributs de la classe FireResistance.

        Returns:
            float: xc,o = Profondeur de la couche carbonisée unidimensionnelle, mm.
            float: xc,n = Profondeur de la couche carbonisée fictive, mm.

        """
        bo = 0.65
        bn = 0.7
        if self.product in ("sciage", "clt_v1_v2", "clt_e1_e2_e3"):
            bn = 0.8

        t = self.duration
        xco = bo * t
        xcn = bn * t
        if self.product in ("clt_v1_v2", "clt_e1_e2_e3"):
            if xco > 38:
                xco = xcn

        return xco, xcn

    def _zero_layer(self) -> float:
        """
        B.5 Épaisseur de la couche de résistance nulle.

        Args:
            self (FireResistance): Attributs de la classe FireResistance.

        Returns:
            float: xt = Profondeur de la couche de résistance nulle, mm.

        """
        xt = 7

        t = self.duration
        if t < 20:
            xt = (t / 20) * 7

        return xt

    def effective_section(self) -> tuple[float, float, float, float, float]:
        """
        B.6 Résistance de la section effective.
            B.6.2 Section transversale effective.
             B.6.3 Résistance de la section transversale effective.

        Args:
            self (FireResistance): Attributs de la classe FireResistance.

        Returns:
            float: b = Largeur effective de l'élément, mm.
            float: d = Hauteur effective de l'élément, mm.
            int: phi = Coefficient de résistance.
            int: Kh = Coefficient de système.
            float: Kfi = Coefficient de correction pour le calcul de la résistance au feu.

        Raises:
            ValueError: Si b ou d est plus petit que 70 mm.

        """
        xco, xcn = self._char_layer()
        xt = self._zero_layer()

        b = self.width
        d = self.depth
        if self.sides == "2_faces":
            if self.top_bottom == "2_faces":
                pass
            elif self.top_bottom == "1_face":
                d -= xt + xco
            else:
                d -= 2 * xt + 2 * xco
        elif self.sides == "1_face":
            if self.top_bottom == "2_faces":
                b -= xt + xco
            elif self.top_bottom == "1_face":
                b -= xt + xcn
                d -= xt + xcn
            else:
                b -= xt + xcn
                d -= 2 * xt + 2 * xcn
        else:
            if self.top_bottom == "2_faces":
                b -= 2 * xt + 2 * xco
            elif self.top_bottom == "1_face":
                b -= 2 * xt + 2 * xcn
                d -= xt + xcn
            else:
                b -= 2 * xt + 2 * xcn
                d -= 2 * xt + 2 * xcn

        if min(b, d) < 70:
            raise ValueError(
                f"\nb = {b} mm."
                f"\nd = {d} mm.\n"
                "Voir note tableau B.2. CSA O86:19:\n "
                "Lorsque la plus petite dimension de la section effective d'un élément soumis\n "
                "à de la chaleur sur ses faces parallèles est inférieure à 70 mm, la vitesse de\n "
                "combustion augmentera à mesure que l'augmentation de température au-delà de la\n "
                "couche carbonisée atteint le milieu de la section. Dans ce cas, une analyse de\n "
                "transfert de chaleur peut être nécessaire pour déterminer la section\n "
                "transversale effective à utiliser."
            )

        phi, kh, kfi = self._factors()

        return b, d, phi, kh, kfi


# TESTS
def _tests():
    """
    Tests pour les calculs de conception générale.

    """
    # Test limit_states_design
    # (charge, résistance, résultat attendu) - ratios calculés à la main
    limit_states_cases = [
        (12.3, 27, "État limite respecté: 45.56%"),  # 12,3 / 27 = 0,45556
        (26.9, 27, "État limite respecté: 99.63%"),  # 0,99630 : < 1, respecté
        (27, 27, "État limite respecté: 100.00%"),  # ratio = 1,00 : ne dépasse pas (5.1.2 b))
        (27.0001, 27, "État limite dépassé: 100.00%"),  # 1,0000037 > 1 : dépassé
        (30, 27, "État limite dépassé: 111.11%"),  # 30 / 27 = 1,11111
        (0, 27, "État limite respecté: 0.00%"),  # charge nulle
        (None, 27, "Spécifiez une charge pour vérifier l'état limite"),
        (5, 0, "État limite dépassé: résistance pondérée nulle ou négative"),
        (0, 0, "État limite dépassé: résistance pondérée nulle ou négative"),
    ]
    for load, resistance, expected_result in limit_states_cases:
        test_limit_states_design = limit_states_design(load=load, resistance=resistance)
        assert (
            test_limit_states_design == expected_result
        ), f"limit_states_design({load}, {resistance}) -> FAILED\n {expected_result = }\n {test_limit_states_design = }"

    # Test load_duration
    test_load_duration = load_duration(duration="continue", dead=1, live=0.5, snow=0.1)
    expected_result = 0.8701813447471219
    assert (
        test_load_duration == expected_result
    ), f"load_duration -> FAILED\n {expected_result = }\n {test_load_duration = }"

    # Test cross_section
    test_section = cross_section(net=25, gross=30)
    expected_result = "Section nette valide: 25 > 22.5 (75% de la section brute)."
    assert (
        test_section == expected_result
    ), f"cross_section -> FAILED\n {expected_result = }\n {test_section = }"

    # Test floor_vibration for joist
    test_floor_vibration_joist = Vibration(
        span=2,
        bracing=True,
        glued=True,
        gypsum=True,
        joist_axial_stiffness=100,
        joist_bending_stiffness=100,
        joist_depth=0.3,
        joist_mass=100,
        joist_spacing=0.4,
        multiple_span=True,
        subfloor="OSB 5/8",
        topping="béton",
        topping_thickness=0.03,
    ).floor_vibration()
    expected_result = (
        "Critère de vibration non-satisfait:\n"
        "\tPortée maximale\t->\t1.2597785160882118 m.\n"
        "\tPortée actuelle\t->\t2 m."
    )
    assert (
        test_floor_vibration_joist == expected_result
    ), f"floor_vibration_joist -> FAILED\n {expected_result = }\n {test_floor_vibration_joist = }"

    # Test floor_vibration for CLT
    test_floor_vibration_clt = Vibration(
        span=2,
        clt_bending_stiffness=6.5e12,
        clt_mass=1000,
        multiple_span=True,
    ).floor_vibration()
    expected_result = (
        "Critère de vibration satisfait:\n"
        "\tPortée maximale\t->\t5.44902505257897 m.\n"
        "\tPortée actuelle\t->\t2 m."
    )
    assert (
        test_floor_vibration_clt == expected_result
    ), f"floor_vibration_clt -> FAILED\n {expected_result = }\n {test_floor_vibration_clt = }"

    # Test fire_resistance
    test_fire_resistance = FireResistance(
        duration=30,
        width=140,
        depth=350,
        sides="2_faces",
        top_bottom="2_faces",
        product="sciage",
    ).effective_section()
    expected_result = (140, 350, 1, 1, 1.5)
    assert (
        test_fire_resistance == expected_result
    ), f"fire_resistance -> FAILED\n {expected_result = }\n {test_fire_resistance = }"


# RUN FILE
if __name__ == "__main__":
    _tests()


# END
