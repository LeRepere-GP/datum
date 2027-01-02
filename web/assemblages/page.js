// Page des assemblages. Aucun calcul de la norme ici : chaque changement est envoyé au moteur (POST /api/assemblages),
// qui répond en quelques ms avec le résultat de l'attache choisie, sa figure à l'échelle et leurs textes déjà écrits.
'use strict';
const $ = id => document.getElementById(id);
const DONNEES = JSON.parse($('donnees').textContent), CHOIX = DONNEES.choix;
const CLE = 'datum_assemblages'; // entrées gardées dans ce navigateur seulement
const DEFAUT = {
  unite: 'metrique', nombre_d_elements: 2, piece_laterale: '2x6', piece_principale: '2x6', essence_laterale: 'spf',
  essence_principale: 'spf', classe_laterale: '', classe_principale: '', angle: '0', chevauchement: '', duree: 'normale',
  humide: false, vert: false, traite: false, incise: false, thuya: false, N_f: '', sens: 'traction', attache: 'vis',
  calibre: null, longueur: null, nombre_vis: null, cote_S_P: '', cote_S_Q: '', cote_a: '', cote_e: '',
  cote_e_continu: '', bout_piece_1: 'depasse',
};
let etat = {...DEFAUT}, derniere = DONNEES.resultat, attente = null, envoi = 0;
try { // seulement les champs connus : un travail gardé par une version précédente de la page reste lisible
  const garde = JSON.parse(localStorage.getItem(CLE) || '{}');
  for (const champ in DEFAUT) if (champ in garde) etat[champ] = garde[champ];
} catch { /* stockage refusé : valeurs par défaut */ }

const AIDES = {}; // textes sous les champs, sans erreur

// --- Textes ---
const propre = t => String(t).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
// Symboles de la norme : « N_f » -> N avec f en indice, « \theta_{(1)} » -> θ avec (1) en indice
const avecSymboles = t => propre(t).replace(/\\theta/g, 'θ').replace(/\\phi/g, 'ϕ').replace(/\\alpha/g, 'α')
  .replace(/\\(?:text|mathrm)\{([^}]*)\}/g, '$1')
  .replace(/([A-Za-zθϕα])_(?:\{([^}]*)\}|([A-Za-z0-9]+))/g, (_, base, long, court) => `${base}<sub>${long || court}</sub>`);

// --- Affichage clair ou sombre (gardé à part : ce n'est pas une donnée de l'assemblage) ---
function afficherEn(affichage) {
  document.documentElement.dataset.affichage = affichage;
  document.querySelector('meta[name=theme-color]').content = affichage === 'clair' ? '#eae6e0' : '#252220';
  for (const b of $('affichage').children) b.setAttribute('aria-checked', b.dataset.valeur === affichage);
}
$('affichage').replaceChildren(...[['clair', 'Clair'], ['sombre', 'Sombre']].map(([valeur, nom]) => {
  const b = document.createElement('button');
  b.type = 'button'; b.textContent = nom; b.dataset.valeur = valeur;
  b.setAttribute('role', 'radio');
  b.onclick = () => { afficherEn(valeur); try { localStorage.setItem('datum_affichage', valeur); } catch { /* stockage refusé */ } };
  return b;
}));
afficherEn(document.documentElement.dataset.affichage);

// --- Champs ---
function segments(id, champ, options) {
  $(id).replaceChildren(...options.map(([valeur, nom]) => {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = nom; b.dataset.valeur = valeur;
    b.setAttribute('role', 'radio');
    b.onclick = () => changer({[champ]: valeur});
    return b;
  }));
}
function remplir(select, options, valeur) {
  const html = options.map(([v, nom]) => `<option value="${propre(v ?? '')}">${propre(nom)}</option>`).join('');
  if (select.dataset.html !== html) { select.innerHTML = html; select.dataset.html = html; }
  select.value = String(valeur ?? '');
}
// Les clous suivront, puis les boulons (ordre de Gabriel, 2 janv. 2027)
segments('attache', 'attache', [['clous', 'Clous'], ['vis', 'Vis'], ['boulons', 'Boulons']]);
for (const b of $('attache').children) if (b.dataset.valeur !== 'vis') { b.disabled = true; b.title = 'À venir'; }
segments('unite', 'unite', [['metrique', 'kN, mm'], ['imperial', 'lb, po']]);
segments('nombre_d_elements', 'nombre_d_elements', [[2, '2 éléments'], [3, '3 éléments']]);
segments('angles', 'angle', [['0', '0°'], ['45', '45°'], ['90', '90°']]);
segments('bout', 'bout_piece_1', [['depasse', 'Dépasse'], ['bord', 'Au bord']]);
segments('duree', 'duree', [['courte', 'Courte'], ['normale', 'Normale'], ['continue', 'Continue']]);
segments('sens', 'sens', [['traction', 'Traction'], ['compression', 'Compr.']]);
const PUCES = [['humide', 'Milieu humide'], ['vert', 'Bois vert'], ['traite', 'Traité'], ['incise', 'Incisé'], ['thuya', 'Thuya géant']];
$('puces').replaceChildren(...PUCES.map(([champ, nom]) => {
  const b = document.createElement('button');
  b.type = 'button'; b.className = 'up'; b.textContent = nom; b.dataset.champ = champ;
  b.onclick = () => changer({[champ]: !etat[champ]});
  return b;
}));
for (const champ of document.querySelectorAll('#entrees [name]')) {
  if (champ.tagName === 'INPUT') {
    champ.value = etat[champ.name];
    champ.oninput = () => changer({[champ.name]: champ.value}, 90); // un seul calcul à la fin d'une frappe rapide
  } else champ.onchange = () => changer({[champ.name]: champ.value});
}
$('effacer').onclick = () => {
  const {unite, attache} = etat; // l'unité et l'attache ne sont pas des données de l'assemblage
  fermerLaBulle();
  changer({...DEFAUT, unite, attache});
  for (const champ of document.querySelectorAll('#entrees input')) champ.value = etat[champ.name];
};

/** Vrai si un texte n'a aucune unité : nombres et opérations seulement (x : multiplication ; 1e3 : notation scientifique ; « 50% de »). */
const sansUnite = t => !/[a-wyz"'”’″′]/i.test(t.replace(/(\d)e([+-]?\d)/gi, '$1$2').replace(/\b(de|of)\b/gi, ''));
/** « 7+3 » -> « (7+3) kN » : l'unité écrite s'applique à tout le calcul. */
const avecUnite = (t, unite) => `${/^[\d\s.,/]+$/.test(t) ? t : `(${t})`} ${unite}`;
/** Modifie les entrées, puis demande le calcul (après « delai » ms sans autre changement). */
function changer(nouveau, delai = 0) {
  if ('unite' in nouveau && nouveau.unite !== etat.unite && etat.N_f.trim() && sansUnite(etat.N_f)) {
    // Un nombre sans unité garde son sens : « 10 » entré en kN devient « 10 kN », jamais 10 lb
    nouveau.N_f = $('N_f').value = avecUnite(etat.N_f.trim(), etat.unite === 'imperial' ? 'lb' : 'kN');
  }
  if ('unite' in nouveau && nouveau.unite !== etat.unite) {
    // De même pour les dimensions : « 90 » entré en mm reste 90 mm, jamais 90 po
    for (const champ of ['chevauchement', 'cote_S_P', 'cote_S_Q', 'cote_a', 'cote_e', 'cote_e_continu'])
      if (etat[champ].trim() && sansUnite(etat[champ])) nouveau[champ] = avecUnite(etat[champ].trim(), etat.unite === 'imperial' ? 'po' : 'mm');
    if ('chevauchement' in nouveau) $('chevauchement').value = nouveau.chevauchement;
  }
  if ('angle' in nouveau && $('angle').value !== nouveau.angle) $('angle').value = nouveau.angle;
  Object.assign(etat, nouveau);
  try { localStorage.setItem(CLE, JSON.stringify(etat)); } catch { /* stockage refusé */ }
  afficherLesEntrees();
  $('droite').setAttribute('aria-busy', 'true');
  clearTimeout(attente);
  attente = setTimeout(calculer, delai);
}
// Un ordinateur partagé ne garde rien après la déconnexion (comme l'application Streamlit)
$('deconnexion').onsubmit = () => { try { localStorage.removeItem(CLE); } catch { /* stockage refusé */ } };
async function calculer() {
  const numero = ++envoi;
  let reponse;
  try {
    const r = await fetch('/api/assemblages', {method: 'POST', body: JSON.stringify(etat)});
    if (r.status === 401) { location.reload(); return; } // connexion expirée : écran de connexion, entrées gardées
    if (!r.ok) throw new Error(r.status);
    reponse = await r.json();
  } catch {
    reponse = {erreur: {champ: '', message: 'Le calcul n’a pas répondu. Vérifiez la connexion, puis modifiez une entrée pour réessayer.'}};
  }
  if (numero !== envoi) return; // une entrée plus récente est déjà partie : sa réponse compte
  derniere = reponse;
  afficher();
}

// --- Affichage ---
function afficherLesEntrees() {
  for (const [id, champ] of [['attache', 'attache'], ['unite', 'unite'], ['nombre_d_elements', 'nombre_d_elements'], ['angles', 'angle'], ['duree', 'duree'], ['bout', 'bout_piece_1'], ['sens', 'sens']])
    for (const b of $(id).children) b.setAttribute('aria-checked', b.dataset.valeur === String(etat[champ]));
  for (const b of $('puces').children) b.setAttribute('aria-pressed', etat[b.dataset.champ]);
  for (const nom of ['laterale', 'principale']) remplir(document.querySelector(`[name=essence_${nom}]`), CHOIX.essences, etat[`essence_${nom}`]);
  $('unite_N_f').hidden = !sansUnite(etat.N_f); // « 7 kN » écrit au complet : pas une deuxième unité à côté
  $('unite_N_f').textContent = etat.unite === 'imperial' ? 'lb' : 'kN';
  const trois = etat.nombre_d_elements === 3, parallele = Number(String(etat.angle).replace(',', '.')) === 0;
  $('nom_laterale').textContent = trois ? 'Pièces 1 et 3 (identiques)' : 'Pièce 1';
  $('nom_bout').textContent = trois ? 'Bout des pièces 1 et 3' : 'Bout de la pièce 1';
  $('bout').firstChild.textContent = trois ? 'Dépassent' : 'Dépasse';
  AIDES.N_f = `Charge totale, dans l'axe ${trois ? 'des pièces 1 et 3' : 'de la pièce 1'}.`;
  $('bloc_chevauchement').hidden = !parallele;
  $('bloc_bout').hidden = parallele;
  $('aide_figure').textContent = `Dimensions en ${etat.unite === 'imperial' ? 'po' : 'mm'}, à l'échelle. Touchez une cote pour la changer.`
    + (parallele ? '' : ' (1) et (2) : pièce où la cote est mesurée.');
}
function afficher() {
  $('droite').removeAttribute('aria-busy');
  const erreur = derniere.erreur;
  for (const p of document.querySelectorAll('[data-sous]')) {
    const champ = p.dataset.sous, refuse = erreur && erreur.champ === champ;
    p.classList.toggle('refus', !!refuse);
    const piece = derniere.pieces?.[champ.replace('piece_', '')];
    p.textContent = refuse ? erreur.message : piece && champ.startsWith('piece_') ? piece.compris : AIDES[champ] || '';
  }
  // Entrée refusée : les anciens résultats ne correspondent plus, ils sont retirés (jamais laissés à l'écran)
  $('figure').style.visibility = $('aide_figure').style.visibility = erreur ? 'hidden' : ''; // la place reste : rien ne saute
  $('droite').className = 'up carte';
  if (erreur) {
    $('droite').innerHTML = `<p class="verdict" role="alert">${propre(erreur.champ ? 'Corrigez l’entrée en rouge pour voir les résultats.' : erreur.message)}</p>`;
    if (erreur.champ.startsWith('cote_') && $('bulle').hidden) ouvrirLaBulle(erreur.champ.slice(5)); // travail gardé
    decrireLaBulle();
    return;
  }
  for (const [nom, piece] of Object.entries(derniere.pieces))
    remplir(document.querySelector(`[name=classe_${nom}]`), piece.classes.length ? piece.classes.map(c => [c, c]) : [['', 'Aucune classe']], piece.classe);
  const a = derniere.attache;
  regler(a);
  dessiner(a);
  ecrireLesResultats(a);
  decrireLaBulle();
}
const verdict = a => a.empechement ? 'Assemblage impossible' : a.conforme ? 'Conforme' : 'Non conforme';
const pourcent = a => a.ratio === null ? '' : `${(a.ratio * 100).toFixed(2)}%`;

// --- Centre : ce qu'on fait varier ---
$('reglages').innerHTML = `<div><label for="calibre">Calibre</label><select class="up" id="calibre"></select></div>
  <div><label for="longueur">Longueur</label><select class="up" id="longueur"></select></div>
  <div><label id="nom_nombre">Nombre de vis</label><div class="pas" role="group" aria-labelledby="nom_nombre">
    <button type="button" class="up" id="moins" aria-label="Une vis de moins">−</button><output class="in" id="nombre"></output>
    <button type="button" class="up" id="plus" aria-label="Une vis de plus">+</button></div></div>
  <button type="button" class="lien" id="proposer">Revenir à la proposition de Datum</button>`;
for (const champ of ['calibre', 'longueur']) $(champ).onchange = () => changer({[champ]: $(champ).value === '' ? null : Number($(champ).value)});
// Le nombre affiché change tout de suite : deux clics rapides, avant la réponse du moteur, comptent pour deux
const ajouterDesVis = n => changer({nombre_vis: Number($('nombre').value = Math.max(1, Number($('nombre').value) + n))});
$('moins').onclick = () => ajouterDesVis(-1);
$('plus').onclick = () => ajouterDesVis(1);
const CHOISIS = {calibre: null, longueur: null, nombre_vis: null, cote_S_P: '', cote_S_Q: '', cote_a: '', cote_e: '', cote_e_continu: ''};
$('proposer').onclick = () => { fermerLaBulle(); changer(CHOISIS); };
function regler(a) {
  const [calibre, po] = a.choisi || [], longueur = CHOIX.longueurs.find(l => l[0] === po);
  remplir($('calibre'), [['', etat.calibre === null && calibre ? `${calibre} (proposé)` : 'Proposé'], ...CHOIX.calibres.map(c => [c, c])], etat.calibre);
  remplir($('longueur'), [['', etat.longueur === null && longueur ? `${longueur[1].split(' (')[0]} (proposé)` : 'Proposée'], ...CHOIX.longueurs], etat.longueur);
  $('nombre').value = a.refus ? etat.nombre_vis ?? '' : a.nombre;
  $('moins').disabled = !(Number($('nombre').value) > 1);
  $('plus').disabled = !$('nombre').value;
  $('proposer').style.visibility = Object.keys(CHOISIS).some(champ => etat[champ] !== CHOISIS[champ]) ? 'visible' : 'hidden';
}

// --- Figure : le SVG vient du moteur (aucun texte entré par l'utilisateur) ; chaque cote ouvre une petite bulle ---
let coteOuverte = '';
function dessiner(a) {
  const active = document.activeElement?.closest?.('[data-cote]')?.dataset.cote;
  $('figure').innerHTML = a.figure || '';
  $('aide_figure').hidden = !a.figure;
  for (const g of $('figure').querySelectorAll('[data-cote]')) {
    const symbole = g.dataset.cote;
    g.setAttribute('tabindex', '0');
    g.setAttribute('role', 'button');
    g.setAttribute('aria-label', `Changer : ${a.cotes[symbole].description}`);
    g.classList.toggle('ouverte', symbole === coteOuverte);
    g.onclick = () => ouvrirLaBulle(symbole, g);
    g.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); ouvrirLaBulle(symbole, g); } };
  }
  if (active) $('figure').querySelector(`[data-cote="${active}"]`)?.focus();
}
function ouvrirLaBulle(symbole, g) {
  coteOuverte = symbole;
  $('bulle').hidden = false;
  $('valeur_bulle').value = etat[`cote_${symbole}`];
  // Sous la cote touchée, sans sortir du cadre ; la bulle ne bouge plus quand la figure se redessine
  const cadre = $('cadre').getBoundingClientRect(), b = $('bulle'), r = g?.querySelector('rect').getBoundingClientRect();
  b.style.left = `${r && r.left + r.right > cadre.left + cadre.right ? cadre.width - b.offsetWidth : 0}px`; // cache peu la figure
  const dessous = r ? r.bottom - cadre.top + 8 : 0;
  b.style.top = `${r && dessous + b.offsetHeight > cadre.height ? Math.max(0, r.top - cadre.top - b.offsetHeight - 8) : dessous}px`;
  for (const autre of $('figure').querySelectorAll('[data-cote]')) autre.classList.toggle('ouverte', autre.dataset.cote === symbole);
  decrireLaBulle();
  $('valeur_bulle').focus();
  $('valeur_bulle').select();
}
function fermerLaBulle() {
  if ($('bulle').hidden) return;
  $('bulle').hidden = true;
  const g = $('figure').querySelector(`[data-cote="${coteOuverte}"]`);
  coteOuverte = '';
  for (const ouverte of $('figure').querySelectorAll('.ouverte')) ouverte.classList.remove('ouverte');
  g?.focus();
}
/** Minimum de la norme, ou raison du refus, sous le champ de la bulle. */
function decrireLaBulle() {
  if ($('bulle').hidden) return;
  const refus = derniere.erreur?.champ === `cote_${coteOuverte}` ? derniere.erreur.message : '';
  const cote = derniere.attache?.cotes?.[coteOuverte];
  if (cote) $('nom_bulle').innerHTML = `${avecSymboles(cote.nom)}, ${avecSymboles(cote.description)}`;
  $('aide_bulle').textContent = refus || (cote ? `Minimum : ${cote.minimum}` : '');
  $('aide_bulle').classList.toggle('refus', !!refus || !!cote?.trop_petit);
  $('valeur_bulle').placeholder = etat.unite === 'imperial' ? 'po' : 'mm';
}
/** Une cote et celle dont elle dépend : la dernière entrée l'emporte (ex. e fixe S_Q, la largeur de la pièce étant donnée). */
function changerLaCote(symbole, valeur, delai) {
  const angle = Number(String(etat.angle).replace(',', '.')), nouveau = {[`cote_${symbole}`]: valeur};
  if (valeur.trim()) {
    const paires = [['e', 'S_Q']];
    if (angle > 0) {
      const lignes = angle > 30 ? 'S_P' : 'S_Q'; // espacement mesuré dans la pièce 2 (figure 12.16)
      paires.push(['e_continu', lignes]);
      if (etat.bout_piece_1 === 'bord') paires.push(['a', lignes]); // a fixe alors la rive de la pièce 2
    } else if (etat.chevauchement) paires.push(['a', 'S_P']);
    for (const paire of paires) if (paire.includes(symbole)) nouveau[`cote_${paire.find(s => s !== symbole)}`] = '';
  }
  changer(nouveau, delai);
}
$('valeur_bulle').oninput = () => changerLaCote(coteOuverte, $('valeur_bulle').value, 90);
$('valeur_bulle').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); fermerLaBulle(); } };
$('proposer_bulle').onclick = () => { $('valeur_bulle').value = ''; changerLaCote(coteOuverte, '', 0); };
$('fermer_bulle').onclick = fermerLaBulle;
document.addEventListener('keydown', e => { if (e.key === 'Escape') fermerLaBulle(); });
document.addEventListener('pointerdown', e => { if (!e.target.closest('#bulle, [data-cote]')) fermerLaBulle(); });

// --- Droite : résultats ---
function ecrireLesResultats(a) {
  const d = $('droite'), ouvert = d.querySelector('details')?.open;
  if (a.refus) {
    d.classList.add('non');
    d.innerHTML = `<div class="tete"><span class="verdict mauvais">Calcul impossible</span><small>${avecSymboles(a.refus)}</small></div>`;
    return;
  }
  d.classList.toggle('non', a.conforme === false || !!a.empechement);
  const solutions = a.solutions.map((s, i) => `<button type="button" class="up petit" data-solution="${i}">${avecSymboles(s.texte)}</button>`).join('');
  d.innerHTML = `<div class="tete"><span class="R">${avecSymboles(a.symbole)} = ${propre(a.resistance)}</span>
      <span class="verdict ${a.conforme === false || a.empechement ? 'mauvais' : ''}">${a.conforme === null && !a.empechement ? 'Entrez N<sub>f</sub> pour dimensionner' : `${verdict(a)} ${a.empechement ? '' : pourcent(a)}`}</span>
      <div class="barre in"><i style="transform:scaleX(${a.ratio === null ? 0 : Math.min(a.ratio, 1)})"></i></div>
      <small>${propre(a.attache)}. ${propre(a.gouverne)}</small></div>
    <div class="suite">${a.empechement ? `<p class="mauvais">${avecSymboles(a.empechement)}</p>` : ''}
    ${solutions ? `<p>Ce qui fonctionne :</p><div class="puces">${solutions}</div>` : ''}
    ${a.raison ? `<p class="alerte">${avecSymboles(a.raison)}</p>` : ''}
    ${a.disposition && !a.empechement ? `<p><b>Disposition :</b> ${propre(a.disposition)}.</p>` : ''}
    <h2>Espacements minimaux</h2>
    <dl>${a.espacements.map(e => `<dt>${avecSymboles(e.symbole)}</dt><dd>≥ ${propre(e.valeur)}${
      e.choisi ? `<small class="${e.trop_petit ? 'mauvais' : ''}">Choisi : ${propre(e.choisi)}</small>` : ''}</dd>`).join('')}</dl>
    ${a.avertissements.map(t => `<p class="alerte">${avecSymboles(t)}</p>`).join('')}
    <details ${ouvert ? 'open' : ''}><summary>Voir le calcul</summary><table>${a.etapes.map(e =>
    `<tr><td>${propre(e.article)}</td><td>${avecSymboles(e.description)}${e.symbole ? `, ${avecSymboles(e.symbole)}` : ''}</td><td>${propre(e.valeur)}</td></tr>`).join('')}</table>
    ${a.notes.map(t => `<p class="sous">${avecSymboles(t)}</p>`).join('')}</details></div>`;
  for (const b of d.querySelectorAll('[data-solution]')) b.onclick = () => changer(a.solutions[b.dataset.solution].champs);
}

afficherLesEntrees();
// Entrées par défaut : le résultat est déjà dans la page. Sinon (travail gardé), il est demandé tout de suite.
if (JSON.stringify(etat) === JSON.stringify(DEFAUT)) afficher(); else calculer();
