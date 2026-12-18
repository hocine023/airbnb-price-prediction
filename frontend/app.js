'use strict';

const $ = id => document.getElementById(id);
const fmt = (x, decimals=0) => x.toLocaleString('fr-FR', { minimumFractionDigits:decimals, maximumFractionDigits:decimals });
const euro = (x, decimals=0) => fmt(x, decimals)+' €';
const echapper = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const equip = {wifi:'Wi-Fi',cuisine:'Cuisine',ascenseur:'Ascenseur',climatisation:'Climatisation',
  parking:'Parking gratuit sur place',piscine:'Piscine',balcon:'Balcon ou terrasse',travail:'Bureau dédié'};
const nombres = [
  ['accommodates','Voyageurs',1,16,2],['bedrooms','Chambres',0,33,1],
  ['beds','Lits',0,32,1],['bathrooms','Salles de bains',0,42,1,.5],['minimum_nights','Nuits minimum',1,30,2]
];
const libelles = {...equip,...Object.fromEntries(nombres.map(n=>n.slice(0,2))),quartier:'Quartier ou commune',
  room_type:'Type de location',famille:'Propriété'};
let catalogue, marche, dernier;
// Le libellé à l’écran peut restituer les accents perdus dans l’export.
// La valeur de chaque option reste la clé d’origine, commune à l’API et au modèle.
const accents = new Map(Object.entries({
  'Bgles':'Bègles','Ambars-et-Lagrave':'Ambarès-et-Lagrave','Ambs':'Ambès',
  'Artigues-Prs-Bordeaux':'Artigues-près-Bordeaux','Beaudsert':'Beaudésert',
  'Caudran':'Caudéran','Centre ville (Merignac)':'Centre ville (Mérignac)',
  'La Glacire':'La Glacière','La Paillre-Compostelle':'La Paillère-Compostelle',
  'Le Taillan-Mdoc':'Le Taillan-Médoc','Saint-Aubin-de-Mdoc':'Saint-Aubin-de-Médoc',
  'Saint-Mdard-en-Jalles':'Saint-Médard-en-Jalles','Nansouty - Saint Gens':'Nansouty - Saint Genès',
  'Nos':'Noès','Palmer-Gravires-Cavailles':'Palmer-Gravières-Cavaillès'
}));
const libelle = s => accents.get(s) || s;
const choix = (id, items, defaut) => {
  $(id).replaceChildren(...items.map(s=>new Option(libelle(s),s)));
  if(items.includes(defaut)) $(id).value=defaut;
};
function filtrer(zone,quartier,room_type){
  return marche.lignes.find(r=>r.zone===zone && r.quartier===quartier && r.room_type===room_type);
}
function erreur(message){
  $('alerte').textContent=message;
  $('alerte').hidden=!message;
  if(message) $('alerte').scrollIntoView({block:'center'});
}
async function api(url, opts={}){
  const res=await fetch('/api/'+url,opts);
  if(!res.ok){
    let retour={};
    try{retour=await res.json();}catch{}
    throw Error(typeof retour.detail==='string'?retour.detail:'Vérifiez les valeurs du formulaire ou relancez le serveur.');
  }
  return res.json();
}
function navigation(){
  const pages=['accueil','estimation','marche','resultats'];
  let cible=location.hash.slice(1);
  if(!pages.includes(cible)) cible='accueil';
  if(cible==='resultats'&&!dernier)cible='estimation';
  for(const id of pages) $(id).hidden=id!==cible;
  document.querySelectorAll('nav a').forEach(l=>{
    if(l.hash==='#'+cible)l.setAttribute('aria-current','page');
    else l.removeAttribute('aria-current');
  });
  document.title='Nuitée · '+({accueil:'Prix par nuit',estimation:'Estimation',marche:'Marché local',resultats:'Résultat'})[cible];
  erreur('');
  $('contenu').focus({preventScroll:true});
  window.scrollTo(0,0);
}
function initialiserFormulaire(){
  $('compteurs').innerHTML=nombres.map(([nom,label,min,max,val,step=1])=>
    `<div class="pas"><label for="${nom}">${label}</label><div>
       <button type="button" data-sens="-1" aria-label="Réduire · ${label}">−</button>
       <input id="${nom}" name="${nom}" required type="number" step="${step}" min="${min}" max="${max}" value="${val}">
       <button type="button" data-sens="1" aria-label="Augmenter · ${label}">+</button>
    </div></div>`).join('');
  $('options').innerHTML=Object.entries(equip).map(([k,v])=>
    `<label><input id="${k}" type="checkbox" ${['wifi','cuisine'].includes(k)?'checked':''}>${v}</label>`).join('');
  $('compteurs').addEventListener('click',ev=>{
    const action=ev.target.closest('button');
    if(!action) return;
    const input=action.parentNode.querySelector('input');
    action.dataset.sens==='1'?input.stepUp():input.stepDown();
    resume();
  });
  choix('zone',Object.keys(catalogue),'Paris');
  secteurs('Popincourt');
  $('zone').addEventListener('change',()=>secteurs());
  $('form').addEventListener('input',resume);
  $('form').addEventListener('submit',estimer);
}
function secteurs(q){
  const zone=catalogue[$('zone').value];
  choix('quartier',[...zone.quartiers].sort((a,b)=>a.localeCompare(b,'fr')),q||zone.quartiers[0]);
  choix('type',zone.types,$('type').value);
  choix('famille',zone.familles,$('famille').value);
  resume();
}
function valeurs(){
  const d=Object.fromEntries(new FormData($('form')));
  for(const [nom] of nombres)d[nom]=Number(d[nom]);
  for(const cle of Object.keys(equip)) d[cle]=$(cle).checked;
  return d;
}
function resume(){
  const d=valeurs();
  const secteur=filtrer(d.zone,d.quartier);
  const ref=secteur||filtrer(d.zone);
  $('titreResume').textContent=d.zone;
  $('resume').innerHTML=`<p>${echapper(libelle(d.quartier))}<br>${echapper(d.famille)} · ${echapper(d.room_type)}</p>
    <p>${d.accommodates} pers. · ${d.bedrooms} ch. · ${d.beds} lit${d.beds>1?'s':''}</p>
    <div class="marcheprix">${euro(ref.mediane)}</div>
    <small>Médiane ${secteur?'du secteur':'du territoire'} par nuit, tous types confondus · ${fmt(ref.n)} annonces</small>`;
}
async function estimer(ev){
  ev.preventDefault();
  erreur('');
  $('calculer').disabled=true;
  const d=valeurs();
  try{
    const r=await api('predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
    dernier=d;
    afficherResultat(d,r);
    $('dernier').hidden=false;
    location.hash='resultats';
  }catch(e){erreur(e.message);}
  finally{$('calculer').disabled=false;}
}
function afficherResultat(d,r){
  const m=r.reference;
  const ecart=100*(r.prix/m.mediane-1);
  const debut=Math.max(0,Math.min(m.q1,r.prix)*.65), fin=Math.max(m.q3,r.prix)*1.24;
  const pos=x=>100*(x-debut)/(fin-debut);
  $('titreBien').textContent=libelle(d.quartier)+' · '+d.zone;
  const facteurs=Object.keys(r.importance).slice(0,3).map(k=>({accommodates:'la capacité',quartier:'le quartier',bedrooms:'le nombre de chambres'}[k]||libelles[k].toLowerCase()));
  $('resultat').innerHTML=`<div class="resultgrid">
    <div class="panneau"><span>Prix estimé par nuit</span><strong id="prix" class="big">${euro(r.prix,2)}</strong>
    <small>${echapper(d.famille)} · ${d.accommodates} pers. · ${d.bedrooms} ch.</small></div>
    <div class="benchmark"><h2>${fmt(Math.abs(ecart),1)} % ${ecart<0?'sous':'au-dessus de'} la médiane</h2>
      <p>${echapper(r.perimetre.split(' · ').map(libelle).join(' · '))} · ${fmt(m.n)} annonces</p>
      <div class="echelle" role="img" aria-label="Position de l’estimation par rapport aux quartiles du marché">
        <span class="plage" style="left:${pos(m.q1)}%;width:${pos(m.q3)-pos(m.q1)}%"></span>
        <span class="mediane" style="left:${pos(m.mediane)}%"></span>
        <span class="marque" style="left:${Math.max(4,pos(r.prix))}%"><b>${euro(r.prix)}</b></span>
      </div>
      <div class="ligneprix"><span>Q1 · ${euro(m.q1)}</span><strong>Médiane · ${euro(m.mediane)}</strong><span>Q3 · ${euro(m.q3)}</span></div>
      <p class="petit">La bande bleue regroupe la moitié centrale des prix du marché. Elle ne mesure pas l’incertitude de la prédiction.</p>
    </div></div>
    <div class="details"><div><h2>Principaux facteurs</h2>
       <p>Les trois variables les plus importantes sont ${echapper(facteurs[0])}, ${echapper(facteurs[1])} et ${echapper(facteurs[2])}.</p>
       <p class="petit">Ce classement porte sur l’ensemble du test. Il ne chiffre pas l’effet d’un équipement sur ce bien.</p></div>
    <div><h2>Précision à l’échelle du territoire</h2>
       <p>Sur le test pour ${echapper(d.zone)}, la moitié des estimations s’écartent du prix affiché de ${euro(r.medae_zone,2)} ou moins.</p>
       <p class="petit">${echapper(r.avertissement||'Les biens atypiques et les tarifs élevés demandent une vérification complémentaire.')}</p>
    </div></div>`;
}
function ouvrirMarche(z,q,t){
  $('zoneM').value=z;
  const local=catalogue[z];
  choix('quartierM',['Tous les secteurs',...local.quartiers.slice().sort((a,b)=>a.localeCompare(b,'fr'))],q);
  choix('typeM',['Tous les types',...local.types],t);
  dessinerMarche();
}
function barres(id,items,unite){
  const maxi=Math.max(...items.map(a=>a.valeur));
  if(!items.length){$(id).textContent='Effectifs insuffisants par capacité.';return;}
  $(id).innerHTML=items.map((a,i)=>`<button class="barre" type="button" data-ligne="${i}" aria-label="${echapper(a.detail)}">
    <span>${a.label}</span><span class="rail"><i style="width:${maxi?100*a.valeur/maxi:0}%"></i></span>
    <span>${fmt(a.valeur)}${unite}</span></button>`).join('');
  const lignes=Array.from($(id).querySelectorAll('button'));
  const decrire=i=>{
    lignes.forEach((b,k)=>b.classList.toggle('active',i===k));
    $(id+'Texte').textContent=items[i].detail;
  };
  lignes.forEach((b,i)=>['mouseenter','focus','click'].forEach(evt=>b.addEventListener(evt,()=>decrire(i))));
  decrire(items.findIndex(a=>a.valeur===maxi));
}
function dessinerMarche(){
  const z=$('zoneM').value;
  const q=$('quartierM').selectedIndex?$('quartierM').value:undefined;
  const t=$('typeM').selectedIndex?$('typeM').value:undefined;
  const m=filtrer(z,q,t);
  if(!m){
    $('dashboard').innerHTML='<p class="panneau">Moins de dix annonces pour cette sélection. Élargissez le secteur ou le type de logement.</p>';
    return;
  }
  const stats=[['Annonces',fmt(m.n)],['Prix médian',euro(m.mediane,2)],['Prix moyen',euro(m.moyenne,2)],['Troisième quartile',euro(m.q3,2)]];
  $('dashboard').innerHTML=`<div class="indicateurs">${stats.map(([a,b])=>`<div class="kpi"><small>${a}</small><strong>${b}</strong></div>`).join('')}</div>
    <div class="graphes"><div><h2>Répartition des prix</h2><p class="petit">Prix par nuit en euros · nombre d’annonces</p><div id="hist"></div><output id="histTexte"></output></div>
    <div><h2>Prix selon la capacité</h2><p class="petit">Voyageurs · tarif médian par nuit</p><div id="cap"></div><output id="capTexte"></output></div></div>`;
  const bornes=(m.bornes||marche.bornes).map(x=>fmt(Math.round(x)));
  barres('hist',m.hist.map((valeur,i)=>{
    const label=`${bornes[i]} – ${bornes[i+1]}`;
    return {valeur,label,detail:`${label} € par nuit · ${fmt(valeur)} annonces (${fmt(100*valeur/m.n,1)} %)`};
  }),'');
  barres('cap',Object.entries(m.capacites).map(([cle,[n,valeur]])=>{
    const label=(cle==='6'?'6 et +':cle)+' pers.';
    return {valeur,label,detail:`${label} · ${fmt(n)} annonces · prix médian de ${euro(valeur,2)}`};
  }),' €');
}
async function initialiser(){
  [catalogue,marche]=await Promise.all([api('zones'),api('market')]);
  const date=new Intl.DateTimeFormat('fr-FR',{month:'long',year:'numeric'}).format(new Date(marche.periode+'-15'));
  document.querySelectorAll('.date').forEach(s=>s.textContent=date);
  const villes=Object.keys(catalogue).sort((a,b)=>filtrer(b).n-filtrer(a).n);
  const total=villes.reduce((s,z)=>s+filtrer(z).n,0);
  $('provenance').textContent=`Les données regroupent ${fmt(total)} annonces de ${date} dans quatre territoires. Les tarifs mensuels et les devis en devise incertaine sont exclus.`;
  for(const z of villes){
    const row=filtrer(z);
    const b=document.createElement('a');
    b.className='ville';b.href='#marche';
    b.innerHTML=`<span class="ligne">${echapper(z)} <span><svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M3 15 15 3M4 3H15V14"/></svg></span></span><span class="prix">${euro(row.mediane)}</span> <span class="unite">${fmt(row.n)} annonces</span>`;
    b.addEventListener('click',()=>ouvrirMarche(z));
    $('villes').append(b);
  }
  initialiserFormulaire();
  choix('zoneM',villes,'Paris');
  ouvrirMarche('Paris');
  $('zoneM').onchange=()=>ouvrirMarche($('zoneM').value);
  $('quartierM').onchange=$('typeM').onchange=dessinerMarche;
  $('reset').onclick=()=>ouvrirMarche($('zoneM').value);
  $('voirMarche').onclick=()=>{
    ouvrirMarche(dernier.zone,dernier.quartier,dernier.room_type);
    location.hash='marche';
  };
  $('methode').onclick=()=>$('aide').showModal();
  addEventListener('hashchange',navigation);
  navigation();
}
initialiser().catch(e=>erreur('Chargement impossible. Vérifiez le serveur local et rechargez la page. '+e.message));
