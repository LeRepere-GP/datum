# Accès du compte Groupe Lantier (issue #56)

**Ce fichier est lu par l'application.** Pour changer ce que voit le compte Groupe Lantier, coche ou
décoche une case : remplace `[ ]` par `[x]`, ou l'inverse. Le changement s'applique après le merge
dans `main` (GitHub : bouton crayon ✏️, puis « Propose changes » et une PR).

Le compte **admin** voit toujours tout. Ne modifie pas les identifiants entre accents graves (ex.
`flexion`) : l'application s'en sert pour reconnaître chaque fonction.

## Fonctions offertes au compte Groupe Lantier

Seulement des fonctions **intégrées au nouveau moteur** et **testées**. Claude ajoute ici chaque
nouvelle fonction intégrée, **non cochée** ; c'est toi qui décides de la cocher.

- [x] `flexion` : Flexion (6.5.3). Limite : bloquée si d/b dépasse la limite de 6.5.3.2 (K_L selon 7.5.6.4, à venir) ; poutres composées selon 6.5.3.2.4 (lecture stricte, #48).
- [x] `cisaillement` : Cisaillement (6.5.4.3) et cisaillement par fissuration à l'entaille (6.5.4.4).
- [x] `compression_parallele` : Compression parallèle au fil (6.5.5), y compris les éléments composés de 2 à 5 plis cloués, boulonnés ou à anneaux fendus (6.5.5.4, #32 ; assemblage non vérifié, exigences en notes). Éléments assemblés avec cales d'espacement (6.5.5.3, #115) : annexe A.6.5.5.3 ou pièces seules (cales et connecteurs non vérifiés, exigences en notes).
- [x] `compression_perpendiculaire` : Compression perpendiculaire au fil (6.5.6), y compris f_cp à partir de la densité G (A.6.5.6).
- [ ] `compression_oblique` : Compression oblique par rapport au fil (6.5.7), appliquée à la pièce principale d'un embrèvement simple ou double (modèle de l'issue #122). Pièce principale de plusieurs plis permise (b = largeur totale, assemblage des plis non vérifié). Limites : cisaillement de la longueur d'extrémité, section réduite et pièce secondaire non vérifiés (notes).
- [x] `traction` : Traction parallèle au fil (6.5.8), avec réduction de la section en option (section résiduelle, 5.3.8). Limites : MSR, f_t de la colonne « 64 à 184 mm » du tableau 6.8 au-delà de 184 mm (#31) ; MSR de moins de 64 mm de hauteur refusé (tableau 6.8).
- [x] `flexion_et_charge_axiale` : Flexion et charge axiale combinées (6.5.9) : compression ou traction, axe fort ou faible (selon l'onglet Flexion), éléments composés selon 6.5.5.4 ; équation détaillée de l'annexe A.6.5.9 en option (Δ_L entrée). Charges et résistances reprises des onglets Flexion, Compression parallèle et Traction. Limite : éléments avec cales d'espacement non offerts.
- [ ] `feu` : case « Résistance au feu » (annexe B, informative) dans les calculs Moment de flexion (axe fort), Cisaillement, Compression parallèle et Traction : degré de résistance au feu en heures, selon la pièce et les charges spécifiées D et L ou S (B.1.4 et B.7). Limites : pièce d'un seul pli d'au moins 70 mm d'épaisseur ; pièce entaillée, section réduite, flexion à plat, assemblages (B.9) et plaques de plâtre (B.8) non offerts ; la durée s'arrête quand la section effective a moins de 70 mm entre deux faces exposées (tableau B.2).
- [x] `clous` : page Assemblages, clous et pointes, résistance latérale (12.9.3) : assemblages bois sur bois à 2 ou 3 éléments, clou de la liste des tableaux A.21 et A.22 ou entré à la main, avec les épaisseurs et la pénétration minimales (12.9.2.2) et les espacements minimaux (tableau 12.25). Bois au choix pour chaque élément (à 3 éléments, la plus petite densité des deux éléments latéraux est utilisée). À 2 éléments, plaque d'acier (CSA S16 ou CSA S136) ou panneau structural possible côté tête. Limites : résistance de la plaque elle-même non vérifiée (avertissement) ; arrachement (12.9.4) et déformation (A.12.9.3.3) pas encore offerts.
- [x] `vis` : page Assemblages, vis à bois de calibre 6 à 12 (12.11) : résistance latérale (12.11.3) à 2 ou 3 éléments en bois, ou plaque d'acier ou panneau structural côté tête à 2 éléments ; arrachement (12.11.4) en option, à 2 éléments seulement. Vis proposée selon les épaisseurs et la pénétration minimales (12.11.2.4). Disposition proposée des vis sur la face et vérification qu'elles entrent, pièces alignées ou à un angle (12.11.2.2). Limites : résistance de la plaque elle-même non vérifiée (avertissement) ; aucune interaction entre la charge latérale et l'arrachement (la norme n'en donne pas).
- [x] `boulons` : page Assemblages, boulons (12.4.4) dans du bois de sciage : bois entre deux plaques d'acier ou sur une plaque, bois sur bois à 2 ou 3 éléments, à un angle de 0° à 90°, en traction ou en compression. Rupture ductile, cisaillement de file, déchirement de groupe, traction nette et fendage ; nombre de boulons proposé selon N_f. Limites : goujons et éléments composés non offerts ; groupe toujours centré ; résistance de la plaque elle-même et cisaillement de l'élément (12.2.1.6) non vérifiés (avertissements).
- [ ] `tirefond` : page Assemblages, tire-fond de 1/4 à 3/4 po (12.6) : plaque d'acier ou élément en bois de même fil sur un élément principal en bois de sciage ; résistance latérale (12.6.5) à un angle de 0° à 90° du fil et arrachement (12.6.6) en option ; longueur et nombre proposés. Limites : pose dans le bois de bout, pièces en bois à un angle et éléments composés non offerts ; groupe toujours centré ; aucune interaction entre la charge latérale et l'arrachement (la norme n'en donne pas) ; résistance de la plaque elle-même et cisaillement du bois (12.2.1.6) non vérifiés (avertissements).
- [ ] `fleche` : page Tenue en service, flèche (5.4) : flèche élastique comparée à ℓ/180 (5.4.2, avec ou sans contreflèche) et flèche sous les charges continues comparée à ℓ/360 (5.4.3). Limites : la flèche n'est pas calculée, l'ingénieur l'entre (la norme ne donne pas de formule) ; vibrations (A.5.4.5), accumulation d'eau (5.4.4) et limites du CNB non offertes.
- [x] `note_pdf` : Note de calcul PDF (vérifications offertes seulement). Limite : figures schématiques à venir.
- [x] `calculatrice_unites` : Calculatrice d'unités (issue #100), page à part, indépendante des calculs de la norme : longueurs, aires, volumes, moments d'inertie, forces, moments, charges réparties, pressions et contraintes, poids volumiques.

## Fonctions testées convenablement

Une fonction **non cochée** ici affiche l'avertissement « En test : vérifiez les résultats avant de les
utiliser dans un dossier », dans la page et dans sa page de la note PDF, pour **tous** les comptes.
Coche-la quand elle est testée convenablement.

- [ ] `flexion`
- [x] `cisaillement`
- [ ] `compression_parallele`
- [ ] `compression_perpendiculaire`
- [ ] `compression_oblique`
- [x] `traction`
- [x] `flexion_et_charge_axiale`
- [ ] `feu`
- [ ] `clous`
- [ ] `vis`
- [ ] `boulons`
- [ ] `tirefond`
- [ ] `fleche`
- [x] `note_pdf`
- [x] `calculatrice_unites`

## Pas encore intégrées au nouveau moteur (non offertes)

Aucune : toutes les vérifications des pages Bois de sciage, Assemblages et Tenue en service sont intégrées.

Les propriétés de base (dimensions A.3, catégorie 6.2, résistances prévues 6.3, coefficients 6.4) sont
affichées à tous les comptes : elles servent à toutes les vérifications.
