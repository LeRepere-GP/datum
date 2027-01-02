# Icônes des types de calcul (issue #62) : proposition

Une icône SVG par type de calcul, dessinée au trait (64 x 64), sans texte. Couleurs des
fichiers : `#233614` (élément, appuis, déformée) et accent `#9E5A00` (charges). À l'affichage, `#233614` devient
noir pour tous les comptes (règle de Gabriel du 17 déc. 2026, issue #211) et l'accent prend la couleur du compte
(`couleurs.toml`).

Icônes : flexion, cisaillement, cisaillement à l'entaille (6.5.4.4, figure 6.1 : entaille à la rive
en traction, longueur e jusqu'au centre de l'appui, fissure en pointillé au coin rentrant), compression parallèle,
compression perpendiculaire (6.5.6.2 : réaction de l'appui seulement, par-dessous), compression près
d'un appui (6.5.6.3, figure 6.2 : réaction de l'appui et charge d'un autre élément appuyé sur le dessus), compression
oblique (6.5.7 : embrèvement, pièce secondaire appuyée dans l'entaille, charge dans son axe ; issue #122), traction,
flexion et charge axiale, clous (12.9.3 : deux éléments cloués qui glissent, traits noirs, règle de Gabriel du 17 déc. 2026),
vis (12.11.3 et 12.11.4) et boulons (12.4.4), même modèle que les clous (approuvées par Gabriel le 1er janv. 2027),
tire-fond (12.6.5 et 12.6.6), même modèle,
flèche (5.4.2 et 5.4.3 : poutre fléchie, flèche et portée ; approuvée par Gabriel le 1er janv. 2027).

Petites icônes : appuis en triangles ; l'élément appuyé sur le dessus (compression près d'un appui)
est hachuré. Grandes figures : une pièce de bois vue en bout porte un X (figure 6.1 de la norme) et les
appuis sont hachurés.

Aperçu : `apercu.png`. Style validé (issue #62).

Utilisation (issue #89) : en haut de chaque onglet, une seule icône à côté du titre (Streamlit n'accepte
pas d'image dans le nom d'un onglet ; cisaillement : `cisaillement.svg`, compression perpendiculaire :
`compression_pres_appui.svg`) et dans la note PDF, à côté du titre de chaque vérification. La fonction
`icone_de_l_article()` de `moteur/commun/figures.py` choisit l'icône selon l'article et remplace les
couleurs de la marque par celles du compte. Grandes figures détaillées (variables du calcul, ex. longueur
d'appui) : `figure()` du même fichier.
