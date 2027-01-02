// Page des assemblages. Aucun calcul de la norme ici : chaque changement est envoyé au moteur (POST /api/assemblages),
// qui répond en environ 10 ms avec les résultats de toutes les attaches et leurs textes déjà écrits.
'use strict';
const $ = id => document.getElementById(id);
const DONNEES = JSON.parse($('donnees').textContent), CHOIX = DONNEES.choix;
const CLE = 'datum_assemblages'; // entrées gardées dans ce navigateur seulement
const DEFAUT = {
  unite: 'metrique', nombre_d_elements: 2, piece_laterale: '2x6', piece_principale: '2x6', essence_laterale: 'spf',
  essence_principale: 'spf', classe_laterale: '', classe_principale: '', angle: '0', chevauchement: '', duree: 'normale',
  humide: false, vert: false, traite: false, incise: false, thuya: false, N_f: '', sens: 'traction', ouverte: 'clous',
  clou: null, calibre: null, longueur: null, diametre: 0.5, nombre_clous: null, nombre_vis: null, par_file: null, files: null,
};
const NOMS = {clous: 'Clous', vis: 'Vis', boulons: 'Boulons'};
let etat = {...DEFAUT}, derniere = DONNEES.resultat, attente = null, envoi = 0;
try { etat = {...DEFAUT, ...JSON.parse(localStorage.getItem(CLE) || '{}')}; } catch { /* stockage refusé : valeurs par défaut */ }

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
segments('unite', 'unite', [['metrique', 'kN'], ['imperial', 'lb']]);
segments('nombre_d_elements', 'nombre_d_elements', [[2, '2 éléments'], [3, '3 éléments']]);
segments('angles', 'angle', [['0', '0°'], ['45', '45°'], ['90', '90°']]);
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
  const {unite, ouverte} = etat; // l'unité et l'attache regardée ne sont pas des données de l'assemblage
  changer({...DEFAUT, unite, ouverte});
  for (const champ of document.querySelectorAll('#entrees input')) champ.value = etat[champ.name];
};

/** Modifie les entrées, puis demande le calcul (après « delai » ms sans autre changement). */
function changer(nouveau, delai = 0) {
  if ('unite' in nouveau && nouveau.unite !== etat.unite && /^[\d\s.,]+$/.test(etat.N_f.trim())) {
    // Un nombre sans unité garde son sens : « 10 » entré en kN devient « 10 kN », jamais 10 lb
    nouveau.N_f = $('N_f').value = `${etat.N_f.trim()} ${etat.unite === 'imperial' ? 'lb' : 'kN'}`;
  }
  if ('angle' in nouveau && $('angle').value !== nouveau.angle) $('angle').value = nouveau.angle;
  Object.assign(etat, nouveau);
  try { localStorage.setItem(CLE, JSON.stringify(etat)); } catch { /* stockage refusé */ }
  afficherLesEntrees();
  $('resultat').setAttribute('aria-busy', 'true');
  clearTimeout(attente);
  attente = setTimeout(calculer, delai);
}
async function calculer() {
  const numero = ++envoi;
  let reponse;
  try {
    const r = await fetch('/api/assemblages', {method: 'POST', body: JSON.stringify(etat)});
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
  for (const [id, champ] of [['unite', 'unite'], ['nombre_d_elements', 'nombre_d_elements'], ['angles', 'angle'], ['duree', 'duree'], ['sens', 'sens']])
    for (const b of $(id).children) b.setAttribute('aria-checked', b.dataset.valeur === String(etat[champ]));
  for (const b of $('puces').children) b.setAttribute('aria-pressed', etat[b.dataset.champ]);
  for (const nom of ['laterale', 'principale']) remplir(document.querySelector(`[name=essence_${nom}]`), CHOIX.essences, etat[`essence_${nom}`]);
  $('unite_N_f').hidden = /[a-z]/i.test(etat.N_f); // « 7 kN » écrit au complet : pas une deuxième unité à côté
  $('unite_N_f').textContent = etat.unite === 'imperial' ? 'lb' : 'kN';
  $('nom_laterale').textContent = etat.nombre_d_elements === 3 ? 'Pièces latérales' : 'Pièce latérale';
  $('nom_principale').textContent = etat.nombre_d_elements === 3 ? 'Pièce centrale' : 'Pièce principale';
  $('bloc_chevauchement').hidden = !(Number(String(etat.angle).replace(',', '.')) === 0);
}
const AIDES = {N_f: document.querySelector('[data-sous=N_f]').textContent};
function afficher() {
  $('resultat').removeAttribute('aria-busy');
  const erreur = derniere.erreur;
  for (const p of document.querySelectorAll('[data-sous]')) {
    const champ = p.dataset.sous, refuse = erreur && erreur.champ === champ;
    p.classList.toggle('refus', !!refuse);
    const piece = derniere.pieces?.[champ.replace('piece_', '')];
    p.textContent = refuse ? erreur.message : piece && champ.startsWith('piece_') ? piece.compris : AIDES[champ] || '';
  }
  // Entrée refusée : les anciens résultats ne correspondent plus, ils sont retirés (jamais laissés à l'écran)
  $('message').hidden = !erreur;
  $('attaches').hidden = $('detail').hidden = !!erreur;
  if (erreur) { $('message').textContent = erreur.champ ? 'Corrigez l’entrée en rouge pour voir les résultats.' : erreur.message; return; }
  for (const [nom, piece] of Object.entries(derniere.pieces))
    remplir(document.querySelector(`[name=classe_${nom}]`), piece.classes.length ? piece.classes.map(c => [c, c]) : [['', 'Aucune classe']], piece.classe);
  comparer();
  detailler();
}
const classeEtat = a => a.refus ? 'refuse' : a.conforme === false ? 'non' : '';
const verdict = a => a.refus ? 'Impossible' : a.empechement ? 'N’entre pas' : a.conforme === null ? `${a.resistance}` : a.conforme ? 'Conforme' : 'Non conforme';
const pourcent = a => a.ratio === null ? '' : `${(a.ratio * 100).toFixed(2)}%`;
function comparer() {
  const boite = $('attaches');
  if (!boite.childElementCount) for (const nom in NOMS) {
    const b = document.createElement('button');
    b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.nom = nom;
    b.onclick = () => changer({ouverte: nom});
    boite.append(b);
  }
  for (const b of boite.children) {
    const a = derniere.attaches[b.dataset.nom];
    b.className = `up ${classeEtat(a)}`;
    b.setAttribute('aria-checked', b.dataset.nom === etat.ouverte);
    b.innerHTML = a.refus ? `<strong>${NOMS[b.dataset.nom]}</strong><span class="etat">Impossible</span><span>${avecSymboles(a.refus)}</span>`
      : `<strong>${propre(a.titre)}</strong><span>${propre(a.attache)}</span>`
        + `<div class="barre in"><i style="transform:scaleX(${a.ratio === null ? 0 : Math.min(a.ratio, 1)})"></i></div>`
        + `<span class="etat">${propre(verdict(a))} ${a.conforme === null ? '' : pourcent(a)}</span>`;
  }
}
const pas = (champ, nom, valeur) => `<div><label>${nom}</label><div class="pas"><button type="button" class="up" data-pas="${champ}" data-valeur="${valeur - 1}"
  ${valeur <= 1 ? 'disabled' : ''} aria-label="${nom} : un de moins">−</button><output class="in">${valeur}</output><button type="button" class="up" data-pas="${champ}"
  data-valeur="${valeur + 1}" aria-label="${nom} : un de plus">+</button></div></div>`;
const MANUELS = {clous: ['nombre_clous', 'clou'], vis: ['nombre_vis', 'calibre', 'longueur'], boulons: ['par_file', 'files']};
function reglages(nom, a) {
  const manuel = MANUELS[nom].some(champ => etat[champ] !== null);
  const choix = nom === 'clous' ? '<div><label for="clou">Clou</label><select class="up" id="clou"></select></div>'
    : nom === 'vis' ? '<div><label>Vis</label><div class="deux"><select class="up" id="calibre" aria-label="Calibre"></select><select class="up" id="longueur" aria-label="Longueur"></select></div></div>'
    : '<div><label for="diametre">Diamètre</label><select class="up" id="diametre"></select></div>';
  const nombres = a.refus ? '' : nom === 'boulons' ? `<div class="deux">${pas('par_file', 'Par file', a.par_file)}${pas('files', 'Files', a.files)}</div>`
    : pas(`nombre_${nom}`, `Nombre de ${nom}`, a.nombre);
  return `<div class="reglages">${choix}${nombres}${manuel ? '<button type="button" class="lien" id="proposer">Revenir à la proposition de Datum</button>' : ''}
    ${a.refus ? '' : `<dl>${a.espacements.map(e => `<dt>${avecSymboles(e.symbole)}</dt><dd>≥ ${propre(e.valeur)}</dd>`).join('')}</dl>`}</div>`;
}
function detailler() {
  const nom = etat.ouverte, a = derniere.attaches[nom], d = $('detail'), ouvert = d.querySelector('details')?.open;
  const actif = document.activeElement, repere = d.contains(actif) ? (actif.id ? `#${actif.id}` : actif.dataset.pas
    ? `[data-pas=${actif.dataset.pas}][aria-label="${actif.getAttribute('aria-label')}"]` : '') : '';
  d.className = `up carte ${classeEtat(a)}`;
  const tete = a.refus ? `<div class="tete"><span class="verdict mauvais">${avecSymboles(a.refus)}</span></div>`
    : `<div class="tete"><span class="R">${avecSymboles(a.symbole)} = ${propre(a.resistance)}</span>
       <span class="verdict ${a.conforme === false ? 'mauvais' : ''}">${a.conforme === null ? 'Entrez N<sub>f</sub> pour dimensionner' : `${propre(verdict(a))} ${pourcent(a)}`}</span>
       <small>${propre(a.gouverne)}</small></div>`;
  const notes = a.refus ? '' : `<div class="notes">${a.empechement ? `<p class="mauvais">${avecSymboles(a.empechement)}</p>` : ''}
    ${a.disposition ? `<p><b>Disposition :</b> ${propre(a.disposition)}.</p>` : ''}
    ${a.avertissements.map(t => `<p class="alerte">${avecSymboles(t)}</p>`).join('')}</div>`;
  const calcul = a.refus ? '' : `<details ${ouvert ? 'open' : ''}><summary>Voir le calcul</summary><table>${(a.etapes || []).map(e =>
    `<tr><td>${propre(e.article)}</td><td>${avecSymboles(e.description)}${e.symbole ? `, ${avecSymboles(e.symbole)}` : ''}</td><td>${propre(e.valeur)}</td></tr>`).join('')}</table>
    ${(a.notes || []).map(t => `<p class="sous">${avecSymboles(t)}</p>`).join('')}</details>`;
  // La figure est un SVG fait par le moteur (aucun texte entré par l'utilisateur)
  d.innerHTML = `${tete}<div class="figure">${a.figure || ''}</div>${reglages(nom, a)}${notes}${calcul}`;
  const propose = etat.ouverte === 'vis' && !a.refus ? a.choisi : [];
  if (nom === 'clous') brancher('clou', [['', etat.clou === null && !a.refus ? `Proposé : ${a.attache}` : 'Proposé par Datum'], ...CHOIX.clous]);
  if (nom === 'vis') {
    const longueur = CHOIX.longueurs.find(l => l[0] === propose[1]);
    brancher('calibre', [['', etat.calibre === null && propose[0] ? `Proposé : calibre ${propose[0]}` : 'Calibre proposé'], ...CHOIX.calibres.map(c => [c, `Calibre ${c}`])]);
    brancher('longueur', [['', etat.longueur === null && longueur ? `Proposé : ${longueur[1]}` : 'Longueur proposée'], ...CHOIX.longueurs]);
  }
  if (nom === 'boulons') brancher('diametre', CHOIX.diametres);
  for (const b of d.querySelectorAll('[data-pas]')) b.onclick = () => changer({[b.dataset.pas]: Number(b.dataset.valeur)});
  if ($('proposer')) $('proposer').onclick = () => changer(Object.fromEntries(MANUELS[nom].map(champ => [champ, null])));
  if (repere) d.querySelector(repere)?.focus(); // le clavier garde sa place après un nouveau résultat
}
function brancher(id, options) {
  remplir($(id), options, etat[id]);
  $(id).onchange = () => changer({[id]: $(id).value === '' ? null : Number($(id).value)});
}

afficherLesEntrees();
// Entrées par défaut : le résultat est déjà dans la page. Sinon (travail gardé), il est demandé tout de suite.
if (JSON.stringify(etat) === JSON.stringify(DEFAUT)) afficher(); else calculer();
