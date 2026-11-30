"""Carnet du chasseur - lit le journal de chasse de Way of the Hunter et
genere une page de statistiques (bestiaire + stats generales).

Utilisation :  python woth_stats.py            (cherche la sauvegarde tout seul)
               python woth_stats.py --watch    (mode direct : mise a jour pendant le jeu)
               python woth_stats.py chemin\\vers\\SaveData.sav
Prerequis   :  pip install pyooz
Le script ne modifie JAMAIS la sauvegarde : il la lit seulement.
"""
import datetime
import glob
import json
import math
import os
import re
import struct
import sys
import webbrowser

TEMPLATE = r'''<title>Carnet du chasseur</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@400;500;600;700&family=Barlow:wght@400;500;600&display=swap">
<style>
/* Layout: écran de menu façon jeu — bandeau titre + onglets dorés, contenu sur panneaux vert nuit translucides */
:root{
  --bg:#0f1512; --bg2:#16201b; --panel:rgba(30,42,36,.78); --panel-solid:#1c2822; --line:rgba(214,190,140,.16);
  --ink:#ece6d8; --muted:#a3a99b; --gold:#d9b15f; --gold-soft:rgba(217,177,95,.14); --gold-ink:#1b1408;
  --eat:#d9a441; --drink:#4f9fd1; --rest:#8d7bb8; --rare:#c79bf0;
  --display:"Barlow Condensed","Arial Narrow",system-ui,sans-serif;
  --body:"Barlow",system-ui,-apple-system,"Segoe UI",sans-serif;
  color-scheme:dark;
}
*{box-sizing:border-box}
html{background:var(--bg)}
body{margin:0;background:
   radial-gradient(1200px 600px at 80% -10%, rgba(78,104,80,.35), transparent 60%),
   radial-gradient(900px 500px at -10% 10%, rgba(120,96,50,.18), transparent 60%),
   linear-gradient(180deg,var(--bg2),var(--bg) 420px);
  background-color:var(--bg);background-attachment:fixed;color:var(--ink);font-family:var(--body);font-size:15px;line-height:1.5;
  padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:24px 56px}
.wrap{max-width:1200px;margin:0 auto;display:flex;flex-direction:column;gap:22px}
h1,h2,h3{font-family:var(--display);font-weight:500;letter-spacing:.12em;text-transform:uppercase;margin:0;text-wrap:balance}
h1{font-size:clamp(1.9rem,4.6vw,2.9rem);letter-spacing:.16em}
h2{font-size:1.35rem;color:var(--gold)}
h3{font-size:1.1rem}
.muted{color:var(--muted)} .note{font-size:.85rem;color:var(--muted)}
.eyebrow{font-family:var(--display);letter-spacing:.22em;text-transform:uppercase;color:var(--gold);font-size:.85rem}
header{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:12px;border-bottom:1px solid var(--line);padding-bottom:14px}
nav.tabs{display:flex;flex-wrap:wrap;gap:4px;border-bottom:1px solid var(--line)}
nav.tabs button{font-family:var(--display);font-size:1.05rem;letter-spacing:.14em;text-transform:uppercase;background:none;border:0;color:var(--muted);padding:10px 16px;cursor:pointer;border-bottom:2px solid transparent;margin-bottom:-1px}
nav.tabs button[aria-selected="true"]{color:var(--gold);border-bottom-color:var(--gold);background:linear-gradient(180deg,transparent,var(--gold-soft))}
nav.tabs button:hover{color:var(--ink)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.kpi{background:var(--panel);border:1px solid var(--line);padding:12px 14px}
.kpi b{display:block;font-family:var(--display);font-size:1.9rem;font-weight:500;letter-spacing:.04em;font-variant-numeric:tabular-nums;line-height:1.1}
.kpi span{color:var(--muted);font-size:.78rem;text-transform:uppercase;letter-spacing:.1em}
section[role="tabpanel"]{display:flex;flex-direction:column;gap:16px}
[hidden]{display:none!important}
.toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
select,input[type="text"]{font:inherit;padding:7px 10px;border:1px solid var(--line);background:var(--panel-solid);color:var(--ink);border-radius:3px;min-width:0}
.btn{font-family:var(--display);letter-spacing:.12em;text-transform:uppercase;font-size:.95rem;padding:7px 14px;border:1px solid var(--gold);background:transparent;color:var(--gold);cursor:pointer;border-radius:2px}
.btn.solid{background:var(--gold);color:var(--gold-ink)}
.btn:hover{background:var(--gold-soft)} .btn.solid:hover{filter:brightness(1.08);background:var(--gold)}
.link{font:inherit;background:none;border:0;color:var(--gold);cursor:pointer;padding:0;text-decoration:underline;text-underline-offset:3px}
.panel{background:var(--panel);border:1px solid var(--line);padding:16px;min-width:0;display:flex;flex-direction:column;gap:12px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:14px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,250px),1fr));gap:12px}
.card{position:relative;background:var(--panel);border:1px solid var(--line);padding:14px;display:flex;flex-direction:column;gap:10px;cursor:pointer;color:inherit;transition:border-color .15s, transform .15s}
.card:hover{border-color:var(--gold);transform:translateY(-1px)}
.card{border-left:4px solid var(--tier,var(--line))} .card .icon,.dlg .icon{border-color:var(--tier,var(--gold));box-shadow:0 0 0 1px var(--tier,transparent),0 0 14px -4px var(--tier,transparent)}
.tier{display:inline-block;padding:1px 8px;border:1px solid var(--tier);color:var(--tier);font-size:.78rem;letter-spacing:.06em;text-transform:uppercase;font-family:var(--display)}
.tgrid{display:grid;grid-template-columns:minmax(110px,1.4fr) repeat(5,minmax(44px,1fr));gap:4px;align-items:center}
.tgrid .h{font-size:.75rem;color:var(--muted);text-align:center;letter-spacing:.06em}
.tgrid .c{text-align:center;padding:6px 0;border:1px solid var(--line);font-variant-numeric:tabular-nums;color:var(--muted);background:rgba(0,0,0,.18)}
.tgrid .c.on{color:var(--gold-ink);font-weight:600;background:var(--tier);border-color:var(--tier)}
.tgrid .lab{font-size:.92rem;display:flex;align-items:center;gap:8px;min-width:0}
.tgrid .lab .icon{width:28px;height:28px}
.rgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:10px;margin-top:12px}
.rcard{display:flex;gap:12px;align-items:center;border:1px solid var(--line);padding:12px;background:rgba(0,0,0,.18)}
.rcard.got{border-color:var(--rare);box-shadow:inset 3px 0 0 var(--rare)}
.rcard .icon{width:44px;height:44px}
.rcard.got .icon{border-color:var(--rare)}
.rcard:not(.got) .icon{opacity:.45;filter:grayscale(1)}
.rcard b{display:block;font-weight:500;margin-bottom:4px}
.rcard .st{font-size:.82rem;color:var(--muted);margin-top:4px}
.rcard.got .st{color:var(--rare)}
.taxi .meta{font-size:.82rem;color:var(--muted);margin-top:4px}
.taxi{border-left:4px solid var(--tier,var(--line))}
.rcard.taxi .icon{border-color:var(--tier,var(--gold));opacity:1;filter:none}
.taxi .meta span.n{white-space:nowrap}
.taxi .acts{margin-left:auto;align-self:flex-start}
.taxi-out{margin-top:14px} .taxi-out summary{cursor:pointer;color:var(--muted);font-size:.9rem}
.taxi-out .taxi{opacity:.6}
.chip.expo{border-color:var(--gold);color:var(--gold)}
.note.sortval{color:var(--ink)} .note.sortval b{color:var(--gold);font-weight:600}
.hunt-hero{background:linear-gradient(135deg,rgba(217,177,95,.16),rgba(0,0,0,.25) 60%),var(--panel);border-color:rgba(217,177,95,.35)}
.hero-top{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:10px}
.hero-top h2{font-size:1.7rem;letter-spacing:.1em}
.hero-kpis{display:flex;gap:18px;color:var(--muted);font-size:.85rem;letter-spacing:.08em;text-transform:uppercase}
.hero-kpis b{display:block;font-family:var(--display);font-size:1.6rem;color:var(--ink);letter-spacing:.04em}
.bag{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:14px 0 4px;padding:10px 12px;border:1px dashed rgba(217,177,95,.35);background:rgba(0,0,0,.22)}
.bag .lbl{font-family:var(--display);letter-spacing:.16em;text-transform:uppercase;color:var(--gold);font-size:.85rem;margin-right:6px}
.gunchip{display:inline-flex;align-items:center;gap:6px;padding:5px 10px;border:1px solid var(--gold);color:var(--ink);background:var(--gold-soft);font-size:.88rem}
.tcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:12px;margin-top:14px}
.tcard{position:relative;display:flex;flex-direction:column;gap:10px;padding:14px;border:1px solid var(--line);border-top:3px solid var(--tier,var(--gold));background:rgba(0,0,0,.25)}
.tcard .head{display:flex;gap:12px;align-items:center}
.tcard .icon{width:56px;height:56px;border-color:var(--tier,var(--gold));box-shadow:0 0 16px -4px var(--tier,var(--gold))}
.tcard h3{font-size:1.15rem;line-height:1.1}
.tcard .x{position:absolute;top:8px;right:8px;background:none;border:0;color:var(--muted);cursor:pointer;font-size:1rem}
.tcard .x:hover{color:var(--ink)}
.tstats{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.tstats div{padding:6px 8px;background:rgba(255,255,255,.03);border:1px solid var(--line)}
.tstats span{display:block;font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.tstats b{font-family:var(--display);font-size:1.05rem;font-weight:500}
.goal{font-size:.85rem;color:var(--muted)}
.goal b{color:var(--ink);font-weight:500}
.phead{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.ptiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,150px),1fr));gap:8px;margin-top:12px}
.ptile{display:flex;align-items:center;gap:10px;padding:8px 10px;border:1px solid var(--line);background:rgba(0,0,0,.2);color:var(--ink);cursor:pointer;text-align:left;font:inherit;position:relative;transition:border-color .15s,background .15s}
.ptile:hover{border-color:var(--gold)}
.ptile .icon{width:36px;height:36px}
.ptile .nm{font-size:.88rem;line-height:1.15}
.ptile .ct{display:block;font-size:.72rem;color:var(--muted)}
.ptile[aria-pressed="true"]{border-color:var(--gold);background:linear-gradient(135deg,rgba(217,177,95,.22),rgba(217,177,95,.05))}
.ptile[aria-pressed="true"]::after{content:"✓";position:absolute;top:4px;right:7px;color:var(--gold);font-size:.8rem}
.ptile.unh .icon{opacity:.5}
.empty-hunt{display:flex;align-items:center;gap:14px;color:var(--muted)}
.empty-hunt .big{font-size:2.2rem;color:var(--gold);opacity:.6}
.credits{margin-top:28px;font-size:.75rem;color:var(--muted)}
.legend-tiers{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 12px}
.card .head{display:flex;gap:12px;align-items:center}
.icon{flex:none;width:52px;height:52px;border-radius:50%;border:1px solid var(--gold);display:grid;place-items:center;background:radial-gradient(circle at 50% 35%,rgba(217,177,95,.22),rgba(0,0,0,.25));overflow:hidden}
.icon img{width:74%;height:74%;object-fit:contain}
.icon span{font-family:var(--display);font-size:1.2rem;letter-spacing:.06em;color:var(--gold)}
.icon.big{width:84px;height:84px} .icon.big span{font-size:1.8rem}
.card .title{min-width:0;flex:1}
.card h3{font-size:1.05rem;line-height:1.15}
.latin{font-style:italic;color:var(--muted);font-size:.82rem}
.card .count{font-family:var(--display);font-size:2rem;font-weight:500;color:var(--gold);line-height:1;font-variant-numeric:tabular-nums}
.card.unhunted{opacity:.55} .card.unhunted .count{color:var(--muted)}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{font-size:.76rem;padding:2px 8px;border:1px solid var(--line);color:var(--ink);background:rgba(0,0,0,.2)}
.chip.rare{border-color:var(--rare);color:var(--rare)}
.chip.gun{border-color:var(--gold);color:var(--gold)}
.minibar{display:flex;height:6px;overflow:hidden;background:rgba(255,255,255,.06);position:relative}
.minibar i{position:absolute;top:0;bottom:0}
.pick{position:absolute;top:10px;right:10px;width:26px;height:26px;border:1px solid var(--line);background:rgba(0,0,0,.35);color:var(--muted);display:grid;place-items:center;font-size:1rem;cursor:pointer;padding:0}
.pick[aria-pressed="true"]{border-color:var(--gold);background:var(--gold);color:var(--gold-ink)}
.card .count-wrap{margin-right:30px;text-align:right}
.bars{display:flex;flex-direction:column;gap:6px}
.barrow{display:grid;grid-template-columns:minmax(90px,180px) 1fr 44px;gap:10px;align-items:center;font-size:.9rem}
.barrow .lab{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.track{height:8px;background:rgba(255,255,255,.07);overflow:hidden}
.fill{height:100%;background:linear-gradient(90deg,#9c7a35,var(--gold))}
.barrow .val{text-align:right;font-variant-numeric:tabular-nums;color:var(--muted)}
.chart{overflow-x:auto}
.chart svg{display:block;width:100%;height:auto;min-width:420px}
.stars{color:var(--gold);letter-spacing:1px;white-space:nowrap}
.stars i{color:rgba(255,255,255,.22);font-style:normal}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:.85rem;color:var(--muted)}
.legend b{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px}
.timeline{display:grid;grid-template-columns:minmax(110px,180px) 1fr;gap:6px 12px;align-items:center}
.timeline .name{font-family:var(--display);letter-spacing:.08em;text-transform:uppercase;font-size:.95rem;display:flex;gap:8px;align-items:center;min-width:0}
.timeline .name .icon{width:28px;height:28px} .timeline .name .icon span{font-size:.75rem}
.tl{position:relative;height:26px;background:rgba(255,255,255,.05);border:1px solid var(--line)}
.tl .seg{position:absolute;top:0;bottom:0;display:flex;align-items:center;justify-content:center;font-size:.7rem;color:#0d0d0d;overflow:hidden;white-space:nowrap}
.tl .seg.todo{color:var(--muted)}
.tl .now{position:absolute;top:-4px;bottom:-4px;width:2px;background:#fff;box-shadow:0 0 6px #fff}
.hours{position:relative;height:18px;font-size:.72rem;color:var(--muted)}
.hours span{position:absolute;transform:translateX(-50%)}
.tlbox{overflow-x:auto} .tlbox>.timeline{min-width:560px}
.empty{border:1px dashed var(--line);padding:14px;color:var(--muted);font-size:.9rem}
dialog{border:1px solid var(--gold);background:var(--panel-solid);color:var(--ink);padding:0;max-width:min(860px,calc(100vw - 24px));width:100%;max-height:calc(100vh - 32px)}
dialog::backdrop{background:rgba(5,8,6,.72)}
.dlg{display:flex;flex-direction:column;gap:16px;padding:20px;overflow:auto;max-height:calc(100vh - 34px)}
.dlg .top{display:flex;gap:16px;align-items:center}
.dlg .top .title{flex:1;min-width:0}
.dlg h2{font-size:1.8rem;color:var(--ink)}
.close{background:none;border:1px solid var(--line);color:var(--ink);width:34px;height:34px;cursor:pointer;font-size:1.2rem;flex:none}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px}
.fact{border:1px solid var(--line);padding:8px 10px;background:rgba(0,0,0,.18)}
.fact span{display:block;font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--muted)}
.fact b{font-family:var(--display);font-weight:500;font-size:1.25rem;letter-spacing:.03em;font-variant-numeric:tabular-nums}
.slots{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}
.slot{display:flex;flex-direction:column;gap:4px}
.slot label{font-size:.75rem;text-transform:uppercase;letter-spacing:.1em;color:var(--muted)}
.tablebox{overflow-x:auto;border:1px solid var(--line);background:var(--panel)}
table{border-collapse:collapse;width:100%;font-size:.87rem;min-width:780px}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{font-family:var(--display);text-transform:uppercase;letter-spacing:.1em;font-weight:500;color:var(--gold);background:var(--panel-solid);position:sticky;top:0}
td.num{text-align:right;font-variant-numeric:tabular-nums}
tr:last-child td{border-bottom:0}
.slider{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.slider input{width:min(320px,100%);accent-color:var(--gold)}
.slider output{font-family:var(--display);font-size:1.4rem;color:var(--gold);min-width:60px}
.doing{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),1fr));gap:8px}
.doing div{border:1px solid var(--line);padding:8px 10px;background:rgba(0,0,0,.2);display:flex;justify-content:space-between;gap:8px}
:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
@media (prefers-reduced-motion:reduce){.card{transition:none}.card:hover{transform:none}}
</style>

<div class="wrap">
  <header>
    <div>
      <div class="eyebrow">Way of the Hunter · Journal de chasse</div>
      <h1>Carnet du chasseur</h1>
      <div class="muted" id="sub"></div>
    </div>
  </header>

  <div class="kpis" id="kpis"></div>

  <nav class="tabs" role="tablist">
    <button role="tab" id="t-bestiaire" aria-controls="p-bestiaire" aria-selected="true">Bestiaire</button>
    <button role="tab" id="t-chasse" aria-controls="p-chasse" aria-selected="false">Préparer une chasse</button>
    <button role="tab" id="t-trophees" aria-controls="p-trophees" aria-selected="false">Trophées</button>
    <button role="tab" id="t-stats" aria-controls="p-stats" aria-selected="false">Statistiques</button>
    <button role="tab" id="t-journal" aria-controls="p-journal" aria-selected="false">Journal</button>
  </nav>

  <section role="tabpanel" id="p-bestiaire" aria-labelledby="t-bestiaire">
    <div class="toolbar">
      <label for="sort" class="muted">Trier par</label>
      <select id="sort"><option value="count">Nombre de prises</option><option value="name">Nom</option><option value="trophy">Meilleur trophée</option><option value="total">Poids total</option><option value="weight">Record de poids</option><option value="quality">Meilleure qualité</option></select>
      <span class="note">Clique sur un animal pour sa fiche · ＋ pour l'ajouter à ta prochaine chasse</span>
    </div>
    <div class="cards" id="cards"></div>
  </section>

  <section role="tabpanel" id="p-chasse" aria-labelledby="t-chasse" hidden>
    <div class="panel hunt-hero" id="planHero"></div>
    <div class="panel">
      <div class="phead"><h2>Choisis tes cibles</h2><button class="link" id="planClear">Tout retirer</button></div>
      <div class="ptiles" id="planPick"></div>
    </div>
  </section>

  <section role="tabpanel" id="p-trophees" aria-labelledby="t-trophees" hidden>
    <div class="panel">
      <h2>Taxidermie</h2>
      <div class="note">Les animaux empaillés de ta collection, comme dans l’assistant de taxidermie du jeu. Ceux que tu jettes disparaissent tout seuls.</div>
      <div class="rgrid" id="taxiGrid"></div>
    </div>
    <div class="panel">
      <h2>Suivi des trophées</h2>
      <div class="note">Pour chaque espèce, le nombre de mâles par classement de trophée (le jeu ne donne pas de trophée aux femelles). Une case vide = trophée encore à décrocher.</div>
      <div class="legend-tiers" id="tierLegend"></div>
      <div class="tablebox" style="padding:4px"><div id="trophyMatrix" style="min-width:420px"></div></div>
    </div>
    <div class="panel">
      <h2>Albinos et animaux rares</h2>
      <div class="note">Variantes de couleur rares de la Vallée des Nez-Percés (liste établie par des joueurs) et toutes celles trouvées dans ta sauvegarde.</div>
      <div class="rgrid" id="rareGrid"></div>
    </div>
  </section>

  <section role="tabpanel" id="p-stats" aria-labelledby="t-stats" hidden>
    <div class="panel"><h3>Prises par jour de chasse</h3><div class="chart" id="days"></div></div>
    <div class="grid2">
      <div class="panel"><h3>Tirs mortels</h3><div class="bars" id="organs"></div></div>
      <div class="panel"><h3>Classement de chasse</h3><div class="bars" id="starsDist"></div></div>
      <div class="panel"><h3>Classement de trophée</h3><div class="bars" id="trophyDist"></div></div>
      <div class="panel"><h3>Proies perdues</h3><div class="note">Animaux tirés mais jamais récupérés. Le jeu ne note ni la date ni le lieu.</div><div class="bars" id="lost"></div></div>
    </div>
  </section>

  <section role="tabpanel" id="p-journal" aria-labelledby="t-journal" hidden>
    <div class="toolbar">
      <select id="fsp" aria-label="Filtrer par espèce"><option value="">Toutes les espèces</option></select>
      <span class="note" id="fcount"></span>
    </div>
    <div class="tablebox"><table>
      <thead><tr><th>#</th><th>Date</th><th>Espèce</th><th>Sexe</th><th>Poids</th><th>Qualité</th><th>Tir mortel</th><th>Chasse</th><th>Trophée</th><th>Heure (jeu)</th><th>Carte</th></tr></thead>
      <tbody id="rows"></tbody>
    </table></div>
    <button class="link" id="more" hidden>Afficher tout le journal</button>
  </section>
  <div class="credits">Logos des espèces : jeu Way of the Hunter quand disponibles, sinon game-icons.net (CC BY 3.0).</div>
</div>

<dialog id="dlg" aria-labelledby="dlgTitle"><div class="dlg" id="dlgBody"></div></dialog>
<datalist id="gunList"></datalist>

<script>
const DATA = /*__DATA__*/;

const SPECIES = {
  AlcesAmericanus:["Orignal","Alces americanus"], AnasPlatyrhynchos:["Canard colvert","Anas platyrhynchos"],
  AnserAnser:["Oie cendrée","Anser anser"], AnserRossii:["Oie de Ross","Anser rossii"],
  AythyaAffinis:["Petit fuligule","Aythya affinis"], CanisLupus:["Loup gris","Canis lupus"],
  CervusCanadensis:["Wapiti des Rocheuses","Cervus canadensis"], LepusAmericanus:["Lièvre d'Amérique","Lepus americanus"],
  MeleagrisGallopavoSilvestris:["Dindon sauvage","Meleagris gallopavo silvestris"],
  OdocoileusHemionus:["Cerf mulet","Odocoileus hemionus"], OdocoileusVirginianus:["Cerf à queue blanche","Odocoileus virginianus"],
  OreamnosAmericanus:["Chèvre des montagnes","Oreamnos americanus"], OvisCanadensis:["Mouflon canadien","Ovis canadensis"],
  PhasianusColchicus:["Faisan de Colchide","Phasianus colchicus"], PumaConcolorCouguar:["Cougar d'Amérique du Nord","Puma concolor couguar"],
  SusScrofa:["Sanglier","Sus scrofa"], TaxideaTaxus:["Blaireau d'Amérique","Taxidea taxus"],
  UrsusAmericanus:["Ours noir","Ursus americanus"], VulpesVulpes:["Renard roux","Vulpes vulpes"]
};
/* Horaires : { Espece: [["eat"|"drink"|"rest", début, fin], ...] } en heures de jeu (6.5 = 06:30). */
const SCHEDULES = {};
/* Logos : { Espece: "data:image/..." } */
const ICONS = /*__ICONS__*/{
"TaxideaTaxus": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADsAAAA7CAYAAADFJfKzAAAD0ElEQVR42u2ZTUgbQRTH36RtzDYuq5toCdWAQdhDreKlkIvkUNSS0IPQD7BYxFIaU6ylCC0UajGEUMmh1QjBlFUMiyQHPaxgwINepMfawkKPeorSKmg0pzo9tCNh82E+SSzzgyW7M7s783/vzcybDQCFQqFQKBQKhUKhUCiUFBBCedfZbLa6sbGxW7FY7Ds5FEWRnU7njYqK0ev1wPM8EgRBW+g7BEHQejye7p2dnS84ByYnJx0FGT6fmxsbGzUAAHt7e6fp6o1Go8bn8z0ZGBgIkLK1tbUPAACHh4c/k++tqam5CgBgt9vHC+n4ysrKuMPheF8WD4qiOCSK4hC5HhkZ6VAURSYHrgCyLL8rudDl5eU3xKuiKA5hjHGyUEVR5Pn5+acXXrBW+3co8jyPSAM8z6eEfzQa9eAKYbPZ6kom2O1238YYY7/f/wAAgPyGQiGnyWTShEIhJ64gsVjsOwBAR0cHU9QEhTHGAAAGg0EzMTFxf3h4eHFmZuYhx3E8uae/v3+m0ktcbW0tOj4+Ljx8ieW0Wi34/f4H5DrZCLhKmJqaulfQ0oMQgtPTU/zvHFmtVnZzc/MQAGB2dnYAAGBra+srAMD09PS3akhe5ubmngwODn7OO+OJx+O7xHNWq5Ul1mNZ9sw4Lpfr5snJyS9cRdTX16O8hcbj8V210IsAyQPSrRYpYYwQgqOjo12WZa9hjM/GZXL4EhoaGq6T856enjGGYfhqCGee5zUHBwc4r4ckSXqOMcaSJD1vamq6lMusXQ2QJIMkQeWyKKoWwZk2JZeydZ5hGMQwDEokEueKTSQS0Nrautve3u6odCi3tLT8liRpQ12e0dX7+/uYHBdtD22328fdbvftorZ45xGNRj3d3d1vctlYbG9v/0gua25ubgUA6Ovr+5BPm6urq24AgN7e3rfqOoPBoCm5s8gElutmIJ+JbnFx8UW2d3V2djKZJsiFhYVnZQsfdWMmk0lTrFhSvrGx8SmbWEEQtPm2VTKx4XD4JQCAWvDS0tJrAACdTpfyvNlsvqz26nnLW3K9LMvvyiZWr9efnYfD4ZeZGkmuI2LVBAKBR+qOGo1GTTaxwWDwsfo9Xq/3TsnFtrW16YhgdSeIV8l4TufZZFiWRecJ6erq4nLNhb1e751IJPIqEom8Klqo2Wy+DADg8/nuphNKshe10GxiOY5DgUDgEcdxKQKCweDjXMejxWK5UrbPqOlEEqHq8M0UwpmihnyxVItcX1//mC6EK4rFYrnicrluFmttnU4Ho6OjnfQvBwqFQqFQKBQKhUKhUP5z/gA4Px2GsmznKgAAAABJRU5ErkJggg==",
"UrsusAmericanus": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAD4UlEQVR42u2aT0jbUBzHf2k1sBStrcVaLUGsUnaZl623naTX7TScY6JsoHNkjNEVHEx2kV1E3VYP7WB6KGRClHTaHTwWZpHdOusxIAjq1AmythO7mh22QAn51zUtTX0fKCTtL+/P9/1e3nu/XwEQCAQCgUAgEAgE4hKCVapgkiQb5ubmnhUKhd9yNhRFvT08PLwwnGp2ux0rvrbb7Vg0Gn3El8nKykqQYZhAzXa8u7u7sfg+nU7H+ArBMEzA6XSa1Nok2OM4Xj0hNjY2wnwVSSQS7/x+f6vf728NBALX4/H4q3g8/qrYhmXZiYp33OVymfgaxu12m1mWnaiIGDRNU7yB0CqCScuo0zRNDQ4Ohi7dMuhwOExHR0cFw3YOw7CyPGB+fv6JkUc3mUy+BwDw+XyWkj3A6KMv0NHRYd7f37/Q7AFWqxWrh9EXmJmZeVzSFDg9PeUBAAYGBt7UgwBKW3FNO6x6IBqNPirpHWCz2bCTk5MLqDOkVgUTXCJ4nucnJydvGn7LqxXxeWF1dfUlQRDqU8Dlcpn29vYK9eLyHo+nEQCA47i84afA2traZE9PD479o7293by8vPxc+Ihd3uPxNHIcl5fqvOE8AMdxLJ/Pq9r19fVdEa5TqdSvks8CFosFMpkMb8S9fakYagpsbm5+qIoA2WwWLj16L0mpVIoZGRnpWV9ff11OOU1NTVhVBFhaWnqqR2AzGAz69BQ2EoncBwDwer14zXkAy7ITDMMEent7G6XKDAaDPqXnSZJs8Hq9uFo9wom1pkZfSwzu4OBgSyknINiJd3ByXlBTrl+OAMWdF9xbrb6KdH5xcfGhUqWdnZ3mrq6uBqnfaJqmlMp2u91muXLFCRAcx1WnYEXeAWqdV7L7XwEWFhYeiENx/yI5t9QOOlUToLjzAACxWOyFXgLIpb+0eIHuIogryOVyP6TspATQMi9LfUaLCILHVGQrPDY2dkPq+1wu9/N/Kpudnb1dfL+9vf1Jyf78/BxaWloU2xiJRPTLJjMME9AyOnJpskQi8a6UEU2n0zEleyEbbbVaMbW0ui4COJ1OUzkCCAHItrY22VETp9RDodAdi+Vv3kIcrRETCoXuKIlAkmSDLkIkk8n3QlZFCofDoRoyk4vEyv2RQhBBjdHR0auZTOa70va7pCO2hjM4yDkDRVHXdnZ2vgMADA8P3wcAODs7ywIADA0NheXK3N3d/SpcNzc3dwAATE9P352amvqipdEEQUA2m5VsVDgcvjc+Pv6x7k+rBEGAHiuC2agC5PN5sNls3ziOS2xtbX3u7++/dXx8fAEIBAKBQCAQCAQCgVDnD8pVA+px2zuXAAAAAElFTkSuQmCC",
"CanisLupus": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADgAAAA4CAYAAACohjseAAADW0lEQVR42u1az0sbQRR+kxhLChtIEJdIiRLdiwc9eMulUHppyaXgHm0PBdPDXiS0oFgCIhJJU6Qh0CaihcBSdlBCtAX/AAUll/bk1RySmx5ig9Da6aVb1uBuNvsj6yz5ToHdzObb78335r0XgD76oBfT09N+15Irl8uLhBDCsqzHdeTGxsYGyD9gjJOuJug6Fcvl8iIAgJKgq1QkhJCdnZ3X5Basr68/pZ6gGjkZwWAQUU0wHA57tAhub2+/pIkPUgtTzS8hRI2KHqNhTG2I7u/vp4hORCKRAVcqKOPs7OzXzMzMfdcR3N3dfYMQQqOjoz7qQrRarZb0hKerTQYAoFKpLFOZJrpRh4Z0YcpkaFHxRoFLugRVB/GVlZVHxADuMklL6rzZ2dl3GOPkna8bjYSoWlk1ODhIv4vqwenp6bd8Pr8IALC1tfWj1Wq5i6Aa9vb23gIAJBKJtUaj8adnjE9OTj4TBxAOhz09MZnj4+OvTuyVer1+LUnSgu0EWZZ94JQh8Dz/vlQqvXK0ZdELhEIhe4+AThO0XUVJkhbcoiLSUtHxJG1BtaJqzSMjI16nCYqiKNimoGw49Xr92kmSfr8fXV1d2UPQDaFKxdTo4OBgzbbFu+mTtkOSpAVRFIWhoSFLcqstLcrJycl7ejtsoVAIqZ0pRVEU9BLZ2Nh4pnYtnU4/6Xni78YV9RJsNBrfte6xlGinxG/HKUnvvRjjpFbLpOcmEwgEPHrV1puLeZ7PchznM9wbGh4e9ljd5S4UCnN6asRIJDKgV3WO43ymCeZyOb69KDaqJsMwSO8ES22bYIyThondVkLF43H28PDwo9IQjK67urr6uNu2ZDQa9QmCMCUIwlQ0GrVm+KN0PwAAJUGr3Fme/TMMg9rD10zf1ZDJxGKxBADA0dHRJ6vM5+LiggAANJtNMj8/X+rp3EN+k6IoCvF4nFWGq9E1vV7v/3U3NzdfaD3X1s45x3E+tdxkZt1KpbLcaR1bK3zlXpDfIMY4afatjo+P+5TkCoXCXCeCtvRo2pVSkjPzB4R2h2QYBnXKk2YIqv7IYrH4HAAgk8l8AQBYWlr6oLxeq9V+G3ngxMTEjaFFs9kknWrQ8/Nzw9vhTk5oU6nUQ/nz5eXlz2w2W4U++nAn/gL4A7V/JzwtfQAAAABJRU5ErkJggg==",
"AythyaAffinis": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADEAAAAxCAYAAABznEEcAAAB6UlEQVR42u2YPWvCQBiAz2glHZ2CGFwcDBQq7eTvcOsodDAgSihChoJ26dChk+hUEJJJCYokguDokH8g5bbg6J5B2ut0JcWolw9MQu+BDBfukve5N5f3EgAoFAqFQqFQiFAUpYEcKIrSSJTAZDJ5Qi4kRuSYQGJEeJ5PIwJIrpWKSoI4wFTqbIxMVFkg7Vsqla4SuRacaJrWiaXEfr+3kQcMw+glXgKLCIKQjY3Ecrl8PRXwfD5/xoebjCiKN5FLyLJc9fJKFQQhaxhGD/fZbDZG5BIcxzFB6kJsOCZhmuZH4vdMfrKR8TqgXC5ndV1fOM8VCoU7Z3s2m3VbrdYAt3e73beXe1iWZRaLxWqos5bP5xlVVUXkE7fXo6ZpnVNjxuOxFJoAhHCFEEKqqor4QAHAheucRCiLHEK4ghCums3mLc4GujBe9lh/kCTp3hk8AAAEnX2/+HqkWJYFLMv+tiuVyjWKmECPk7NCxl0i45YN27ZjUTkXi8ULSb+Dj6K4CHjhQGK9Xg/iEpxlWZ++B0+nUznqtTAcDh8Cz0KUIrlcLrwfGDzPpy8po+t610+cxMb4g71Wq72FNUmj0egRAADq9Xqg7bevtHEcx/T7feJqyjAM02633wEAYLvdftG/zxQKhUKh/Ed+AMdYH7R9oj3FAAAAAElFTkSuQmCC",
"OdocoileusHemionus": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAF20lEQVR42u1bX0hbVxj/kmuSu4QsxLnG4B8kxSkDK+5B9rBFWnyxjKSKLX0QqnHgHmQ2q44qQpuSMTMXjdJCHbMpCllRU1LXdAilyxBfhi/TF6HUCRbNShdJ/yia6beXHjlNo96Ym+Te4O/Fm3O/853z/c7vfOece68ARzjCEYSKc+fOFZw/f76Qq31OTo5U9EFbLJaPyPX6+vq/XOqYzeZcs9mcmxHBz87OjgIAzM7OjtpstpPknl6vf2t0iR0AgM/n6/T5fJ30fblczqlNQUvmypUrv5Pr1dXVHY1GI9FoNBJ65Pequ7W1JV4C6Glgs9lOEiWo1WppOBxGAICbN2/am5qamoid2+12k2tERACAioqK90Q1BWQyGeAb9PT01Oh0OikJJpZtMBicB4DdvwSbm5svubYpGAVUVlaqIpEIOByO06Sss7PTPDAwUBdtW1ZWxkYiEXA6nc3RwWcEEBGJGg6yDQaD8zQJLMvC5ubmS5ZlYWxszHpQ/SwxEdPT01MDAHD58uXf9rLp6uo65XA4zOFw+KVCoVCLauSPHTsmJQpgWRYQEV0uV63L5apFRHz06FFfdB273V5NlKJSqXZzCD2VRIe+vj4zUnC5XLWEnGgwDAMYBVEHTxPgcrlqY90nmxyGYXYVgIioUqkyIwkS+SMikpGPRQaxsdvt1QzDgMPhOJ0xRIRCoUUSoM/n61xcXPyDvl9SUiJHRDSZTLkmkymXtt9ruoiWAILJycnukpISOQDA5ORkdygUWoy2Gx0d/SojpkF3d/dneAhkxOjTpzyugYdCocWMCp7g+PHjsoOCNxgMMmKv1Wol8fgXLGMsy8ZdR6vVStbW1jCeOhKhK4DLeQAAQCKRHCoWzgpQKpWcndKSPIzkybXX6+3gWo/LwSdhBRQVFWU1NDR8arFYvgMAWF5e/ovcm5mZuT8yMhJYWFjYSnTU8/LymOvXr3ecOXPm+7hGUyqVcBQMNwI0Go0kHA6jUqmE169fc/b84MED25u1PNjW1jZEyhUKxVvtKRQKssvroOUeb+AAACMjIy0XLlz4iXcFxBt8KlFQUJD19OnT7UR8SPhKQqnGxsZGSKlUfpCon32ToJAPFeXl5bmHWffjIqC5ublciMFPTEy0P378OAIAEO+6L5qN0H44e/asMyUN0Y+YhILx8fFLfMYoqiS4trb2d3Z2toFPn6KZAuPj49/wHTwnPHz4sFcI0k/WUVcUCtDpdMyzZ892ZDJZ6hvPz89n0jnydru9mo/1PuEjaTqDTzvGxsas6SCAYZikxybYHOB2u5u3t7eTLn1OzvV6vXRlZWXPU9ft27e/bGxs/HljYyNEl09NTfXSv3d2dratVmt/f3+/ta6u7odkPOFJCvR6vRQR8dWrV/9Ey9TtdjcfxqfX6+3YT/6CkqPH42n1eDytLS0tH/O1PhcWFmbRfm7dumUZGhpqEBwBHo+nFRFRr9dLYxHA1+oyNzfnpcsEEXxpaamcdKi0tFQ+PT19g+70xYsXKxLxf+fOnbZoMgVFgN/vv4qI6Pf7rwIA0ARMT0/fSNS/wWCQCZoAevRpNSAi1tTUfMj3JkuQCiCjT9TA1+iTNz+CJoD+AisYDM6TzsXzwiKePBDdZirAeQlzOp276/1BmxgxgTMBvb29f969e/db8pt+hZWxiCVHsoPjaxrk5eUx6ZwCBz2GuhSdkIqKirL4TFQ5OTnSdCbBuLexS0tL/927d6/rzbT4ItEOPH/+fCdWeVofgOyngGSogPY1ODhYj4goKAKKi4vfSXjk+x0+VEAIGBwcrNdqtZJUEsBpCrx48WI7Bjm/AAC0t7f/mmgnJiYm2gEATpw48Tl51VVWVva+YBSw19uYWB8pJdIOmQaBQGAgEAgMCEYB9fX1P+p0undsh4eHGwEAnjx5ssVXh4xGowYAoKqq6uu0K4D8ywoiYiwC6NMcX+0YjUaN0WjUpEoBB8JkMuWq1eqkJySr1frJtWvXTsERjnCEVOJ/DPUzcpskQ6MAAAAASUVORK5CYII=",
"PumaConcolorCouguar": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADkAAAA5CAYAAACMGIOFAAADM0lEQVR42u2YX0hacRTHj0vBJjg2WdAflgjBXq5D5noYxFjYSy/Rk+xhL27BBkUwfZkMtiAGMriwQQSx3Qoj7qaBSY4JITY20ClY2sNVZlkGXkoMN3y4bfnb0x1yybR5tRq/z9O95/x+5/L9nXN+v3svAAaDwWAwGAwGg8FgMJgjaSrniEQidCaT+dLS0tIklUqL+/v7xf9KeXd3twKVIR6Pe4eHh7XnSY9EaOjq6pIlEomDkwZKp9PBWCz2ye12fwAA4DjuAACgs7OzHQBApVJdBQCQyWQyAAC5XH4RAEChUCgBABiGWWMYZmN+fj5Vd9Ucx/1Ep8zc3Nzjugk0m816dIaoS7nm8/kdpVLZfqb6SSKR1BrjQulNNpv9XnrvdDotQ0ND1+taPhWYmpq6L3rQeDzuzeVyG729vZeFvvNetlXTKGEURZlomh5FCCGapkcbKpKiKFMjRLpcrqeliypaT1aDyWSiGrmoDofjCQCA2+1+1tBsRiIRut6ZDAQC74Qt0rBMAgB4PJ63QpvNZuuPRqPOvb09plAo7PL2QqGwu7m5+Xl1dfX9yMjIDaPReG1xcdF6kufNzMw8BAAgCEJ+qhtQLfOz2Wyi0q6KEELJZNIvjLO9vR3gx3u93peiZRIAIBgM1tSbDMN85K+3trZCBEE0C8dYrdbb/LXFYrml0WjuDA4OtpWOCYVCC8Vi8TfHcT/UavVNUY8cgiDktWRyYmLCyM+NRqMLAABqtVoqzGZHR8ffz8GlpaXnCCGk1+sV5eKyLBvzeDwv6lKytcxnWTZWavf7/a95n7BEWZaNIYSQRqORlYtps9n6RRN5eHj4CyGE8vn8Ti0ip6enHwh9mUxmrdwCrqysvEEIobGxsbtH2UXdfGoRabfbH1WqguP8fX19Kt6fSqW+IoRQLpfbaG1tvSCawJ6enkv8Q9Lp9Ld/fWuqJtOV4ul0umbRjw+SJAdK+9HhcJjFPnYmJyfvndoLOgCAwWC4Eg6H7eFw2O7z+chq562vr7t8Ph9JkuTAcePGx8cNvMDl5eVXov/jOQvodLpmrVbbBgAwOzubxD9VMRgMBoPBYDAYDAaDqRN/AMsLAPMXr66RAAAAAElFTkSuQmCC",
"PhasianusColchicus": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADMAAAAzCAYAAAA6oTAqAAACvElEQVR42u2YP4jaUBjAvxeJbQ3+bRSEbIKCSN3klq6d6nBwN7RgCxlKBaXccBWhTgcuSpU4KOKmpGLRwUUKxVE6uN3o5uSgWzm3vi6XI5caz2vyopH8QNAk5Hu/9733vfcEsLCwsAAAQAhBLpc7OSqhxWJx7XA4AADAZrOZXwhjjI9GyOFw3BOiafo4hKrV6ikAQCKRYEwpYrfbAQCgWq2eYoxxvV5/cxRFwSxCaNcHMcYYAKDRaLxNp9PfSDeMZVlK/rtSqXyQvqdSqYamlweDQQrf0uv1LozoaaxCt9v9pPnlciEpU/sSklda0whtkpAqbalUeq05QK/XuzBCiOM4G5EhpkQUxQxpoVgs9lQeg1g1ZVmW2pR+PRmNRldEOyyTybxQy47WgMFgkAIAYBjmHxEiMrPZ7KfeQj6f7269YxhGtYIRGWYYYywIwtm2iiP18q4EAgFKWViUdDqdtO4yNE3fE/J6vWhT8H6/f/mQVCQSsQ+Hwy94Bx6SQf8rJAjCWTab/X57/kHFYvFVPp//senZwWDweb1e/5Zfc7lcz5PJ5NVjYvr9fttyufxDfEGLx+PP5vP5L0wQ5X5Nt8woN6CkWa1WM5Zlw9ueobQGcblclBEy5XL5nSHniGazmcKEMfRgNB6Pv5ISabVa7wEAnE4nIjpnjJg/CKGd2qnrePf5fLrPH4/HQ8G+UFtAtQyvvaKH0EGISIRCIXrXbYqSdrv98SD//nms0MGKSBnaVUR+FDBNZhaLxfVkMmluyshBC/X7/Ut5o71e711j3W43Mk1WlEJSheI4zhaNRp8AANRqtfNarXYuXTeNzKZ7brcbmU5m27ph+EZS655N7fiMEIKbm5uVqWREUcyo3S8UCi95ng+bQsbpdCJJSC1D0+m0LX1MISWKYmZbhnieD/M8HzaNkIWFhQUR/gL+ucxxUAZxjwAAAABJRU5ErkJggg==",
"VulpesVulpes": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAD4AAAA+CAYAAABzwahEAAACzUlEQVR42u2YwWvacBTHn51JNaEHw1AECdIULF5EArLDbpNJ66mwy067dlAYhRUdePAgopct6MGLN3soUlGEHIT+Fzs5/wERd+1ho3u77DeyNLFxLmm6vg8E5Pd7kvf9vV/e770fAEEQBEEQBEEQBEEQBEHcH+fn528fnehoNLqFiBiNRrceXbTxF+YFeci6bJ0PhUK3xpbL5ZdSqfQMAGCxWPwAAFAUhfvvop1MJoNog67r1Vgs9tdRz+fzUqFQeMoer7UFVk3OZrOrvb29F6tsLi8v3wMAnJycfOI4LtBut8/YHMdx2+x3sVisOnFoNBp9KJfLH6fT6bd7izj6gE6n85r5k0qleNdFD4fDMvoIT5Kp30Qz+v3+qSuCB4PBGT4Adnd3OQCARCLx5J+KHwwGZ8PhsCzLcpCNy7IcnEwmdb9FX1VVwZOEl81mw35ZgEql8txT8QAAtVot76ao+Xz+Wdf16l12vV7v2PPjLh6Pb11cXLxzS3wmkwk7sfNUvLFqcyp+PB5XFEXhFEXhnNjrul71pXhz9K0ckiQpIEnSrQrRLH42m11ZCQcAcLLlEREbjcaB58J5nres9Nh8JpMJ39ULAAD0+/1T85jTHWJcLLtGyxPh9Xr9pZ19JBIJmMWzI0qW5eCm4vf393lXy1xRFP/I8qqqCswBjnPWsTJ7c93Axlnrq6qqsM5RWqvV8q5H/Obm5juLDktkq+yZyF6vd4yImEwmg3Z5wNzzr7sAPO9SbyOKIhi/L/O3tmq7GzuwXC4nGucFQQBEREEQbD+vZrN52Gw2D9fp8jZiZ2fnd6ZmL06n09tWWbjVar2yOg7tHGJH5Srh8Xjc+6svo2gWbfOdXDqd3tY07Yg9VqLN/zGK5nkeNE07srJZt97Y5KbIkkajccAEsCTn1Jlut/uGZXYrrq+vvyIimheNIAiCIAiCIAiCIAiCIHzOT2bWdB8Xb+4hAAAAAElFTkSuQmCC"
};
/* Logos de secours (game-icons.net, CC BY 3.0) pour les espèces sans logo du jeu */
const ICONS_FALLBACK = {"AlcesAmericanus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m139.3%2020.25l-16.1%204.5c9.4%2033.5%2022.3%2051.1%2037%2060.3c14.9%209.4%2032.1%2010.2%2050.9%208.5c25-2.3%2053.2-9.6%2082%201.1c7.8%203.5%2016%207.95%2024.7%2013.85c4.6-1.4%208.6-3.2%2012.6-4.5c0%200%203.2-10.25-2-23.35c-4.5-11.5-15.7-26-44-36.2l-5.6%2015.6c17.4%206.4%2026.8%2014.3%2031.6%2021.8c.7%201.1%201.2%202.1%201.7%203.1c-3.8-2-7.7-3.8-11.5-5.2c-28.1-13-50.6-13.8-68.6-15.8c-9.6-1-17.7-2.2-24.4-7c-6.7-4.9-11.7-13.4-16-28.2l-16%204.7c5.7%2019.6%2013.3%2030.4%2022.2%2036.9c4%202.9%208.3%205%2012.9%206.5c-15.8.85-30.7.67-41.7-5.9c-12.2-7.7-21.9-22.9-29.7-50.7m89.5%203.6c-.9%2011.2%201.1%2020.3%204.4%2027.7c7.7.96%2014.4%201.1%2021.4%202.3c-5.4-6-10.2-15.2-9.2-28.8zm120.3%2013.5l-10.9%2012.5c8.2%207.2%2010.5%2015.8%2010.5%2023.1c-4.4-3.92-8.4-6.53-13.1-8.9c7.2%208.42%208.2%2023.36%208.7%2031.4l15.5%201.7s17.6-35.2-10.7-59.8m-80.7%2069.35c-17.5%202-26.8-2.6-32.4%2013.8c0%200%2018.8%2027.9%2068.9%2027.2c-2.8%2011.4-1.5%2019.8-1.5%2029.9c0%2033.6-27%2062.9-86.5%2062.9c-30.2%200-66.9%205.4-94.9%2020.5c-19.9%2010.7-35.47%2026.2-42.36%2047.7l7.81%2010.9l14.95.2v61.7l-18.24%2028.3l5.24%2082h17.3l1.5-66c8.6-5%2028.3-18%2045.1-38c22.8-26.9%2040.3-66%2019.7-114.4l15.4-6.5c16.9%2039.7%2011%2074.1-3.8%20101.8c28.3-.9%2052.6-2.7%2073.2-6.1l-4.7-56.3l16.6-1.4l15.8%20186.9h17.2l2.9-121.7c13.7-5.8%2044.9-27.1%2059.5-101.1c1.8-9%202.8-16.6%203.3-23.1c2.3-16.5%203.6-35.1%204-56.3l-24.5-7.7h75.3l7.3-16.5c-7.1.3-15.6-3.4-15.6-3.4l1.7-8h15.8l-85.5-44.3c-9.5%203.6-19.5%208.3-26.5%2014c-5.6-4-25-16.5-52-17m95.5%20226.6c-9.7%2018.1-20.1%2031.6-29.1%2041.2l47.1%2020.8l-20.9%2047.5l15%207l33.4-64.8l-44.3-37.4c-.4-2.3-.9-6.8-1.2-14.3m-153.8%2050.8c-11.3.7-23.3%201.2-36.1%201.4c-8.7%2011.5-18.7%2022.6-29.1%2031.2l8.7%2075h17.1v-65c7.3-6%2024.9-21.3%2039.4-42.6%22/%3E%3C/svg%3E", "AnasPlatyrhynchos": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M319.398%2026.76c-9.51-.074-19.237%202.177-28.966%208.615c-75.118%2049.7-18.154%20114.97-2.026%20166.176c11.882%202.75%2026.068%203.496%2040.574%201.786c17.012-2.006%2034.346-7.262%2049.022-15.365c-6.18-11.668%203.62-29.6%209.035-38.728l83.396-8.392c12.108-7.608%2021.486-19.257%204.055-24.213l-82.885-11.448c7.013-28.32-22.403-65.608-41.035-71.92c-9.898-3.354-20.393-6.427-31.17-6.51zm29.043%2049.21c8.286%200%2015%206.716%2015%2015c0%208.285-6.714%2015-15%2015c-8.283%200-15-6.715-15-15s6.717-15%2015-15m43.038%20125.055c-18.094%2011.122-39.446%2017.72-60.388%2020.188c-14.264%201.682-28.372%201.5-41.283-.82c-77.015%2018.895-133.99%2036.876-211.24%2036.876c-24.21-3.115-31.616-11.996-50.368-20.08c16.237%2056.88%203.742%2095.626%2064.382%20131.193c105.145%2050.197%20218.445%2051.527%20320%200c21.96-11.142%2033.838-103.735%2017.986-127.114c-8.27-12.196-27.656-30.114-39.09-40.245zm-28.93%2055.27c.275%2028.072-13.338%2050.968-33.58%2067.04c-20.24%2016.074-46.96%2026.048-75.013%2030.925c-28.053%204.876-57.493%204.613-83.498-.717s-48.854-15.582-62.87-32.49l13.856-11.487c9.996%2012.058%2029.158%2021.53%2052.63%2026.342c23.47%204.81%2050.974%205.107%2076.8.617s49.922-13.804%2066.902-27.287s26.994-30.408%2026.774-52.765l17.997-.178zM176.17%20416.35l-.266%2044.437c-11.283%205.013-20.25%2012.844-27.486%2024.455h144c-14.892-14.892-33.408-29.823-64.274-31.777l.188-29.123a481%20481%200%200%201-17.986-2.06l-.204%2031.265c-5.774.325-11.17.92-16.205%201.844l.21-35.566c-6.128-1.044-12.176-2.194-17.978-3.474z%22/%3E%3C/svg%3E", "AnserAnser": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M370.019%2018.023c-2.843-.035-5.859.197-9.075.73c-81.664%2013.54-38.657%20142.295-36.095%20217.397c-84.163-16.327-168.007%20121.048-289.118%20152.787c58.086%2052.473%20206.05%2089.6%20331.739%2011.85c39.804-24.622%2045.26-92.014%2034.343-165.049c-6.703-44.845-71.755-133.176-10.269-141.266l.611-.504c12.884-10.608%2016.606-23.842%2022.522-37.699l1.699-3.976c-11.688-16.016-23.17-33.986-46.357-34.27m5.08%2019.625a9%209%200%200%201%209%209a9%209%200%200%201-9%209a9%209%200%200%201-9-9a9%209%200%200%201%209-9m52.703%2034.172c-3.28%208.167-7.411%2017.45-14.612%2026.293c21.035%207.63%2041.929%203.078%2063.079-.863c-15.515-9.272-32.003-18.195-48.467-25.43m-89.608%20181.053c19.109%2025.924%2021.374%2053.965%2011.637%2078.183s-30.345%2044.797-55.67%2060.49c-50.65%2031.389-121.288%2044.45-170.553%2017.11l8.735-15.738c40.364%2022.4%20106.342%2011.833%20152.338-16.67c22.997-14.252%2040.72-32.684%2048.449-51.906s6.596-39.053-9.426-60.79zM273.28%20456.322a333%20333%200%200%201-19.095%203.232l-3.508%2016.426h-13.084l3.508-14.842a400%20400%200%200%201-18.852%201.506l-7.408%2031.336h95.79v-18h-41.548z%22/%3E%3C/svg%3E", "AnserRossii": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M43.9%20465H458v-20H43.9zm79.4-39h123.9l3.6-9l-43.3-15L94%20410c8.9%206%2018.9%2011%2029.3%2016m148.4%200h82.8c35.2-27%2045.8-70%2040.7-105l-26.6-182L473%20129l-1-25l-54-1l-13-38c-28.1-27-128.6-30-107.8%2076c22.1%20113-2.2%20136-2.2%20136l21.6%2012s22.9-26%20.2-152c-10.3-58%2025.7-84%2077-56l9.9%2035l-26.1%203l-16.3-17l13.7-5s-26.6-19-49.1-5l27.8%2051l18.4%20148s-12.2%2057-135.3%2094c-15.2%205%2052.7%2011%2052.7%2011zm210.3%200v-14h-88c-3%205-6.2%2010-9.5%2014zM312.3%20308l-65.1-24L39.9%20386h41.6c29.6-1%2091.8-5%20147.2-24c33.6-12%2065.1-29%2083.6-54%22/%3E%3C/svg%3E", "CervusCanadensis": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m139.3%2020.25l-16.1%204.5c9.4%2033.5%2022.3%2051.1%2037%2060.3c14.9%209.4%2032.1%2010.2%2050.9%208.5c25-2.3%2053.2-9.6%2082%201.1c7.8%203.5%2016%207.95%2024.7%2013.85c4.6-1.4%208.6-3.2%2012.6-4.5c0%200%203.2-10.25-2-23.35c-4.5-11.5-15.7-26-44-36.2l-5.6%2015.6c17.4%206.4%2026.8%2014.3%2031.6%2021.8c.7%201.1%201.2%202.1%201.7%203.1c-3.8-2-7.7-3.8-11.5-5.2c-28.1-13-50.6-13.8-68.6-15.8c-9.6-1-17.7-2.2-24.4-7c-6.7-4.9-11.7-13.4-16-28.2l-16%204.7c5.7%2019.6%2013.3%2030.4%2022.2%2036.9c4%202.9%208.3%205%2012.9%206.5c-15.8.85-30.7.67-41.7-5.9c-12.2-7.7-21.9-22.9-29.7-50.7m89.5%203.6c-.9%2011.2%201.1%2020.3%204.4%2027.7c7.7.96%2014.4%201.1%2021.4%202.3c-5.4-6-10.2-15.2-9.2-28.8zm120.3%2013.5l-10.9%2012.5c8.2%207.2%2010.5%2015.8%2010.5%2023.1c-4.4-3.92-8.4-6.53-13.1-8.9c7.2%208.42%208.2%2023.36%208.7%2031.4l15.5%201.7s17.6-35.2-10.7-59.8m-80.7%2069.35c-17.5%202-26.8-2.6-32.4%2013.8c0%200%2018.8%2027.9%2068.9%2027.2c-2.8%2011.4-1.5%2019.8-1.5%2029.9c0%2033.6-27%2062.9-86.5%2062.9c-30.2%200-66.9%205.4-94.9%2020.5c-19.9%2010.7-35.47%2026.2-42.36%2047.7l7.81%2010.9l14.95.2v61.7l-18.24%2028.3l5.24%2082h17.3l1.5-66c8.6-5%2028.3-18%2045.1-38c22.8-26.9%2040.3-66%2019.7-114.4l15.4-6.5c16.9%2039.7%2011%2074.1-3.8%20101.8c28.3-.9%2052.6-2.7%2073.2-6.1l-4.7-56.3l16.6-1.4l15.8%20186.9h17.2l2.9-121.7c13.7-5.8%2044.9-27.1%2059.5-101.1c1.8-9%202.8-16.6%203.3-23.1c2.3-16.5%203.6-35.1%204-56.3l-24.5-7.7h75.3l7.3-16.5c-7.1.3-15.6-3.4-15.6-3.4l1.7-8h15.8l-85.5-44.3c-9.5%203.6-19.5%208.3-26.5%2014c-5.6-4-25-16.5-52-17m95.5%20226.6c-9.7%2018.1-20.1%2031.6-29.1%2041.2l47.1%2020.8l-20.9%2047.5l15%207l33.4-64.8l-44.3-37.4c-.4-2.3-.9-6.8-1.2-14.3m-153.8%2050.8c-11.3.7-23.3%201.2-36.1%201.4c-8.7%2011.5-18.7%2022.6-29.1%2031.2l8.7%2075h17.1v-65c7.3-6%2024.9-21.3%2039.4-42.6%22/%3E%3C/svg%3E", "LepusAmericanus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M242.29%2027.29c-4.165%200-4.79.695-5.593%203.058s-.714%208.368%204.065%2017.097c8.758%2016%2032.356%2039.726%2078.675%2064.582c7.15-7.48%2015.604-12.92%2024.57-16.713c-25.48-14.076-44.05-29.58-58.892-42.158c-18.93-16.04-31.326-25.867-42.826-25.867zm-66.274%2054.66c-3.815.007-4.68.864-5.07%201.355c-.39.49-1%201.882-.485%205.125c1.03%206.484%207.16%2018.015%2018%2028.943c21.683%2021.855%2060.793%2042.287%20109.542%2034.72c2.13-.33%204.725-.616%207.846%201.194c3.12%201.81%204.73%205.96%204.77%208.36c.076%204.807-1.495%206.874-2.722%209.546c-2.452%205.345-4.35%2011.657-4.375%2011.47v.003c1.98%2015%2014.374%2026.28%2032.396%2034.63c18.023%208.353%2040.75%2013.004%2058.875%2014.737c12.552%201.2%2027.23.995%2040.9-1.388c-1.555-2.715-2.676-5.576-3.31-8.516c-1.763-8.156.105-16.39%204.093-23.327c6.392-11.12%2018.112-19.685%2032.36-22.83c-4.64-7.837-10.434-16.323-17.024-24.592c-19.92-24.992-47.433-46.955-67.978-47.384c-20.465-.427-44.107%206.055-57.367%2024.242c-2.24%203.07-5.56%204.144-8.018%204.46c-2.457.318-4.623.1-6.92-.284c-4.592-.766-9.7-2.373-15.613-4.527c-11.825-4.308-26.625-10.89-42.127-17.774c-15.502-6.883-31.668-14.06-45.744-19.44s-26.546-8.735-32.027-8.724zm224.422%2061.915a16%2016%200%200%201%2015.533%2015.994a16%2016%200%200%201-32%200a16%2016%200%200%201%2016.467-15.995zM39.79%20190.777c-.804.006-2.017.25-4.017%201.24h-.002c-4.252%202.103-7.437%207.213-8.883%2016.325c-1.447%209.11-.696%2021.27%201.888%2033.53c2.585%2012.263%206.954%2024.683%2012.116%2034.634c3.023%205.827%206.386%2010.568%209.53%2014.133c4.966-17.297%2013.943-33.833%2027.697-48.44a42.8%2042.8%200%200%201-8.365-7.046c-7.05-7.717-11.604-16.873-15.648-24.877s-7.82-14.854-10.64-17.605c-1.408-1.376-2.22-1.714-2.99-1.84a4%204%200%200%200-.683-.055zm437.63%202.06c-11.655%201.13-21.29%207.89-25.342%2014.936c-2.183%203.797-2.794%207.368-2.105%2010.555c.51%202.36%201.71%204.797%204.408%207.29c11.853-4.564%2021.157-11.42%2026.145-20.938c-.286.42.182-1.32-.504-4.184c-.494-2.07-1.397-4.71-2.6-7.66zm-198.496%207.724a568%20568%200%200%200-7.3.034c-71.537.806-120.588%2013.47-152.624%2032.187c-36.613%2021.393-51.716%2050.092-54.844%2081.44c-3.128%2031.346%206.6%2065.513%2022%2094.56c14.84%2027.988%2035.094%2051.027%2051.97%2062.22H312.19c-.134-1.91-.67-3.555-1.502-5.188c-1.637-3.21-4.918-6.56-10.032-9.687c-10.228-6.256-27.12-11.045-44.812-14.438c-17.693-3.392-36.175-5.596-50.625-8c-7.227-1.2-13.393-2.377-18.532-4.125c-2.57-.873-4.92-1.813-7.313-3.593c-2.392-1.782-5.313-5.385-5.313-9.97c0-2.61%201.27-4.982%202.375-6.22c1.107-1.236%202.03-1.74%202.75-2.124c1.442-.765%202.283-.952%203.125-1.156c1.686-.408%203.238-.605%205.125-.813c3.776-.414%208.714-.75%2014.72-1.187c12.01-.875%2028.107-2.106%2044.968-4.688c33.722-5.162%2069.382-16.778%2081.156-36.437c6.403-10.69%205.69-20.67-.56-31.156c-6.253-10.487-18.818-20.728-35.72-27.376c-33.803-13.297-84.07-12.464-132.72%2022.47l-10.5-14.627c33.327-23.93%2067.99-33.66%2099-33.78c18.608-.072%2035.892%203.33%2050.782%209.187c19.854%207.81%2035.666%2019.93%2044.594%2034.906c8.93%2014.976%2010.196%2033.537.563%2049.625c-17.64%2029.45-58.476%2039.55-93.876%2044.97c-5.897.902-11.315%201.47-16.844%202.092c8.423%201.25%2017.318%202.606%2026.22%204.313c18.544%203.556%2036.893%208.25%2050.842%2016.78c6.975%204.267%2012.99%209.656%2016.657%2016.845c2.058%204.04%203.204%208.593%203.37%2013.375h130.66c2.072-1.76%203.435-3.254%203.844-4.063c.538-1.064.46-1.178.25-2.062c-.423-1.77-3.667-6.165-7.78-11.125c-2.527-3.044-11.017-7.917-21.658-10.594c-10.64-2.677-23.344-3.65-34.25-2.22l-2.344.283l-2.218-.876c-6.667-2.715-11.864-9.652-12.25-16.313s1.89-12.352%204.72-18.467c5.655-12.23%2014.802-26.366%2022.186-42.72c7.384-16.352%2012.907-34.52%2011.72-53.843c-1.153-18.73-8.467-38.93-27.84-60.88c-.622-.052-1.248-.1-1.86-.16h-.002c-19.505-1.864-43.524-6.62-64.08-16.146c-15.233-7.06-29.065-17.167-36.415-31.074c-4.692-.1-9.332-.172-13.85-.18z%22/%3E%3C/svg%3E", "MeleagrisGallopavoSilvestris": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M419.1%2021.18c-5.5%2013.76-17.6%2026.38-26.6%2030.87l-29.9-13.97c-5.5%2014.92-3.3%2024.37%203.5%2032.96c-9.4%204.87-20.5%205.17-32.7%202.27c-1.5%2015.76%2010.9%2029.39%2026.2%2029.39c6-7.82%2015.2-16.68%2027.2-22.75c14.7-7.42%2034.5-9.25%2053.6%202.76c24.1-1.56%2031.4-27.47%2031.4-44.17c-20.3%208.09-25.9%2015.21-46.3%2017.73c10.5-10.22%202.7-26.56-6.4-35.09M68.76%2089.2c26.79%2016.4%2052.74%2027.7%2058.64%2050.1c-35.13-11.3-66.12%207.7-87.19%2041c27.57-9.3%2045.01-15.7%2074.59-12.9c-26.81%2011.7-54.33%2025.1-52.48%2047.1c19.05-11%2023.5-17.7%2052.68-17.6c-28.21%2016.9-43.69%2028.1-37.58%2066.5c9.55-16.1%2033.08-31.6%2050.28-34.4c-24.8%2030-29.27%2048.6-18.8%2078.9c8.9-13.6%2018-37.1%2036.1-47.2c-9.2%2020-5.5%2049.6%203.2%2063.6c9.4-17.4%2016.4-35.8%2035-50.2c20.4%2033.1%2035.7%2067.3%2085.7%2094.6c7.8%208.4%2012.4%2018.4%2013.2%2032.4H337l17.5-32.2c52.1-20%2081.4-51.1%2096.5-87.5c-8.3-4.5-13.4-12.4-16.9-19.9c-13.3%2013.2-20.8%2025.8-29.7%2041.4c-8.7-12.5-15.5-27.6-17.1-41.3c-11.7%209.7-18.7%2019.6-27.4%2031.7c-6.7-14.4-12.2-31.2-12.4-44.9c-19%206.5-24.4%2014.7-37%2029.2c-6.3-21.3-12.7-47.2-6.6-62.6c-75.9%203.8-67-92.4-98.4-118.06c.6%2014.46-8.2%2040.16-13.1%2042.06c-20-46.54-89-49.79-123.64-49.8m343.04%201.27c-6.2%200-11.8%201.88-17.4%204.65c-11.3%206.58-20.6%2015.78-27.2%2026.88c-1.8%2014.9.6%2029.7.1%2044.5c-.6%2020.5-16.8%2042-34.9%2045.4c-2.1.3-4.1.7-6.1%201c-10.8%208-8.2%2019.6-5.7%2029.9c15.3-10.2%2029.4-12.4%2046.3-15.2c-2.1%2010.3-2.8%2021.7-1.2%2031.1c12.7-12.8%2024-20.4%2038.4-30.8c-.7%2013.4-1.2%2028.7%201.8%2040.3c11.2-15%2020.9-23.3%2035.1-33.5c4.4%209.1%2010%2025.8%2015.8%2030.5c2.6-8.5%204.4-17.3%205.8-26.2c1.9-13.9-3.9-27-10.4-40.3c-12.9-.4-25.6-7.6-35.1-17.8c-12.2-12.9-19.3-33.1-10.2-52.5l2.3-5c10.9.3%2022.8.7%2032.1%203.5c12.5%201.7%2024.4%2012%2029.3%2010.2c-3.2-13.1-12.5-34.6-34.6-31.1c1.1-10.04-17.3-15.29-24.2-15.53m-1.7%207.12c4.1%200%207.4%203.21%207.4%207.21s-3.3%207.2-7.4%207.2s-7.5-3.2-7.5-7.2s3.4-7.26%207.5-7.21m10.4%2043.31c-2.7%2010.5%201.5%2020.5%208.9%2028.4c6.6%207%2015.5%2011.1%2022.5%2012.1c-.2-16.6-1.9-26.9-5.5-31.9c-6.7-7.6-17.2-8.1-25.9-8.6M286.1%20418.2l3.3%2018.4c-10.3%202.4-21.2%203.7-35.9%201.8l-2.2%2016.8c13.1%201.8%2024.2%201.2%2034.1-.4l-18.6%2018.5l.9%2017.2l27.5-21.7l3.6%2022l16.8-2.9l-5.7-34.7l13.6-.8l8.5%2037.2l16.6-3.7l-3.7-16.1c18%208.6%2036.4%2010.4%2051.8%2012.7l-15.1-17.9c-20.3-3.1-23.1-3.9-41-17.3l-5.5-29.1h-17.2l3.2%2017.3l-14.4.8l-3.3-18.1z%22/%3E%3C/svg%3E", "OdocoileusVirginianus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m139.3%2020.25l-16.1%204.5c9.4%2033.5%2022.3%2051.1%2037%2060.3c14.9%209.4%2032.1%2010.2%2050.9%208.5c25-2.3%2053.2-9.6%2082%201.1c7.8%203.5%2016%207.95%2024.7%2013.85c4.6-1.4%208.6-3.2%2012.6-4.5c0%200%203.2-10.25-2-23.35c-4.5-11.5-15.7-26-44-36.2l-5.6%2015.6c17.4%206.4%2026.8%2014.3%2031.6%2021.8c.7%201.1%201.2%202.1%201.7%203.1c-3.8-2-7.7-3.8-11.5-5.2c-28.1-13-50.6-13.8-68.6-15.8c-9.6-1-17.7-2.2-24.4-7c-6.7-4.9-11.7-13.4-16-28.2l-16%204.7c5.7%2019.6%2013.3%2030.4%2022.2%2036.9c4%202.9%208.3%205%2012.9%206.5c-15.8.85-30.7.67-41.7-5.9c-12.2-7.7-21.9-22.9-29.7-50.7m89.5%203.6c-.9%2011.2%201.1%2020.3%204.4%2027.7c7.7.96%2014.4%201.1%2021.4%202.3c-5.4-6-10.2-15.2-9.2-28.8zm120.3%2013.5l-10.9%2012.5c8.2%207.2%2010.5%2015.8%2010.5%2023.1c-4.4-3.92-8.4-6.53-13.1-8.9c7.2%208.42%208.2%2023.36%208.7%2031.4l15.5%201.7s17.6-35.2-10.7-59.8m-80.7%2069.35c-17.5%202-26.8-2.6-32.4%2013.8c0%200%2018.8%2027.9%2068.9%2027.2c-2.8%2011.4-1.5%2019.8-1.5%2029.9c0%2033.6-27%2062.9-86.5%2062.9c-30.2%200-66.9%205.4-94.9%2020.5c-19.9%2010.7-35.47%2026.2-42.36%2047.7l7.81%2010.9l14.95.2v61.7l-18.24%2028.3l5.24%2082h17.3l1.5-66c8.6-5%2028.3-18%2045.1-38c22.8-26.9%2040.3-66%2019.7-114.4l15.4-6.5c16.9%2039.7%2011%2074.1-3.8%20101.8c28.3-.9%2052.6-2.7%2073.2-6.1l-4.7-56.3l16.6-1.4l15.8%20186.9h17.2l2.9-121.7c13.7-5.8%2044.9-27.1%2059.5-101.1c1.8-9%202.8-16.6%203.3-23.1c2.3-16.5%203.6-35.1%204-56.3l-24.5-7.7h75.3l7.3-16.5c-7.1.3-15.6-3.4-15.6-3.4l1.7-8h15.8l-85.5-44.3c-9.5%203.6-19.5%208.3-26.5%2014c-5.6-4-25-16.5-52-17m95.5%20226.6c-9.7%2018.1-20.1%2031.6-29.1%2041.2l47.1%2020.8l-20.9%2047.5l15%207l33.4-64.8l-44.3-37.4c-.4-2.3-.9-6.8-1.2-14.3m-153.8%2050.8c-11.3.7-23.3%201.2-36.1%201.4c-8.7%2011.5-18.7%2022.6-29.1%2031.2l8.7%2075h17.1v-65c7.3-6%2024.9-21.3%2039.4-42.6%22/%3E%3C/svg%3E", "OreamnosAmericanus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m273%20459l7.79-20l6.21%2020l5.79-23.33l-4.25-48c-7.76%207.94-17.54%2017.85-29.74%2030.27zm38.5-380.86a115%20115%200%200%200-21.13-19.6c-17.315-11.88-35.418-18.913-55.08-22.14c-18.751-3.067-37.99-2.743-56.33.12A204%20204%200%200%200%20133%2049.42a184%20184%200%200%200-29.62%2015.36c-12.304%208.597-10.431%206.828.95%201.82a179.6%20179.6%200%200%201%2030.9-10c50.427-4.832%2098.41-7.579%20134.17%2027.17a80%2080%200%200%201%2012.28%2016c4.714%208.06%207.805%2016.877%209.66%2025.59l45.69%202.84c-5.032-17.752-15.256-37.574-25.53-50.06m50.05%2026.63c-8.531-13.217-18.495-25.428-29.66-34.88a78.2%2078.2%200%200%200-15.79-10.38c2.67%202.68%205.22%205.45%207.61%208.32a138%20138%200%200%201%209.13%2012.11l.1.14l.09.14c9.772%2015.14%2017.164%2033.862%2020.78%2049.15l22.19%201.3a254%20254%200%200%200-14.43-25.91zm29.89%2043l70%20179.4l-11.82%2028.37l-65.77-37.94l-8%2013.86l67.56%2039l-4.327%205.754L394.12%20372l-65.33-31.47a42.4%2042.4%200%200%200-9.29-1.43c-5.71%200-9.52%202.06-12.71%206.62c-2.53%203.61-78.5%2080.52-147.64%20150.28H16V243.73l92.85%203.85l96.61-33.26l10.13-11a214.7%20214.7%200%200%201%2038%2024.27a18.57%2018.57%200%200%200%2011.61%203.93c13.792-1.574%2022.025-9.12%2032.83-17.83c-3.267-21.244-6.724-43.71-9.56-62.1q-9.694-3.232-19.39-6.46l4.39-4.78zm-37.25%2065.02c-4.024-14.705-20.114-19.427-30.58-18.14c-3.073.432-6.167%201.427-8.77%202.68c.868%203.09%202.17%207.87%203.79%2010.35c6.527%209.211%2017.348%2013.898%2027.64%2012.51c3.967-.672%208.94-3.676%207.92-7.4m61.63%20105.47l19%2020l11.6-11l-19-20zM475%20172.99s-40.54-27.8-57-1.2l11.25%2028.83zM294%20382.05l13.4%2022.28l-.4-35.64c-3.29%203.45-7.53%207.82-12.95%2013.36zm-30.6-167c5.858%201.872%2017.61-6.048%2017.33-8.01l-6.67-43.33l-28-9.31c-17.65-2.861-58.224-4.989-67.27%209.28c39.596%2039.732%2039.526%2016.87%2084.61%2051.37m127.08%20172.89c-15.313-7.704-30.838-14.996-46.28-22.44c5.153%2029.387%2010.895%2058.672%2015.75%2088.11l25.26%2037.33l-2.6-34L400%20469.61v-28.67l10.19-41.95l6.67-11.05z%22/%3E%3C/svg%3E", "OvisCanadensis": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M392.8%20107.5c9.3%205.3%2025.8%209.3%2040%209.2c7.7-.1%2014.6-1.2%2019.5-3.2c5-1.8%206.9-4.9%208.9-8.8c-9.2-6.08-22.1-12.27-31.8-12.87c-14.9.53-28.8%208.13-36.6%2015.67m-253%2020.2c-1.7%205.5-7.9%208.1-13%205.4c-26.5-14.5-50.46-6.9-67.71%208.7c-35.93%2032.6-45.13%2087.3-32.47%20145.7c7.31%2033.6%2018.99%2053%2041.29%2062.8c0%20.1.1.1.15.1c2.22%201%204.21%201.9%206.09%202.8l4.61-22c1.02-4.9%205.8-8%2010.66-7s7.98%205.8%206.96%2010.7l-23.5%20112c4.79%207.2%2016.4%201.2%2021.3-1.2l38.12-106.5c10.8-9.4%2021.2-19%2028.7-29.2c6.6-9.1%2010.4-18.4%2010.6-23.5c.2-5%204.4-8.9%209.4-8.7s9%204.6%208.6%209.6c-.6%2011.2-6.2%2022.4-14%2033.2c-7.3%2010-16.7%2019.6-27.2%2027.2l-3.3%208.9c6.9%208.7%2013.4%2013.8%2019.6%2016.8c8.8%204.1%2017.7%204.6%2028.5%203.3c16.4-1.9%2034.6-12.9%2043.5-37.2c2.8-7.7%2013.6-8%2016.8-.5c7.7%2021.2%2036.1%2032.6%2055.1%2024l-3.9-23.3c-.8-4.9%202.5-9.6%207.4-10.4c4.9-.9%209.6%202.5%2010.4%207.4l17.6%20105.9c9.2%206.3%2014.5%202.4%2019.9-4.4l-13.8-114.4c-.7-5.3%203.3-10%208.6-10.2c4.8-.2%208.8%203.3%209.3%208l4.3%2035.7c5.1-1.2%209.1-2.5%2012.4-5c4.3-3.2%208.5-8.7%2012.1-21.5c1.7-6%209-8.5%2014.1-4.7c13.6%208.3%2027.4-1.8%2035.6-12.2c12.9-16.5%2014.7-42.4%2013.2-69.2q-3.15.45-6.3.6c-8.8.5-17.9-.9-25.7-4.4c-12.4-7-22-18.4-28.2-28.9c-3.9-6.8-7.3-13.7-10.5-20c-5.4%209.9-11%2023.1-19.2%2025c-12.5%202.1-23.9-3.7-29.8-12.7c-5.9-8.9-7.4-20.2-4.8-31.1c2.7-11.7%209.8-38.3%2022.6-56.1c2.2-2.9%204.5-5.3%206.8-7.4c-7.5-3.1-16.2-3.8-22.9-3.8c-5.8%200-13.5%201.8-19.7%205c-6.2%203.3-10.7%207.8-12.2%2011.8c-3.2%208.5-15.5%207.5-17.3-1.3c-3.8-22.78-53.9-17.8-65.6%202c-3.8%207-14.1%205.9-16.5-1.7c-8.1-22.61-62.7-21.3-66.7%205.9m345-1.5c1.7%2016.4%203.5%2032.2%204.2%2045.6c1.8%206.5%206%2018.9%208.7%207.3c.9-4.1.8-11-.4-18.6c-.1-7.1-14.5-47.3-12.5-34.3m-112.7-2.5c-11.9%2015-19.2%2037.4-23.3%2053.7c-.6%205.8-.6%2012.6%202.3%2017.1c2.3%203.4%204.8%205.2%209.4%205c5.8-9.4%2012.1-19.8%2015.6-28.2c-1.2-7.9-2.8-19.9-3.6-31.4c-.4-5.8-.6-11.2-.4-16.2m94.4%202.4c-2.4%201.6-4.8%203.1-7.5%204.1c-7.8%203.2-16.8%204.4-26%204.5c-14.8.1-30.2-2.7-42.9-8.4c0%203.6.1%207.7.4%2012.3c.9%2012.6%203%2027.2%204%2033.5c10.5%2016.6%2019.9%2044.4%2036.8%2052.5c5.8%202%2011.9%203.1%2017.2%202.9c6-.4%2010.6-2.6%2011.5-3.7c3.5-8%205.9-15.2%207.3-22.3c2.1-10.9%203.4-23.3%203.6-31.6c.3-6.4-.6-13.3-1.1-18.7c-1.4%204.1-5.7%206.6-10%205.9s-7.5-4.4-7.5-8.8c0-5.1%204.2-9.2%209.3-9c3%200%205.8%201.7%207.4%204.3c-.9-6.1-1.4-12-2.5-17.5m-58.3%2016.5c4.9.2%208.7%204.2%208.7%209c0%205-4%209-9%209c-4.9%200-9-4-9-9s4.2-9.1%209.3-9m47.5%2048.3c3.7-.1%206.5%201.9%206.5%206.2c0%207.8-5.8%2015-12.7%2019l-1-23.1c2.5-1.4%205-2.1%207.2-2.1m-24.1%202c1.8-.1%203.9.4%205.8%201.3l3.8%2022.5c-6-3.7-15.4-3.6-16.5-16.1c-.5-5.2%202.8-7.7%206.9-7.7m-30.9%20164.2c-3.7%205.1-7.6%209.1-12.6%2012.1l16.6%2062c7.6%201.5%2015.9%201%2019.2-5.1zm-241.2%2033.7l1.5%2046.8c7.9%207.9%2012.9%204.8%2019.7-3l-3.7-39.5c-6.3-.9-12.6-2.2-17.5-4.3%22/%3E%3C/svg%3E", "SusScrofa": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m244.3%2066.3l11.5%2025.2l-36.4-13.9l3.4%2021.5l-190.66%20122l-10.27%20125.1l18.23-1.9C77.07%20386.1%2047.94%20462%2047.94%20462h32.17l30.79-63.1s-41.49-73.4-7.8-124.9c-3.69%2081%2043.7%20117.1%2043.7%20117.1l35.3-9.4l-2%2017.1l59-16.9s-66.8-57.8-36.5-128.1l15.3-9c-16.2%20119%2072%20114.5%2091.6%20217.2h26.1l-51.5-223.9l17.7%2010s13.1%2037.7%2023.3%2066.9c7%2020%2026.2%2033.2%2047.4%2032.6l29.3-.9c11.8-8.9%2016.4-18%2017-26.4c.3-5-.6-9.6-2-13.4c-7.5%2010.7-21.3%2023.5-44.5%2024.3l-.5-16.7c28.4-.9%2036.7-27.4%2036.7-27.4c.9-2.9%203.3-5%206.3-5.7c2.9-.6%206%20.5%208%202.8c0%200%2014%2016.4%2012.6%2037.2c-.5%207.7-3%2016.1-9.2%2024.5l18.9-.6l45-48c-69.5-46.6-55-96.4-43.9-146.8l-63.7-26.6c2.1%2020.1%201.9%2036.9%201.9%2036.9l-16.7-.2s.6-39.5-7.7-68.1c-2.3-7.9-5-15.2-9.1-19.7c-44.2%2033.7-31.6%2097.8-31.6%2097.8l-16.3%203.1s-7.7-41.4%209.7-78.9zm231.7%200l-55.7%2046.9l33.6%2018.6zM346.4%20209.4s9.7.2%2019.5%204.8c9.7%204.5%2019.6%2013.3%2019.8%2030.3c-53.7%204.1-39.3-35.1-39.3-35.1m10.9%20171.1l17.8%2081h28.2l-7.6-77.1z%22/%3E%3C/svg%3E"};
for (const k in ICONS_FALLBACK) if (!ICONS[k]) ICONS[k] = ICONS_FALLBACK[k];
/* Animaux rares connus (liste de joueurs, Vallée des Nez-Percés) */
const RARE_KNOWN = [["OdocoileusVirginianus","Albino"],["OdocoileusHemionus","Melanistic"],["OdocoileusHemionus","Hollywood"],["CanisLupus","Melanistic"],["OreamnosAmericanus","Melanistic"]];
const TIERS = [["Aucun","#4d544b"],["Pierre","#9b9384"],["Bronze","#c0814f"],["Argent","#cfd5db"],["Or","#e6bd52"],["Diamant","#7fd8ec"]];
const tierVar = n => `--tier:${TIERS[n||0][1]}`;
const tierTag = n => n?`<span class="tier" style="${tierVar(n)}">${"★".repeat(n)} ${TIERS[n][0]}</span>`:`<span class="note">Aucun trophée</span>`;
function trophyGrid(keys, withIcon){
  const head = `<div></div>${[1,2,3,4,5].map(n=>`<div class="h" style="color:${TIERS[n][1]}">${n}★</div>`).join("")}`;
  const rows = keys.map(k=>{ const c=[0,0,0,0,0,0]; (bySp[k]||[]).filter(r=>r.sex==="M").forEach(r=>c[r.t||0]++);
    return `<div class="lab">${withIcon?iconHTML(k)+`<span>${esc(spName(k))}</span>`:"<span>Mâles</span>"}</div>`+
      [1,2,3,4,5].map(n=>`<div class="c ${c[n]?"on":""}" style="${tierVar(n)}" title="${c[n]} trophée(s) ${n}★">${c[n]||"·"}</div>`).join("");
  }).join("");
  return `<div class="tgrid">${head}${rows}</div>`;
}
const ORGANS = {2:"Létal",3:"Organe vital ou artère",6:"Un seul poumon",7:"Instantané",8:"Artère"};
const RARE = {Albino:"Albinos",Hollywood:"Hollywood (légendaire)",Melanistic:"Mélanique",Leucistic:"Leucique",Piebald:"Pie"};
const MAPS = {Idaho_01:"Vallée des Nez-Percés",Transylvania_01:"Transylvanie",Alaska_01:"Alaska"};
const ACT = {eat:["Manger","var(--eat)"],drink:["Boire","var(--drink)"],rest:["Se reposer","var(--rest)"]};

const spName = k => (SPECIES[k]||[k.replace(/([a-z])([A-Z])/g,"$1 $2")])[0];
const latin = k => (SPECIES[k]||["",""])[1];
const organName = o => ORGANS[o] || ("Autre (n°"+o+")");
const stars = n => "★".repeat(n)+"<i>"+"•".repeat(Math.max(0,5-n))+"</i>";
const fmt = (x,d=1) => x.toLocaleString("fr-FR",{minimumFractionDigits:d,maximumFractionDigits:d});
const kg = w => w>=100?fmt(w,0)+" kg":fmt(w,2)+" kg";
const esc = s => String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const hh = h => { const m=Math.round(h*60)%1440; return String(Math.floor(m/60)).padStart(2,"0")+":"+String(m%60).padStart(2,"0"); };
const initials = k => spName(k).split(/[\s'’-]+/).filter(w=>w.length>2).slice(0,2).map(w=>w[0].toUpperCase()).join("");
const iconHTML = (k,cls="") => `<div class="icon ${cls}" aria-hidden="true">${ICONS[k]?`<img src="${ICONS[k]}" alt="">`:`<span>${esc(initials(k))}</span>`}</div>`;

const STORE = "carnet_du_chasseur_v2";
let prefs = {guns:{}, plan:[], hour:6, tab:"bestiaire"};
try { Object.assign(prefs, JSON.parse(localStorage.getItem(STORE)||"{}")); } catch(e) {}
const savePrefs = () => { try { localStorage.setItem(STORE, JSON.stringify(prefs)); } catch(e) {} };
const allGuns = () => [...new Set(Object.values(prefs.guns).flat().filter(Boolean))].sort((a,b)=>a.localeCompare(b,"fr"));
function refreshGunList(){ document.getElementById("gunList").innerHTML = allGuns().map(g=>`<option value="${esc(g)}">`).join(""); }

const R = DATA.records.filter(r=>r.d).sort((a,b)=>a.d<b.d?-1:1);
R.forEach((r,i)=>{ r.n=i+1; r.date=new Date(r.d); });
const LOST = DATA.records.filter(r=>!r.d);
const bySp = {}; R.forEach(r=>(bySp[r.sp] ||= []).push(r));
const lostBy = {}; LOST.forEach(r=>(lostBy[r.sp] ||= []).push(r));
const allSpecies = [...new Set([...Object.keys(SPECIES), ...Object.keys(bySp)])];
document.getElementById("sub").textContent =
  `Sauvegarde lue le ${new Date(DATA.generated).toLocaleString("fr-FR",{dateStyle:"long",timeStyle:"short"})} · ${R.length} entrées du journal`;

const days = {}; R.forEach(r=>{const k=r.d.slice(0,10); days[k]=(days[k]||0)+1;});
const kpis = [
  [R.length,"Prises"],[Object.keys(bySp).length,"Espèces"],
  [fmt(R.reduce((s,r)=>s+r.w,0)/1000,2)+" t","Poids total"],
  [fmt(R.reduce((s,r)=>s+r.q,0)/R.length*100,0)+" %","Qualité moyenne"],
  [Math.round(R.filter(r=>r.o===3).length/R.length*100)+" %","Tirs vitaux/artère"],
  [Object.keys(days).length,"Jours de chasse"],[R.filter(r=>r.v).length,"Animaux rares"]
];
document.getElementById("kpis").innerHTML = kpis.map(([v,l])=>`<div class="kpi"><b>${v}</b><span>${l}</span></div>`).join("");

const tabs = [...document.querySelectorAll('[role="tab"]')];
function showTab(name){
  tabs.forEach(t=>{ const on = t.id==="t-"+name; t.setAttribute("aria-selected",on); document.getElementById(t.getAttribute("aria-controls")).hidden=!on; });
  prefs.tab=name; savePrefs();
  if(name==="chasse") renderPlan();
}
tabs.forEach(t=>t.addEventListener("click",()=>showTab(t.id.slice(2))));

function segs(k){ return (SCHEDULES[k]||[]).map(([type,a,b])=> b>a ? [[type,a,b]] : [[type,a,24],[type,0,b]]).flat(); }
function activityAt(k,h){ const s = segs(k).find(([,a,b])=>h>=a && h<b); return s ? s[0] : null; }
function timelineRow(k, withName=true, nowH=null){
  const parts = segs(k).map(([t,a,b])=>`<div class="seg" style="left:${a/24*100}%;width:${(b-a)/24*100}%;background:${ACT[t][1]}" title="${ACT[t][0]} ${hh(a)}–${hh(b)}">${(b-a)>=2?ACT[t][0]:""}</div>`).join("");
  const now = nowH==null ? "" : `<div class="now" style="left:${nowH/24*100}%"></div>`;
  const bar = SCHEDULES[k] ? `<div class="tl">${parts}${now}</div>` : `<div class="tl"><div class="seg todo" style="left:0;width:100%">Horaires à compléter</div>${now}</div>`;
  return (withName?`<div class="name">${iconHTML(k)}<span>${esc(spName(k))}</span></div>`:"<div></div>")+bar;
}
const hoursAxis = () => `<div></div><div class="hours">${[0,3,6,9,12,15,18,21,24].map(h=>`<span style="left:${h/24*100}%">${String(h%24).padStart(2,"0")}h</span>`).join("")}</div>`;

function speciesStats(k){
  const rs = bySp[k]||[];
  if(!rs.length) return null;
  const org = {}; rs.forEach(r=>org[r.o]=(org[r.o]||0)+1);
  return { rs, m: rs.filter(r=>r.sex==="M").length, best: rs.reduce((a,b)=>b.w>a.w?b:a), bq: rs.reduce((a,b)=>b.q>a.q?b:a),
    avgW: rs.reduce((s,r)=>s+r.w,0)/rs.length, totW: rs.reduce((s,r)=>s+r.w,0), avgS: rs.reduce((s,r)=>s+r.s,0)/rs.length,
    bestT: Math.max(...rs.map(r=>r.t||0)), org, rares: [...new Set(rs.filter(r=>r.v).map(r=>RARE[r.v]||r.v))] };
}
function renderCards(){
  const mode = document.getElementById("sort").value;
  const list = allSpecies.map(k=>({k, st: speciesStats(k)}));
  const cmp = {
    count:(a,b)=>(b.st?b.st.rs.length:0)-(a.st?a.st.rs.length:0) || spName(a.k).localeCompare(spName(b.k),"fr"),
    name:(a,b)=>spName(a.k).localeCompare(spName(b.k),"fr"),
    weight:(a,b)=>(b.st?b.st.best.w:0)-(a.st?a.st.best.w:0), total:(a,b)=>(b.st?b.st.totW:0)-(a.st?a.st.totW:0), trophy:(a,b)=>(b.st?b.st.bestT:-1)-(a.st?a.st.bestT:-1) || (b.st?b.st.rs.length:0)-(a.st?a.st.rs.length:0), quality:(a,b)=>(b.st?b.st.bq.q:0)-(a.st?a.st.bq.q:0)}[mode];
  document.getElementById("cards").innerHTML = list.sort(cmp).map(({k,st})=>{
    const guns = (prefs.guns[k]||[]).filter(Boolean);
    const inPlan = prefs.plan.includes(k);
    const sched = SCHEDULES[k] ? `<div class="minibar" title="Journée type">${segs(k).map(([t,a,b])=>`<i style="left:${a/24*100}%;width:${(b-a)/24*100}%;background:${ACT[t][1]}"></i>`).join("")}</div>` : "";
    return `<div class="card ${st?"":"unhunted"}" style="${st&&st.bestT?tierVar(st.bestT):""}" role="button" tabindex="0" data-sp="${k}" aria-label="Fiche ${esc(spName(k))}">
      <button class="pick" data-pick="${k}" aria-pressed="${inPlan}" title="${inPlan?"Retirer de":"Ajouter à"} la prochaine chasse">${inPlan?"✓":"＋"}</button>
      <div class="head">${iconHTML(k)}<div class="title"><h3>${esc(spName(k))}</h3><div class="latin">${esc(latin(k))}</div></div>
        <div class="count-wrap"><div class="count">${st?st.rs.length:0}</div></div></div>
      ${st?`<div class="chips"><span class="chip">♂ ${st.m}</span><span class="chip">♀ ${st.rs.length-st.m}</span>${st.rares.map(v=>`<span class="chip rare">${esc(v)}</span>`).join("")}</div>
      <div class="note">Record ${kg(st.best.w)} · total ${kg(st.totW)}</div>${mode==="quality"?`<div class="note sortval">Meilleure qualité : <b>${fmt(st.bq.q*100,1)} %</b></div>`:""}<div>${tierTag(st.bestT)}</div>`:`<div class="note">Pas encore chassé</div>`}
      ${sched}
      ${guns.length?`<div class="chips">${guns.map(g=>`<span class="chip gun">${esc(g)}</span>`).join("")}</div>`:""}
    </div>`;}).join("");
}
document.getElementById("sort").addEventListener("change",renderCards);
document.getElementById("cards").addEventListener("click",e=>{
  const p = e.target.closest("[data-pick]");
  if(p){ e.stopPropagation(); togglePlan(p.dataset.pick); return; }
  const c = e.target.closest(".card"); if(c) openSpecies(c.dataset.sp);
});
document.getElementById("cards").addEventListener("keydown",e=>{
  if((e.key==="Enter"||e.key===" ") && e.target.classList.contains("card")){ e.preventDefault(); openSpecies(e.target.dataset.sp); }
});

const dlg = document.getElementById("dlg"), dlgBody = document.getElementById("dlgBody");
function openSpecies(k){
  const st = speciesStats(k);
  const guns = prefs.guns[k]||["",""];
  const inPlan = prefs.plan.includes(k);
  const last = st ? st.rs.slice(-8).reverse() : [];
  const lost = (lostBy[k]||[]).length;
  const orgBars = st ? (()=>{const e=Object.entries(st.org).sort((a,b)=>b[1]-a[1]);const mx=e[0][1];return e.map(([o,v])=>`<div class="barrow"><span class="lab">${esc(organName(+o))}</span><div class="track"><div class="fill" style="width:${v/mx*100}%"></div></div><span class="val">${v}</span></div>`).join("")})() : "";
  dlgBody.innerHTML = `
    <div class="top" style="${st&&st.bestT?tierVar(st.bestT):""}">${iconHTML(k,"big")}<div class="title"><div class="eyebrow">Bestiaire</div><h2 id="dlgTitle">${esc(spName(k))}</h2><div class="latin">${esc(latin(k))}</div></div>
      <button class="close" id="dlgClose" aria-label="Fermer">✕</button></div>
    ${st?`<div class="facts">
      <div class="fact"><span>Prises</span><b>${st.rs.length}</b></div>
      <div class="fact"><span>Mâles / femelles</span><b>${st.m} / ${st.rs.length-st.m}</b></div>
      <div class="fact"><span>Record de poids</span><b>${kg(st.best.w)}</b></div>
      <div class="fact"><span>Poids moyen</span><b>${kg(st.avgW)}</b></div>
      <div class="fact"><span>Poids total</span><b>${kg(st.totW)}</b></div>
      <div class="fact"><span>Meilleure qualité</span><b>${fmt(st.bq.q*100,2)} %</b></div>
      <div class="fact"><span>Meilleur trophée</span><b class="stars">${stars(st.bestT)}</b></div>
      <div class="fact"><span>Chasse moyenne</span><b>${fmt(st.avgS,1)} ★</b></div>
      <div class="fact"><span>Proies perdues</span><b>${lost}</b></div>
    </div>
    <div><h3>Trophées obtenus</h3><div class="note" style="margin:4px 0 8px">Mâles par classement de trophée (pas de trophée pour les femelles). Meilleur : ${tierTag(st.bestT)}</div>${trophyGrid([k],false)}</div>
    <div><h3>Tirs mortels</h3><div class="bars" style="margin-top:8px">${orgBars}</div></div>`
    :`<div class="empty">Tu n'as pas encore chassé cet animal.</div>`}
    <div><h3>Équipement enregistré</h3>
      <div class="slots" style="margin-top:8px">
        <div class="slot"><label for="gun1">Arme principale</label><input type="text" id="gun1" list="gunList" placeholder="ex. .308 à verrou" value="${esc(guns[0]||"")}"></div>
        <div class="slot"><label for="gun2">Arme secondaire</label><input type="text" id="gun2" list="gunList" placeholder="ex. Fusil 12" value="${esc(guns[1]||"")}"></div>
      </div>
      <div class="note" style="margin-top:6px">Enregistré automatiquement dans ce navigateur.</div>
    </div>
    <div class="toolbar">
      <button class="btn solid" id="dlgPlan">${inPlan?"Retirer de la chasse":"Ajouter à la prochaine chasse"}</button>
      ${st?`<button class="btn" id="dlgLog">Voir les ${st.rs.length} prises</button>`:""}
    </div>
    ${last.length?`<div><h3>Dernières prises</h3><div class="tablebox" style="margin-top:8px"><table style="min-width:560px"><thead><tr><th>#</th><th>Date</th><th>Poids</th><th>Qualité</th><th>Tir mortel</th><th>Chasse</th><th>Trophée</th></tr></thead><tbody>
      ${last.map(r=>`<tr><td class="num">${r.n}</td><td>${r.date.toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})}${r.v?` <span class="chip rare">${esc(RARE[r.v]||r.v)}</span>`:""}</td><td class="num">${kg(r.w)}</td><td class="num">${fmt(r.q*100,1)} %</td><td>${esc(organName(r.o))}</td><td><span class="stars">${stars(r.s)}</span></td><td><span class="stars">${stars(r.t||0)}</span></td></tr>`).join("")}
    </tbody></table></div></div>`:""}`;
  const saveGuns = () => { prefs.guns[k] = [document.getElementById("gun1").value.trim(), document.getElementById("gun2").value.trim()]; savePrefs(); refreshGunList(); renderCards(); renderPlan(); };
  dlgBody.querySelectorAll("#gun1,#gun2").forEach(i=>i.addEventListener("change",saveGuns));
  document.getElementById("dlgClose").onclick = ()=>dlg.close();
  document.getElementById("dlgPlan").onclick = ()=>{ togglePlan(k); dlg.close(); };
  const lg = document.getElementById("dlgLog"); if(lg) lg.onclick = ()=>{ dlg.close(); fsp.value=k; showAll=false; renderRows(); showTab("journal"); };
  dlg.showModal();
}
dlg.addEventListener("click",e=>{ if(e.target===dlg) dlg.close(); });

function togglePlan(k){ prefs.plan = prefs.plan.includes(k) ? prefs.plan.filter(x=>x!==k) : [...prefs.plan,k]; savePrefs(); renderCards(); renderPlan(); }
document.getElementById("planClear").onclick = ()=>{ prefs.plan=[]; savePrefs(); renderCards(); renderPlan(); };
function renderPlan(){
  const sorted = allSpecies.slice().sort((a,b)=>spName(a).localeCompare(spName(b),"fr"));
  document.getElementById("planPick").innerHTML = sorted.map(k=>{ const n=(bySp[k]||[]).length, on=prefs.plan.includes(k);
    return `<button class="ptile ${n?"":"unh"}" data-plan="${k}" aria-pressed="${on}">${iconHTML(k)}<span class="nm">${esc(spName(k))}<span class="ct">${n?n+" prise"+(n>1?"s":""):"jamais chassé"}</span></span></button>`; }).join("");
  const sel = prefs.plan.filter(k=>allSpecies.includes(k));
  const uniq = [...new Set(sel.flatMap(k=>(prefs.guns[k]||[]).filter(Boolean)))];
  const hero = document.getElementById("planHero");
  if(!sel.length){
    hero.innerHTML = `<div class="empty-hunt"><span class="big">◎</span><div><h2>Ta prochaine chasse</h2><div class="note">Choisis une ou plusieurs cibles ci-dessous (ou avec ＋ dans le Bestiaire) : tu verras ici leur fiche et les armes à mettre dans ton sac.</div></div></div>`;
    return;
  }
  const cards = sel.map(k=>{
    const st = speciesStats(k), g=(prefs.guns[k]||[]).filter(Boolean);
    const best = st?st.bestT:0, next = best<5 ? best+1 : 0;
    const goal = !st ? `Première prise à faire` : next ? `Prochain trophée : <b>${"★".repeat(next)} ${TIERS[next][0]}</b>` : `Trophée Diamant déjà obtenu`;
    return `<div class="tcard" style="${best?tierVar(best):""}">
      <button class="x" data-unplan="${k}" aria-label="Retirer ${esc(spName(k))}">✕</button>
      <div class="head">${iconHTML(k)}<div><h3>${esc(spName(k))}</h3><div class="latin">${esc(latin(k))}</div></div></div>
      <div class="tstats"><div><span>Prises</span><b>${st?st.rs.length:0}</b></div><div><span>Record</span><b>${st?kg(st.best.w):"—"}</b></div><div><span>Trophée</span><b>${best?`<span style="color:${TIERS[best][1]}">${"★".repeat(best)}</span>`:"—"}</b></div></div>
      <div class="goal">🎯 ${goal}</div>
      <div>${g.length?g.map(x=>`<span class="gunchip">${esc(x)}</span>`).join(" "):`<span class="note">Aucune arme enregistrée · <button class="link" data-open="${k}">choisir</button></span>`}</div>
    </div>`; }).join("");
  hero.innerHTML = `<div class="hero-top"><div><div class="eyebrow">Préparer une chasse</div><h2>Ta prochaine chasse</h2></div>
      <div class="hero-kpis"><div><b>${sel.length}</b>cible${sel.length>1?"s":""}</div><div><b>${uniq.length}</b>arme${uniq.length>1?"s":""}</div></div></div>
    <div class="bag"><span class="lbl">Dans le sac</span>${uniq.length?uniq.map(g=>`<span class="gunchip">${esc(g)}</span>`).join(""):`<span class="note">Enregistre une arme dans la fiche d'un animal pour la voir ici.</span>`}</div>
    <div class="tcards">${cards}</div>`;
}
document.getElementById("planPick").addEventListener("click",e=>{ const b=e.target.closest("[data-plan]"); if(b) togglePlan(b.dataset.plan); });
document.getElementById("planHero").addEventListener("click",e=>{
  const o=e.target.closest("[data-open]"); if(o){ openSpecies(o.dataset.open); return; }
  const x=e.target.closest("[data-unplan]"); if(x) togglePlan(x.dataset.unplan); });

(function(){
  const keys = Object.keys(days).sort(); const max = Math.max(...Object.values(days));
  const W = Math.max(420, keys.length*44), H = 200, pb = 34, pt = 18, step = W/keys.length, bw = Math.min(28,step*.6);
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Prises par jour">`;
  [0, Math.ceil(max/2), max].forEach(t=>{const y=H-pb-(H-pb-pt)*t/max; s+=`<line x1="0" x2="${W}" y1="${y}" y2="${y}" stroke="rgba(214,190,140,.16)" stroke-width="1"/>`;});
  keys.forEach((k,i)=>{
    const v = days[k], h=(H-pb-pt)*v/max, x=i*step+(step-bw)/2, y=H-pb-h, dt = new Date(k+"T12:00:00");
    s+=`<rect x="${x}" y="${y}" width="${bw}" height="${h}" fill="#d9b15f"><title>${dt.toLocaleDateString("fr-FR")} : ${v} prises</title></rect>`;
    s+=`<text x="${x+bw/2}" y="${y-5}" text-anchor="middle" font-size="11" fill="#ece6d8">${v}</text>`;
    s+=`<text x="${x+bw/2}" y="${H-pb+16}" text-anchor="middle" font-size="11" fill="#a3a99b">${dt.toLocaleDateString("fr-FR",{day:"2-digit",month:"2-digit"})}</text>`;
  });
  document.getElementById("days").innerHTML = s+"</svg>";
})();
function barList(el, pairs){
  const max = Math.max(1,...pairs.map(p=>p[1]));
  document.getElementById(el).innerHTML = pairs.map(([l,v])=>
    `<div class="barrow"><span class="lab">${l}</span><div class="track"><div class="fill" style="width:${v/max*100}%"></div></div><span class="val">${v}</span></div>`).join("");
}
const oc = {}; R.forEach(r=>oc[r.o]=(oc[r.o]||0)+1);
barList("organs", Object.entries(oc).sort((a,b)=>b[1]-a[1]).map(([o,v])=>[esc(organName(+o)),v]));
const sc=[0,0,0,0,0,0], tc=[0,0,0,0,0,0]; R.forEach(r=>{sc[r.s]++; tc[Math.min(5,r.t||0)]++;});
barList("starsDist", [5,4,3,2,1,0].map(n=>[`<span class="stars">${stars(n)}</span>`,sc[n]]));
document.getElementById("tierLegend").innerHTML = [1,2,3,4,5].map(n=>tierTag(n)).join("");
document.getElementById("trophyMatrix").innerHTML = trophyGrid(Object.keys(bySp).sort((a,b)=>spName(a).localeCompare(spName(b),"fr")), true);
(function(){
  const seen = new Set(RARE_KNOWN.map(([k,v])=>k+"|"+v));
  const extra = []; R.concat(LOST).forEach(r=>{ if(r.v && !seen.has(r.sp+"|"+r.v)){ seen.add(r.sp+"|"+r.v); extra.push([r.sp,r.v]); } });
  document.getElementById("rareGrid").innerHTML = RARE_KNOWN.concat(extra).map(([k,v])=>{
    const rs = (bySp[k]||[]).filter(r=>r.v===v), lost = (lostBy[k]||[]).filter(r=>r.v===v).length;
    const best = rs.length ? rs.reduce((a,b)=>b.w>a.w?b:a) : null, m = rs.filter(r=>r.sex==="M").length;
    const st = rs.length ? `${rs.length} prise${rs.length>1?"s":""} (♂ ${m} · ♀ ${rs.length-m}) · record ${kg(best.w)}` : (lost ? `${lost} perdu${lost>1?"s":""}, jamais récupéré` : "Pas encore abattu");
    return `<div class="rcard ${rs.length?"got":""}">${iconHTML(k)}<div><b>${esc(spName(k))}</b><span class="chip rare">${esc(RARE[v]||v)}</span><div class="st">${st}</div></div></div>`; }).join("");
})();
/* Taxidermie */
function renderTaxi(){
  const all = R.filter(r=>r.tx).sort((a,b)=>a.d<b.d?1:-1);
  const card = r => `<div class="rcard taxi" style="${r.t?tierVar(r.t):""}">${iconHTML(r.sp)}<div><b>${esc(spName(r.sp))} ${r.sex==="M"?"♂":"♀"}</b>
      ${r.v?`<span class="chip rare">${esc(RARE[r.v]||r.v)}</span> `:""}${r.ex?`<span class="chip expo">Exposé</span>`:""}
      <div class="meta"><span class="n">${r.date.toLocaleDateString("fr-FR")}</span> · <span class="n">${kg(r.w)}</span> · <span class="n">${fmt(r.q*100,1)} %</span></div>
      <div class="meta">Chasse <span class="stars">${stars(r.s)}</span> · Trophée ${r.t?tierTag(r.t):"—"}</div></div></div>`;
  document.getElementById("taxiGrid").innerHTML = all.length ? all.map(card).join("") : `<div class="note">Aucun animal empaillé pour l’instant.</div>`;
}
renderTaxi();
barList("trophyDist", [5,4,3,2,1,0].map(n=>[`<span class="stars">${stars(n)}</span>`,tc[n]]));
if (LOST.length) barList("lost", Object.entries(lostBy).sort((a,b)=>b[1].length-a[1].length).map(([k,v])=>[esc(spName(k)),v.length]));
else document.getElementById("lost").innerHTML = '<div class="note">Aucune proie perdue.</div>';

const fsp = document.getElementById("fsp");
Object.keys(bySp).sort((a,b)=>spName(a).localeCompare(spName(b),"fr")).forEach(k=>fsp.insertAdjacentHTML("beforeend",`<option value="${k}">${esc(spName(k))}</option>`));
let showAll = false;
document.getElementById("more").addEventListener("click",()=>{showAll=true;renderRows();});
function renderRows(){
  const k = fsp.value; const all = R.filter(r=>!k||r.sp===k).slice().reverse();
  const rs = showAll ? all : all.slice(0,30);
  const more = document.getElementById("more"); more.hidden = rs.length===all.length; more.textContent = `Afficher les ${all.length} prises`;
  document.getElementById("fcount").textContent = `${all.length} prise${all.length>1?"s":""}`;
  document.getElementById("rows").innerHTML = rs.map(r=>`<tr>
    <td class="num">${r.n}</td><td>${r.date.toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})}</td>
    <td>${esc(spName(r.sp))}${r.v?` <span class="chip rare">${esc(RARE[r.v]||r.v)}</span>`:""}</td>
    <td>${r.sex==="M"?"Mâle":"Femelle"}</td><td class="num">${kg(r.w)}</td><td class="num">${fmt(r.q*100,2)} %</td>
    <td>${esc(organName(r.o))}</td><td><span class="stars">${stars(r.s)}</span></td><td><span class="stars">${stars(r.t||0)}</span></td><td class="num">${r.gt}</td><td>${esc(MAPS[r.map]||r.map||"")}</td></tr>`).join("");
}
fsp.addEventListener("change",()=>{showAll=false;renderRows();});

refreshGunList(); renderCards(); renderRows(); showTab(["bestiaire","chasse","trophees","stats","journal"].includes(prefs.tab)?prefs.tab:"bestiaire");
</script>
'''

BASE = datetime.datetime(1, 1, 1)

# Mise à jour automatique : au lancement, le carnet compare sa version avec celle en ligne.
VERSION = '2026.11.30.4'
UPDATE_URL = 'https://raw.githubusercontent.com/drdarky-tech/carnet-du-chasseur/main/woth_stats.py'


def self_update():
    """Remplace ce fichier par la version en ligne si elle est plus récente, puis relance."""
    if not UPDATE_URL or '--no-update' in sys.argv:
        return
    try:
        import urllib.request
        with urllib.request.urlopen(UPDATE_URL, timeout=6) as r:
            new = r.read()
        m = re.search(rb"^VERSION = '([0-9.]+)'", new, re.M)
        if not m or b'def build(' not in new:
            return
        ver = lambda v: tuple(int(x) for x in v.split('.'))
        if ver(m.group(1).decode()) <= ver(VERSION):
            return
        me = os.path.abspath(__file__)
        compile(new, me, 'exec')          # refuse un fichier abîmé
        with open(me + '.new', 'wb') as fh:
            fh.write(new)
        os.replace(me + '.new', me)
        print("Carnet mis à jour en version", m.group(1).decode())
        import subprocess                 # relance la nouvelle version (chemins avec espaces gérés)
        sys.exit(subprocess.call([sys.executable, me] + sys.argv[1:] + ['--no-update']))
    except Exception as e:                # pas d'internet, GitHub en panne... on garde la version actuelle
        print("Mise à jour impossible pour l'instant :", e)


MARK = re.compile(rb'\x71\x00\x00\x00\x08.{4}\x00(.{8})', re.S)


def find_save():
    root = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'WayOfTheHunter', 'Saved', 'SaveGames')
    cands = [p for p in glob.glob(os.path.join(root, 'Account_*', 'SaveData.sav')) if '_development' not in p]
    if not cands:
        sys.exit("Sauvegarde introuvable dans %s.\nIndique le chemin : python woth_stats.py chemin\\SaveData.sav" % root)
    return max(cands, key=os.path.getmtime)


def decompress(raw):
    try:
        import ooz
    except ImportError:
        sys.exit("Il manque le module pyooz. Lance d'abord :  pip install pyooz")
    tag, chunk, _csz, usz = struct.unpack_from('<4Q', raw, 12)
    if tag != 0x9E2A83C1:
        sys.exit("Format de sauvegarde inattendu (la mise a jour du jeu a peut-etre change le format).")
    n = (usz + chunk - 1) // chunk
    off = 44
    blocks = [struct.unpack_from('<2Q', raw, off + 16 * i) for i in range(n)]
    off += 16 * n
    out = bytearray()
    for c, u in blocks:
        out += ooz.decompress(raw[off:off + c], u)
        off += c
    return bytes(out)


def name_table(d):
    i = d.find(b'\xe1\x0e\x7b\x94\xcf\xa3\x90\x17\x04\x00\x00\x00N\x00o\x00n\x00e\x00')
    if i < 0:
        sys.exit("Table des noms introuvable dans la sauvegarde.")
    count = struct.unpack_from('<I', d, i - 4)[0]
    o, names = i, {}
    for _ in range(count):
        h = d[o:o + 8]
        ln = struct.unpack_from('<I', d, o + 8)[0]
        o += 12
        names[h] = d[o:o + 2 * ln].decode('utf-16le', 'replace').rstrip('\x00')
        o += 2 * ln
    return names, i - 4


def harvests(d, names, end):
    def is_rec(r):
        return names.get(d[r:r + 8], '').startswith('BP_') and d[r + 8:r + 12] == b'\0\0\0\0'
    m = MARK.search(d, 0, end)
    while m and not names.get(m.group(1), '').startswith('BP_'):
        m = MARK.search(d, m.start() + 1, end)
    if not m:
        sys.exit("Journal de chasse introuvable dans la sauvegarde.")
    r = m.start() + 10
    while is_rec(r - 118):
        r -= 118
    out = []
    while is_rec(r):
        rec = d[r:r + 118]
        f = lambda k: struct.unpack_from('<f', rec, k)[0]
        ts = struct.unpack_from('<q', rec, 37)[0]
        bp = names[rec[:8]]
        parts = bp[3:-2].split('_')          # ex. OdocoileusVirginianus_M_Albino
        gt = struct.unpack_from('<q', rec, 67)[0] / 1e7 % 86400
        out.append({
            'sp': parts[0],
            'sex': parts[1] if len(parts) > 1 else '',
            'v': parts[2] if len(parts) > 2 else '',
            'w': round(f(16), 3),
            'q': round(f(20), 4),
            'o': rec[75],
            's': max(0, min(5, math.floor(f(77) * 5 + 0.5))),
            't': rec[28],
            'd': (BASE + datetime.timedelta(microseconds=ts // 10)).isoformat() if ts > 0 else None,
            'gt': '%02d:%02d' % (gt // 3600, gt % 3600 // 60),
            'map': names.get(rec[55:63], ''),
            'tx': 1 if ts > 0 and rec[45:49] == b'\x01\x00\x00\x00' else 0,
            'id': struct.unpack_from('<I', d, r - 5)[0],
        })
        r += 118
    return out


def mounted_ids(d, ids, end):
    """Taxidermies encore gardées : leur fiche de mesures commence par [id][u32][0x0C]."""
    kept = set()
    for v in ids:
        pat = struct.pack('<I', v)
        i = d.find(pat, 0, end)
        while i != -1:
            if d[i + 8:i + 9] == b'\x0c':
                kept.add(v)
                break
            i = d.find(pat, i + 1, end)
    return kept


def displayed_ids(d, names, end):
    """Ids des prises posées sur un socle du chalet (BP_Taxidermy*)."""
    ids = set()
    for h, n in names.items():
        if not n.startswith('BP_Taxidermy'):
            continue
        i = d.find(h, 0, end)
        while i != -1:
            try:
                ln = struct.unpack_from('<I', d, i + 12)[0]
                if 8 <= ln <= 64 and d[i + 16] == 1:
                    v = struct.unpack_from('<I', d, i + 21)[0]
                    if v:
                        ids.add(v)
            except struct.error:
                pass
            i = d.find(h, i + 1, end)
    return ids


LIVE_JS = """<script>
/* Mode direct : la page se recharge toute seule (onglet, chasse et armes sont gardés). */
(function(){
  const K = "carnet_scroll";
  try { const y = +sessionStorage.getItem(K); if (y) window.scrollTo(0, y); } catch (e) {}
  const banner = document.createElement("div");
  banner.textContent = "Mode direct : mise à jour automatique pendant que tu joues";
  banner.style.cssText = "font-size:.8rem;color:var(--accent);letter-spacing:.06em;text-transform:uppercase";
  const h = document.querySelector("header"); if (h) h.appendChild(banner);
  const busy = () => { const d = document.getElementById("dlg"); const a = document.activeElement;
    return (d && d.open) || (a && /INPUT|SELECT|TEXTAREA/.test(a.tagName)); };
  setInterval(() => { if (busy()) return;
    try { sessionStorage.setItem(K, String(window.scrollY)); } catch (e) {}
    location.reload(); }, 30000);
})();
</script>"""


def build(path, live=False):
    with open(path, 'rb') as fh:
        d = decompress(fh.read())
    names, end = name_table(d)
    recs = harvests(d, names, end)
    shown = displayed_ids(d, names, end)
    kept = mounted_ids(d, [x['id'] for x in recs if x['tx']], end)
    for x in recs:
        x['tx'] = 1 if x['tx'] and x['id'] in kept else 0   # empaillé et encore dans la collection
        x['ex'] = 1 if x['tx'] and x['id'] in shown else 0  # posé sur un socle du chalet
        del x['id']
    data = {'generated': datetime.datetime.now().isoformat(), 'records': recs}
    html = TEMPLATE.replace('/*__DATA__*/', json.dumps(data, ensure_ascii=False))
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(out_dir, 'carnet_du_chasseur.html')
    tmp = out + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write('<!doctype html><html lang="fr"><head><meta charset="utf-8">'
                 '<meta name="viewport" content="width=device-width,initial-scale=1"></head><body>')
        fh.write(html)
        if live:
            fh.write(LIVE_JS)
        fh.write('</body></html>')
    os.replace(tmp, out)
    with open(os.path.join(out_dir, 'journal_de_chasse.json'), 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    return out, sum(1 for r in recs if r['d'])


def game_running():
    import subprocess
    try:
        res = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return 'wayofthehunter' in res.stdout.lower().replace(' ', '')
    except Exception:
        return True   # en cas de doute, on continue de surveiller


def watch(path):
    """Surveille la sauvegarde et regenere la page a chaque changement.
    S'arrete tout seul 2 minutes apres la fermeture du jeu."""
    import time
    for essai in range(10):                        # la sauvegarde peut etre en cours d'ecriture
        try:
            out, n = build(path, live=True)
            break
        except Exception as e:
            print("lecture reportee :", e)
            time.sleep(5)
    else:
        raise SystemExit("Impossible de lire la sauvegarde.")
    print("%d prises. Page : %s" % (n, out))
    webbrowser.open('file:///' + out.replace('\\', '/'))
    last = os.path.getmtime(path)
    seen_game, gone_since = False, None
    while True:
        time.sleep(5)
        try:
            m = os.path.getmtime(path)
            if m != last:
                time.sleep(3)                      # laisse le jeu finir d'ecrire
                m = os.path.getmtime(path)
                out, n = build(path, live=True)
                last = m                           # seulement si la lecture a reussi
                print(time.strftime('%H:%M:%S'), "mise a jour :", n, "prises")
        except Exception as e:                     # sauvegarde en cours d'ecriture : on reessaie
            print("lecture reportee :", e)
        recent = time.time() - last < 900          # sauvegarde recente = on joue encore
        if game_running() or recent:
            seen_game, gone_since = seen_game or not recent, None
        elif seen_game or time.time() - START > 300:
            gone_since = gone_since or time.time()
            if time.time() - gone_since > 120:
                try:
                    build(path, live=False)        # derniere version, sans rechargement auto
                except Exception as e:
                    print("derniere lecture impossible :", e)
                print("Jeu ferme, fin de la surveillance.")
                return


START = __import__('time').time()


def setup_log():
    """Sans fenêtre (pythonw), les messages vont dans carnet.log à côté du script."""
    if sys.stdout is None or sys.stderr is None:
        try:
            f = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'carnet.log'),
                     'a', encoding='utf-8', buffering=1)
            sys.stdout = sys.stderr = f
            print('---', datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S'), 'version', VERSION)
        except OSError:
            pass


def main():
    setup_log()
    self_update()
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    path = args[0] if args else find_save()
    print("Lecture de", path)
    if '--watch' in sys.argv:
        watch(path)
        return
    out, n = build(path)
    print("%d prises lues. Page creee : %s" % (n, out))
    webbrowser.open('file:///' + out.replace('\\', '/'))


if __name__ == '__main__':
    main()
