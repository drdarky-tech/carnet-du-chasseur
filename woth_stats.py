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
  --eat:#d9a441; --drink:#4f9fd1; --rest:#8d7bb8; --rare:#c79bf0; --dlc:#4fd1b5;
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
.tgrid{display:grid;grid-template-columns:minmax(110px,1.4fr) repeat(7,minmax(44px,1fr));gap:4px;align-items:center}
.tgrid .h{font-size:.75rem;color:var(--muted);text-align:center;letter-spacing:.06em}
.tgrid .c{text-align:center;padding:6px 0;border:1px solid var(--line);font-variant-numeric:tabular-nums;color:var(--muted);background:rgba(0,0,0,.18)}
.tgrid .c.on{color:var(--gold-ink);font-weight:600;background:var(--tier);border-color:var(--tier)}
.tgrid .c.zero{color:var(--ink)} .tgrid .c.tot{color:var(--gold);font-weight:600;border-color:var(--gold)}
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
.dlc{display:inline-block;vertical-align:middle;font-family:var(--display);font-weight:600;font-size:.7rem;line-height:1.3;letter-spacing:.08em;padding:0 5px;border-radius:3px;background:var(--dlc);color:#0c1a17}
.mapgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,330px),1fr));gap:12px;align-items:start}
.mapc{border:1px solid var(--line);background:rgba(0,0,0,.2);padding:14px;display:flex;flex-direction:column;gap:7px}
.mapc.none{opacity:.6} .mapc h3{display:flex;align-items:center;gap:8px}
.mrow{display:grid;grid-template-columns:104px 1fr 48px;gap:10px;align-items:center;font-size:.9rem}
.mrow .lab{color:var(--tier);font-family:var(--display);letter-spacing:.05em;text-transform:uppercase;white-space:nowrap} .mrow .fill{background:var(--tier)}
.mrow b{font-weight:500;text-align:right;font-variant-numeric:tabular-nums} .mrow.full b{color:var(--tier)} .mrow.full b::before{content:"✓ "}
.mapc summary{cursor:pointer;color:var(--muted);font-size:.85rem;margin-top:4px}
.mlist{display:flex;flex-direction:column;margin-top:8px}
.mlist button{font:inherit;font-size:.88rem;display:flex;justify-content:space-between;gap:10px;align-items:center;text-align:left;background:none;border:0;border-top:1px solid var(--line);color:var(--ink);padding:6px 2px;cursor:pointer}
.mdots{display:flex;gap:3px;flex:none} .mdots i{font-style:normal;font-size:.72rem;width:28px;text-align:center;padding:1px 0;border:1px solid var(--line);color:var(--muted);opacity:.55} .mdots i.on{background:var(--tier);border-color:var(--tier);color:var(--gold-ink);font-weight:600;opacity:1}
.mlist button:hover{color:var(--gold)}
.grp{grid-column:1/-1;display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin-top:10px;padding-bottom:6px;border-bottom:1px solid var(--line)}
.grp:first-child{margin-top:0} .grp h3{color:var(--gold)}
.kpi b small{font-size:1.1rem;color:var(--muted)}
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
.sgrid{width:100%;min-width:0;border-collapse:separate;border-spacing:3px;table-layout:fixed}
.sgrid th,.sgrid td{padding:6px 4px;text-align:center;border:0;font-variant-numeric:tabular-nums}
.sgrid td{background:rgba(0,0,0,.22);border-bottom:2px solid var(--tier,var(--line));color:var(--tier,var(--muted))}
.sgrid td.maybe{border-bottom-style:dashed}
.odds{color:var(--muted);font-size:.8rem} .odds i{font-style:normal;letter-spacing:1px}
.recs{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,190px),1fr));gap:10px}
.rec{border:1px solid var(--line);background:rgba(0,0,0,.18);padding:12px;display:flex;flex-direction:column;gap:10px}
.rec h4{margin:0;font-weight:500;color:var(--gold)}
.rec .l{display:grid;gap:2px}
.rec .l>span{font-size:.78rem;color:var(--muted)} .rec .l b{font-size:1.25rem;font-weight:600}
.shame{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:12px;margin-top:12px}
#combos{grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr))}
.shame .big{font-family:var(--display);font-size:1.7rem;color:var(--gold);line-height:1.2}
.shame>div{border:1px solid var(--line);background:rgba(0,0,0,.18);padding:12px}
.shame h3{display:flex;justify-content:space-between;gap:10px;margin:0 0 4px} .shame ol{list-style:none;margin:10px 0 0;padding:0 8px 0 0;max-height:440px;overflow-y:auto;scrollbar-width:thin;scrollbar-color:var(--gold) transparent}
.shame li{display:flex;gap:10px;align-items:center;padding:8px 0;border-top:1px solid var(--line)} .shame li .icon{width:36px;height:36px;flex:none}
.shame li>div:last-child{min-width:0} .shame li b{font-weight:500}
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
/* ===== Prises d'un jour ===== */
.dbar{cursor:pointer;outline:none} .dbar .hit{fill:transparent} .dbar .bar{fill:#d9b15f;opacity:.55}
.dbar:hover .hit{fill:rgba(217,177,95,.08)} .dbar[aria-pressed="true"] .hit{fill:rgba(217,177,95,.14)}
.dbar:hover .bar,.dbar[aria-pressed="true"] .bar{opacity:1} .dbar[aria-pressed="true"] .dl{fill:#d9b15f;font-weight:600}
.dbar:focus-visible .hit{stroke:#d9b15f;stroke-width:2}
.dayhead{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between}
.dayhead h2::first-letter{text-transform:uppercase}
.dayhead input[type="date"]{font:inherit;padding:6px 10px;border:1px solid var(--line);background:var(--panel-solid);color:var(--ink);border-radius:3px;color-scheme:dark}
.dayhead .btn:disabled{opacity:.35;cursor:default;background:transparent}
.seg2{display:flex} .seg2 .btn+.btn{border-left:0} .seg2 .btn[aria-pressed="true"]{background:var(--gold);color:var(--gold-ink)}
.dayfacts{grid-template-columns:repeat(4,minmax(0,1fr))} .dayfacts .fact b .tier{display:inline-block;color:var(--tier);font-size:.9rem;letter-spacing:.06em}
@media (max-width:760px){.dayfacts{grid-template-columns:repeat(2,minmax(0,1fr))}}
.dsp{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:10px}
/* ===== Cartes à collectionner ===== */
.shelf{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,150px),1fr));gap:10px}
.pile{position:relative;display:flex;flex-direction:column;align-items:center;gap:4px;padding:12px 8px 10px;border:1px solid var(--line);background:rgba(0,0,0,.22);color:var(--ink);font:inherit;cursor:pointer;transition:border-color .15s,transform .15s}
.pile:hover:not(:disabled){border-color:var(--pc);transform:translateY(-2px)}
.pile:disabled{cursor:default} .pile:disabled>:not(.pg){opacity:.4}
.pile .pg{width:100%;margin-top:auto;padding-top:5px;font-size:.78rem;font-variant-numeric:tabular-nums;color:var(--muted)} .pile .pg b{color:var(--ink);font-weight:600}
.pile .pg .track{height:5px;margin-bottom:4px} .pile .pg .fill{background:var(--pc)}
.pile .nb{position:absolute;top:6px;right:8px;font-family:var(--display);font-size:1.3rem;line-height:1;color:var(--pc)}
.pile .lb{font-family:var(--display);letter-spacing:.1em;text-transform:uppercase;font-size:.95rem}
.pile .st{font-size:.75rem;color:var(--muted)}
.mini-pack,.bigpack{position:relative;border:0;background:none;color:#fff;filter:drop-shadow(0 6px 8px rgba(0,0,0,.55))}
.mini-pack{--z:4px;width:52px;height:74px;display:grid;place-items:center;font-size:1.5rem}
/* Sachet métallisé : bords crantés, soudures en haut et en bas, reflet */
.mini-pack::before,.bigpack::before{content:"";position:absolute;inset:0;
  background:repeating-linear-gradient(90deg,rgba(0,0,0,.22) 0 1px,rgba(255,255,255,.2) 1px 3px) 0 0/100% 11% no-repeat,repeating-linear-gradient(90deg,rgba(0,0,0,.22) 0 1px,rgba(255,255,255,.2) 1px 3px) 0 100%/100% 11% no-repeat,
    linear-gradient(90deg,rgba(0,0,0,.35),transparent 14%,rgba(255,255,255,.28) 30%,transparent 46%,transparent 78%,rgba(255,255,255,.14) 88%,rgba(0,0,0,.4)),radial-gradient(70% 42% at 50% 48%,color-mix(in srgb,var(--pc) 60%,#fff 40%),transparent),
    linear-gradient(170deg,color-mix(in srgb,var(--pc) 88%,#fff 12%),color-mix(in srgb,var(--pc) 42%,#000 58%));
  -webkit-mask:conic-gradient(from 135deg at top,#0000,#000 1deg 89deg,#0000 90deg) top/calc(2*var(--z)) 51% repeat-x,conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) bottom/calc(2*var(--z)) 51% repeat-x;
  mask:conic-gradient(from 135deg at top,#0000,#000 1deg 89deg,#0000 90deg) top/calc(2*var(--z)) 51% repeat-x,conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) bottom/calc(2*var(--z)) 51% repeat-x}
.mini-pack>*,.bigpack>*{position:relative} .mini-pack .emb{width:34px;height:34px;filter:drop-shadow(0 1px 2px rgba(0,0,0,.6))}
.pile.mega{--pc:#8fd3ff;border-style:dashed}
.tcg-bar{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;justify-content:space-between}
.prog{flex:1;min-width:200px}
.prog .track{height:10px;margin-top:6px}
.frags{font-family:var(--display);font-size:1.3rem;color:#8fd3ff;letter-spacing:.04em}
.frags small{font-family:var(--body);font-size:.78rem;color:var(--muted);letter-spacing:0;margin-left:4px}
.fam-head{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin-top:26px;border-bottom:1px solid var(--line);padding-bottom:6px}
.fam-head h3{color:var(--fc)} .fam-head .note{margin-left:auto}
.album{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:16px 14px}
#album .album{margin-top:14px} #album .slot-c{aspect-ratio:63/88;content-visibility:auto;overflow-clip-margin:30px}
.slot-c{position:relative;background:none;border:0;padding:0;font:inherit;color:inherit;cursor:pointer;text-align:left}
.slot-c .qty{position:absolute;top:-6px;right:-6px;z-index:3;background:var(--gold);color:var(--gold-ink);font-family:var(--display);font-size:.8rem;padding:0 7px;border-radius:10px}
.slot-c .new{position:absolute;top:-7px;left:-5px;z-index:3;background:#e2574c;color:#fff;font-family:var(--display);font-size:.75rem;letter-spacing:.08em;padding:0 6px;text-transform:uppercase}
.vdots{position:absolute;bottom:-7px;left:50%;transform:translateX(-50%);z-index:3;display:flex;gap:3px;background:var(--bg);padding:2px 5px;border-radius:8px}
.vdots i{width:7px;height:7px;border-radius:50%;background:rgba(255,255,255,.12)}
.vdots i.on{background:var(--vc)}
/* La carte : cinq matières (pierre, bronze, argent, or, diamant). Plus la brillance monte, plus la photo prend de place.
   --mx / --my : position du reflet. Fixe dans l'album, elle suit la souris au survol et dérive seule dans la fiche et à l'ouverture. */
@property --mx{syntax:"<percentage>";inherits:true;initial-value:30%}
@property --my{syntax:"<percentage>";inherits:true;initial-value:22%}
@property --an{syntax:"<angle>";inherits:true;initial-value:40deg}
@property --rx{syntax:"<angle>";inherits:false;initial-value:0deg}
@property --ry{syntax:"<angle>";inherits:false;initial-value:0deg}
.tc{--vc:#9b9384;--mx:var(--sx,30%);--my:22%;--pan:#17191a;--txt:#f3efe4;--sub:#b3b0a3;--shine:.35;position:relative;width:100%;aspect-ratio:63/88;border-radius:5%/3.6%;padding:4%;display:flex;overflow:hidden;
  background:var(--metal);box-shadow:0 10px 22px -12px #000,0 0 0 1px rgba(0,0,0,.6);color:var(--txt);font-size:11px;line-height:1.25;text-align:left;container-type:inline-size;
  transform:perspective(800px) rotateX(var(--rx)) rotateY(var(--ry));transition:--mx .6s ease-out,--my .6s ease-out,--an .6s ease-out,--rx .6s ease-out,--ry .6s ease-out,box-shadow .3s}
.tc.live{transition:--rx .12s linear,--ry .12s linear,box-shadow .3s}
.tc.v1{padding:5.2%;--pan:#1d1e1d;--metal:var(--grain) 0 0/160px,linear-gradient(155deg,#a29c8f,#7b766b 45%,#57534b)}
.tc.v2{padding:4.8%;--pan:#1f1611;--metal:var(--grain) 0 0/260px,linear-gradient(150deg,#e3a877 0,#a8653a 22%,#7a4425 48%,#c98553 68%,#5c301a 100%)}
.tc.v3{--pan:#151a20;--shine:.55;--metal:var(--brush) 0 0/220px,linear-gradient(140deg,#fff 0,#aab3bd 18%,#6f7984 38%,#eef2f6 52%,#8b96a2 70%,#dfe5ea 84%,#69737e 100%)}
.tc.v4{--pan:#191408;--shine:.6;--sub:#cdbb8c;--metal:linear-gradient(135deg,#fff3c0 0,#e2b13c 16%,#8f5f10 36%,#ffe48f 50%,#c48a1f 66%,#ffedb0 82%,#94640f 100%)}
.tc.v5{--pan:#0c1424;--shine:.75;--sub:#b5cfe6;padding:2.6%;--metal:conic-gradient(from var(--an) at 50% 50%,#bdf3ff,#e6d3ff,#ffd3ea,#fff3cf,#d1ffe6,#a9e6ff,#d8cdff,#bdf3ff)}
.tc.v3{box-shadow:0 10px 22px -12px #000,0 0 0 1px rgba(0,0,0,.6),0 0 14px -6px #dfe8f2}
.tc.v4{box-shadow:0 10px 22px -12px #000,0 0 0 1px #4a3208,0 0 18px -4px #e6b23f}
.tc.v5{box-shadow:0 10px 22px -12px #000,0 0 0 1px #28405e,0 0 16px -3px #8fe4ff,0 0 30px -8px #d58cff}
.tc-in{position:relative;flex:1;min-width:0;display:flex;flex-direction:column;overflow:hidden;border-radius:3.4%/2.5%;
  background:radial-gradient(120% 60% at 50% 100%,color-mix(in srgb,var(--fc,#d9b15f) 30%,transparent),transparent 75%),var(--pan);box-shadow:0 0 0 1px rgba(0,0,0,.65),0 0 0 2px rgba(255,255,255,.18)}
.tc-photo{position:relative;flex:1 1 0;min-height:0;overflow:hidden;background:radial-gradient(circle at 50% 40%,color-mix(in srgb,var(--fc,#d9b15f) 55%,#000),#0d110f 85%)}
.tc-photo::after{content:"";position:absolute;inset:0;box-shadow:inset 0 -8cqw 9cqw -6cqw var(--pan),inset 0 0 6cqw rgba(0,0,0,.45)}
.tc.v4 .tc-photo,.tc.v5 .tc-photo{position:absolute;inset:0 0 auto;aspect-ratio:1.18;-webkit-mask:linear-gradient(#000 66%,transparent);mask:linear-gradient(#000 66%,transparent)}
.tc.v5 .tc-photo{aspect-ratio:1.08}
.tc-photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 35%;display:block}
.tc-photo .ph,.tc.missing .ph,.emb{display:block;background:currentColor;-webkit-mask:var(--em) center/contain no-repeat;mask:var(--em) center/contain no-repeat}
.tc-photo .ph{position:absolute;inset:20% 28%;color:#fff;opacity:.22}
img.f-Albino{filter:grayscale(1) brightness(1.55) contrast(.85)}
img.f-Melanistic{filter:grayscale(.6) brightness(.38) contrast(1.3)}
img.f-Hollywood{filter:sepia(.7) hue-rotate(-15deg) saturate(1.6) contrast(1.1)}
img.f-Leucistic{filter:grayscale(.8) brightness(1.4)}
img.f-Piebald{filter:contrast(1.5) saturate(.5)}
.tc-tag{position:absolute;z-index:5;left:0;top:4.5cqw;padding:.6cqw 4cqw .6cqw 2.6cqw;font-family:var(--display);font-weight:600;letter-spacing:.08em;text-transform:uppercase;font-size:max(8px,4.4cqw);line-height:1.25;color:#fff;background:rgba(8,12,10,.78);clip-path:polygon(0 0,100% 0,calc(100% - 2.4cqw) 50%,100% 100%,0 100%)}
.tc.v3 .tc-tag{top:10cqw} .tc.v4 .tc-tag{top:18cqw}
.tc-tag.dl{background:linear-gradient(90deg,#0c6b5a,#17937c)}
.tc-body{position:relative;z-index:2;flex:none;display:flex;flex-direction:column;padding:2cqw 3.6cqw 1.6cqw}
.tc.v4 .tc-body,.tc.v5 .tc-body{margin-top:auto;padding-top:9cqw;background:linear-gradient(180deg,transparent,color-mix(in srgb,var(--pan) 82%,transparent) 9cqw,var(--pan) 60%)}
.tc-seal{position:absolute;right:3cqw;top:-8cqw;width:15cqw;height:15cqw;border-radius:50%;display:grid;place-items:center;background:var(--metal);box-shadow:0 .6cqw 2cqw rgba(0,0,0,.6),inset 0 0 0 .5cqw rgba(255,255,255,.35)}
.tc.v4 .tc-seal,.tc.v5 .tc-seal{top:0}
.tc-seal::before{content:"";position:absolute;inset:1.3cqw;border-radius:50%;background:color-mix(in srgb,var(--fc) 55%,#0b0f0d);box-shadow:inset 0 .6cqw 1.6cqw rgba(0,0,0,.6)}
.tc-seal .emb{position:relative;width:9cqw;height:9cqw;color:#fff}
.tc-name{font-family:var(--display);font-weight:700;text-transform:uppercase;letter-spacing:.03em;font-size:10cqw;line-height:1.02;padding:.9cqw 15cqw 0 0;text-wrap:balance;overflow-wrap:anywhere;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;text-shadow:0 .4cqw 1cqw rgba(0,0,0,.7)}
.tc-name.lg{font-size:8.2cqw}
.tc-name,.tc-lat,.tc-info,.tc-mini,.tc-fur{flex:none}
.tc.v3 .tc-name,.tc.v4 .tc-name,.tc.v5 .tc-name{text-shadow:none;color:transparent;-webkit-background-clip:text;background-clip:text;filter:drop-shadow(0 .4cqw .5cqw rgba(0,0,0,.85))}
.tc.v3 .tc-name{background-image:linear-gradient(180deg,#fff 20%,#aeb9c4 60%,#f4f7fa)}
.tc.v4 .tc-name{background-image:linear-gradient(180deg,#fff6cf 15%,#eebb45 58%,#ffe9a3)}
.tc.v5 .tc-name{background-image:linear-gradient(100deg,#fff 10%,#a7ecff 35%,#e5c6ff 60%,#ffd9ec 80%,#fff)}
.tc-lat{font-style:italic;color:var(--sub);font-size:max(8.5px,4.8cqw);line-height:1.2;margin-top:.6cqw;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tc-info{display:grid;grid-template-columns:auto 1fr;gap:.5cqw 3cqw;font-size:max(9px,4.7cqw);margin-top:2.2cqw;align-items:center}
.tc-info>span{color:var(--sub);font-family:var(--display);text-transform:uppercase;letter-spacing:.07em;font-size:.88em} .tc-info b{font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.uicn{display:inline-block;padding:0 1.6cqw;border-radius:1cqw;font-family:var(--display);font-weight:700;color:#111;letter-spacing:.04em}
.tc-txt{font-size:max(9px,4.7cqw);line-height:1.28;color:color-mix(in srgb,var(--txt) 88%,transparent);margin-top:2cqw;padding-top:2cqw;border-top:1px solid color-mix(in srgb,var(--vc) 45%,transparent);min-height:0;overflow:hidden}
.tc-mini{display:none}
.tc-foot{position:relative;z-index:2;flex:none;display:flex;justify-content:space-between;align-items:center;gap:1cqw;padding:1cqw 3cqw;background:var(--metal);color:#17130a;font-family:var(--display);font-weight:700;text-transform:uppercase;letter-spacing:.08em;font-size:max(8.5px,5cqw);line-height:1.2;text-shadow:0 1px 0 rgba(255,255,255,.35);border-top:1px solid rgba(0,0,0,.55)}
.tc-foot .st{letter-spacing:0}
.tc-foot .rar{background:#0d1110;color:var(--rr);padding:0 2cqw;border-radius:3cqw;letter-spacing:.03em;text-shadow:none}
/* Petit format (album) : l'image, le nom et l'essentiel */
@container (max-width:185px){
  .tc-info,.tc-tag.ig,.tc.fur .tc-txt,.tc.v4 .tc-txt,.tc.v5 .tc-txt{display:none}
  .tc-txt{flex:none;padding-top:1.4cqw;margin-top:1.6cqw;font-size:max(8.5px,5.4cqw);line-height:1.22;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2}
  .tc-mini{display:flex;justify-content:space-between;align-items:center;gap:2cqw;margin-top:auto;padding-top:2.4cqw;font-size:max(9px,5.8cqw);font-weight:600;white-space:nowrap}
  .tc-name{font-size:11.4cqw} .tc-name.lg{font-size:9cqw} .tc-name.xl{font-size:6.8cqw} .tc-lat{font-size:max(8.5px,5.6cqw)} .tc-tag{font-size:max(8px,5.2cqw)}
  .tc.v4 .tc-photo{aspect-ratio:.98} .tc.v5 .tc-photo{aspect-ratio:.92}
}
/* Ornements du cadre : rivets de bronze, griffes d'argent, feuilles d'or */
.tc::before{content:"";position:absolute;inset:0;z-index:4;pointer-events:none;border-radius:inherit}
.tc.v1::before{box-shadow:inset 0 0 0 1px rgba(255,255,255,.14),inset 0 -2cqw 3cqw -1cqw rgba(0,0,0,.5)}
.tc.v2::before{--rv:radial-gradient(circle at 38% 32%,#ffdcb8 0 8%,#b06a3c 32%,#4b2511 62%,transparent 66%);background:var(--rv) 1.2% .9%/6% 4.3% no-repeat,var(--rv) 98.8% .9%/6% 4.3% no-repeat,var(--rv) 1.2% 99.1%/6% 4.3% no-repeat,var(--rv) 98.8% 99.1%/6% 4.3% no-repeat;box-shadow:inset 0 0 0 1px rgba(255,220,180,.35)}
.tc.v3::before,.tc.v4::before{background:var(--metal);-webkit-mask:var(--corner);mask:var(--corner);filter:drop-shadow(0 1px 1px rgba(0,0,0,.8))}
.tc.v3::before{--corner:var(--ca) 0 0/17% auto no-repeat,var(--cb) 100% 0/17% auto no-repeat}
.tc.v4::before{--corner:var(--oa) 0 0/25% auto no-repeat,var(--ob) 100% 0/25% auto no-repeat}
.tc.v5::before{box-shadow:inset 0 0 0 1px rgba(255,255,255,.8)}
/* Les brillances */
.tc-foil,.tc-foil::after,.tc-glare{position:absolute;inset:0;pointer-events:none}
.tc-foil{z-index:1;display:none}
.tc.v3 .tc-foil{display:block;opacity:.42;mix-blend-mode:color-dodge;background:repeating-linear-gradient(90deg,rgba(255,255,255,.05) 0 1px,transparent 1px 3px),linear-gradient(112deg,transparent 34%,#8b98a6 44%,#e9f1f8 50%,#8b98a6 56%,transparent 66%);background-size:auto,300% 100%;background-position:0 0,calc(100% - var(--mx)) 0}
.tc.v4 .tc-foil{display:block;opacity:.55;mix-blend-mode:overlay;background:repeating-conic-gradient(from calc(var(--an)*.12) at 50% -12%,#c08a1e 0 2deg,#4a3206 4deg 7deg,#c08a1e 9deg),linear-gradient(115deg,transparent 30%,#c98f22 47%,#ffdf85 50%,#c98f22 53%,transparent 70%);background-size:auto,280% 100%;background-position:0 0,calc(100% - var(--mx)) 0;background-blend-mode:screen}
.tc.v5 .tc-foil{display:block;opacity:.42;mix-blend-mode:color-dodge;background:var(--facet) calc(var(--mx)*.12) calc(var(--my)*.12)/44% auto,repeating-linear-gradient(118deg,#d9415f 0,#d99a35 7%,#5bc268 14%,#35b3d9 21%,#7a5fe0 28%,#d9415f 35%);background-size:44% auto,260% 260%;background-position:calc(var(--mx)*.12) calc(var(--my)*.12),var(--mx) var(--my);background-blend-mode:multiply}
.tc.v4 .tc-foil::after,.tc.v5 .tc-foil::after{content:"";background:var(--spark) 0 0/62% auto;-webkit-mask:radial-gradient(circle at var(--mx) var(--my),#000 8%,transparent 62%);mask:radial-gradient(circle at var(--mx) var(--my),#000 8%,transparent 62%)}
.tc.v4 .tc-foil::after{opacity:.8}
.tc-glare{z-index:5;border-radius:inherit;opacity:var(--shine);mix-blend-mode:soft-light;background:radial-gradient(90% 70% at var(--mx) var(--my),#fff,rgba(255,255,255,.15) 45%,rgba(0,0,0,.35) 95%)}
.tc.live.v3 .tc-foil,.tc.live.v4 .tc-foil,.tc.live.v5 .tc-foil{opacity:.62}
/* Fourrure rare : liseré et bandeau à la couleur de la robe, sur toutes les brillances */
.tc.fur{--fu:#ff9a5c;--fu2:#7d3410;--sub:color-mix(in srgb,var(--fu) 45%,#cfcabb)} .tc.fAlbino{--fu:#fff1ea;--fu2:#b9a3a0} .tc.fMelanistic{--fu:#a99bd6;--fu2:#19142b} .tc.fHollywood{--fu:#ffb45e;--fu2:#8a3a0c} .tc.fLeucistic{--fu:#f1e3c4;--fu2:#a08a5f} .tc.fPiebald{--fu:#e8d3bd;--fu2:#6b4a33}
.tc.fur .tc-in{box-shadow:0 0 0 1px rgba(0,0,0,.65),0 0 0 2px var(--fu),inset 0 0 7cqw -2cqw var(--fu)}
.tc-fur{align-self:flex-start;margin:0 0 1.4cqw -3.6cqw;padding:.5cqw 4.4cqw .5cqw 3.6cqw;font-family:var(--display);font-weight:700;letter-spacing:.1em;text-transform:uppercase;font-size:max(8px,4.8cqw);line-height:1.25;color:#fff;background:linear-gradient(90deg,var(--fu2),color-mix(in srgb,var(--fu) 55%,var(--fu2)));clip-path:polygon(0 0,100% 0,calc(100% - 2.6cqw) 100%,0 100%);text-shadow:0 1px 1px rgba(0,0,0,.6)}
/* Emplacement vide */
.tc.missing{padding:0;background:radial-gradient(90% 60% at 50% 42%,color-mix(in srgb,var(--vc) 13%,#151d19),#111814);box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--vc) 38%,transparent),inset 0 0 0 5px #111814,inset 0 0 0 6px color-mix(in srgb,var(--vc) 16%,transparent)}
.tc.missing::before{display:none}
.tc.missing .ph{position:absolute;inset:25% 27% 39%;color:var(--vc);opacity:.17}
.tc.missing .lab{position:absolute;inset:auto 0 9%;text-align:center;font-family:var(--display);letter-spacing:.1em;text-transform:uppercase;font-size:max(10px,7cqw);line-height:1.3;color:color-mix(in srgb,var(--vc) 62%,#26302b)} .tc.missing .lab b{display:block;font-weight:500;font-size:1.5em}
.slot-c:hover .tc.missing{box-shadow:inset 0 0 0 1px var(--vc),inset 0 0 0 5px #111814,inset 0 0 0 6px color-mix(in srgb,var(--vc) 16%,transparent)}
/* Cartes ultra secrètes : cadre noir irisé, personnage détaché devant un fond holographique, couleur propre à chaque carte */
.tc.sec{--vc:#ff4fd8;--a:hsl(var(--h) 95% 72%);--shine:.6;padding:3%;--metal:linear-gradient(rgba(6,4,14,.42),rgba(6,4,14,.42)),conic-gradient(from var(--an) at 50% 50%,#ff2fb9,#5a35ff,#21d4fd,#17e0a0,#ffe14f,#ff7a3c,#ff2fb9);box-shadow:0 0 0 1px #000,0 0 18px -3px #ff4fd8,0 0 30px -8px #21d4fd}
.tc.sec::before{box-shadow:inset 0 0 0 1px rgba(255,255,255,.4)}
.sec-in{position:relative;flex:1;min-width:0;overflow:hidden;background:#07050f;clip-path:polygon(9% 0,100% 0,100% 93.6%,91% 100%,0 100%,0 6.4%)}
.sec-pic,.sec-pic>*{position:absolute;inset:0;width:100%;height:100%}
.sec-pic{height:78%;-webkit-mask:linear-gradient(#000 74%,transparent);mask:linear-gradient(#000 74%,transparent)}
.sec-art{object-fit:cover;image-rendering:pixelated}
.sec-holo{mix-blend-mode:color-dodge;opacity:.6;background:var(--spark) calc(var(--mx)*.3) calc(var(--my)*.3)/50% auto,radial-gradient(60% 50% at var(--mx) var(--my),#fff6,transparent),repeating-linear-gradient(125deg,#8a2560 0,#3a2a9a 8%,#14708f 16%,#127a5a 24%,#8a6a20 32%,#8a2560 40%);background-size:50% auto,auto,240% 240%;background-position:calc(var(--mx)*.3) calc(var(--my)*.3),0 0,var(--mx) var(--my)}
.sec-pic .sec-wiki{inset:9% 4% auto;width:92%;height:80%;object-fit:contain;filter:drop-shadow(0 0 1.6cqw var(--a)) drop-shadow(0 1.4cqw 1.6cqw #000);transform:translate(calc((50% - var(--mx))*.06),calc((50% - var(--my))*.05))}
.sec-pic .sec-wiki.full{inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 22%;filter:none;transform:scale(1.06) translate(calc((50% - var(--mx))*.04),0)}
.sec-pic .sec-wiki.wide{height:80%;-webkit-mask:linear-gradient(#000 82%,transparent);mask:linear-gradient(#000 82%,transparent)}
.sec-pic.op .sec-holo{z-index:1;opacity:.3}
.sec-hud{position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(0deg,rgba(0,0,0,.13) 0 1px,transparent 1px 3px)}
.sec-top{position:absolute;z-index:2;left:0;right:0;top:0;display:flex;justify-content:space-between;align-items:center;padding:0 3cqw 0 0;height:9cqw}
.sec-top b{display:flex;align-items:center;height:7.4cqw;padding:0 5.5cqw 0 9.5cqw;font-family:var(--display);font-weight:700;letter-spacing:.14em;font-size:max(8.5px,5cqw);color:#fff;background:linear-gradient(90deg,#ff2fb9,#6a3cff);clip-path:polygon(0 0,100% 0,calc(100% - 4cqw) 100%,0 100%)}
.sec-top .emb{width:9cqw;height:7.6cqw;margin-top:2cqw;color:#fff;filter:drop-shadow(0 0 1cqw #000)}
.sec-box{position:absolute;z-index:2;left:0;right:0;bottom:0;padding:9cqw 4.4cqw 2.4cqw;background:linear-gradient(180deg,transparent,rgba(7,5,15,.86) 11cqw,#07050f 60%)}
.sec-name{font-family:var(--display);font-weight:700;text-transform:uppercase;letter-spacing:.03em;font-size:12.4cqw;line-height:.95;color:#fff;text-wrap:balance;overflow-wrap:anywhere;text-shadow:.45cqw 0 0 #ff2fb9,-.45cqw 0 0 #21d4fd,0 .6cqw 2cqw #000}
.sec-name.lg{font-size:9.8cqw}
.sec-game{display:flex;align-items:center;gap:2cqw;margin-top:1.6cqw;font-weight:600;color:#ece6fa;font-size:max(9px,5.1cqw);line-height:1.15} .sec-game::before{content:"";flex:none;width:1.2cqw;align-self:stretch;background:var(--a)}
.sec-type{margin-top:1.6cqw;color:var(--a);font-family:var(--display);font-weight:600;letter-spacing:.07em;text-transform:uppercase;font-size:max(9px,4.8cqw);line-height:1.2}
.sec-txt{font-size:max(9px,4.7cqw);line-height:1.28;color:#e2dcf2;margin-top:1cqw}
.sec-foot{display:flex;justify-content:space-between;gap:1cqw;margin-top:2.4cqw;padding:1.6cqw 6cqw 0 0;border-top:1px solid color-mix(in srgb,var(--a) 60%,transparent);color:#fff;font-family:var(--display);font-weight:600;letter-spacing:.1em;text-transform:uppercase;font-size:max(8.5px,4.8cqw);line-height:1.2;white-space:nowrap}
@container (max-width:185px){.sec-type,.sec-txt{display:none} .sec-game{font-size:max(9px,5.8cqw)}}
.tc.sec.missing{--vc:#a04ad0;padding:0;background:repeating-linear-gradient(0deg,rgba(255,79,216,.035) 0 2px,transparent 2px 5px),radial-gradient(80% 55% at 50% 42%,#32124f,#0d0719);box-shadow:inset 0 0 0 1px #6a2f92,inset 0 0 0 5px #0d0719,inset 0 0 0 6px #3a1a55}
.tc.sec.missing .q{position:absolute;inset:0 0 14%;display:grid;place-items:center;font-family:var(--display);font-weight:700;font-size:44cqw;color:#3b1a5c;text-shadow:.8cqw 0 0 #ff2fb955,-.8cqw 0 0 #21d4fd55}
.tc.sec.missing .lab{color:#a865cf}
/* Dans la fiche et à l'ouverture, le reflet bouge tout seul */
.zoom .tc:not(.missing):not(.live),.flip.on .tc:not(.live){animation:drift 7s ease-in-out infinite}
@keyframes drift{0%,100%{--mx:18%;--my:18%;--an:20deg;--ry:-5deg;--rx:3deg}50%{--mx:84%;--my:62%;--an:200deg;--ry:5deg;--rx:-3deg}}
.dlcbar{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr));gap:8px}
.dlcbar button{font:inherit;text-align:left;color:var(--ink);background:rgba(0,0,0,.2);border:1px solid var(--line);padding:8px 10px;cursor:pointer}
.dlcbar button:hover,.dlcbar button[aria-pressed="true"]{border-color:var(--dlc)} .dlcbar button[aria-pressed="true"]{background:color-mix(in srgb,var(--dlc) 16%,transparent)}
.dlcbar .note{display:block} .dlcbar .track{margin-top:6px;height:5px} .dlcbar .fill{background:var(--dlc)}
.sec-head{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;margin:18px 0 12px;padding:6px 12px;color:#fff;background:linear-gradient(90deg,#4a1470,#142a66);border-left:3px solid #ff4fd8;font-family:var(--display);letter-spacing:.08em;text-transform:uppercase}
.sec-lock{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline;margin:14px 0 4px;padding:10px 12px;border:1px dashed #6a3a8a;background:rgba(60,20,90,.18);color:var(--ink)} .sec-lock span{color:var(--muted);font-size:.88rem}
.pile.ultra{border-color:#b04ad0;box-shadow:0 0 14px -5px #ff4fd8} .pile.ultra .mini-pack{--pc:#a84fe8}
.pile .pg.sl{margin-top:0} .pile .pg.sl.on{color:#ff9be9} .pile .pg.sl.on .fill{background:linear-gradient(90deg,#ff4fd8,#21d4fd)}
.flip.secret .back{background:conic-gradient(from 40deg,#ff2fb9,#5a35ff,#21d4fd,#17e0a0,#ffe14f,#ff7a3c,#ff2fb9);box-shadow:0 0 28px 5px #ff4fd8;color:#fff}
.flip.secret .back::before{box-shadow:0 0 0 1px #000,inset 0 0 14cqw #000;background:repeating-linear-gradient(0deg,rgba(0,0,0,.28) 0 1px,transparent 1px 4px),radial-gradient(circle at 50% 46%,#5a1f8a,#12082a 65%)}
.flip.secret .back .rd{background:none;box-shadow:none;font-family:var(--display);font-weight:700;font-size:56cqw;line-height:1;text-shadow:2cqw 0 0 #ff2fb9,-2cqw 0 0 #21d4fd}
.tag.s{background:linear-gradient(90deg,#ff2fb9,#7a3cff);color:#fff}
.sec-unlock{visibility:hidden;max-width:560px;padding:12px 16px;border:1px solid #ff4fd8;background:linear-gradient(120deg,#35104f,#10204f);color:#fff;text-align:center} .sec-unlock.on{visibility:visible;animation:deal .4s} .sec-unlock b{display:block;font-family:var(--display);letter-spacing:.08em;text-transform:uppercase;font-size:1.15rem;color:#ff9be9}
/* Ouverture */
.opening{display:flex;flex-direction:column;align-items:center;gap:18px;text-align:center}
.bigpack{--pc:#c0814f;--z:7px;width:200px;height:292px;cursor:pointer;font:inherit;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;animation:float 2.6s ease-in-out infinite;filter:drop-shadow(0 18px 22px color-mix(in srgb,var(--pc) 45%,#000))}
.bigpack .em{font-size:4.6rem;line-height:1;width:118px;height:118px;display:grid;place-items:center;filter:drop-shadow(0 3px 5px rgba(0,0,0,.55))} .bigpack .em .emb{width:100%;height:100%}
.bigpack b{font-family:var(--display);font-weight:700;font-size:1.65rem;line-height:1;letter-spacing:.08em;text-transform:uppercase;padding:0 14px;text-shadow:0 2px 4px rgba(0,0,0,.6)}
.bigpack .st{letter-spacing:3px;color:#fff;background:rgba(0,0,0,.5);padding:1px 12px 2px;border-radius:12px;color:var(--sc,#fff)}
.bigpack.tear{animation:tear .55s ease-in forwards}
@keyframes float{50%{transform:translateY(-6px) rotate(-1deg)}}
@keyframes tear{30%{transform:scale(1.06) rotate(2deg)}60%{transform:scale(1.08) rotate(-3deg);opacity:1}100%{transform:scale(1.35);opacity:0;filter:brightness(3)}}
.reveal{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,220px));justify-content:center;gap:22px 18px;width:100%}
.reveal.many{grid-template-columns:repeat(auto-fit,minmax(130px,180px))}
@media (max-width:640px){.reveal,.reveal.many{grid-template-columns:repeat(2,minmax(0,190px));gap:20px 12px} .reveal>.flip:last-child:nth-child(odd){grid-column:1/-1;justify-self:center;width:calc(50% - 6px)}}
.flip{perspective:900px;background:none;border:0;padding:0;cursor:pointer;font:inherit;color:inherit;position:relative;animation:deal .4s ease-out backwards}
.flip .inner{position:relative;transition:transform .55s;transform-style:preserve-3d}
.flip.on .inner{transform:rotateY(180deg)}
.flip .back,.flip .front{backface-visibility:hidden}
.flip .front{position:absolute;inset:0;transform:rotateY(180deg);text-align:left}
.flip .back{aspect-ratio:63/88;border-radius:5%/3.6%;position:relative;overflow:hidden;container-type:inline-size;color:var(--gold);box-shadow:0 10px 22px -12px #000;
  background:linear-gradient(#0000,#0000) padding-box,linear-gradient(135deg,#fff3c0,#c48a1f 25%,#7a5010 45%,#ffe48f 60%,#a87418 80%,#ffedb0)}
.flip .back::before{content:"";position:absolute;inset:4%;border-radius:3%/2.2%;box-shadow:0 0 0 1px #000,inset 0 0 0 1.4cqw #14201a,inset 0 0 0 1.9cqw #a88443,inset 0 0 16cqw #000;background:radial-gradient(circle at 50% 50%,#3c5a48,transparent 58%),repeating-linear-gradient(45deg,rgba(217,177,95,.13) 0 1px,transparent 1px 7cqw),repeating-linear-gradient(-45deg,rgba(217,177,95,.13) 0 1px,transparent 1px 7cqw),#17261e}
.flip .back .rd{position:absolute;left:50%;top:46%;width:56cqw;height:56cqw;transform:translate(-50%,-50%);border-radius:50%;display:grid;place-items:center;background:#12201a;box-shadow:0 0 0 .8cqw #d9b15f,0 0 0 2.4cqw #17261e,0 0 0 2.9cqw #8a6a30,0 3cqw 8cqw #000}
.flip .back .emb{width:36cqw;height:36cqw;background:linear-gradient(160deg,#fff0bd,#d9a441 55%,#8f6420)}
.flip .back .tt{position:absolute;left:0;right:0;bottom:11cqw;text-align:center;font-family:var(--display);font-weight:600;font-size:7.4cqw;line-height:1.1;letter-spacing:.2em;text-indent:.2em;text-transform:uppercase}
.flip.glow .back{box-shadow:0 0 22px 2px var(--gc)}
/* Éclat au retournement d'une carte Or, Diamant ou ultra secrète */
.flip.burst::before{content:"";position:absolute;inset:-34% -52%;pointer-events:none;opacity:0;background:repeating-conic-gradient(from 0deg,var(--gc) 0 5deg,transparent 9deg 18deg);-webkit-mask:radial-gradient(closest-side,#000 25%,transparent);mask:radial-gradient(closest-side,#000 25%,transparent)}
.flip.burst.on::before{animation:burst 1.5s .15s ease-out}
.flip.on{z-index:1}
.flip .tag{position:absolute;bottom:-9px;left:50%;transform:translateX(-50%);z-index:3;font-family:var(--display);font-size:.75rem;letter-spacing:.1em;text-transform:uppercase;padding:0 7px;white-space:nowrap;opacity:0;transition:opacity .3s .4s}
.flip.on .tag{opacity:1}
.tag.n{background:#e2574c;color:#fff} .tag.d{background:#2c3a33;color:#ece6d8} .tag.f{background:#2c3a33;color:#8fd3ff}
@keyframes burst{0%{opacity:0;transform:scale(.5)}25%{opacity:.85}100%{opacity:0;transform:scale(1.15) rotate(28deg)}}
@keyframes deal{from{transform:translateY(30px) scale(.8);opacity:0}}
.zoom{display:flex;flex-wrap:wrap;gap:20px;align-items:flex-start}
.zoom .tcbox{width:min(340px,100%);padding:4px 6px 12px} .zoom .tcbox .tc{touch-action:none}
.zoom .side{flex:1;min-width:220px;display:flex;flex-direction:column;gap:10px}
.vers{display:flex;gap:6px;flex-wrap:wrap}
.vers button{font:inherit;font-size:.82rem;padding:3px 9px;border:1px solid var(--line);background:rgba(0,0,0,.2);color:var(--muted);cursor:pointer}
.vers button.own{color:var(--ink);border-color:var(--vc)}
.vers button[aria-pressed="true"]{background:var(--vc);color:#111}
.credit{font-size:.75rem;color:var(--muted)} .credit a{color:var(--muted)}
.toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:50;background:var(--panel-solid);border:1px solid var(--gold);padding:12px 18px;color:var(--ink);box-shadow:0 10px 30px -10px #000;cursor:pointer;animation:deal .4s;max-width:calc(100vw - 32px)}
.toast b{color:var(--gold)}
@media (prefers-reduced-motion:reduce){.tc,.bigpack,.flip,.flip::before{animation:none!important}.flip .inner{transition:none}}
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
    <button role="tab" id="t-vivants" aria-controls="p-vivants" aria-selected="false">Animaux vivants</button>
    <button role="tab" id="t-trophees" aria-controls="p-trophees" aria-selected="false">Trophées</button>
    <button role="tab" id="t-stats" aria-controls="p-stats" aria-selected="false">Statistiques</button>
    <button role="tab" id="t-journal" aria-controls="p-journal" aria-selected="false">Journal</button>
    <button role="tab" id="t-cartes" aria-controls="p-cartes" aria-selected="false">Cartes</button>
  </nav>

  <section role="tabpanel" id="p-bestiaire" aria-labelledby="t-bestiaire">
    <div class="toolbar">
      <label for="sort" class="muted">Trier par</label>
      <select id="sort"><option value="count">Nombre de prises</option><option value="name">Nom</option><option value="trophy">Meilleur trophée</option><option value="total">Poids total</option><option value="weight">Record de poids</option><option value="quality">Meilleure qualité</option></select>
      <label for="where" class="muted">Afficher</label>
      <select id="where"></select>
      <span class="note" id="bestCount"></span>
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
      <h2>Progression par carte</h2>
      <div class="note">Pour chaque carte, le nombre d'espèces dont tu as décroché chaque trophée. Chaque trophée compte uniquement pour son palier : un Or ne valide pas l'Argent. Seules les prises faites sur cette carte comptent.</div>
      <div class="mapgrid" id="mapProg"></div>
    </div>
    <div class="panel">
      <h2>Suivi des trophées</h2>
      <div class="note">Pour chaque espèce, le nombre de prises par classement de trophée. La colonne 0★ regroupe les femelles, à qui le jeu ne donne jamais de trophée, et les éventuels mâles sans étoile. Un point = trophée encore à décrocher.</div>
      <div class="legend-tiers" id="tierLegend"></div>
      <div class="tablebox" style="padding:4px"><div id="trophyMatrix" style="min-width:560px"></div></div>
    </div>
    <div class="panel">
      <h2>Albinos et animaux rares</h2>
      <div class="note">Variantes de couleur rares de la Vallée des Nez-Percés (liste établie par des joueurs) et toutes celles trouvées dans ta sauvegarde.</div>
      <div class="rgrid" id="rareGrid"></div>
    </div>
    <div class="panel">
      <h2>Panthéon de la honte</h2>
      <div class="note">Les trophées que tu aurais préféré ne pas voir ici. Ils y sont tous, les pires en premier : fais défiler chaque liste.</div>
      <div class="shame" id="shame"></div>
    </div>
  </section>

  <section role="tabpanel" id="p-vivants" aria-labelledby="t-vivants" hidden>
    <div class="panel">
      <h2 id="liveTitle">Animaux vivants</h2>
      <div class="note" id="liveNote"></div>
      <div class="rgrid" id="liveRare" style="margin-top:0"></div>
    </div>
    <div class="panel" id="topPanel" hidden>
      <h3>Où chercher tes <span class="stars">★★★★★</span></h3>
      <div class="note" id="topNote"></div>
      <div class="recs" id="topZones"></div>
    </div>
    <div class="panel">
      <h3>Prédit ou réel ?</h3>
      <div class="note" id="checkNote"></div>
      <div class="recs" id="checkSum"></div>
      <div class="tablebox" id="checkBox" hidden><table style="min-width:560px">
        <thead><tr><th>Date</th><th>Animal</th><th>Score prédit</th><th>Score réel</th><th>Trophée prédit</th><th>Trophée réel</th><th>Résultat</th></tr></thead>
        <tbody id="checkRows"></tbody>
      </table></div>
      <button class="link" id="checkMore" style="margin-top:10px" hidden>Afficher tout</button>
    </div>
    <div id="liveMain">
      <div class="toolbar" style="margin-bottom:10px">
        <select id="liveSp" aria-label="Espèce"></select>
        <select id="liveZone" aria-label="Zone"></select>
        <select id="liveSex" aria-label="Sexe"><option value="M">Mâles</option><option value="F">Femelles</option><option value="">Mâles et femelles</option></select>
        <select id="liveSort" aria-label="Trier par"><option value="s">Meilleur trophée</option><option value="q">Meilleure qualité</option><option value="a">Plus âgés</option></select>
        <span class="note" id="liveCount" aria-live="polite"></span>
      </div>
      <div class="tablebox"><table style="min-width:560px">
        <thead><tr><th>Espèce</th><th>Sexe</th><th>Âge</th><th>Qualité</th><th>Score</th><th>Trophée</th><th id="liveWhere">Carte</th></tr></thead>
        <tbody id="liveRows"></tbody>
      </table></div>
      <button class="link" id="liveMore" style="margin-top:10px" hidden>Afficher plus</button>
    </div>
  </section>

  <section role="tabpanel" id="p-stats" aria-labelledby="t-stats" hidden>
    <div class="panel"><h3>Prises par jour de chasse</h3><div class="note">Clique sur un jour pour retrouver tout ce que tu as chassé ce jour-là.</div><div class="chart" id="days"></div></div>
    <div class="panel" id="dayPanel">
      <div class="dayhead">
        <h2 id="dayTitle" aria-live="polite"></h2>
        <div class="toolbar">
          <button class="btn" id="dayPrev" aria-label="Jour de chasse précédent" title="Jour de chasse précédent">‹</button>
          <input type="date" id="dayPick" aria-label="Choisir un jour">
          <button class="btn" id="dayNext" aria-label="Jour de chasse suivant" title="Jour de chasse suivant">›</button>
          <div class="seg2" role="group" aria-label="Affichage du jour"><button class="btn" data-dayview="resume">Résumé</button><button class="btn" data-dayview="detail">Détaillé</button></div>
          <button class="btn" id="dayPng" title="Enregistre une image qui résume ce jour de chasse">Exporter en PNG</button>
        </div>
      </div>
      <div id="dayBody"></div>
    </div>
    <div class="panel">
      <h2>La plus belle tuerie</h2>
      <div class="note">Ton plus gros combo en 1, 5 et 10 minutes, à l'heure des tirs et non du ramassage. Le temps passé en pause ne compte pas. Les proies jamais récupérées et percutées en voiture n'y sont pas, car le jeu ne note pas leur heure.</div>
      <div class="shame" id="combos"></div>
    </div>
    <div class="panel"><h2>Tes meilleurs et tes pires</h2><div class="recs" id="recs"></div></div>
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
      <thead><tr><th>#</th><th>Date</th><th>Espèce</th><th>Sexe</th><th>Poids</th><th>Qualité</th><th>Tir mortel</th><th>Chasse</th><th>Trophée</th><th>Score</th><th>Heure (jeu)</th><th>Carte</th></tr></thead>
      <tbody id="rows"></tbody>
    </table></div>
    <button class="link" id="more" hidden>Afficher tout le journal</button>
  </section>
  <section role="tabpanel" id="p-cartes" aria-labelledby="t-cartes" hidden>
    <div class="panel">
      <div class="phead"><h2>Boosters à ouvrir</h2><button class="link" id="openAll">Tout ouvrir</button></div>
      <div class="note">Chaque animal prélevé donne un booster de sa famille : 3 cartes tirées parmi les animaux du jeu de cette famille, leurs fourrures rares et une vingtaine d'autres espèces du monde entier. Les animaux du jeu sont <b style="color:#b9c1b5">● communs</b>, les espèces du monde <b style="color:#5fa8e8">◆ rares</b>, les fourrures rares <b style="color:#ff9a5c">✦ ultra rares</b> (3 %). Les doublons sont détruits en fragments, qui servent à acheter des Méga packs. Ta note de chasse décide de la brillance des cartes, de Pierre à Diamant.<br><b style="color:#ff7be3">✦ Ultra secrets</b> : trouve toutes les cartes d'une famille (hors DLC, une brillance suffit) et ses boosters peuvent cacher 20 cartes d'un autre monde.</div>
      <div class="shelf" id="shelf"></div>
      <h3 style="margin-top:6px">Boosters DLC</h3>
      <div class="note">Une prise sur la carte d'un DLC donne le booster de ce DLC à la place du booster de famille : 3 cartes parmi les animaux de cette carte, dont au moins une <b style="color:#4fd1b5">⬢ exclu DLC</b>. C'est le seul moyen de les obtenir.</div>
      <div class="shelf" id="shelfDlc"></div>
    </div>
    <div class="panel">
      <div class="tcg-bar">
        <div class="prog"><h2 id="collTitle">Collection</h2><div class="track"><div class="fill" id="collFill"></div></div><div class="note" id="collSub"></div></div>
        <div class="frags" id="frags"></div>
        <button class="link" id="resetTcg">Repartir de zéro</button>
      </div>
      <div class="toolbar">
        <select id="cfFam" aria-label="Famille"><option value="">Toutes les familles</option></select>
        <select id="cfDlc" aria-label="DLC"><option value="">Jeu de base et DLC</option></select>
        <select id="cfOwn" aria-label="Possession"><option value="">Toutes les cartes</option><option value="own">Mes cartes</option><option value="miss">Cartes manquantes</option><option value="game">Animaux du jeu</option><option value="sec">✦ Ultra secrets</option></select>
        <select id="cfVer" aria-label="Brillance"><option value="">Toutes les brillances</option></select>
      </div>
      <div><h3>Exclus DLC</h3><div class="note" style="margin:2px 0 8px">À gagner uniquement en chassant sur la carte du DLC. Clique sur un DLC pour voir ses cartes.</div><div class="dlcbar" id="dlcBar"></div></div>
      <div id="album"></div>
      <div class="credits">Photos : Wikipédia et Wikimedia Commons, chargées depuis Internet. Auteur et licence de chaque photo dans la fiche de la carte.</div>
    </div>
  </section>
  <div class="credits">Logos des espèces : jeu Way of the Hunter quand disponibles, sinon game-icons.net (CC BY 3.0).</div>
</div>

<dialog id="dlg" aria-labelledby="dlgTitle"><div class="dlg" id="dlgBody"></div></dialog>
<datalist id="gunList"></datalist>

<script>
const DATA = /*__DATA__*/;

/* Toutes les espèces chassables (liste de l'encyclopédie du jeu) : code de la sauvegarde, nom français, nom latin,
   cartes du jeu où on la trouve. Les codes des espèces jamais vues dans une vraie
   sauvegarde sont déduits du nom latin : canonSpecies() rattrape les écarts. */
const SPECIES = {
  AlcesAmericanus:["Orignal","Alces americanus","np"],
  AlcesAmericanusGigas:["Orignal d'Alaska","Alces americanus gigas","au el"],
  AlcesAlces:["Élan d'Europe","Alces alces","li"],
  RangiferTarandusGroenlandicus:["Caribou de la toundra","Rangifer tarandus groenlandicus","au el"],
  RangiferTarandusTarandus:["Renne des montagnes","Rangifer tarandus tarandus","li"],
  CervusCanadensis:["Wapiti des Rocheuses","Cervus canadensis","np ma"],
  CervusCanadensisRoosevelti:["Wapiti de Roosevelt","Cervus canadensis roosevelti","au el"],
  CervusElaphus:["Cerf élaphe","Cervus elaphus","tr li"],
  CervusElaphusNZ:["Cerf élaphe de Nouvelle-Zélande","Cervus elaphus","ma"],
  CervusNippon:["Cerf sika","Cervus nippon","ma"],
  RusaUnicolor:["Sambar","Rusa unicolor","ma"],
  DamaDama:["Daim","Dama dama","tr ma li"],
  CapreolusCapreolus:["Chevreuil","Capreolus capreolus","tr li"],
  OdocoileusHemionus:["Cerf mulet","Odocoileus hemionus","np"],
  OdocoileusHemionusSitkensis:["Cerf de Sitka","Odocoileus hemionus sitkensis","au el"],
  OdocoileusVirginianus:["Cerf à queue blanche","Odocoileus virginianus","np ma"],
  OreamnosAmericanus:["Chèvre des montagnes","Oreamnos americanus","np au el"],
  OvisCanadensis:["Mouflon canadien","Ovis canadensis","np el"],
  OvisAriesMusimon:["Mouflon","Ovis aries musimon","tr li"],
  RupicapraRupicapra:["Chamois","Rupicapra rupicapra","tr ma"],
  CapraHircus:["Chèvre férale","Capra hircus","ma"],
  HemitragusJemlahicus:["Tahr de l'Himalaya","Hemitragus jemlahicus","ma"],
  BisonBisonAthabascae:["Bison des bois","Bison bison athabascae","au el"],
  SyncerusCaffer:["Buffle du Cap","Syncerus caffer","ti"],
  ConnochaetesGnou:["Gnou noir","Connochaetes gnou","ti"],
  ConnochaetesTaurinus:["Gnou bleu","Connochaetes taurinus","ti"],
  TaurotragusOryx:["Élan du Cap","Taurotragus oryx","ti"],
  OryxGazella:["Oryx gazelle","Oryx gazella","ti"],
  TragelaphusStrepsiceros:["Grand koudou","Tragelaphus strepsiceros","ti"],
  AntidorcasMarsupialis:["Springbok","Antidorcas marsupialis","ti"],
  SusScrofa:["Sanglier","Sus scrofa","tr ma li"],
  SusScrofaFeral:["Cochon féral","Sus scrofa (féral)","ma"],
  PhacochoerusAfricanus:["Phacochère commun","Phacochoerus africanus","ti"],
  UrsusAmericanus:["Ours noir","Ursus americanus","np au"],
  UrsusArctos:["Ours brun","Ursus arctos","tr li"],
  UrsusArctosMiddendorffi:["Ours Kodiak","Ursus arctos middendorffi","au el"],
  CanisLupus:["Loup gris","Canis lupus","np tr au li el"],
  CanisAureus:["Chacal doré","Canis aureus","tr"],
  VulpesVulpes:["Renard roux","Vulpes vulpes","np tr au li el"],
  VulpesLagopus:["Renard polaire","Vulpes lagopus","li"],
  CrocutaCrocuta:["Hyène tachetée","Crocuta crocuta","ti"],
  PumaConcolorCouguar:["Cougar d'Amérique du Nord","Puma concolor couguar","np au el"],
  PantheraLeo:["Lion","Panthera leo","ti"],
  LynxLynx:["Lynx boréal","Lynx lynx","li"],
  TaxideaTaxus:["Blaireau d'Amérique","Taxidea taxus","np"],
  MelesMeles:["Blaireau européen","Meles meles","tr li"],
  MellivoraCapensis:["Ratel","Mellivora capensis","ti"],
  GuloGulo:["Glouton","Gulo gulo","li"],
  LepusAmericanus:["Lièvre d'Amérique","Lepus americanus","np au el"],
  LepusEuropaeus:["Lièvre d'Europe","Lepus europaeus","tr ma li"],
  OryctolagusCuniculus:["Lapin de garenne","Oryctolagus cuniculus","ma li"],
  AnasPlatyrhynchos:["Canard colvert","Anas platyrhynchos","np tr au ma li el"],
  AythyaAffinis:["Petit fuligule","Aythya affinis","np au el"],
  MelanittaPerspicillata:["Macreuse à front blanc","Melanitta perspicillata","au el"],
  AnserRossii:["Oie de Ross","Anser rossii","np"],
  AnserAnser:["Oie cendrée","Anser anser","tr ma li"],
  AlopochenAegyptiaca:["Ouette d'Égypte","Alopochen aegyptiaca","ti"],
  PhasianusColchicus:["Faisan de Colchide","Phasianus colchicus","np tr ma li el"],
  MeleagrisGallopavoSilvestris:["Dindon sauvage","Meleagris gallopavo","np ma el"],
  NumidaMeleagris:["Pintade de Numidie","Numida meleagris","ti ma"]
};
/* Cartes du jeu : nom, DLC ?, morceau du code de carte dans la sauvegarde */
const REGIONS = {np:["Vallée des Nez-Percés",0,/idaho/i], tr:["Transylvanie",0,/transylv/i], au:["Aurora Shores",1,/alaska/i],
  ti:["Tikamoon Plains",1,/africa/i], ma:["Matariki Park",1,/zealand/i], li:["Lintukoto Reserve",1,/finland/i], el:["Elkcrest Island",1,/kodiak|elkcrest/i]};
const regionOf = m => Object.keys(REGIONS).find(k=>REGIONS[k][2].test(m||"")) || "";
const mapName = m => { const g=regionOf(m); return g ? REGIONS[g][0] : (m==="None" ? "" : m||""); };
const regionsOf = k => ((SPECIES[k]||[])[2]||"").split(" ").filter(Boolean);
/* DLC = absente des deux cartes du jeu de base */
const isDlc = k => { const g=regionsOf(k); return g.length>0 && g.every(x=>REGIONS[x][1]); };
const dlcTag = k => isDlc(k) ? `<span class="dlc" title="Il faut un DLC : ${regionsOf(k).map(x=>REGIONS[x][0]).join(" ou ")}">DLC</span>` : "";
const GAME_SPECIES = Object.keys(SPECIES);
/* Rangement : jeu de base, puis chaque DLC (une espèce présente dans plusieurs DLC est rangée dans le premier) */
const GROUPS = [["base","Jeu de base",""],["au","Aurora Shores","aussi dans Elkcrest Island, un DLC gratuit"],["ti","Tikamoon Plains",""],["ma","Matariki Park",""],["li","Lintukoto Reserve",""],["","Autres",""]];
const groupOf = k => { const g=regionsOf(k); return !g.length ? "" : isDlc(k) ? g[0] : "base"; };
const grouped = (keys, html) => GROUPS.map(([g,name,sub])=>{ const l=keys.filter(k=>groupOf(k)===g); return l.length ?
  `<div class="grp"><h3>${esc(name)}</h3>${g&&g!=="base"?`<span class="dlc">DLC</span>`:""}<span class="note">${l.filter(k=>bySp[k]).length} / ${l.length} chassées${sub?" · "+sub:""}</span></div>`+l.map(html).join("") : ""; }).join("");
/* Ramène le code lu dans la sauvegarde à une espèce de la liste (code exact, puis nom latin et carte du jeu) */
const canonCache = {};
function canonSpecies(code, map){
  const g = regionOf(map), id = code+"|"+g;
  if(id in canonCache) return canonCache[id];
  const n = code.toLowerCase(), words = k => SPECIES[k][1].toLowerCase().split(" ").filter(w=>/^[a-z]+$/.test(w));
  const here = l => { const h = l.filter(k=>regionsOf(k).includes(g)); return h.length ? h : l; };
  const common = k => { const c=k.toLowerCase(); let i=0; while(i<c.length && c[i]===n[i]) i++; return i; };
  let res = code;
  if(SPECIES[code]){
    /* même code pour deux sous-espèces : la carte du jeu tranche (ex. ours brun / ours Kodiak) */
    if(g && !regionsOf(code).includes(g)) res = GAME_SPECIES.find(k=>k!==code && k.startsWith(code) && regionsOf(k).includes(g)) || code;
  } else {
    let l = GAME_SPECIES.filter(k=>{ const w=words(k); return n.startsWith(w[0]) && n.includes(w[1]); });      /* genre + espèce */
    if(!l.length) l = GAME_SPECIES.filter(k=>words(k)[1].length>4 && n.endsWith(words(k)[1]));                 /* genre renommé */
    if(!l.length){ l = here(GAME_SPECIES.filter(k=>n.startsWith(words(k)[0]))); if(l.length>1) l = []; }        /* genre seul, sans ambiguïté */
    if(!l.length) l = GAME_SPECIES.filter(k=>words(k).length>2 && n.startsWith(words(k)[0]) && n.endsWith(words(k)[2]));  /* sous-espèce */
    if(/^sus.*(feral|domes|pig)/.test(n)) l = ["SusScrofaFeral"];
    if(l.length) res = here(l).sort((a,b)=>common(b)-common(a) || a.length-b.length)[0];
  }
  /* espèce absente de cette carte du jeu : l'unique cousine qui y vit (ex. élan d'Alaska noté « Alces alces ») */
  if(SPECIES[res] && g && !regionsOf(res).includes(g) && (isDlc(res) || res.startsWith("Alces"))){
    const c = GAME_SPECIES.filter(k=>words(k)[0]===words(res)[0] && regionsOf(k).includes(g)); if(c.length===1) res = c[0];
  }
  return canonCache[id] = res;
}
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
const ICONS_FALLBACK = {"AlcesAmericanus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m139.3%2020.25l-16.1%204.5c9.4%2033.5%2022.3%2051.1%2037%2060.3c14.9%209.4%2032.1%2010.2%2050.9%208.5c25-2.3%2053.2-9.6%2082%201.1c7.8%203.5%2016%207.95%2024.7%2013.85c4.6-1.4%208.6-3.2%2012.6-4.5c0%200%203.2-10.25-2-23.35c-4.5-11.5-15.7-26-44-36.2l-5.6%2015.6c17.4%206.4%2026.8%2014.3%2031.6%2021.8c.7%201.1%201.2%202.1%201.7%203.1c-3.8-2-7.7-3.8-11.5-5.2c-28.1-13-50.6-13.8-68.6-15.8c-9.6-1-17.7-2.2-24.4-7c-6.7-4.9-11.7-13.4-16-28.2l-16%204.7c5.7%2019.6%2013.3%2030.4%2022.2%2036.9c4%202.9%208.3%205%2012.9%206.5c-15.8.85-30.7.67-41.7-5.9c-12.2-7.7-21.9-22.9-29.7-50.7m89.5%203.6c-.9%2011.2%201.1%2020.3%204.4%2027.7c7.7.96%2014.4%201.1%2021.4%202.3c-5.4-6-10.2-15.2-9.2-28.8zm120.3%2013.5l-10.9%2012.5c8.2%207.2%2010.5%2015.8%2010.5%2023.1c-4.4-3.92-8.4-6.53-13.1-8.9c7.2%208.42%208.2%2023.36%208.7%2031.4l15.5%201.7s17.6-35.2-10.7-59.8m-80.7%2069.35c-17.5%202-26.8-2.6-32.4%2013.8c0%200%2018.8%2027.9%2068.9%2027.2c-2.8%2011.4-1.5%2019.8-1.5%2029.9c0%2033.6-27%2062.9-86.5%2062.9c-30.2%200-66.9%205.4-94.9%2020.5c-19.9%2010.7-35.47%2026.2-42.36%2047.7l7.81%2010.9l14.95.2v61.7l-18.24%2028.3l5.24%2082h17.3l1.5-66c8.6-5%2028.3-18%2045.1-38c22.8-26.9%2040.3-66%2019.7-114.4l15.4-6.5c16.9%2039.7%2011%2074.1-3.8%20101.8c28.3-.9%2052.6-2.7%2073.2-6.1l-4.7-56.3l16.6-1.4l15.8%20186.9h17.2l2.9-121.7c13.7-5.8%2044.9-27.1%2059.5-101.1c1.8-9%202.8-16.6%203.3-23.1c2.3-16.5%203.6-35.1%204-56.3l-24.5-7.7h75.3l7.3-16.5c-7.1.3-15.6-3.4-15.6-3.4l1.7-8h15.8l-85.5-44.3c-9.5%203.6-19.5%208.3-26.5%2014c-5.6-4-25-16.5-52-17m95.5%20226.6c-9.7%2018.1-20.1%2031.6-29.1%2041.2l47.1%2020.8l-20.9%2047.5l15%207l33.4-64.8l-44.3-37.4c-.4-2.3-.9-6.8-1.2-14.3m-153.8%2050.8c-11.3.7-23.3%201.2-36.1%201.4c-8.7%2011.5-18.7%2022.6-29.1%2031.2l8.7%2075h17.1v-65c7.3-6%2024.9-21.3%2039.4-42.6%22/%3E%3C/svg%3E", "AnasPlatyrhynchos": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M319.398%2026.76c-9.51-.074-19.237%202.177-28.966%208.615c-75.118%2049.7-18.154%20114.97-2.026%20166.176c11.882%202.75%2026.068%203.496%2040.574%201.786c17.012-2.006%2034.346-7.262%2049.022-15.365c-6.18-11.668%203.62-29.6%209.035-38.728l83.396-8.392c12.108-7.608%2021.486-19.257%204.055-24.213l-82.885-11.448c7.013-28.32-22.403-65.608-41.035-71.92c-9.898-3.354-20.393-6.427-31.17-6.51zm29.043%2049.21c8.286%200%2015%206.716%2015%2015c0%208.285-6.714%2015-15%2015c-8.283%200-15-6.715-15-15s6.717-15%2015-15m43.038%20125.055c-18.094%2011.122-39.446%2017.72-60.388%2020.188c-14.264%201.682-28.372%201.5-41.283-.82c-77.015%2018.895-133.99%2036.876-211.24%2036.876c-24.21-3.115-31.616-11.996-50.368-20.08c16.237%2056.88%203.742%2095.626%2064.382%20131.193c105.145%2050.197%20218.445%2051.527%20320%200c21.96-11.142%2033.838-103.735%2017.986-127.114c-8.27-12.196-27.656-30.114-39.09-40.245zm-28.93%2055.27c.275%2028.072-13.338%2050.968-33.58%2067.04c-20.24%2016.074-46.96%2026.048-75.013%2030.925c-28.053%204.876-57.493%204.613-83.498-.717s-48.854-15.582-62.87-32.49l13.856-11.487c9.996%2012.058%2029.158%2021.53%2052.63%2026.342c23.47%204.81%2050.974%205.107%2076.8.617s49.922-13.804%2066.902-27.287s26.994-30.408%2026.774-52.765l17.997-.178zM176.17%20416.35l-.266%2044.437c-11.283%205.013-20.25%2012.844-27.486%2024.455h144c-14.892-14.892-33.408-29.823-64.274-31.777l.188-29.123a481%20481%200%200%201-17.986-2.06l-.204%2031.265c-5.774.325-11.17.92-16.205%201.844l.21-35.566c-6.128-1.044-12.176-2.194-17.978-3.474z%22/%3E%3C/svg%3E", "AnserAnser": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M370.019%2018.023c-2.843-.035-5.859.197-9.075.73c-81.664%2013.54-38.657%20142.295-36.095%20217.397c-84.163-16.327-168.007%20121.048-289.118%20152.787c58.086%2052.473%20206.05%2089.6%20331.739%2011.85c39.804-24.622%2045.26-92.014%2034.343-165.049c-6.703-44.845-71.755-133.176-10.269-141.266l.611-.504c12.884-10.608%2016.606-23.842%2022.522-37.699l1.699-3.976c-11.688-16.016-23.17-33.986-46.357-34.27m5.08%2019.625a9%209%200%200%201%209%209a9%209%200%200%201-9%209a9%209%200%200%201-9-9a9%209%200%200%201%209-9m52.703%2034.172c-3.28%208.167-7.411%2017.45-14.612%2026.293c21.035%207.63%2041.929%203.078%2063.079-.863c-15.515-9.272-32.003-18.195-48.467-25.43m-89.608%20181.053c19.109%2025.924%2021.374%2053.965%2011.637%2078.183s-30.345%2044.797-55.67%2060.49c-50.65%2031.389-121.288%2044.45-170.553%2017.11l8.735-15.738c40.364%2022.4%20106.342%2011.833%20152.338-16.67c22.997-14.252%2040.72-32.684%2048.449-51.906s6.596-39.053-9.426-60.79zM273.28%20456.322a333%20333%200%200%201-19.095%203.232l-3.508%2016.426h-13.084l3.508-14.842a400%20400%200%200%201-18.852%201.506l-7.408%2031.336h95.79v-18h-41.548z%22/%3E%3C/svg%3E", "AnserRossii": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M43.9%20465H458v-20H43.9zm79.4-39h123.9l3.6-9l-43.3-15L94%20410c8.9%206%2018.9%2011%2029.3%2016m148.4%200h82.8c35.2-27%2045.8-70%2040.7-105l-26.6-182L473%20129l-1-25l-54-1l-13-38c-28.1-27-128.6-30-107.8%2076c22.1%20113-2.2%20136-2.2%20136l21.6%2012s22.9-26%20.2-152c-10.3-58%2025.7-84%2077-56l9.9%2035l-26.1%203l-16.3-17l13.7-5s-26.6-19-49.1-5l27.8%2051l18.4%20148s-12.2%2057-135.3%2094c-15.2%205%2052.7%2011%2052.7%2011zm210.3%200v-14h-88c-3%205-6.2%2010-9.5%2014zM312.3%20308l-65.1-24L39.9%20386h41.6c29.6-1%2091.8-5%20147.2-24c33.6-12%2065.1-29%2083.6-54%22/%3E%3C/svg%3E", "CervusCanadensis": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m139.3%2020.25l-16.1%204.5c9.4%2033.5%2022.3%2051.1%2037%2060.3c14.9%209.4%2032.1%2010.2%2050.9%208.5c25-2.3%2053.2-9.6%2082%201.1c7.8%203.5%2016%207.95%2024.7%2013.85c4.6-1.4%208.6-3.2%2012.6-4.5c0%200%203.2-10.25-2-23.35c-4.5-11.5-15.7-26-44-36.2l-5.6%2015.6c17.4%206.4%2026.8%2014.3%2031.6%2021.8c.7%201.1%201.2%202.1%201.7%203.1c-3.8-2-7.7-3.8-11.5-5.2c-28.1-13-50.6-13.8-68.6-15.8c-9.6-1-17.7-2.2-24.4-7c-6.7-4.9-11.7-13.4-16-28.2l-16%204.7c5.7%2019.6%2013.3%2030.4%2022.2%2036.9c4%202.9%208.3%205%2012.9%206.5c-15.8.85-30.7.67-41.7-5.9c-12.2-7.7-21.9-22.9-29.7-50.7m89.5%203.6c-.9%2011.2%201.1%2020.3%204.4%2027.7c7.7.96%2014.4%201.1%2021.4%202.3c-5.4-6-10.2-15.2-9.2-28.8zm120.3%2013.5l-10.9%2012.5c8.2%207.2%2010.5%2015.8%2010.5%2023.1c-4.4-3.92-8.4-6.53-13.1-8.9c7.2%208.42%208.2%2023.36%208.7%2031.4l15.5%201.7s17.6-35.2-10.7-59.8m-80.7%2069.35c-17.5%202-26.8-2.6-32.4%2013.8c0%200%2018.8%2027.9%2068.9%2027.2c-2.8%2011.4-1.5%2019.8-1.5%2029.9c0%2033.6-27%2062.9-86.5%2062.9c-30.2%200-66.9%205.4-94.9%2020.5c-19.9%2010.7-35.47%2026.2-42.36%2047.7l7.81%2010.9l14.95.2v61.7l-18.24%2028.3l5.24%2082h17.3l1.5-66c8.6-5%2028.3-18%2045.1-38c22.8-26.9%2040.3-66%2019.7-114.4l15.4-6.5c16.9%2039.7%2011%2074.1-3.8%20101.8c28.3-.9%2052.6-2.7%2073.2-6.1l-4.7-56.3l16.6-1.4l15.8%20186.9h17.2l2.9-121.7c13.7-5.8%2044.9-27.1%2059.5-101.1c1.8-9%202.8-16.6%203.3-23.1c2.3-16.5%203.6-35.1%204-56.3l-24.5-7.7h75.3l7.3-16.5c-7.1.3-15.6-3.4-15.6-3.4l1.7-8h15.8l-85.5-44.3c-9.5%203.6-19.5%208.3-26.5%2014c-5.6-4-25-16.5-52-17m95.5%20226.6c-9.7%2018.1-20.1%2031.6-29.1%2041.2l47.1%2020.8l-20.9%2047.5l15%207l33.4-64.8l-44.3-37.4c-.4-2.3-.9-6.8-1.2-14.3m-153.8%2050.8c-11.3.7-23.3%201.2-36.1%201.4c-8.7%2011.5-18.7%2022.6-29.1%2031.2l8.7%2075h17.1v-65c7.3-6%2024.9-21.3%2039.4-42.6%22/%3E%3C/svg%3E", "LepusAmericanus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M242.29%2027.29c-4.165%200-4.79.695-5.593%203.058s-.714%208.368%204.065%2017.097c8.758%2016%2032.356%2039.726%2078.675%2064.582c7.15-7.48%2015.604-12.92%2024.57-16.713c-25.48-14.076-44.05-29.58-58.892-42.158c-18.93-16.04-31.326-25.867-42.826-25.867zm-66.274%2054.66c-3.815.007-4.68.864-5.07%201.355c-.39.49-1%201.882-.485%205.125c1.03%206.484%207.16%2018.015%2018%2028.943c21.683%2021.855%2060.793%2042.287%20109.542%2034.72c2.13-.33%204.725-.616%207.846%201.194c3.12%201.81%204.73%205.96%204.77%208.36c.076%204.807-1.495%206.874-2.722%209.546c-2.452%205.345-4.35%2011.657-4.375%2011.47v.003c1.98%2015%2014.374%2026.28%2032.396%2034.63c18.023%208.353%2040.75%2013.004%2058.875%2014.737c12.552%201.2%2027.23.995%2040.9-1.388c-1.555-2.715-2.676-5.576-3.31-8.516c-1.763-8.156.105-16.39%204.093-23.327c6.392-11.12%2018.112-19.685%2032.36-22.83c-4.64-7.837-10.434-16.323-17.024-24.592c-19.92-24.992-47.433-46.955-67.978-47.384c-20.465-.427-44.107%206.055-57.367%2024.242c-2.24%203.07-5.56%204.144-8.018%204.46c-2.457.318-4.623.1-6.92-.284c-4.592-.766-9.7-2.373-15.613-4.527c-11.825-4.308-26.625-10.89-42.127-17.774c-15.502-6.883-31.668-14.06-45.744-19.44s-26.546-8.735-32.027-8.724zm224.422%2061.915a16%2016%200%200%201%2015.533%2015.994a16%2016%200%200%201-32%200a16%2016%200%200%201%2016.467-15.995zM39.79%20190.777c-.804.006-2.017.25-4.017%201.24h-.002c-4.252%202.103-7.437%207.213-8.883%2016.325c-1.447%209.11-.696%2021.27%201.888%2033.53c2.585%2012.263%206.954%2024.683%2012.116%2034.634c3.023%205.827%206.386%2010.568%209.53%2014.133c4.966-17.297%2013.943-33.833%2027.697-48.44a42.8%2042.8%200%200%201-8.365-7.046c-7.05-7.717-11.604-16.873-15.648-24.877s-7.82-14.854-10.64-17.605c-1.408-1.376-2.22-1.714-2.99-1.84a4%204%200%200%200-.683-.055zm437.63%202.06c-11.655%201.13-21.29%207.89-25.342%2014.936c-2.183%203.797-2.794%207.368-2.105%2010.555c.51%202.36%201.71%204.797%204.408%207.29c11.853-4.564%2021.157-11.42%2026.145-20.938c-.286.42.182-1.32-.504-4.184c-.494-2.07-1.397-4.71-2.6-7.66zm-198.496%207.724a568%20568%200%200%200-7.3.034c-71.537.806-120.588%2013.47-152.624%2032.187c-36.613%2021.393-51.716%2050.092-54.844%2081.44c-3.128%2031.346%206.6%2065.513%2022%2094.56c14.84%2027.988%2035.094%2051.027%2051.97%2062.22H312.19c-.134-1.91-.67-3.555-1.502-5.188c-1.637-3.21-4.918-6.56-10.032-9.687c-10.228-6.256-27.12-11.045-44.812-14.438c-17.693-3.392-36.175-5.596-50.625-8c-7.227-1.2-13.393-2.377-18.532-4.125c-2.57-.873-4.92-1.813-7.313-3.593c-2.392-1.782-5.313-5.385-5.313-9.97c0-2.61%201.27-4.982%202.375-6.22c1.107-1.236%202.03-1.74%202.75-2.124c1.442-.765%202.283-.952%203.125-1.156c1.686-.408%203.238-.605%205.125-.813c3.776-.414%208.714-.75%2014.72-1.187c12.01-.875%2028.107-2.106%2044.968-4.688c33.722-5.162%2069.382-16.778%2081.156-36.437c6.403-10.69%205.69-20.67-.56-31.156c-6.253-10.487-18.818-20.728-35.72-27.376c-33.803-13.297-84.07-12.464-132.72%2022.47l-10.5-14.627c33.327-23.93%2067.99-33.66%2099-33.78c18.608-.072%2035.892%203.33%2050.782%209.187c19.854%207.81%2035.666%2019.93%2044.594%2034.906c8.93%2014.976%2010.196%2033.537.563%2049.625c-17.64%2029.45-58.476%2039.55-93.876%2044.97c-5.897.902-11.315%201.47-16.844%202.092c8.423%201.25%2017.318%202.606%2026.22%204.313c18.544%203.556%2036.893%208.25%2050.842%2016.78c6.975%204.267%2012.99%209.656%2016.657%2016.845c2.058%204.04%203.204%208.593%203.37%2013.375h130.66c2.072-1.76%203.435-3.254%203.844-4.063c.538-1.064.46-1.178.25-2.062c-.423-1.77-3.667-6.165-7.78-11.125c-2.527-3.044-11.017-7.917-21.658-10.594c-10.64-2.677-23.344-3.65-34.25-2.22l-2.344.283l-2.218-.876c-6.667-2.715-11.864-9.652-12.25-16.313s1.89-12.352%204.72-18.467c5.655-12.23%2014.802-26.366%2022.186-42.72c7.384-16.352%2012.907-34.52%2011.72-53.843c-1.153-18.73-8.467-38.93-27.84-60.88c-.622-.052-1.248-.1-1.86-.16h-.002c-19.505-1.864-43.524-6.62-64.08-16.146c-15.233-7.06-29.065-17.167-36.415-31.074c-4.692-.1-9.332-.172-13.85-.18z%22/%3E%3C/svg%3E", "MeleagrisGallopavoSilvestris": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M419.1%2021.18c-5.5%2013.76-17.6%2026.38-26.6%2030.87l-29.9-13.97c-5.5%2014.92-3.3%2024.37%203.5%2032.96c-9.4%204.87-20.5%205.17-32.7%202.27c-1.5%2015.76%2010.9%2029.39%2026.2%2029.39c6-7.82%2015.2-16.68%2027.2-22.75c14.7-7.42%2034.5-9.25%2053.6%202.76c24.1-1.56%2031.4-27.47%2031.4-44.17c-20.3%208.09-25.9%2015.21-46.3%2017.73c10.5-10.22%202.7-26.56-6.4-35.09M68.76%2089.2c26.79%2016.4%2052.74%2027.7%2058.64%2050.1c-35.13-11.3-66.12%207.7-87.19%2041c27.57-9.3%2045.01-15.7%2074.59-12.9c-26.81%2011.7-54.33%2025.1-52.48%2047.1c19.05-11%2023.5-17.7%2052.68-17.6c-28.21%2016.9-43.69%2028.1-37.58%2066.5c9.55-16.1%2033.08-31.6%2050.28-34.4c-24.8%2030-29.27%2048.6-18.8%2078.9c8.9-13.6%2018-37.1%2036.1-47.2c-9.2%2020-5.5%2049.6%203.2%2063.6c9.4-17.4%2016.4-35.8%2035-50.2c20.4%2033.1%2035.7%2067.3%2085.7%2094.6c7.8%208.4%2012.4%2018.4%2013.2%2032.4H337l17.5-32.2c52.1-20%2081.4-51.1%2096.5-87.5c-8.3-4.5-13.4-12.4-16.9-19.9c-13.3%2013.2-20.8%2025.8-29.7%2041.4c-8.7-12.5-15.5-27.6-17.1-41.3c-11.7%209.7-18.7%2019.6-27.4%2031.7c-6.7-14.4-12.2-31.2-12.4-44.9c-19%206.5-24.4%2014.7-37%2029.2c-6.3-21.3-12.7-47.2-6.6-62.6c-75.9%203.8-67-92.4-98.4-118.06c.6%2014.46-8.2%2040.16-13.1%2042.06c-20-46.54-89-49.79-123.64-49.8m343.04%201.27c-6.2%200-11.8%201.88-17.4%204.65c-11.3%206.58-20.6%2015.78-27.2%2026.88c-1.8%2014.9.6%2029.7.1%2044.5c-.6%2020.5-16.8%2042-34.9%2045.4c-2.1.3-4.1.7-6.1%201c-10.8%208-8.2%2019.6-5.7%2029.9c15.3-10.2%2029.4-12.4%2046.3-15.2c-2.1%2010.3-2.8%2021.7-1.2%2031.1c12.7-12.8%2024-20.4%2038.4-30.8c-.7%2013.4-1.2%2028.7%201.8%2040.3c11.2-15%2020.9-23.3%2035.1-33.5c4.4%209.1%2010%2025.8%2015.8%2030.5c2.6-8.5%204.4-17.3%205.8-26.2c1.9-13.9-3.9-27-10.4-40.3c-12.9-.4-25.6-7.6-35.1-17.8c-12.2-12.9-19.3-33.1-10.2-52.5l2.3-5c10.9.3%2022.8.7%2032.1%203.5c12.5%201.7%2024.4%2012%2029.3%2010.2c-3.2-13.1-12.5-34.6-34.6-31.1c1.1-10.04-17.3-15.29-24.2-15.53m-1.7%207.12c4.1%200%207.4%203.21%207.4%207.21s-3.3%207.2-7.4%207.2s-7.5-3.2-7.5-7.2s3.4-7.26%207.5-7.21m10.4%2043.31c-2.7%2010.5%201.5%2020.5%208.9%2028.4c6.6%207%2015.5%2011.1%2022.5%2012.1c-.2-16.6-1.9-26.9-5.5-31.9c-6.7-7.6-17.2-8.1-25.9-8.6M286.1%20418.2l3.3%2018.4c-10.3%202.4-21.2%203.7-35.9%201.8l-2.2%2016.8c13.1%201.8%2024.2%201.2%2034.1-.4l-18.6%2018.5l.9%2017.2l27.5-21.7l3.6%2022l16.8-2.9l-5.7-34.7l13.6-.8l8.5%2037.2l16.6-3.7l-3.7-16.1c18%208.6%2036.4%2010.4%2051.8%2012.7l-15.1-17.9c-20.3-3.1-23.1-3.9-41-17.3l-5.5-29.1h-17.2l3.2%2017.3l-14.4.8l-3.3-18.1z%22/%3E%3C/svg%3E", "OdocoileusVirginianus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m139.3%2020.25l-16.1%204.5c9.4%2033.5%2022.3%2051.1%2037%2060.3c14.9%209.4%2032.1%2010.2%2050.9%208.5c25-2.3%2053.2-9.6%2082%201.1c7.8%203.5%2016%207.95%2024.7%2013.85c4.6-1.4%208.6-3.2%2012.6-4.5c0%200%203.2-10.25-2-23.35c-4.5-11.5-15.7-26-44-36.2l-5.6%2015.6c17.4%206.4%2026.8%2014.3%2031.6%2021.8c.7%201.1%201.2%202.1%201.7%203.1c-3.8-2-7.7-3.8-11.5-5.2c-28.1-13-50.6-13.8-68.6-15.8c-9.6-1-17.7-2.2-24.4-7c-6.7-4.9-11.7-13.4-16-28.2l-16%204.7c5.7%2019.6%2013.3%2030.4%2022.2%2036.9c4%202.9%208.3%205%2012.9%206.5c-15.8.85-30.7.67-41.7-5.9c-12.2-7.7-21.9-22.9-29.7-50.7m89.5%203.6c-.9%2011.2%201.1%2020.3%204.4%2027.7c7.7.96%2014.4%201.1%2021.4%202.3c-5.4-6-10.2-15.2-9.2-28.8zm120.3%2013.5l-10.9%2012.5c8.2%207.2%2010.5%2015.8%2010.5%2023.1c-4.4-3.92-8.4-6.53-13.1-8.9c7.2%208.42%208.2%2023.36%208.7%2031.4l15.5%201.7s17.6-35.2-10.7-59.8m-80.7%2069.35c-17.5%202-26.8-2.6-32.4%2013.8c0%200%2018.8%2027.9%2068.9%2027.2c-2.8%2011.4-1.5%2019.8-1.5%2029.9c0%2033.6-27%2062.9-86.5%2062.9c-30.2%200-66.9%205.4-94.9%2020.5c-19.9%2010.7-35.47%2026.2-42.36%2047.7l7.81%2010.9l14.95.2v61.7l-18.24%2028.3l5.24%2082h17.3l1.5-66c8.6-5%2028.3-18%2045.1-38c22.8-26.9%2040.3-66%2019.7-114.4l15.4-6.5c16.9%2039.7%2011%2074.1-3.8%20101.8c28.3-.9%2052.6-2.7%2073.2-6.1l-4.7-56.3l16.6-1.4l15.8%20186.9h17.2l2.9-121.7c13.7-5.8%2044.9-27.1%2059.5-101.1c1.8-9%202.8-16.6%203.3-23.1c2.3-16.5%203.6-35.1%204-56.3l-24.5-7.7h75.3l7.3-16.5c-7.1.3-15.6-3.4-15.6-3.4l1.7-8h15.8l-85.5-44.3c-9.5%203.6-19.5%208.3-26.5%2014c-5.6-4-25-16.5-52-17m95.5%20226.6c-9.7%2018.1-20.1%2031.6-29.1%2041.2l47.1%2020.8l-20.9%2047.5l15%207l33.4-64.8l-44.3-37.4c-.4-2.3-.9-6.8-1.2-14.3m-153.8%2050.8c-11.3.7-23.3%201.2-36.1%201.4c-8.7%2011.5-18.7%2022.6-29.1%2031.2l8.7%2075h17.1v-65c7.3-6%2024.9-21.3%2039.4-42.6%22/%3E%3C/svg%3E", "OreamnosAmericanus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m273%20459l7.79-20l6.21%2020l5.79-23.33l-4.25-48c-7.76%207.94-17.54%2017.85-29.74%2030.27zm38.5-380.86a115%20115%200%200%200-21.13-19.6c-17.315-11.88-35.418-18.913-55.08-22.14c-18.751-3.067-37.99-2.743-56.33.12A204%20204%200%200%200%20133%2049.42a184%20184%200%200%200-29.62%2015.36c-12.304%208.597-10.431%206.828.95%201.82a179.6%20179.6%200%200%201%2030.9-10c50.427-4.832%2098.41-7.579%20134.17%2027.17a80%2080%200%200%201%2012.28%2016c4.714%208.06%207.805%2016.877%209.66%2025.59l45.69%202.84c-5.032-17.752-15.256-37.574-25.53-50.06m50.05%2026.63c-8.531-13.217-18.495-25.428-29.66-34.88a78.2%2078.2%200%200%200-15.79-10.38c2.67%202.68%205.22%205.45%207.61%208.32a138%20138%200%200%201%209.13%2012.11l.1.14l.09.14c9.772%2015.14%2017.164%2033.862%2020.78%2049.15l22.19%201.3a254%20254%200%200%200-14.43-25.91zm29.89%2043l70%20179.4l-11.82%2028.37l-65.77-37.94l-8%2013.86l67.56%2039l-4.327%205.754L394.12%20372l-65.33-31.47a42.4%2042.4%200%200%200-9.29-1.43c-5.71%200-9.52%202.06-12.71%206.62c-2.53%203.61-78.5%2080.52-147.64%20150.28H16V243.73l92.85%203.85l96.61-33.26l10.13-11a214.7%20214.7%200%200%201%2038%2024.27a18.57%2018.57%200%200%200%2011.61%203.93c13.792-1.574%2022.025-9.12%2032.83-17.83c-3.267-21.244-6.724-43.71-9.56-62.1q-9.694-3.232-19.39-6.46l4.39-4.78zm-37.25%2065.02c-4.024-14.705-20.114-19.427-30.58-18.14c-3.073.432-6.167%201.427-8.77%202.68c.868%203.09%202.17%207.87%203.79%2010.35c6.527%209.211%2017.348%2013.898%2027.64%2012.51c3.967-.672%208.94-3.676%207.92-7.4m61.63%20105.47l19%2020l11.6-11l-19-20zM475%20172.99s-40.54-27.8-57-1.2l11.25%2028.83zM294%20382.05l13.4%2022.28l-.4-35.64c-3.29%203.45-7.53%207.82-12.95%2013.36zm-30.6-167c5.858%201.872%2017.61-6.048%2017.33-8.01l-6.67-43.33l-28-9.31c-17.65-2.861-58.224-4.989-67.27%209.28c39.596%2039.732%2039.526%2016.87%2084.61%2051.37m127.08%20172.89c-15.313-7.704-30.838-14.996-46.28-22.44c5.153%2029.387%2010.895%2058.672%2015.75%2088.11l25.26%2037.33l-2.6-34L400%20469.61v-28.67l10.19-41.95l6.67-11.05z%22/%3E%3C/svg%3E", "OvisCanadensis": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M392.8%20107.5c9.3%205.3%2025.8%209.3%2040%209.2c7.7-.1%2014.6-1.2%2019.5-3.2c5-1.8%206.9-4.9%208.9-8.8c-9.2-6.08-22.1-12.27-31.8-12.87c-14.9.53-28.8%208.13-36.6%2015.67m-253%2020.2c-1.7%205.5-7.9%208.1-13%205.4c-26.5-14.5-50.46-6.9-67.71%208.7c-35.93%2032.6-45.13%2087.3-32.47%20145.7c7.31%2033.6%2018.99%2053%2041.29%2062.8c0%20.1.1.1.15.1c2.22%201%204.21%201.9%206.09%202.8l4.61-22c1.02-4.9%205.8-8%2010.66-7s7.98%205.8%206.96%2010.7l-23.5%20112c4.79%207.2%2016.4%201.2%2021.3-1.2l38.12-106.5c10.8-9.4%2021.2-19%2028.7-29.2c6.6-9.1%2010.4-18.4%2010.6-23.5c.2-5%204.4-8.9%209.4-8.7s9%204.6%208.6%209.6c-.6%2011.2-6.2%2022.4-14%2033.2c-7.3%2010-16.7%2019.6-27.2%2027.2l-3.3%208.9c6.9%208.7%2013.4%2013.8%2019.6%2016.8c8.8%204.1%2017.7%204.6%2028.5%203.3c16.4-1.9%2034.6-12.9%2043.5-37.2c2.8-7.7%2013.6-8%2016.8-.5c7.7%2021.2%2036.1%2032.6%2055.1%2024l-3.9-23.3c-.8-4.9%202.5-9.6%207.4-10.4c4.9-.9%209.6%202.5%2010.4%207.4l17.6%20105.9c9.2%206.3%2014.5%202.4%2019.9-4.4l-13.8-114.4c-.7-5.3%203.3-10%208.6-10.2c4.8-.2%208.8%203.3%209.3%208l4.3%2035.7c5.1-1.2%209.1-2.5%2012.4-5c4.3-3.2%208.5-8.7%2012.1-21.5c1.7-6%209-8.5%2014.1-4.7c13.6%208.3%2027.4-1.8%2035.6-12.2c12.9-16.5%2014.7-42.4%2013.2-69.2q-3.15.45-6.3.6c-8.8.5-17.9-.9-25.7-4.4c-12.4-7-22-18.4-28.2-28.9c-3.9-6.8-7.3-13.7-10.5-20c-5.4%209.9-11%2023.1-19.2%2025c-12.5%202.1-23.9-3.7-29.8-12.7c-5.9-8.9-7.4-20.2-4.8-31.1c2.7-11.7%209.8-38.3%2022.6-56.1c2.2-2.9%204.5-5.3%206.8-7.4c-7.5-3.1-16.2-3.8-22.9-3.8c-5.8%200-13.5%201.8-19.7%205c-6.2%203.3-10.7%207.8-12.2%2011.8c-3.2%208.5-15.5%207.5-17.3-1.3c-3.8-22.78-53.9-17.8-65.6%202c-3.8%207-14.1%205.9-16.5-1.7c-8.1-22.61-62.7-21.3-66.7%205.9m345-1.5c1.7%2016.4%203.5%2032.2%204.2%2045.6c1.8%206.5%206%2018.9%208.7%207.3c.9-4.1.8-11-.4-18.6c-.1-7.1-14.5-47.3-12.5-34.3m-112.7-2.5c-11.9%2015-19.2%2037.4-23.3%2053.7c-.6%205.8-.6%2012.6%202.3%2017.1c2.3%203.4%204.8%205.2%209.4%205c5.8-9.4%2012.1-19.8%2015.6-28.2c-1.2-7.9-2.8-19.9-3.6-31.4c-.4-5.8-.6-11.2-.4-16.2m94.4%202.4c-2.4%201.6-4.8%203.1-7.5%204.1c-7.8%203.2-16.8%204.4-26%204.5c-14.8.1-30.2-2.7-42.9-8.4c0%203.6.1%207.7.4%2012.3c.9%2012.6%203%2027.2%204%2033.5c10.5%2016.6%2019.9%2044.4%2036.8%2052.5c5.8%202%2011.9%203.1%2017.2%202.9c6-.4%2010.6-2.6%2011.5-3.7c3.5-8%205.9-15.2%207.3-22.3c2.1-10.9%203.4-23.3%203.6-31.6c.3-6.4-.6-13.3-1.1-18.7c-1.4%204.1-5.7%206.6-10%205.9s-7.5-4.4-7.5-8.8c0-5.1%204.2-9.2%209.3-9c3%200%205.8%201.7%207.4%204.3c-.9-6.1-1.4-12-2.5-17.5m-58.3%2016.5c4.9.2%208.7%204.2%208.7%209c0%205-4%209-9%209c-4.9%200-9-4-9-9s4.2-9.1%209.3-9m47.5%2048.3c3.7-.1%206.5%201.9%206.5%206.2c0%207.8-5.8%2015-12.7%2019l-1-23.1c2.5-1.4%205-2.1%207.2-2.1m-24.1%202c1.8-.1%203.9.4%205.8%201.3l3.8%2022.5c-6-3.7-15.4-3.6-16.5-16.1c-.5-5.2%202.8-7.7%206.9-7.7m-30.9%20164.2c-3.7%205.1-7.6%209.1-12.6%2012.1l16.6%2062c7.6%201.5%2015.9%201%2019.2-5.1zm-241.2%2033.7l1.5%2046.8c7.9%207.9%2012.9%204.8%2019.7-3l-3.7-39.5c-6.3-.9-12.6-2.2-17.5-4.3%22/%3E%3C/svg%3E", "SusScrofa": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m244.3%2066.3l11.5%2025.2l-36.4-13.9l3.4%2021.5l-190.66%20122l-10.27%20125.1l18.23-1.9C77.07%20386.1%2047.94%20462%2047.94%20462h32.17l30.79-63.1s-41.49-73.4-7.8-124.9c-3.69%2081%2043.7%20117.1%2043.7%20117.1l35.3-9.4l-2%2017.1l59-16.9s-66.8-57.8-36.5-128.1l15.3-9c-16.2%20119%2072%20114.5%2091.6%20217.2h26.1l-51.5-223.9l17.7%2010s13.1%2037.7%2023.3%2066.9c7%2020%2026.2%2033.2%2047.4%2032.6l29.3-.9c11.8-8.9%2016.4-18%2017-26.4c.3-5-.6-9.6-2-13.4c-7.5%2010.7-21.3%2023.5-44.5%2024.3l-.5-16.7c28.4-.9%2036.7-27.4%2036.7-27.4c.9-2.9%203.3-5%206.3-5.7c2.9-.6%206%20.5%208%202.8c0%200%2014%2016.4%2012.6%2037.2c-.5%207.7-3%2016.1-9.2%2024.5l18.9-.6l45-48c-69.5-46.6-55-96.4-43.9-146.8l-63.7-26.6c2.1%2020.1%201.9%2036.9%201.9%2036.9l-16.7-.2s.6-39.5-7.7-68.1c-2.3-7.9-5-15.2-9.1-19.7c-44.2%2033.7-31.6%2097.8-31.6%2097.8l-16.3%203.1s-7.7-41.4%209.7-78.9zm231.7%200l-55.7%2046.9l33.6%2018.6zM346.4%20209.4s9.7.2%2019.5%204.8c9.7%204.5%2019.6%2013.3%2019.8%2030.3c-53.7%204.1-39.3-35.1-39.3-35.1m10.9%20171.1l17.8%2081h28.2l-7.6-77.1z%22/%3E%3C/svg%3E", "RupicapraRupicapra": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m273%20459l7.79-20l6.21%2020l5.79-23.33l-4.25-48c-7.76%207.94-17.54%2017.85-29.74%2030.27zm38.5-380.86a115%20115%200%200%200-21.13-19.6c-17.315-11.88-35.418-18.913-55.08-22.14c-18.751-3.067-37.99-2.743-56.33.12A204%20204%200%200%200%20133%2049.42a184%20184%200%200%200-29.62%2015.36c-12.304%208.597-10.431%206.828.95%201.82a179.6%20179.6%200%200%201%2030.9-10c50.427-4.832%2098.41-7.579%20134.17%2027.17a80%2080%200%200%201%2012.28%2016c4.714%208.06%207.805%2016.877%209.66%2025.59l45.69%202.84c-5.032-17.752-15.256-37.574-25.53-50.06m50.05%2026.63c-8.531-13.217-18.495-25.428-29.66-34.88a78.2%2078.2%200%200%200-15.79-10.38c2.67%202.68%205.22%205.45%207.61%208.32a138%20138%200%200%201%209.13%2012.11l.1.14l.09.14c9.772%2015.14%2017.164%2033.862%2020.78%2049.15l22.19%201.3a254%20254%200%200%200-14.43-25.91zm29.89%2043l70%20179.4l-11.82%2028.37l-65.77-37.94l-8%2013.86l67.56%2039l-4.327%205.754L394.12%20372l-65.33-31.47a42.4%2042.4%200%200%200-9.29-1.43c-5.71%200-9.52%202.06-12.71%206.62c-2.53%203.61-78.5%2080.52-147.64%20150.28H16V243.73l92.85%203.85l96.61-33.26l10.13-11a214.7%20214.7%200%200%201%2038%2024.27a18.57%2018.57%200%200%200%2011.61%203.93c13.792-1.574%2022.025-9.12%2032.83-17.83c-3.267-21.244-6.724-43.71-9.56-62.1q-9.694-3.232-19.39-6.46l4.39-4.78zm-37.25%2065.02c-4.024-14.705-20.114-19.427-30.58-18.14c-3.073.432-6.167%201.427-8.77%202.68c.868%203.09%202.17%207.87%203.79%2010.35c6.527%209.211%2017.348%2013.898%2027.64%2012.51c3.967-.672%208.94-3.676%207.92-7.4m61.63%20105.47l19%2020l11.6-11l-19-20zM475%20172.99s-40.54-27.8-57-1.2l11.25%2028.83zM294%20382.05l13.4%2022.28l-.4-35.64c-3.29%203.45-7.53%207.82-12.95%2013.36zm-30.6-167c5.858%201.872%2017.61-6.048%2017.33-8.01l-6.67-43.33l-28-9.31c-17.65-2.861-58.224-4.989-67.27%209.28c39.596%2039.732%2039.526%2016.87%2084.61%2051.37m127.08%20172.89c-15.313-7.704-30.838-14.996-46.28-22.44c5.153%2029.387%2010.895%2058.672%2015.75%2088.11l25.26%2037.33l-2.6-34L400%20469.61v-28.67l10.19-41.95l6.67-11.05z%22/%3E%3C/svg%3E", "BisonBisonAthabascae": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M299.8%2098.69c-1.3%200-2.6%200-3.9.1c-51.6%202.71-102.1%2060.91-146.9%2067.51c-58.69%208.6-93.42%205.5-98.58%2058.5c-1.56%2015.5-8.47%2022.6-13.19%2038.4c-6.73%205.6-16.83%2010-17.24%2018.7c-.48%2010.2-1.49%2020.8%206%2030l14.62-9.8c-.81-23.3%205.37-32.6%2014.62-53.5c3.35%2030.2-4.28%2057-12.3%2088.7c3.49%2025.8%209.16%2052.2%2020.61%2076h35.98c-21-23.1-33.71-50-22.11-76c8.76-1.2%2021.3-3.5%2028.89-10.6c13.6%2033%2017.7%2057%2040.1%2086.6h40.5c-20.4-25.8-50.8-36.2-43.5-91.1c30.4.6%2043%206.8%2088.1-5.9l-2.8%2035.6c6.8%2023.8%2024.3%2041.7%2038.4%2061.4h38.6c-17.1-19.6-45.1-30.2-40.5-69.2l8.7-24.5c21.8%2032.6%2041.8%2065.8%2077.9%2093.7h36c-22.2-23.5-63.8-48.7-63-93.7c22.7%204.5%2029.8%209.8%2041%206c8.9%2023.8%2019.1%2044.8%2037%2056.6c21-23.5%2025.5-35.7%2026.2-66.7l22.5%2014.2c6.3%204.6%2019.9-5.4%2018.8-12.7l-3.8-31.5c5.7-11.9%2012.9-23.4%2025.5-33.4c2.6-26.5-10-51.1-25.1-76.1c-5.4-9-32.2-6.8-49.9-12c-46.6-26.7-76.9-64.97-117.2-65.31m73.4%2035.61l7.5%2014.5c11.1%2021.5%2016.9%2031.6%2046.6%2045.2c5.8%203.4%2011.1%208.6%2013.1%2014c2%205.7%201.8%2011.5.4%2016.8c-2.8%2011.1-15.8%2022.6-25.3%2019.7c-32.8-11-51.6-25-58.9-42.8s-1.6-36.5%208.3-53.4zm.2%2038.1c-2.7%208.3-2.9%2015.7-.2%2022.4c4.3%2010.4%2017.2%2021.9%2046.2%2032c4.1-6%207.2-13.2.4-16.4c-18.9-10-36.1-22.5-46.4-38m83.6%2066.8c-3%209-.6%2016.6%204.9%2023.6c-7.7-1.5-18.1.4-20.2-7.9c-1.5-5.9%207.1-10.8%2015.3-15.7%22/%3E%3C/svg%3E", "SyncerusCaffer": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M167.3%2016.62c-24.7%204.14-49.6%207.41-73.41%2015.75c-1.48.01-2.96.04-4.47.08c-6.38.17-13.01.6-19.89%201.26c-11.69-7-32.19-7.85-48.58-11.57c10.1%204.13%2018.87%208.92%2026.06%2014.5c-9.3%201.5-19%203.38-29.13%205.67V411.6c23.41%2026.6%2030.14%2051.7%2032.2%2081.2l52.32-.3c13.4-28%2031.1-47.6%2052.4-61.8c10.8%2011.4%203.8%2028.6%203.2%2042.6c12-20%2023.9-40%2029.2-59.6c8.5-3.4%2017.3-6.5%2026.5-9.3c-.7%2014.2-15.3%2029.1-17.5%2042.4c20-12.4%2037.6-32%2045.1-50.2c13.8-3.5%2028.4-6.9%2043.8-10.7l.1-.1h.2c17.4-3.6%2032.8-1%2046.2%205.2c6.3%2014.8%2021.9%2043.4%2024%2042.8c-2.9-10-4.6-20.5-5.7-31.1c4.2%203.3%208.1%207.1%2011.7%2011c2.1%202.3%204.2%204.7%206.2%207.1c.6%2017.3%204.2%2034.7%2013%2049.3c.7-10.2-1.1-20.2.9-30.5c9.4%2013.7%2017.6%2027.9%2025.7%2039.9c1.6%202.3%202.2%202%203.7%201.5c1.5-.4%202.9-1.9%203.1-3.1c1.5-8.2%201.7-24.9%204.4-40.4c1.3-7.7%203.2-15.4%206.9-22.1c.5-.9%201-1.8%201.6-2.6c-7.1-13.2-11.5-25.2-13.3-36.2c-2-13-.1-25.1%206.2-34.5c10.9-16.6%2032.2-23.3%2059.4-23.3h2c-4.8-31.5-6.7-64.2-11.4-96.3c7.3%209.6%2016.7%2017.3%2028.8%2020.4c-7.3-5.3-26.5-39.5-36.1-59.2c-3.4-13.8-7.8-27.5-13.7-40.7c-.7-.4-1.9-1.2-4.2-2.2c-3.3-1.4-8-3.1-13.7-4.6c-11.3-3.1-26.3-5.8-42.4-7.3c-28-2.4-59.4-.6-80.9%208.7c9.4%2017.8%2023.9%2030.2%2050.2%2034.4l9%201.4l-1.5%209c-1.6%209.2-3.7%2022.9-8.4%2034.6c-2.4%205.9-5.3%2011.5-10.2%2015.9c-4.9%204.3-12.7%206.7-20%204.7c-26.7-7.3-45.5-24.7-57.8-46.6c-2.8%2019.8-4.9%2042.3-5%2064.2c-.1%2034.4%205.2%2067%2017.8%2084.6l-14.6%2010.4c-16.9-23.6-21.4-59-21.2-95c.1-35%205-70.5%2010.3-96.4c-.9-3.4-1.7-7-2.4-10.5c-3-15.4-4.1-31.5-3.5-47.2C230%2080.56%20208.6%2062.92%20183%2050.72c-2.7-1.3-5.5-2.54-8.3-3.72c13.9-2.29%2028.4-3.82%2043.6-4.5c-29.2-5.85-55.2-6.91-80.3-6.45c-2.4-.46-4.8-.86-7.3-1.24c10.7-6.86%2024.5-12.01%2036.6-18.19M271.6%2073.9c-4%2022.71-4.4%2048%200%2070.9c7.1%2036.3%2025.2%2065.9%2060.1%2075.4c2%20.6%201.8.5%203.3-.8c1.4-1.3%203.6-4.6%205.4-9c2.6-6.5%204.3-14.8%205.7-22.5c-34.5-8.8-53-33.7-62.6-61.4c-5.9-17-9.1-35.2-11.9-52.6m98.6%20166.4c11.1%200%2024.7%206.9%2024.2%2015.7c-.6%2010.1-21.1%2011.5-29.8%206.3c-5.5-3.4-9.9-14.2-5.2-18.6c2.5-2.4%206.5-3.4%2010.8-3.4m109.3%2096.5c-23.7.1-38.6%206.2-44.5%2015.2c-3.5%205.2-5%2012-3.4%2021.8c1.2%207.6%204.4%2016.8%209.8%2027.5c.8-.3%201.6-.6%202.5-.8h.1c6.3-1.4%2017.4-4.8%2027.5-9.2c10-4.3%2019.1-10.4%2021.2-13.3c2.3-3.3%202.1-10.1-.6-19.5c-2-6.8-5-14.2-7.1-21.6c-1.9%200-3.7-.1-5.5-.1m-11.7%2015.3c.7%200%201.4%200%202.1.1c3.6.3%207.2%201.5%2010.4%203.7l-10.2%2014.8c-.9-.6-7.9-.8-11%207l-16.8-6.8c4.8-11.6%2015.2-18.7%2025.5-18.8%22/%3E%3C/svg%3E", "ConnochaetesGnou": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M73.813%2039.28c70.517%2036.34%2049.052%20103.816%208.374%20138.22c-88.595%2074.925-82.78%20199.22%2048.25%20244.563c-10.524-32.924-9.554-66.272%202.063-99.063c-30.195-25.72-38.378-63.247%2011.906-135.656c30.388-43.758%2023.922-140.87-70.594-148.063zm361.5%200c-94.516%207.193-100.982%20104.306-70.594%20148.064c47.774%2068.795%2042.742%20106.107%2016.217%20131.72c7.033%2017.736%2012.06%2035.84%2013.282%2054.467c.963%2014.702-.57%2029.68-5.25%2044.72c120.973-48.166%20124.15-167.84%2037.936-240.75c-40.677-34.404-62.11-101.88%208.406-138.22zm-79.875%20268.345c-66.123%209.62-131.398%2017.49-196.22.688c-23.464%2045.56-24.194%2089.256.47%20134.656c65.572-6.135%20131.11-5.805%20196.593.06c15.795-23.503%2020.762-45.73%2019.283-68.28c-1.44-21.957-9.355-44.356-20.125-67.125z%22/%3E%3C/svg%3E", "SusScrofaFeral": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22m213.705%20344.935l2.7%2053.87h-26.24l-19.46-55.41zm150.56.33l-.34%204.38l18.15%2049.16h24.44l-5.66-56.51a326%20326%200%200%201-36.57%202.97zm32.79-164.08a90%2090%200%200%200%2013.05-1.12c51.2-7.62%2036.49-49.56%2036.49-49.56s-40.36%209-52.83%2023.42c.02%200-28.12%2027.26%203.31%2027.26zm81.85-25.33s-6.81%200-15.92.82a47%2047%200%200%201-13.28%2022.9a117%20117%200%200%201%207.44%2014.09c25.25-9.43%2021.79-37.81%2021.79-37.81zm11.8%20100.18v41.49s-53.15%2031.9-134.5%2031.9c-2.19%200-4.44-.15-6.67-.2l-5.48%2069.58h-19l-24.45-66.86l-162.59-5.87l-9.4%2072.73h-22.63s-48.15-101.58-23.18-182.06c-5.55-3.84-11.38-8.17-16.73-12.7c-5.13%202.65-10.26%204.11-15%203.85c-15.76-.85-28.37-12.73-29.78-14.09l11.16-11.46c2.6%202.5%2011.21%209.13%2019.48%209.57a8%208%200%200%200%201.7-.11a46.4%2046.4%200%200%201-4.59-6.47c-5.65-9.83-7-20.32-3.84-28.79a25.1%2025.1%200%200%201%2015.94-14.87c11.29-3.81%2026.85-3.35%2034.75%204.9c2.94%203.07%207.24%209.84%203%2020.7c-3.59%209.29-10.85%2019.34-19.36%2027.12c2.87%202.3%205.94%204.61%209.09%206.87c9.46-20.85%2024.84-39.58%2048.52-53.76a238.9%20238.9%200%200%201%20124-34.31a259.14%20259.14%200%200%201%20120.54%2030.12a81%2081%200%200%200-7.77%209.25c-7.6%2010.67-9.67%2020.49-6.15%2029.19c2.85%207%2010.23%2015.42%2029.24%2015.42a105%20105%200%200%200%2015.41-1.3a80.5%2080.5%200%200%200%2024-7.18c15.75%2025.72%2017.22%2058.67%2028%2061c12.79%202.72%2026.29%206.34%2026.29%206.34m-406.69-94.52c.43-1.12%201.05-3.11.32-3.87c-1.32-1.38-4.81-2.26-8.92-2.26a29.2%2029.2%200%200%200-9.16%201.42c-3.13%201.05-5.12%202.81-6.09%205.38c-1.46%203.95-.46%209.62%202.75%2015.19a36.3%2036.3%200%200%200%204.79%206.25c6.66-5.82%2013.19-14.04%2016.31-22.11m331.14%2081.55a9.05%209.05%200%201%200-9.05%209.05a9.05%209.05%200%200%200%209.05-9.05%22/%3E%3C/svg%3E", "PhacochoerusAfricanus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M179%20121.563c-12.274%200-22.25%209.944-22.25%2022.218c0%2012.275%209.976%2022.25%2022.25%2022.25s22.22-9.975%2022.22-22.25c0-12.273-9.946-22.218-22.22-22.218m163.125%200c-12.274%200-22.22%209.944-22.22%2022.218c0%2012.275%209.946%2022.25%2022.22%2022.25s22.22-9.975%2022.22-22.25c0-12.273-9.946-22.218-22.22-22.218m-85.156%2062.312c-23.045%200-33.798%2012.104-47.44%2029.188c-13.64%2017.083-28.726%2038.97-57.31%2048.593c-13.173%204.435-18.553%2011.14-20.876%2019.97c-2.324%208.827-.713%2020.65%204.53%2032.937c10.488%2024.57%2035.417%2049.49%2057.157%2055.906c42.063%2012.412%2084.4%2012.683%20127.94%200c28.555-8.322%2049.03-32.707%2056.5-56.72c3.733-12.007%204.11-23.718%201.374-32.78c-2.738-9.064-7.992-15.624-17.625-19.533c-27.88-11.31-43.253-32.79-57.19-49.437c-13.934-16.646-24.976-28.125-47.06-28.125zM66.905%20214.28C7.44%20271.357%203.186%20341.1%2064.28%20390.845c52.883%2043.054%20111.193%2030%20143.314%202.562a253%20253%200%200%201-19.844-5c-21.202-6.257-40.77-22.238-54.875-41.656c-51.514%204.825-93.266-52.765-65.97-132.47zm378.813%200c26.9%2078.553-13.272%20135.643-63.75%20132.657c-12.593%2018.7-31.603%2034.424-55.783%2041.47a261%20261%200%200%201-20.968%205.187c32.17%2027.31%2090.363%2040.206%20143.124-2.75c61.096-49.746%2056.84-119.488-2.625-176.563zM230.06%20228.063c.314.013.62.048.907.125c18.405%204.934%2026.124%20123.375-32.782%20123.375c-57.986%200%2012.113-124.317%2031.875-123.5m52.75%200c19.762-.817%2089.83%20123.5%2031.844%20123.5c-58.906%200-51.156-118.44-32.75-123.375c.288-.077.593-.112.906-.125%22/%3E%3C/svg%3E", "UrsusArctos": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M220.41%2035.389c-.584-.175-9.216%201.425-18.76%207.976c-8.948%206.143-18.914%2015.31-27.283%2025.137l.34.268c-6.134%207.797-13.129%2016.816-17.613%2025.767c-4.485%208.951-6.294%2017.19-3.989%2024.71l-17.209%205.274c-4.144-13.518-.522-26.817%205.104-38.046c2.208-4.408%204.753-8.587%207.398-12.52C105.378%2074.11%2062.33%2071.25%2018%2066.748v409.828a265%20265%200%200%201%2024.8-19.922l1.901-1.345l2.313-.254c24.034-2.65%2055.821-6.651%2084.908-15.803c29.086-9.152%2054.934-23.401%2068.633-45.191l2.558-4.073l4.809-.134c91.21-2.547%20140.126-19.862%20193.652-50.153c.126-.095.252-.199.377-.295c-6.874-.376-14.493-.65-22.334-.617c-20.444.086-42.1%203.08-51.367%208.973l-9.658-15.188c16.106-10.242%2039.29-11.694%2060.949-11.785c15.73-.066%2030.683%201.026%2040.254%201.797c6.938-7.739%2013.533-16.503%2019.18-25.514c5.066-8.086%209.33-16.386%2012.537-24.177c-3.821-.55-7.395-1.642-10.633-3.258c-8.283-4.134-14.026-11.447-16.754-19.596c-3.827-11.432-2.087-24.798%205.268-35.777l-64.641-23.35l.277-6.598c.396-9.422-6.387-27.053-14.601-34.712c-21.568-20.112-46.91-21.58-78.06-33.93l-3.554-1.408l-1.453-3.536c-10.662-25.924-17.06-44.024-23.47-55.5c-6.412-11.475-11.574-16.287-23.48-19.841zm-5.808%2020.82l9.84%2015.072c-29.07%2018.978-29.771%2034.937-31.23%2051.65l-17.93-1.562c1.5-17.208%205.882-43.33%2039.32-65.16M119.6%20135.473l8.119%2016.064c-42.266%2021.357-60.741%2047.237-65.88%2070.451c14.366-11.279%2029.7-17.184%2050.218-16.46l15.238.538l-7.834%2013.08c-17.268%2028.834-22.552%2042.534-26.24%2059.696c4.017-1.528%208.007-2.635%2012.119-2.979c9.78-.818%2019.142%202.28%2029.105%207.746l9.5%205.211l-6.869%208.383c-9.978%2012.178-13.966%2020.02-15.224%2027.56c-.477%202.856-.454%205.974-.198%209.333c2.711-2.798%205.58-5.305%208.942-7.198c9.125-5.137%2019.745-5.825%2033.097-4.632l-1.601%2017.927c-11.9-1.063-18.132-.162-22.666%202.391s-8.91%207.798-14.88%2018.39l-11.05%2019.614l-5.516-21.826c-3.535-13.99-5.842-25.216-3.882-36.961c1.486-8.91%205.434-17.37%2012.002-26.742c-3.422-1.103-6.376-1.5-9.258-1.258c-5.244.439-11.572%203.057-20.965%209.203l-17.365%2011.361l3.572-20.441c4.283-24.513%207.539-40.242%2023.588-69.49c-14.037%202.56-23.415%2010.322-37.408%2025.492l-13.442%2014.57l-2.12-19.709c-3.829-35.558%2016.816-78.954%2076.898-109.314m143.707%2026.976c17.788%207.852%2039.24%2014.301%2056.859%2016.617l3.707%2017.616c-3.852.81-7.24.644-10.861.07c-1.363%209.026-9.537%2015.736-18.74%2015.736c-10.089%200-18.946-8.06-18.946-18.396c0-2.45.511-4.766%201.404-6.883c-8.85-3.702-23.717-6.978-28.798-14.723c5.796-2.514%2014.755-10.553%2015.375-10.037M443.633%20225.4c-3.758%206.287-4.294%2013.381-2.438%2018.928c1.396%204.17%203.941%207.317%207.721%209.203c2.142%201.07%204.803%201.797%208.147%201.823c.303-1.51.546-2.968.707-4.348c-.926-6.793-6.555-16.61-14.137-25.606%22/%3E%3C/svg%3E", "CanisAureus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M179.3%2038.94C154.7%2077.7%20142.7%20139.7%20168.4%20185.9l-16.3%209.2c-6.7-11.9-11.2-24.4-13.9-37.2c-34.5-6.3-69.42-7.5-104.98-2.1c34.07%2010.1%2052.77%2023.7%2076.68%2046.7c-26.82%209.7-60.25%2030.2-92.93%2070.2c35.47-8.8%2064.83-11.5%2089.43-6.3c-36.94%2022.5-64.06%2056.1-88.34%20114.1c35.9-17.2%2064.89-18.8%20102.94-18.8c-23.07%2032.7-35.27%2077.2-36.31%20112.8c24.51-26%2057.61-60.2%2087.21-79c3%2029.9%2015%2058.3%2035.9%2085.3c-.2-43.9%2010.3-88.3%2031.6-133.4c-18.8%209-32.4%2018.1-49.9%2029.3c6.2-27.9%2012.4-55.8%2018.7-83.7c-23.3%202.4-39%2010-60.5%2018.5c16.3-33.1%2032.7-66.1%2049.1-99.2l16.8%208.3l-28.4%2057.4c18.4-4.4%2028.7-4.1%2045.7-1.3c-4.5%2020.4-9%2040.7-13.6%2061c65.3-36.2%20148.3-45.9%20226.7-50c7.6-12.9%2013.8-24.2%2018.8-34.8l-6.3-24.4l-24.4%2030.8l-7.8-27.5l-22.5%2029.2l-7.5-26.1l-23.9%2031.5l-7.7-28.2l-23.8%2031.4l1.2-41.1l22.6-42.7l7.6%2028.3l23.9-31.5l7.6%2028.2l23.5-30l6.5%2026.9l24.5-30.8l7.8%2027.5l24.6-32c2.3-10.8%204.6-22.4%207.4-35.7c-55.5-3.7-106.3%204.8-154%209.8c-38-20.8-80.8-26.8-121.9-18.5c-13.6-29.69-27.2-59.38-40.9-89.06M325.5%20158.3c-4.5%2014.2-13%2018.3-24.7%2020.6c-16.1-4.4-28.3-15.5-34.4-30.2c20.4-3.8%2042.4%203.4%2059.1%209.6%22/%3E%3C/svg%3E", "VulpesLagopus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M141.22%2016.563c3.515%2067.68%201%20131.198-4.126%20193.78l-23.625-12.312l14.374%2041.595L66.5%20215.47l53.03%2054.093l-41.28%202.78c30.542%2019.568%2068.55%2032.376%2090.72%2059.532c27.797%2039.67%2043.262%2079.654%2044.75%20155.625c22.76%2010.636%2051.078%2010.06%2071.593%200c4.882-78.093%2015.104-113.097%2043.03-154.78c.038-.056.09-.102.126-.158c22.083-27.63%2060.45-40.486%2091.25-60.218l-41.25-2.78l53-54.095l-61.314%2024.155l14.375-41.594l-22.25%2011.626c-10.843-61.14-19.04-122.3-16.436-183.437c-28.406%2044.014-51.705%2099.365-63.78%20150.5l-18.19-4.282c3.06-12.948%206.76-26.1%2011.063-39.25c-17.632-2.987-35.196-3.496-52.812-1.125c4.92%2012.803%209.39%2026.1%2013.28%2040l-18%205.03C200.25%20115.816%20171.18%2066.398%20141.22%2016.564zm46.75%20244.375c9.412-.07%2019.09%205.25%2028.718%2015.25c18.017%2018.714%2014.723%2047.67-.907%2070.53c2.77-40.466-15.15-63.874-51.905-72.5c7.7-8.95%2015.788-13.218%2024.094-13.28m126.593%200c7.47.056%2014.662%203.535%2021.375%2010.75l-.688%203.25c-35.184%209.16-53.046%2032.384-51.938%2071.78c-14.707-22.86-16.835-51.816%201.938-70.53c10.03-10%2019.902-15.32%2029.313-15.25%22/%3E%3C/svg%3E", "CrocutaCrocuta": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M115.6%2026.1c-6.7%200-13.3%202.65-18.19%207.49C57.27%2073.29-2.739%20153.3%2096.48%20205.9c-27.25-40-58.77-80.4.1-145.1c4.12-4.54%2010.32-6.71%2016.32-5.67c6.1%201.03%2011.1%205.16%2013.5%2010.83c11.7%2028.69%2029.4%2072.24%2029.4%2072.24l-23.5-15.5l10.4%2027.3l-17.9%206l16.8%2013.3l41-33.5s-26.2-57.14-43.3-94.53c-3.6-7.71-10.6-13.21-19-14.74c-1.6-.29-3.1-.43-4.7-.43m280.3%200c-1.6%200-3.1.14-4.7.43c-8.4%201.53-15.4%207.03-19%2014.74c-17.1%2037.39-43.3%2094.53-43.3%2094.53l41%2033.5l16.8-13.3l-17.9-6l10.4-27.3l-23.5%2015.5s17.7-43.55%2029.4-72.24c2.4-5.67%207.4-9.8%2013.5-10.83c6-1.04%2012.2%201.13%2016.3%205.67c58.9%2064.7%2027.4%20105.1.1%20145.1c99.2-52.6%2039.2-132.61-.9-172.31c-4.9-4.84-11.5-7.49-18.2-7.49M255.8%2086.41c-6.5%2039.19-29.1%2065.19-29.1%2065.19l5.4-45.8L82.05%20278l24.65-1.3l-19.95%2021.5l90.95%20154.5l78.1%2028.3l78.1-28.3l91-154.5l-19.9-21.5l24.6%201.3l-150.1-172.2l5.5%2045.8s-22.6-26-29.2-65.19M183.9%20269.9c26.6-.3%2041.9%2027.5%2025.7%2068.3c-15.5-49.8-48.6-16.4-48.6-16.4L144%20306s5.9-4.9%2014.2-9.9l-9.6-12.1c12.7-9.6%2024.8-14%2035.3-14.1m143.9%200c10.5.1%2022.6%204.5%2035.3%2014.1l-9.7%2012.1c8.4%205%2014.3%209.9%2014.3%209.9l-17%2015.8s-33.2-33.4-48.6%2016.4c-16.2-40.8-.9-68.6%2025.7-68.3m-72%2059.9l41.7%2022.3c.4%2016.3-1%2025.8-13.6%2018.6c2.1-28.9-36.1%2016.3%208.9%208.8c0%200-11.4%2016.4-36.6%2016.6h-.7c-25.2-.2-36.7-16.6-36.7-16.6c45.1%207.5%206.9-37.7%209-8.8c-12.7%207.2-14.1-2.3-13.6-18.6zm-72.5%2080.5l32.8%2017.4l39.7-13l39.7%2013l32.9-17.4l-28.2%2034.8h-88.8z%22/%3E%3C/svg%3E", "PantheraLeo": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M123.885%2020.447c-10.348.467-21.337%203.146-32.194%205.366l62.492%2065.628l-21.645.188c-29.376.187-75.695%206.154-103.555%2022.303l31.756%2051.576l-40.625%2021.098v56.577l46.54%2026.32l-46.54%2040.076v32.268c28.217-1.233%2060.63.636%2089.135-8.907l31.902-10.658l-21.828%2025.586c-18.76%2022-29.782%2055.133-50.736%2087.713c31.91-2.394%2063.352-7.65%2096.8-25.81l16.026-8.683l-9.746%2077.124c26.333-12.19%2052.103-28.923%2071.178-49.055c22.683-23.94%2035.713-50.49%2033.36-72.71l-.074-.75c-18.488-12.687-32.26-31.173-39.236-54.18c-8.414-27.753-5.867-62.33%206.643-101.145c-26.406-4.04-46.536-14.637-57.307-30.11c-12.33-17.716-14.222-39.26-7.738-57.018s22.29-32.165%2043.437-33.4c20.558-1.195%2044.48%2010.033%2069.972%2036.102c11.368%204.11%2021.73%208.034%2031.14%2011.94c2.434-21.395-1.46-38.033-10.408-52.9c-8.41-13.975-23.217-26.43-41.1-38.582l4.27%2042.888l-16.425-10.985C222.37%2043.57%20168.973%2018.49%20123.885%2020.597l.002-.225zm100.387%2077.997c-.436.008-.866%200-1.29%200h-.002c-13.54.785-22.545%209.105-26.937%2021.135c-4.393%2012.03-3.243%2027.353%205.51%2039.93c8.755%2012.576%2025.128%2023.158%2053.548%2024.784l12.595.69l-4.344%2011.827c-14.837%2040.46-16.242%2073.928-8.577%2099.212c7.66%2025.267%2024.04%2042.795%2047.305%2052.56h.037l108.59%2038.474c5.65-11.9%2011.672-23.813%2017.988-35.71a40.6%2040.6%200%200%201-16.32%203.41c-22.52%200-40.78-18.262-40.78-40.782c0-22.518%2018.26-40.78%2040.78-40.78c20.66%200%2037.697%2015.373%2040.373%2035.3c10.666-18.062%2021.885-36%2033.48-53.683l-103.224-52.377l-4.746-5.732c-3.93-13.556-11.515-23.32-26.39-33.324c-14.876-10.002-37.034-19.57-67.784-30.623l-2.08-.767l-1.53-1.607c-23.283-24.532-42.7-32.278-56.202-32.024zm119.04%2089.93c8.272%200%2014.657%206.387%2014.657%2014.657c0%208.274-6.387%2014.688-14.658%2014.688c-8.27%200-14.687-6.414-14.687-14.687c0-8.27%206.416-14.655%2014.687-14.655z%22/%3E%3C/svg%3E", "LynxLynx": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M125.726%2026c-16.287%200-25.427%2039.444-23.978%2058.852c1.317%2017.655%206.607%2038.365%2013.272%2053.654c3.822%2013.796%208.49%2026.93%2013.775%2037.282c4.028%207.888%208.492%2013.96%2012.585%2017.735c5.46-7.754%2011.74-15.612%2019.065-23.035a144%20144%200%200%201%208.827-8.223c-8.593-2.614-16.067-6.718-22.364-11.855c-7.06-5.76-12.73-12.61-17.564-19.836c-9.907-16.38-16.03-27.23-17.08-41.336c-1.245-16.658-2.825-46.952%2013.462-63.238m260.578%200c16.286%2016.286%2014.706%2046.58%2013.463%2063.238c-1.053%2014.106-7.175%2024.955-17.08%2041.336c-4.837%207.226-10.506%2014.077-17.566%2019.836c-6.31%205.148-13.8%209.258-22.416%2011.87a144%20144%200%200%201%208.958%208.347c7.286%207.39%2013.535%2015.205%2018.972%2022.91c4.097-3.775%208.567-9.85%2012.6-17.75c5.287-10.352%209.953-23.485%2013.776-37.28c6.664-15.29%2011.954-36%2013.272-53.655C411.73%2065.444%20402.59%2026%20386.304%2026M88.072%20100.542c-8.82%2042.72%203.21%2085.19%2031.705%20128.973c3.27-5.985%206.925-12.78%2011.495-20.405c-7.722-6.027-13.627-14.868-18.795-24.988c-6.558-12.843-11.777-28.11-15.96-43.795c-3.59-13.463-6.4-27.14-8.445-39.785m335.886%200c-2.045%2012.645-4.855%2026.322-8.446%2039.785c-4.182%2015.685-9.402%2030.952-15.96%2043.795c-5.168%2010.122-11.074%2018.965-18.8%2024.992c4.592%207.648%208.244%2014.44%2011.5%2020.4c28.497-43.782%2040.525-86.253%2031.706-128.972m-167.943%2048.622c-38.245%200-63.61%2015.025-82.528%2034.194c-18.92%2019.17-30.717%2042.546-39.753%2058.81c-9.142%2016.456-18.334%2039.176-35.084%2051.738c-13.876%2010.407-19.266%2024.455-19.192%2042.28s6.37%2038.96%2016.606%2059.727C114.78%20433.89%20147.02%20470.293%20171.83%20486c1.816-4.33%202.248-9.616%201.706-16.328c-5.558-3.36-10.754-8.085-15.81-13.423c-9.934-10.487-19.368-24.21-27.768-38.91s-15.707-30.343-20.996-44.623c-5.29-14.28-8.713-26.847-8.713-37.28c0%205.853%2016.934%2017.715%2021.824%2030.918s15.904%2028.094%2023.79%2041.896c7.247%2012.683%2015.337%2024.46%2023.11%2033.158c-.62-3.813-1.16-7.678-1.483-11.565c-1.12-13.43.756-28.464%2012.364-39.077a42%2042%200%200%201%201.947-1.666c-9.152-17.46-16.377-36.25-16.377-53.663c8.547-29.444%2041.044-34.8%2062.12-44.863l-4.524-20.1c-21.01%209.736-74.08.036-72.275-25.38c.48-6.747%206.797-9.56%2015.225-9.422c5.056.084%2010.87%201.23%2016.642%203.23c15.084%205.23%2028.892%2014.14%2040.147%2030.418l-7.365-32.713c-5.208-2.216-10.287-4.592-15.1-6.94c-17.178-8.372-30.59-16.748-30.59-16.748l9.7-15.544s12.686%207.91%2028.916%2015.823c16.232%207.912%2036.45%2015.36%2047.665%2015.36s31.435-7.448%2047.666-15.36c16.23-7.913%2028.917-15.824%2028.917-15.824l9.7%2015.543s-13.412%208.375-30.59%2016.748c-5.022%202.45-10.332%204.93-15.778%207.227l-7.176%2033.202c11.352-16.78%2025.367-25.882%2040.694-31.194c5.77-2%2011.585-3.147%2016.642-3.23c8.427-.14%2014.745%202.674%2015.224%209.42c1.814%2025.55-51.827%2035.225-72.61%2025.237l-4.357%2020.16c21.446%207.972%2060.697%2023.412%2062.29%2044.947c0%2017.412-7.225%2036.204-16.378%2053.663a42%2042%200%200%201%201.945%201.666c11.608%2010.613%2013.483%2025.646%2012.364%2039.077c-.323%203.86-.86%207.7-1.472%2011.485c7.75-8.69%2015.815-20.434%2023.04-33.077c7.886-13.8%2018.9-28.693%2023.79-41.895s21.823-25.065%2021.823-30.918c0%2010.433-3.42%2023-8.71%2037.28s-12.597%2029.924-20.996%2044.624c-8.4%2014.7-17.834%2028.423-27.767%2038.91c-5.04%205.317-10.214%2010.028-15.75%2013.386c-.546%206.73-.117%2012.026%201.702%2016.364c24.72-15.67%2056.953-52.07%2075.688-90.05c10.25-20.774%2016.566-41.924%2016.654-59.758c.088-17.833-5.29-31.88-19.163-42.286c-16.872-12.653-25.803-35.032-35.084-51.737c-8.937-16.088-20.73-39.46-39.68-58.678c-18.948-19.218-44.37-34.328-82.6-34.328zm-20.207%2094.697l8.867%2039.388c3.79-1.137%207.446-1.76%2011.34-1.76c3.824%200%207.417.602%2011.135%201.7l8.467-39.186c-6.682%201.774-13.31%202.88-19.632%202.88c-6.494%200-13.31-1.16-20.177-3.02zm-18.193%2067.87c-.03.01-.062.013-.093.02c-12.85%203.214-26.5%2013.238-33.636%2025.885c.213%203.895.99%208.262%202.205%2012.903c8.31%208.985%2018.027%2020.306%2027.645%2025.805c5.816%203.325%2010.73%204.46%2015.795%203.153c4.71-1.216%2013.273-3.52%2017.284-14.344c2.075-5.6%203.133-20.282-2.266-21.24c-3.927-.786-8.18-2.954-11.296-6.07c-5.545-5.544-9.2-13.11-15.636-26.11zm76.8%200c-6.438%2013-10.093%2020.568-15.637%2026.112c-3.115%203.116-7.37%205.284-11.296%206.07c-4.87-.058-4.394%2016.735-2.346%2021.053c4.93%2010.395%2012.596%2013.316%2017.306%2014.53c5.076%201.31%2010%20.172%2015.82-3.154c9.65-5.51%2019.39-16.87%2027.69-25.86c1.206-4.62%201.98-8.966%202.19-12.845c-7.134-12.647-20.784-22.67-33.635-25.884c-.03-.007-.062-.01-.093-.02zm-38.438%2071.22c-6.825%207.534-14.128%2012.29-21.867%2014.287c-10.7%202.764-21.042-.172-29.47-4.99c-.048-.028-.095-.06-.144-.087c9.026%2015.1%2019.2%2028.293%2025.424%2034.517c5.983%205.983%2015.916%209.53%2026.095%209.53c10.18%200%2020.11-3.547%2026.095-9.53c6.227-6.228%2016.41-19.437%2025.44-34.55c-.066.04-.13.084-.198.122c-8.432%204.817-18.783%207.75-29.49%204.987c-7.743-1.998-15.053-6.752-21.885-14.288z%22/%3E%3C/svg%3E", "MelesMeles": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M104%2066.5c-19.49-.86-36.65%203.7-49.18%2011.8c-14.94%209.7-24.41%2024.2-26.23%2041.5c-1.66%2015.8%203.26%2034.5%2018.44%2053.9l22.98-17.9c-9.37-12-13.44-23.2-12.41-33c.88-8.4%205.79-15.3%2013.07-20c10.69-6.9%2025.97-9.3%2043.03-6.2c20.3%203.6%2042.6%2015%2063.8%2036.1c59.8%2080.6%2056.4%20198.2%2056.4%20198.2c-49.4%2021.9-62.4%2085.1-48.2%20116.1l70.3%2020l70.3-20c14.2-31%201.2-94.2-48.2-116.1c0%200-3.4-117.6%2056.4-198.2c21.2-21.1%2043.5-32.5%2063.8-36.1c17.1-3.1%2032.3-.7%2043%206.2c7.3%204.7%2012.2%2011.6%2013.1%2020c1%209.8-3%2021-12.4%2033l23%2017.9c15.1-19.4%2020.1-38.1%2018.4-53.9c-1.8-17.3-11.3-31.8-26.2-41.5c-33.4-21.6-99.8-18-154.9%2046.2h-92.6c-34.4-40.12-73.3-56.58-105.7-58m-10%20109L20.05%20299.6l15.8%2011.7l-13.48%2031c47.66%209.8%2093.13%2025.5%20129.23%2068c9.7-68.9-79.86-105.6-79.86-105.6zm323.6%200l22.3%20129.2s-89.6%2036.7-79.9%20105.6c36.1-42.5%2081.6-58.2%20129.2-68l-13.5-31l15.9-11.7zm-262%2068.5c-14.1.3-27.4%208.6-32.9%2026.2c.3%2028.7%2040.6%2048.9%2066.5%2041.2c-6-7.5-19.4-19-48.7-25.6l5.5-24.4c26.3%206%2043%2015.5%2053.7%2024.8c-3.2-21-15.8-34.6-30.1-39.8c-4.6-1.7-9.4-2.5-14-2.4m200.8%200c-4.6-.1-9.4.7-14%202.4c-14.3%205.2-26.9%2018.8-30.1%2039.8c10.7-9.3%2027.4-18.8%2053.7-24.8l5.5%2024.4c-29.3%206.6-42.7%2018.1-48.7%2025.6c25.9%207.7%2066.2-12.5%2066.5-41.2c-5.5-17.6-18.8-25.9-32.9-26.2M256%20384.6c72.6%200%2032.9%2051.4%200%2051.4c-16.5%200-34.6-13-39.6-26c-4.9-12.6%203.3-25.4%2039.6-25.4%22/%3E%3C/svg%3E", "OryctolagusCuniculus": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M242.29%2027.29c-4.165%200-4.79.695-5.593%203.058s-.714%208.368%204.065%2017.097c8.758%2016%2032.356%2039.726%2078.675%2064.582c7.15-7.48%2015.604-12.92%2024.57-16.713c-25.48-14.076-44.05-29.58-58.892-42.158c-18.93-16.04-31.326-25.867-42.826-25.867zm-66.274%2054.66c-3.815.007-4.68.864-5.07%201.355c-.39.49-1%201.882-.485%205.125c1.03%206.484%207.16%2018.015%2018%2028.943c21.683%2021.855%2060.793%2042.287%20109.542%2034.72c2.13-.33%204.725-.616%207.846%201.194c3.12%201.81%204.73%205.96%204.77%208.36c.076%204.807-1.495%206.874-2.722%209.546c-2.452%205.345-4.35%2011.657-4.375%2011.47v.003c1.98%2015%2014.374%2026.28%2032.396%2034.63c18.023%208.353%2040.75%2013.004%2058.875%2014.737c12.552%201.2%2027.23.995%2040.9-1.388c-1.555-2.715-2.676-5.576-3.31-8.516c-1.763-8.156.105-16.39%204.093-23.327c6.392-11.12%2018.112-19.685%2032.36-22.83c-4.64-7.837-10.434-16.323-17.024-24.592c-19.92-24.992-47.433-46.955-67.978-47.384c-20.465-.427-44.107%206.055-57.367%2024.242c-2.24%203.07-5.56%204.144-8.018%204.46c-2.457.318-4.623.1-6.92-.284c-4.592-.766-9.7-2.373-15.613-4.527c-11.825-4.308-26.625-10.89-42.127-17.774c-15.502-6.883-31.668-14.06-45.744-19.44s-26.546-8.735-32.027-8.724zm224.422%2061.915a16%2016%200%200%201%2015.533%2015.994a16%2016%200%200%201-32%200a16%2016%200%200%201%2016.467-15.995zM39.79%20190.777c-.804.006-2.017.25-4.017%201.24h-.002c-4.252%202.103-7.437%207.213-8.883%2016.325c-1.447%209.11-.696%2021.27%201.888%2033.53c2.585%2012.263%206.954%2024.683%2012.116%2034.634c3.023%205.827%206.386%2010.568%209.53%2014.133c4.966-17.297%2013.943-33.833%2027.697-48.44a42.8%2042.8%200%200%201-8.365-7.046c-7.05-7.717-11.604-16.873-15.648-24.877s-7.82-14.854-10.64-17.605c-1.408-1.376-2.22-1.714-2.99-1.84a4%204%200%200%200-.683-.055zm437.63%202.06c-11.655%201.13-21.29%207.89-25.342%2014.936c-2.183%203.797-2.794%207.368-2.105%2010.555c.51%202.36%201.71%204.797%204.408%207.29c11.853-4.564%2021.157-11.42%2026.145-20.938c-.286.42.182-1.32-.504-4.184c-.494-2.07-1.397-4.71-2.6-7.66zm-198.496%207.724a568%20568%200%200%200-7.3.034c-71.537.806-120.588%2013.47-152.624%2032.187c-36.613%2021.393-51.716%2050.092-54.844%2081.44c-3.128%2031.346%206.6%2065.513%2022%2094.56c14.84%2027.988%2035.094%2051.027%2051.97%2062.22H312.19c-.134-1.91-.67-3.555-1.502-5.188c-1.637-3.21-4.918-6.56-10.032-9.687c-10.228-6.256-27.12-11.045-44.812-14.438c-17.693-3.392-36.175-5.596-50.625-8c-7.227-1.2-13.393-2.377-18.532-4.125c-2.57-.873-4.92-1.813-7.313-3.593c-2.392-1.782-5.313-5.385-5.313-9.97c0-2.61%201.27-4.982%202.375-6.22c1.107-1.236%202.03-1.74%202.75-2.124c1.442-.765%202.283-.952%203.125-1.156c1.686-.408%203.238-.605%205.125-.813c3.776-.414%208.714-.75%2014.72-1.187c12.01-.875%2028.107-2.106%2044.968-4.688c33.722-5.162%2069.382-16.778%2081.156-36.437c6.403-10.69%205.69-20.67-.56-31.156c-6.253-10.487-18.818-20.728-35.72-27.376c-33.803-13.297-84.07-12.464-132.72%2022.47l-10.5-14.627c33.327-23.93%2067.99-33.66%2099-33.78c18.608-.072%2035.892%203.33%2050.782%209.187c19.854%207.81%2035.666%2019.93%2044.594%2034.906c8.93%2014.976%2010.196%2033.537.563%2049.625c-17.64%2029.45-58.476%2039.55-93.876%2044.97c-5.897.902-11.315%201.47-16.844%202.092c8.423%201.25%2017.318%202.606%2026.22%204.313c18.544%203.556%2036.893%208.25%2050.842%2016.78c6.975%204.267%2012.99%209.656%2016.657%2016.845c2.058%204.04%203.204%208.593%203.37%2013.375h130.66c2.072-1.76%203.435-3.254%203.844-4.063c.538-1.064.46-1.178.25-2.062c-.423-1.77-3.667-6.165-7.78-11.125c-2.527-3.044-11.017-7.917-21.658-10.594c-10.64-2.677-23.344-3.65-34.25-2.22l-2.344.283l-2.218-.876c-6.667-2.715-11.864-9.652-12.25-16.313s1.89-12.352%204.72-18.467c5.655-12.23%2014.802-26.366%2022.186-42.72c7.384-16.352%2012.907-34.52%2011.72-53.843c-1.153-18.73-8.467-38.93-27.84-60.88c-.622-.052-1.248-.1-1.86-.16h-.002c-19.505-1.864-43.524-6.62-64.08-16.146c-15.233-7.06-29.065-17.167-36.415-31.074c-4.692-.1-9.332-.172-13.85-.18z%22/%3E%3C/svg%3E", "MelanittaPerspicillata": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M319.398%2026.76c-9.51-.074-19.237%202.177-28.966%208.615c-75.118%2049.7-18.154%20114.97-2.026%20166.176c11.882%202.75%2026.068%203.496%2040.574%201.786c17.012-2.006%2034.346-7.262%2049.022-15.365c-6.18-11.668%203.62-29.6%209.035-38.728l83.396-8.392c12.108-7.608%2021.486-19.257%204.055-24.213l-82.885-11.448c7.013-28.32-22.403-65.608-41.035-71.92c-9.898-3.354-20.393-6.427-31.17-6.51zm29.043%2049.21c8.286%200%2015%206.716%2015%2015c0%208.285-6.714%2015-15%2015c-8.283%200-15-6.715-15-15s6.717-15%2015-15m43.038%20125.055c-18.094%2011.122-39.446%2017.72-60.388%2020.188c-14.264%201.682-28.372%201.5-41.283-.82c-77.015%2018.895-133.99%2036.876-211.24%2036.876c-24.21-3.115-31.616-11.996-50.368-20.08c16.237%2056.88%203.742%2095.626%2064.382%20131.193c105.145%2050.197%20218.445%2051.527%20320%200c21.96-11.142%2033.838-103.735%2017.986-127.114c-8.27-12.196-27.656-30.114-39.09-40.245zm-28.93%2055.27c.275%2028.072-13.338%2050.968-33.58%2067.04c-20.24%2016.074-46.96%2026.048-75.013%2030.925c-28.053%204.876-57.493%204.613-83.498-.717s-48.854-15.582-62.87-32.49l13.856-11.487c9.996%2012.058%2029.158%2021.53%2052.63%2026.342c23.47%204.81%2050.974%205.107%2076.8.617s49.922-13.804%2066.902-27.287s26.994-30.408%2026.774-52.765l17.997-.178zM176.17%20416.35l-.266%2044.437c-11.283%205.013-20.25%2012.844-27.486%2024.455h144c-14.892-14.892-33.408-29.823-64.274-31.777l.188-29.123a481%20481%200%200%201-17.986-2.06l-.204%2031.265c-5.774.325-11.17.92-16.205%201.844l.21-35.566c-6.128-1.044-12.176-2.194-17.978-3.474z%22/%3E%3C/svg%3E", "AlopochenAegyptiaca": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M370.019%2018.023c-2.843-.035-5.859.197-9.075.73c-81.664%2013.54-38.657%20142.295-36.095%20217.397c-84.163-16.327-168.007%20121.048-289.118%20152.787c58.086%2052.473%20206.05%2089.6%20331.739%2011.85c39.804-24.622%2045.26-92.014%2034.343-165.049c-6.703-44.845-71.755-133.176-10.269-141.266l.611-.504c12.884-10.608%2016.606-23.842%2022.522-37.699l1.699-3.976c-11.688-16.016-23.17-33.986-46.357-34.27m5.08%2019.625a9%209%200%200%201%209%209a9%209%200%200%201-9%209a9%209%200%200%201-9-9a9%209%200%200%201%209-9m52.703%2034.172c-3.28%208.167-7.411%2017.45-14.612%2026.293c21.035%207.63%2041.929%203.078%2063.079-.863c-15.515-9.272-32.003-18.195-48.467-25.43m-89.608%20181.053c19.109%2025.924%2021.374%2053.965%2011.637%2078.183s-30.345%2044.797-55.67%2060.49c-50.65%2031.389-121.288%2044.45-170.553%2017.11l8.735-15.738c40.364%2022.4%20106.342%2011.833%20152.338-16.67c22.997-14.252%2040.72-32.684%2048.449-51.906s6.596-39.053-9.426-60.79zM273.28%20456.322a333%20333%200%200%201-19.095%203.232l-3.508%2016.426h-13.084l3.508-14.842a400%20400%200%200%201-18.852%201.506l-7.408%2031.336h95.79v-18h-41.548z%22/%3E%3C/svg%3E", "NumidaMeleagris": "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20512%20512%22%3E%3Cpath%20fill%3D%22%23fff%22%20d%3D%22M365.852%2031.858c-10.152%202.474-24.915%207.073-37.437%2013.602c-9.2%204.797-17.277%2010.575-21.928%2016.19c-4.65%205.618-6.05%209.96-4.416%2015.587l3.556%2012.254l-12.736-.76c-3.048-.183-4.944-.117-7.364-.262s-5.405-.706-8.27-1.87c-3.86-1.568-9.082-4.65-16.085-8.91a149%20149%200%200%200-.407%2016.006c.38%2012.915%202.02%2027.945%204.82%2041.17c1.328%206.27%203.007%2012.134%204.805%2017.13c2.992-4.705%206.264-9.202%209.84-13.368c17.022-19.818%2040.47-41.586%2069.867-43.697c14.423-1.037%2029.333%205.324%2042.554%2012.41c3.997-7.635%2010.257-13.963%2016.617-19.67c6.403-5.748%2013.146-11.018%2018.95-15.97c-9.552-6.72-16.81-10.074-23.02-10.855c-7.936-.998-16.028%201.45-28.835%208.828l-15.21%208.762l4.7-46.577zm-12.796%2080.995a17%2017%200%200%200-1.672.03c-20.817%201.494-41.72%2019.098-57.5%2037.47c-13.842%2016.117-23.36%2041.13-28.65%2061.556c6.866%201.127%2014.21%202.21%2021.564%202.43c10.95.33%2020.46-1.593%2025.334-5.83l7.04-6.114l5.862%207.25c4.956%206.128%2010.802%2014.087%2014.32%2023.476c1.78%204.75%202.88%2010.128%202.698%2015.607c12.487-2.64%2023.93-7.162%2028.884-12.86l5.256-6.043l6.614%204.52c10.006%206.838%2019.827%2014.582%2026.634%2025.236c1.033-3.752%201.935-7.666%202.416-11.75c1.503-12.738-.18-25.93-6.636-35.494c-10.232-11.257-22.116-22.055-24.93-37.03c-1.066-5.675.69-10.02%202.78-14.29c2.092-4.27%204.972-8.467%208.35-12.593c3.803-4.644%208.228-9.1%2012.948-13.05c-4.015-2.658-8.39-5.55-13.877-8.665c-12.77-7.256-28.594-13.592-37.434-13.86zM48.52%20128.626c-6.353-.037-9.976.466-9.976%201.576c2.82%2012.857%207.998%2026.53%2015.432%2039.48c26.005-3.718%2053.01-5.705%2080.652-5.488c26.75%208.66%2054.68%2016.02%2080.83%2025.338c-25.477-4.52-50.737-6.842-75.512-7.3a490%20490%200%200%200-11.82-.073c-28.5.16-56.26%202.772-82.938%207.17c4.785%2032.48%2020.097%2079.06%2050.397%20120.476c32.95%2045.036%2082.958%2084.022%20156.976%2094.457c58.185%208.202%20107.473-4.926%20132.47-31.346c12.5-13.21%2019.395-29.548%2019.23-49.768c-.157-18.958-6.877-41.526-22.327-67.106c-1.133-.884-2.3-1.766-3.52-2.654c-13.164%2010.368-31.666%2013.752-47.895%2015.322l-18.392%201.78l9.94-15.58c2.974-4.66%202.76-9.265.433-15.474c-1.486-3.962-4.016-8.048-6.75-11.992c-9.13%204.418-19.634%205.185-29.495%204.887c-12.977-.392-25.546-2.913-33.66-4.262l-9.268-1.538l1.936-9.193c2.894-13.746%207.735-30.663%2015.19-46.902c-46.584-23.24-175.11-41.595-211.933-41.812zm303.762.088c8.852%200%2016.186%207.384%2016.186%2016.213s-7.334%2016.213-16.186%2016.213c-8.85%200-16.187-7.384-16.187-16.213s7.336-16.213%2016.187-16.213m73.906%2013.47l-1.707.936c-5.958%203.275-13.704%2010.08-19.133%2016.71c-2.715%203.316-4.887%206.612-6.11%209.108c-.885%201.807-1.032%203.154-1.13%203.35c1.295%205.8%2010.486%2016.914%2020.966%2028.522l.387.427l.326.473a55%2055%200%200%201%204.754%208.342c11.47.563%2023.966-.753%2038.652-3.727l-41.35-30.937s37.437.748%2051.126-1.635c4.696-.818-25.494-22.228-46.78-31.57zM160.52%20231.076l17.516%204.15c-1.628%206.866-6.334%2011.36-11.355%2015.008c-5.02%203.65-10.874%206.607-17%209.354c-5.37%202.408-10.923%204.598-16.195%206.698c17.247%207.16%2039.738%2012.514%2057.944%207.756l8.135-2.127l2.672%207.975c2.102%206.27.8%2012.92-1.97%2018.097c-2.766%205.176-6.815%209.438-11.452%2013.343c-4.408%203.713-9.428%207.075-14.636%2010.11c1.512.4%202.75.78%204.413%201.185c16.154%203.923%2039.21%207.99%2062.21%209.678c22.997%201.688%2046.086.824%2061.544-4.053c7.728-2.44%2013.347-5.8%2016.605-9.553c3.26-3.753%204.8-7.815%204.16-14.64l17.922-1.678c1.02%2010.888-2.2%2020.873-8.49%2028.12c-6.29%207.245-15.014%2011.835-24.78%2014.917c-19.536%206.163-44.068%206.615-68.28%204.837s-47.956-5.964-65.14-10.137c-8.59-2.087-15.446-4.112-20.384-6.105c-2.47-.997-4.277-1.582-6.817-3.805c-1.27-1.112-3.838-3.195-3.59-8.084c.122-2.444%201.414-4.847%202.696-6.168c1.28-1.32%202.438-1.895%203.368-2.295c9.76-4.196%2020.562-10.17%2027.602-16.098a41.5%2041.5%200%200%200%203.95-3.828c-28.726%202.026-57.113-10.163-73.773-20.45l-13.646-8.425l14.302-7.258c9.833-4.99%2023.145-9.453%2034.26-14.44c5.56-2.492%2010.508-5.107%2013.787-7.49c3.277-2.38%204.37-4.38%204.42-4.597zM132.378%20373.31c-9.94%2010.178-24.66%2020.105-40.18%2028.05c-6.34-7.936-13.154-15.46-20.445-22.242L59.495%20392.3c5.485%205.1%2010.75%2010.778%2015.762%2016.814c-5.725%202.31-11.364%204.275-16.715%205.793l4.914%2017.315c6.655-1.89%2013.604-4.25%2020.605-7.035c-.004%2016.89-1.79%2035.74-6.532%2048.816l16.92%206.14c3.645-10.05%205.755-21.453%206.826-32.9c4.775%208.44%209.016%2016.875%2012.606%2024.934l16.443-7.326c-6.96-15.626-16.04-32.46-26.976-48.42c16.785-8.633%2032.574-19.633%2043.97-32.488a244%20244%200%200%201-14.94-10.632zm301.435%2035.127c-15.158.19-32.163%207.857-49.21%2018.494a197%20197%200%200%200-20.456%2014.66c-6.71-5.158-13.73-10.692-20.86-16.23a1086%201086%200%200%200-7.88-6.062c-7.882%201.91-16.138%203.324-24.705%204.232c7.053%204.96%2014.317%2010.433%2021.545%2016.047c6.184%204.802%2012.332%209.672%2018.37%2014.354c-4.958%205.056-9.45%2010.33-13.243%2015.735l14.734%2010.34c3.507-4.998%207.984-10.123%2013.076-15.117c5.09%203.68%2010.056%207.083%2014.82%209.965l9.317-15.4a143%20143%200%200%201-4.667-2.96c19.407-2.33%2039.054-.35%2052.653%202.676l3.91-17.57c-10.58-2.356-23.95-4.223-38.416-4.275l-.19.002c13.615-7.218%2026.607-11.223%2033.21-10.857l1-17.97a44%2044%200%200%200-3.007-.063z%22/%3E%3C/svg%3E"};
/* Espèces proches : même silhouette */
const ICONS_SAME = {"AlcesAmericanusGigas": "AlcesAmericanus", "AlcesAlces": "AlcesAmericanus", "RangiferTarandusGroenlandicus": "AlcesAmericanus", "RangiferTarandusTarandus": "AlcesAmericanus", "CervusCanadensisRoosevelti": "AlcesAmericanus", "CervusElaphus": "AlcesAmericanus", "CervusElaphusNZ": "AlcesAmericanus", "CervusNippon": "AlcesAmericanus", "RusaUnicolor": "AlcesAmericanus", "DamaDama": "AlcesAmericanus", "CapreolusCapreolus": "AlcesAmericanus", "OdocoileusHemionusSitkensis": "AlcesAmericanus", "OvisAriesMusimon": "OvisCanadensis", "CapraHircus": "RupicapraRupicapra", "HemitragusJemlahicus": "RupicapraRupicapra", "ConnochaetesTaurinus": "ConnochaetesGnou", "TaurotragusOryx": "ConnochaetesGnou", "OryxGazella": "ConnochaetesGnou", "TragelaphusStrepsiceros": "ConnochaetesGnou", "AntidorcasMarsupialis": "ConnochaetesGnou", "UrsusArctosMiddendorffi": "UrsusArctos", "MellivoraCapensis": "MelesMeles", "GuloGulo": "MelesMeles", "LepusEuropaeus": "LepusAmericanus"};
for (const k in ICONS_SAME) ICONS_FALLBACK[k] ||= ICONS_FALLBACK[ICONS_SAME[k]];
for (const k in ICONS_FALLBACK) if (!ICONS[k]) ICONS[k] = ICONS_FALLBACK[k];
/* Animaux rares connus (liste de joueurs, Vallée des Nez-Percés) */
const RARE_KNOWN = [["OdocoileusVirginianus","Albino"],["OdocoileusHemionus","Melanistic"],["OdocoileusHemionus","Hollywood"],["CanisLupus","Melanistic"],["OreamnosAmericanus","Melanistic"]];
const TIERS = [["Aucun","#4d544b"],["Pierre","#9b9384"],["Bronze","#c0814f"],["Argent","#cfd5db"],["Or","#e6bd52"],["Diamant","#7fd8ec"]];
const tierVar = n => `--tier:${TIERS[n||0][1]}`;
const tierTag = n => n?`<span class="tier" style="${tierVar(n)}">${"★".repeat(n)} ${TIERS[n][0]}</span>`:`<span class="note">Aucun trophée</span>`;
function trophyGrid(keys, withIcon){
  /* 0★ = femelles (jamais de trophée) et mâles sans étoile : la ligne fait toujours le total des prises. */
  const head = `<div></div><div class="h">0★</div>${[1,2,3,4,5].map(n=>`<div class="h" style="color:${TIERS[n][1]}">${n}★</div>`).join("")}<div class="h" style="color:var(--gold)">Total</div>`;
  const rows = keys.map(k=>{ const rs=bySp[k]||[], c=[0,0,0,0,0,0]; rs.forEach(r=>c[Math.min(5,r.t||0)]++); const f=rs.filter(r=>r.sex!=="M"&&!r.t).length;
    return `<div class="lab">${withIcon?iconHTML(k)+`<span>${esc(spName(k))}</span>`:"<span>Prises</span>"}</div>`+
      `<div class="c ${c[0]?"zero":""}" title="${f} femelle(s), ${c[0]-f} mâle(s) sans étoile">${c[0]||"·"}</div>`+
      [1,2,3,4,5].map(n=>`<div class="c ${c[n]?"on":""}" style="${tierVar(n)}" title="${c[n]} trophée(s) ${n}★">${c[n]||"·"}</div>`).join("")+
      `<div class="c tot" title="${rs.length} prise(s) au total">${rs.length}</div>`;
  }).join("");
  return `<div class="tgrid">${head}${rows}</div>`;
}
const ORGANS = {2:"Létal",3:"Organe vital ou artère",6:"Un seul poumon",7:"Instantané",8:"Artère"};
const RARE = {Albino:"Albinos",Hollywood:"Hollywood (légendaire)",Melanistic:"Mélanique",Leucistic:"Leucique",Piebald:"Pie"};
const ACT = {eat:["Manger","var(--eat)"],drink:["Boire","var(--drink)"],rest:["Se reposer","var(--rest)"]};

const spName = k => (SPECIES[k]||[k.replace(/([a-z])([A-Z])/g,"$1 $2")])[0];
const latin = k => (SPECIES[k]||["",""])[1];
const organName = o => ORGANS[o] || ("Autre (n°"+o+")");
const stars = n => "★".repeat(n)+"<i>"+"•".repeat(Math.max(0,5-n))+"</i>";
/* Barèmes envoyés par woth_stats.py. score : [min, âge maximum] ; ranks : débuts exacts de 2★ à 5★ ; prior : position habituelle de ces débuts, réajustée à chaque prise. */
const {score:SCORE, ranks:RANKS, prior:RANK_PRIOR} = DATA.rules;
const SCORE_MAX = 500;
const scoreAt = ([min,top],q,a) => min+(SCORE_MAX-min)*q*Math.min(1,a/top);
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

/* raw = code d'origine, gardé pour que les boosters déjà ouverts restent ouverts */
DATA.records.forEach(r=>{ r.raw=r.sp; r.sp=canonSpecies(r.sp,r.map); });
const R = DATA.records.filter(r=>r.d).sort((a,b)=>a.d<b.d?-1:1);
R.forEach((r,i)=>{ r.n=i+1; r.date=new Date(r.d); });
const LOST = DATA.records.filter(r=>!r.d);
const bySp = {}; R.forEach(r=>(bySp[r.sp] ||= []).push(r));
/* Barème d'une espèce : connu, ou retrouvé à partir d'au moins 3 mâles du journal s'il n'y a qu'une solution */
const ruleCache = {};
function scoreRule(k){
  if(SCORE[k]) return SCORE[k];
  if(k in ruleCache) return ruleCache[k];
  const l = DATA.records.filter(r=>r.sp===k&&r.sex==="M"&&r.t&&r.sc), sol = [];
  if(l.length>=3) for(let top=Math.max(2,...l.map(r=>r.a)); top<=60; top++) for(let min=50; min<=Math.min(...l.map(r=>r.sc)); min++){
    let e=0, ok=true; for(const r of l){ const d=scoreAt([min,top],r.q,r.a)-r.sc; if(Math.abs(d)>.6){ ok=false; break; } e+=d*d; }
    if(ok) sol.push([e,min,top]); }
  sol.sort((a,b)=>a[0]-b[0]);
  return ruleCache[k] = sol.length && sol.every(s=>s[2]===sol[0][2]&&Math.abs(s[1]-sol[0][1])<=1) ? [sol[0][1],sol[0][2]] : null;
}
/* Le score de départ change selon l'espèce (cougar 344, élan 101) : pour comparer deux espèces, part du chemin entre ce départ et 500. */
const scorePart = (k,s) => { const rule = s ? scoreRule(k) : null; return rule ? (s-rule[0])/(SCORE_MAX-rule[0]) : 0; };
/* Début de chaque rang (indice 1 à 5) : [au plus tôt, au plus tard]. Les prises du journal resserrent les rangs pas encore connus. */
const rankCache = {};
function ranks(k){
  if(rankCache[k]) return rankCache[k];
  const rule = scoreRule(k), l = DATA.records.filter(r=>r.sp===k&&r.sex==="M"&&r.t&&r.sc), out = [null,rule?[rule[0],rule[0]]:null];
  for(let n=2;n<=5;n++) out[n] = RANKS[k] ? [RANKS[k][n-2],RANKS[k][n-2]] :
    [Math.max(rule?rule[0]+1:0,...l.filter(r=>r.t<n).map(r=>r.sc+1)), Math.min(SCORE_MAX,...l.filter(r=>r.t>=n).map(r=>r.sc))];
  return rankCache[k] = out;
}
/* Poids de chaque début de rang possible dans la fourchette laissée par les prises */
const guessCache = {};
function rankGuess(k,n){
  const id = k+n; if(guessCache[id]) return guessCache[id];
  const [lo,hi] = ranks(k)[n], [min] = scoreRule(k), span = SCORE_MAX-min, m = min+RANK_PRIOR[n][0]*span, sd = RANK_PRIOR[n][1]*span, e = [];
  for(let t=lo;t<=hi;t++) e.push(((t-m)/sd)**2/2);
  const low = Math.min(...e), w = e.map(x=>Math.exp(low-x)), sum = w.reduce((a,b)=>a+b,0); let c = 0;
  const cum = w.map(x=>(c+=x)/sum);
  return guessCache[id] = {lo,hi,cum,mid:lo+cum.findIndex(x=>x>=.5)};
}
/* Rang le plus probable pour un score : {n, p}. p = 1 si le rang est sûr. */
function rankOdds(k,s){
  s = Math.round(s); const at = [1,1];
  for(let n=2;n<=5;n++){ const g=rankGuess(k,n); at[n] = Math.min(at[n-1], s<g.lo ? 0 : s>=g.hi ? 1 : g.cum[s-g.lo]); }
  at[6] = 0; let best = {n:1,p:0};
  for(let n=1;n<=5;n++) if(at[n]-at[n+1]>best.p) best = {n,p:at[n]-at[n+1]};
  best.top = at[5];   /* chances d'avoir 5 étoiles */
  return best;
}
const oddsTxt = p => Math.min(99,Math.round(p*100))+" %";
function scoreChart(k){
  const rule = scoreRule(k), g = ranks(k), exact = !!RANKS[k];
  if(!rule) return `<div class="note">Pas encore de charte pour cet animal : le jeu ne donne pas son barème dans la sauvegarde. Le carnet le calculera tout seul quand tu auras récupéré assez de mâles d'âges et de qualités différents (au moins 3).</div>`;
  const [min,top] = rule, pct = s => Math.min(100,Math.ceil((s-min)/(SCORE_MAX-min)*100));
  const rows = [1,2,3,4,5].map(n=>{ const [a,b]=g[n], known = a===b, mid = n>1 ? rankGuess(k,n).mid : a;
    return `<tr><td>${tierTag(n)}</td><td class="num">${known ? `dès ${a}` : `<b>≈ ${mid}</b> <span class="note">(${a} à ${b})</span>`}</td><td class="num">${n===1 ? "toutes" : `${known?"dès":"≈"} ${pct(mid)} %`}</td></tr>`; }).join("");
  const ages = [...new Set([.25,.5,.75,1].map(x=>Math.max(1,Math.round(top*x))))], an = a => a+" an"+(a>1?"s":"");
  const grid = [100,90,80,70,60,50,40].map(q=>`<tr><th scope="row">${q} %</th>${ages.map(a=>{ const s=Math.round(scoreAt(rule,q/100,a)), o=rankOdds(k,s), sure=o.p>=.995; return `<td class="${sure?"":"maybe"}" style="${tierVar(o.n)}" title="${TIERS[o.n][0]}${sure?"":" : "+oddsTxt(o.p)+" de chances"}">${s} <small>${o.n}★${sure?"":" "+oddsTxt(o.p)}</small></td>`; }).join("")}</tr>`).join("");
  return `<div class="note">Le score va de ${min} à ${SCORE_MAX}. Il dépend de la qualité <b>et</b> de l'âge : cet animal ne donne tout son score qu'à ${an(top)}. Un jeune à 100 % vaut donc moins qu'un vieux moyen.</div>
    <div class="tablebox" style="margin-top:8px"><table style="min-width:0"><thead><tr><th>Trophée</th><th>Score de départ</th><th>Qualité qu'il faut à ${an(top)}</th></tr></thead><tbody>${rows}</tbody></table></div>
    ${exact?"":`<div class="note" style="margin-top:6px">≈ = estimation : le rang commence quelque part dans la fourchette entre parenthèses, et le chiffre en gras est le plus probable. Chaque nouvelle prise peut resserrer la fourchette.</div>`}
    <div class="note" style="margin:12px 0 4px">Score exact selon la qualité et l'âge${exact?"":" (en pointillés : trophée le plus probable, avec ses chances)"}</div>
    <div style="overflow-x:auto"><table class="sgrid"><thead><tr><th>Qualité</th>${ages.map(a=>`<th>${an(a)}</th>`).join("")}</tr></thead><tbody>${grid}</tbody></table></div>`;
}
const scoreTxt = r => r.t&&r.sc ? Math.round(r.sc) : "–";
const lostBy = {}; LOST.forEach(r=>(lostBy[r.sp] ||= []).push(r));
const allSpecies = [...new Set([...Object.keys(SPECIES), ...Object.keys(bySp)])];
document.getElementById("sub").textContent =
  `Sauvegarde lue le ${new Date(DATA.generated).toLocaleString("fr-FR",{dateStyle:"long",timeStyle:"short"})} · ${R.length} entrées du journal`;

const days = {}; R.forEach(r=>{const k=r.d.slice(0,10); days[k]=(days[k]||0)+1;});
const kpis = [
  [R.length,"Prises"],[`${GAME_SPECIES.filter(k=>bySp[k]).length}<small> / ${GAME_SPECIES.length}</small>`,"Espèces chassées"],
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
/* Filtre du bestiaire : jeu de base, DLC ou une carte du jeu */
const where = document.getElementById("where");
where.innerHTML = `<option value="">Toutes les espèces</option><option value="base">Jeu de base</option><option value="dlc">DLC uniquement</option><option value="todo">Pas encore chassées</option><optgroup label="Par carte">${Object.entries(REGIONS).map(([k,r])=>`<option value="${k}">${esc(r[0])}${r[1]?" (DLC)":""}</option>`).join("")}</optgroup>`;
where.value = prefs.where||""; if(where.selectedIndex<0) where.value = "";
where.addEventListener("change",()=>{ prefs.where=where.value; savePrefs(); renderCards(); });
const inFilter = k => { const w=where.value; return !w || (w==="base" ? !isDlc(k) : w==="dlc" ? isDlc(k) : w==="todo" ? !bySp[k] : regionsOf(k).includes(w)); };
function renderCards(){
  const mode = document.getElementById("sort").value;
  const list = allSpecies.filter(inFilter).map(k=>({k, st: speciesStats(k)}));
  document.getElementById("bestCount").textContent = `${list.filter(x=>x.st).length} chassée(s) sur ${list.length}`;
  const cmp = {
    count:(a,b)=>(b.st?b.st.rs.length:0)-(a.st?a.st.rs.length:0) || spName(a.k).localeCompare(spName(b.k),"fr"),
    name:(a,b)=>spName(a.k).localeCompare(spName(b.k),"fr"),
    weight:(a,b)=>(b.st?b.st.best.w:0)-(a.st?a.st.best.w:0), total:(a,b)=>(b.st?b.st.totW:0)-(a.st?a.st.totW:0), trophy:(a,b)=>(b.st?b.st.bestT:-1)-(a.st?a.st.bestT:-1) || (b.st?b.st.rs.length:0)-(a.st?a.st.rs.length:0), quality:(a,b)=>(b.st?b.st.bq.q:0)-(a.st?a.st.bq.q:0)}[mode];
  const stats = Object.fromEntries(list.map(x=>[x.k,x.st]));
  document.getElementById("cards").innerHTML = grouped(list.sort(cmp).map(x=>x.k), k=>{
    const st = stats[k];
    const guns = (prefs.guns[k]||[]).filter(Boolean);
    const inPlan = prefs.plan.includes(k);
    const sched = SCHEDULES[k] ? `<div class="minibar" title="Journée type">${segs(k).map(([t,a,b])=>`<i style="left:${a/24*100}%;width:${(b-a)/24*100}%;background:${ACT[t][1]}"></i>`).join("")}</div>` : "";
    return `<div class="card ${st?"":"unhunted"}" style="${st&&st.bestT?tierVar(st.bestT):""}" role="button" tabindex="0" data-sp="${k}" aria-label="Fiche ${esc(spName(k))}">
      <button class="pick" data-pick="${k}" aria-pressed="${inPlan}" title="${inPlan?"Retirer de":"Ajouter à"} la prochaine chasse">${inPlan?"✓":"＋"}</button>
      <div class="head">${iconHTML(k)}<div class="title"><h3>${esc(spName(k))} ${dlcTag(k)}</h3><div class="latin">${esc(latin(k))}</div></div>
        <div class="count-wrap"><div class="count">${st?st.rs.length:0}</div></div></div>
      ${st?`<div class="chips"><span class="chip">♂ ${st.m}</span><span class="chip">♀ ${st.rs.length-st.m}</span>${st.rares.map(v=>`<span class="chip rare">${esc(v)}</span>`).join("")}</div>
      <div class="note">Record ${kg(st.best.w)} · total ${kg(st.totW)}</div>${mode==="quality"?`<div class="note sortval">Meilleure qualité : <b>${fmt(st.bq.q*100,1)} %</b></div>`:""}<div>${tierTag(st.bestT)}</div>`:`<div class="note">Pas encore chassé</div>`}
      ${isDlc(k)?`<div class="note where">${regionsOf(k).map(x=>esc(REGIONS[x][0])).join(" · ")}</div>`:""}
      ${sched}
      ${guns.length?`<div class="chips">${guns.map(g=>`<span class="chip gun">${esc(g)}</span>`).join("")}</div>`:""}
    </div>`;}) || `<div class="empty" style="grid-column:1/-1">Aucune espèce dans ce filtre.</div>`;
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
    <div class="top" style="${st&&st.bestT?tierVar(st.bestT):""}">${iconHTML(k,"big")}<div class="title"><div class="eyebrow">Bestiaire</div><h2 id="dlgTitle">${esc(spName(k))} ${dlcTag(k)}</h2><div class="latin">${esc(latin(k))}</div></div>
      <button class="close" id="dlgClose" aria-label="Fermer">✕</button></div>
    ${st?`<div class="facts">
      <div class="fact"><span>Prises</span><b>${st.rs.length}</b></div>
      <div class="fact"><span>Mâles / femelles</span><b>${st.m} / ${st.rs.length-st.m}</b></div>
      <div class="fact"><span>Record de poids</span><b>${kg(st.best.w)}</b></div>
      <div class="fact"><span>Poids moyen</span><b>${kg(st.avgW)}</b></div>
      <div class="fact"><span>Poids total</span><b>${kg(st.totW)}</b></div>
      <div class="fact"><span>Meilleure qualité</span><b>${fmt(st.bq.q*100,2)} %</b></div>
      <div class="fact"><span>Meilleur score</span><b>${Math.max(0,...st.rs.map(r=>r.t?r.sc:0))?Math.round(Math.max(...st.rs.map(r=>r.t?r.sc:0))):"–"}</b></div>
      <div class="fact"><span>Meilleur trophée</span><b class="stars">${stars(st.bestT)}</b></div>
      <div class="fact"><span>Chasse moyenne</span><b>${fmt(st.avgS,1)} ★</b></div>
      <div class="fact"><span>Proies perdues</span><b>${lost}</b></div>
    </div>
    <div><h3>Trophées obtenus</h3><div class="note" style="margin:4px 0 8px">0★ = femelles (jamais de trophée) et éventuels mâles sans étoile. Meilleur : ${tierTag(st.bestT)}</div><div style="overflow-x:auto"><div style="min-width:500px">${trophyGrid([k],false)}</div></div></div>
    <div><h3>Tirs mortels</h3><div class="bars" style="margin-top:8px">${orgBars}</div></div>`
    :`<div class="empty">Tu n'as pas encore chassé cet animal.</div>`}
    <div><h3>Charte des scores de trophée (mâles)</h3><div style="margin-top:6px">${scoreChart(k)}</div></div>
    ${regionsOf(k).length?`<div><h3>Où le trouver</h3><div class="chips" style="margin-top:8px">${regionsOf(k).map(x=>`<span class="chip">${esc(REGIONS[x][0])}${REGIONS[x][1]?` <span class="dlc">DLC</span>`:""}</span>`).join("")}</div></div>`:""}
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
    ${last.length?`<div><h3>Dernières prises</h3><div class="tablebox" style="margin-top:8px"><table style="min-width:560px"><thead><tr><th>#</th><th>Date</th><th>Poids</th><th>Qualité</th><th>Tir mortel</th><th>Chasse</th><th>Trophée</th><th>Score</th></tr></thead><tbody>
      ${last.map(r=>`<tr><td class="num">${r.n}</td><td>${r.date.toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})}${r.v?` <span class="chip rare">${esc(RARE[r.v]||r.v)}</span>`:""}</td><td class="num">${kg(r.w)}</td><td class="num">${fmt(r.q*100,1)} %</td><td>${esc(organName(r.o))}</td><td><span class="stars">${stars(r.s)}</span></td><td><span class="stars">${stars(r.t||0)}</span></td><td class="num">${scoreTxt(r)}</td></tr>`).join("")}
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
  document.getElementById("planPick").innerHTML = grouped(sorted, k=>{ const n=(bySp[k]||[]).length, on=prefs.plan.includes(k);
    return `<button class="ptile ${n?"":"unh"}" data-plan="${k}" aria-pressed="${on}">${iconHTML(k)}<span class="nm">${esc(spName(k))} ${dlcTag(k)}<span class="ct">${n?n+" prise"+(n>1?"s":""):"jamais chassé"}</span></span></button>`; });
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
    s+=`<g class="dbar" data-day="${k}" role="button" tabindex="0" aria-pressed="false" aria-label="${dt.toLocaleDateString("fr-FR",{dateStyle:"long"})} : ${v} prise${v>1?"s":""}"><title>${dt.toLocaleDateString("fr-FR")} : ${v} prise${v>1?"s":""}</title>`;
    s+=`<rect class="hit" x="${i*step+1}" y="1" width="${step-2}" height="${H-pb+24}"/><rect class="bar" x="${x}" y="${y}" width="${bw}" height="${h}"/>`;
    s+=`<text x="${x+bw/2}" y="${y-5}" text-anchor="middle" font-size="11" fill="#ece6d8">${v}</text>`;
    s+=`<text class="dl" x="${x+bw/2}" y="${H-pb+16}" text-anchor="middle" font-size="11" fill="#a3a99b">${dt.toLocaleDateString("fr-FR",{day:"2-digit",month:"2-digit"})}</text></g>`;
  });
  document.getElementById("days").innerHTML = s+"</svg>";
})();
/* Prises d'un jour précis : résumé ou détail. Le jour choisi survit au rechargement du mode direct ;
   tant qu'on est sur le dernier jour, on suit automatiquement les nouvelles chasses. */
(function(){
  const keys = Object.keys(days).sort(), latest = keys[keys.length-1], DAY = "carnet_jour";
  const $ = id => document.getElementById(id), pick = $("dayPick");
  const time = r => r.date.toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"});
  const rare = r => r.v ? ` <span class="chip rare">${esc(RARE[r.v]||r.v)}</span>` : "";
  let day = latest;
  try { day = sessionStorage.getItem(DAY) || latest; } catch(e) {}
  pick.min = keys[0]; pick.max = latest;

  function summary(rs){
    const sum = f => rs.reduce((s,r)=>s+f(r),0), m = rs.filter(r=>r.sex==="M").length;
    const big = rs.reduce((a,b)=>b.w>a.w?b:a), bq = rs.reduce((a,b)=>b.q>a.q?b:a), bt = Math.max(...rs.map(r=>r.t||0));
    const by = {}; rs.forEach(r=>(by[r.sp] ||= []).push(r));
    const maps = [...new Set(rs.map(r=>mapName(r.map)).filter(Boolean))];
    const fact = (l,v,sub) => `<div class="fact"><span>${l}</span><b>${v}</b>${sub?`<div class="note">${sub}</div>`:""}</div>`;
    return `<div class="facts dayfacts">
      ${fact("Prises",rs.length,`♂ ${m} · ♀ ${rs.length-m}`)}
      ${fact("Espèces",Object.keys(by).length,esc(maps.join(", ")))}
      ${fact("Poids total",kg(sum(r=>r.w)))}
      ${fact("Plus grosse prise",kg(big.w),esc(spName(big.sp)))}
      ${fact("Qualité moyenne",fmt(sum(r=>r.q)/rs.length*100,1)+" %",`Meilleure : ${fmt(bq.q*100,1)} %, ${esc(spName(bq.sp))}`)}
      ${fact("Chasse moyenne",fmt(sum(r=>r.s)/rs.length,1)+" ★")}
      ${fact("Meilleur trophée",bt?tierTag(bt):"—")}
      ${fact("De la 1re à la dernière",rs.length>1?`${time(rs[0])} – ${time(rs[rs.length-1])}`:time(rs[0]))}
    </div>
    <h3 style="margin:16px 0 8px">Animaux chassés</h3>
    <div class="dsp">${Object.entries(by).sort((a,b)=>b[1].length-a[1].length||spName(a[0]).localeCompare(spName(b[0]),"fr")).map(([k,l])=>{
      const t = Math.max(...l.map(r=>r.t||0)), ml = l.filter(r=>r.sex==="M").length, best = l.reduce((a,b)=>b.w>a.w?b:a);
      const rares = [...new Set(l.filter(r=>r.v).map(r=>RARE[r.v]||r.v))];
      return `<div class="rcard taxi" style="${t?tierVar(t):""}">${iconHTML(k)}<div><b>${l.length} × ${esc(spName(k))}</b>${rares.map(v=>` <span class="chip rare">${esc(v)}</span>`).join("")}
        <div class="st">♂ ${ml} · ♀ ${l.length-ml} · max ${kg(best.w)}</div>${t?`<div class="st">${tierTag(t)}</div>`:""}</div></div>`; }).join("")}</div>`;
  }
  function detail(rs){
    return `<div class="tablebox"><table><thead><tr><th>#</th><th>Heure</th><th>Espèce</th><th>Sexe</th><th>Poids</th><th>Qualité</th><th>Tir mortel</th><th>Chasse</th><th>Trophée</th><th>Score</th><th>Heure (jeu)</th><th>Carte</th></tr></thead><tbody>
      ${rs.map(r=>`<tr><td class="num">${r.n}</td><td>${time(r)}</td><td>${esc(spName(r.sp))}${rare(r)}</td><td>${r.sex==="M"?"Mâle":"Femelle"}</td>
        <td class="num">${kg(r.w)}</td><td class="num">${fmt(r.q*100,2)} %</td><td>${esc(organName(r.o))}</td><td><span class="stars">${stars(r.s)}</span></td>
        <td><span class="stars">${stars(r.t||0)}</span></td><td class="num">${scoreTxt(r)}</td><td class="num">${r.gt}</td><td>${esc(mapName(r.map))}</td></tr>`).join("")}
    </tbody></table></div>`;
  }
  function render(){
    const rs = R.filter(r=>r.d.slice(0,10)===day), view = prefs.dayView==="detail" ? "detail" : "resume";
    $("dayTitle").textContent = new Date(day+"T12:00:00").toLocaleDateString("fr-FR",{weekday:"long",day:"numeric",month:"long",year:"numeric"});
    if(pick.value!==day) pick.value = day;
    $("dayPrev").disabled = !keys.some(k=>k<day); $("dayNext").disabled = !keys.some(k=>k>day);
    document.querySelectorAll("[data-dayview]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.dayview===view));
    document.querySelectorAll(".dbar").forEach(g=>g.setAttribute("aria-pressed",g.dataset.day===day));
    $("dayBody").innerHTML = !rs.length ? `<div class="empty">Aucune prise ce jour-là.</div>` : view==="detail" ? detail(rs) : summary(rs);
  }
  function go(k){
    if(!k) return;
    day = k;
    try { if(k===latest) sessionStorage.removeItem(DAY); else sessionStorage.setItem(DAY,k); } catch(e) {}
    render();
  }
  if(!latest){ $("dayPanel").hidden = true; return; }
  $("dayPrev").onclick = ()=>go(keys.filter(k=>k<day).pop());
  $("dayNext").onclick = ()=>go(keys.find(k=>k>day));
  pick.addEventListener("change",()=>go(pick.value));
  document.querySelectorAll("[data-dayview]").forEach(b=>b.onclick=()=>{ prefs.dayView=b.dataset.dayview; savePrefs(); render(); });
  $("dayPng").onclick = async e => { const b = e.currentTarget; b.disabled = true; b.textContent = "Création…";
    try { await huntCard(day); b.textContent = "Image enregistrée"; } catch(err) { console.error(err); b.textContent = "Export impossible"; }
    setTimeout(()=>{ b.disabled = false; b.textContent = "Exporter en PNG"; },2500); };
  $("days").addEventListener("click",e=>{ const g=e.target.closest(".dbar"); if(g) go(g.dataset.day); });
  $("days").addEventListener("keydown",e=>{ const g=e.target.closest(".dbar"); if(g&&(e.key==="Enter"||e.key===" ")){ e.preventDefault(); go(g.dataset.day); } });
  render();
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
/* Progression des trophées par carte du jeu : trophées exacts obtenus par espèce sur cette carte (un Or ne compte pas pour l'Argent) */
(function(){
  const got = {};   /* carte → espèce → nombre de prises par trophée (indice 0 = sans trophée) */
  R.forEach(r=>{ const g=regionOf(r.map); if(g){ const b=(got[g] ||= {}); (b[r.sp] ||= [0,0,0,0,0,0])[Math.min(5,r.t||0)]++; } });
  const box = document.getElementById("mapProg");
  box.innerHTML = Object.entries(REGIONS).map(([g,[name,dlc]])=>{
    const b = got[g]||{}, tiers = k => b[k] ? [1,2,3,4,5].filter(n=>b[k][n]) : [], l = [...new Set([...GAME_SPECIES.filter(k=>regionsOf(k).includes(g)), ...Object.keys(b)])];
    const rows = [1,2,3,4,5].map(n=>{ const c=l.filter(k=>b[k]&&b[k][n]).length;
      return `<div class="mrow ${c===l.length?"full":""}" style="${tierVar(n)}"><span class="lab">${n}★ ${TIERS[n][0]}</span><div class="track"><div class="fill" style="width:${c/l.length*100}%"></div></div><b>${c}/${l.length}</b></div>`; }).join("");
    const list = l.slice().sort((x,y)=>tiers(y).length-tiers(x).length || !!b[y]-!!b[x] || spName(x).localeCompare(spName(y),"fr")).map(k=>
      `<button data-open="${k}"><span>${esc(spName(k))}</span>${b[k]?`<span class="mdots">${[1,2,3,4,5].map(n=>`<i class="${b[k][n]?"on":""}" style="${tierVar(n)}" title="${TIERS[n][0]} : ${b[k][n]||"à décrocher"}">${n}★</i>`).join("")}</span>`:`<span class="note">Pas encore chassé ici</span>`}</button>`).join("");
    return `<div class="mapc ${Object.keys(b).length?"":"none"}"><h3>${esc(name)}${dlc?` <span class="dlc">DLC</span>`:""}</h3>
      <div class="note">${Object.keys(b).length} / ${l.length} espèces chassées</div>${rows}
      <details data-map="${g}" ${(prefs.mapOpen||[]).includes(g)?"open":""}><summary>Voir les ${l.length} espèces</summary><div class="mlist">${list}</div></details></div>`; }).join("");
  box.addEventListener("click",e=>{ const o=e.target.closest("[data-open]"); if(o) openSpecies(o.dataset.open); });
  box.querySelectorAll("details").forEach(d=>d.addEventListener("toggle",()=>{ prefs.mapOpen=[...box.querySelectorAll("details[open]")].map(x=>x.dataset.map); savePrefs(); }));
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

/* ===== Meilleurs et pires ===== */
(function(){
  const dur = s => { const m=Math.round(s/60); return s<60 ? Math.round(s)+" s" : m<60 ? m+" min" : m<1440 ? Math.floor(m/60)+" h "+String(m%60).padStart(2,"0") : Math.floor(m/1440)+" j "+Math.floor(m%1440/60)+" h"; };
  const dist = m => m>=1000 ? fmt(m/1000,2)+" km" : Math.round(m)+" m";
  const an = a => a+" an"+(a>1?"s":""), all = R.filter(r=>r.a!=null);
  const M = [
    ["Score de trophée","Meilleur","Pire",r=>r.sc,r=>String(Math.round(r)),1,all.filter(r=>r.t&&r.sc)],
    ["Âge de l'animal","Plus vieux","Plus jeune",r=>r.a,an,1,all],
    ["Prix de vente","Plus cher","Moins cher",r=>r.p,x=>String(Math.round(x)),1,all],
    ["Temps pour le retrouver (jeu)","Plus rapide","Plus long",r=>r.tr,dur,-1,all.filter(r=>r.tr>=0)],
    ["Distance parcourue après le tir","Plus courte","Plus longue",r=>r.fl,dist,-1,all.filter(r=>r.fl>=0)]
  ];
  const line = (lab,l,val,show,dir) => { const b=l.reduce((x,y)=>dir*val(y)>dir*val(x)?y:x), same=l.filter(r=>show(val(r))===show(val(b))).length-1;
    return `<div class="l"><span>${lab}</span><b>${show(val(b))}</b><div class="note">${esc(spName(b.sp))} ${b.sex==="M"?"♂":"♀"} · ${b.date.toLocaleDateString("fr-FR")}${same?` · et ${same} autre${same>1?"s":""}`:""}</div></div>`; };
  document.getElementById("recs").innerHTML = M.filter(m=>m[6].length).map(([t,a,b,val,show,dir,l])=>`<div class="rec"><h4>${t}</h4>${line(a,l,val,show,dir)}${line(b,l,val,show,-dir)}</div>`).join("") || `<div class="note">Aucune prise pour l'instant.</div>`;
})();
/* ===== La plus belle tuerie ===== */
/* L'horloge du jeu avance 4 fois plus vite que la vraie. Elle repart de zéro à chaque nouvelle partie : on ne mélange pas les parties. */
const COMBO = (function(){
  const SPEED = 4, LATER = 1800*SPEED, K = [], cache = {}; let game = 0, last = 0;
  R.forEach(r=>{ const pick = (r.gk||0)+r.tr; if(pick<last-1) game++; last = pick; if(r.gk) K.push({r,game,t:r.gk/SPEED}); });
  K.sort((a,b)=>a.game-b.game||a.t-b.t);
  const better = (a,b) => !b || a.n>b.n || a.n===b.n&&a.span<b.span;
  /* toutes les séries d'au moins 2 prises qui tiennent dans m minutes, chacune la plus longue possible à partir de son dernier tir */
  const all = m => cache[m] ||= K.map((x,j)=>{ let i=j; while(i&&K[i-1].game===x.game&&x.t-K[i-1].t<=m*60) i--;
    const l = K.slice(i,j+1);
    /* date des tirs : celle du ramassage le plus rapide, moins le temps écoulé depuis le tir */
    const q = l.reduce((a,b)=>b.r.tr<a.r.tr?b:a).r, when = new Date(q.date-q.tr/SPEED*1000);
    return {n:l.length, span:x.t-l[0].t, l, q, when, sure:q.tr<=LATER, day:`${when.getFullYear()}-${String(when.getMonth()+1).padStart(2,"0")}-${String(when.getDate()).padStart(2,"0")}`}; }).filter(c=>c.n>1);
  const top = l => l.reduce((b,c)=>better(c,b)?c:b,null);
  return {LATER, best:m=>top(all(m)),
    /* meilleur combo du jour, et le record à battre ce jour-là (celui de tous les jours d'avant) */
    ofDay(m,day){ const c = top(all(m).filter(x=>x.sure&&x.day===day)), old = top(all(m).filter(x=>x.day<day)); return {c, old, record:!!c&&(!old||c.n>old.n)}; },
    dur(s){ s = Math.max(1,Math.round(s)); return s<60 ? `${s} s` : `${Math.floor(s/60)} min${s%60?` ${String(s%60).padStart(2,"0")} s`:""}`; }};
})();
(function(){
  const {LATER,best,dur} = COMBO;
  document.getElementById("combos").innerHTML = [1,5,10].map(m=>{ const b = best(m);
    if(!b) return `<div><h3><span>${m} minute${m>1?"s":""}</span></h3><div class="note">Pas encore de combo.</div></div>`;
    const {q,when} = b, sp = {}; b.l.forEach(x=>sp[x.r.sp]=(sp[x.r.sp]||0)+1);
    return `<div><h3><span>${m} minute${m>1?"s":""}</span></h3><div class="big">${b.n} prises en ${dur(b.span)}</div>
      <div class="note">${q.tr<=LATER?"Le ":"Avant le "}${when.toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})} · ${esc(mapName(q.map))}<br>${Object.entries(sp).sort((x,y)=>y[1]-x[1]).map(([k,n])=>`${n} × ${esc(spName(k))}`).join(", ")}</div>
      <ol tabindex="0" aria-label="Détail du combo en ${m} minute${m>1?"s":""}">${b.l.map(x=>`<li>${iconHTML(x.r.sp)}<div><b>${esc(spName(x.r.sp))} ${x.r.sex==="M"?"♂":"♀"}</b>${x.r.v?` <span class="chip rare">${esc(RARE[x.r.v]||x.r.v)}</span>`:""}<div class="note">${x===b.l[0]?"Premier tir":x.t-b.l[0].t<.5?"Au même moment":"+ "+dur(x.t-b.l[0].t)} · ${esc(organName(x.r.o))} · ${kg(x.r.w)}${x.r.t?` · <span class="stars">${"★".repeat(x.r.t)}</span>`:""}${x.r.tr>LATER?"<br>Récupéré bien plus tard":""}</div></div></li>`).join("")}</ol></div>`; }).join("");
})();
/* ===== Carte de chasse : résumé d'un jour en PNG ===== */
async function huntCard(day){
  const rs = R.filter(r=>r.d.slice(0,10)===day); if(!rs.length) throw new Error("aucune prise ce jour-là");
  const W = 1080, P = 56, IN = W-2*P, DISP = '"Barlow Condensed","Arial Narrow",sans-serif', BODY = '"Barlow","Segoe UI",sans-serif';
  const INK = "#ece6d8", MUTED = "#a3a99b", GOLD = "#d9b15f", RARE_C = "#c79bf0";
  if(document.fonts) await Promise.all([`500 40px ${DISP}`,`600 40px ${DISP}`,`400 20px ${BODY}`,`500 20px ${BODY}`].map(f=>document.fonts.load(f,"Aé★").catch(()=>{})));
  const by = {}; rs.forEach(r=>(by[r.sp] ||= []).push(r));
  const kinds = Object.entries(by).sort((a,b)=>b[1].length-a[1].length||spName(a[0]).localeCompare(spName(b[0]),"fr"));
  /* sans width/height, certains navigateurs ne dessinent pas un SVG dans un canvas */
  const pics = {}; await Promise.all(kinds.map(([k])=>ICONS[k]&&new Promise(ok=>{ const im = new Image(); im.onload = ()=>{ pics[k]=im; ok(); }; im.onerror = ok;
    im.src = ICONS[k].replace("%3Csvg%20","%3Csvg%20width%3D%22512%22%20height%3D%22512%22%20"); })));
  const star = r => [r.v?1:0, r.t||0, scorePart(r.sp,r.sc), r.w], hero = rs.reduce((a,b)=>{ const x=star(a), y=star(b), i=x.findIndex((v,n)=>v!==y[n]); return i>=0&&y[i]>x[i]?b:a; });
  const recs = [1,5,10].map(m=>({m,...COMBO.ofDay(m,day)})), combos = recs.some(x=>x.c), won = recs.filter(x=>x.record).length;
  const maps = [...new Set(rs.map(r=>mapName(r.map)).filter(Boolean))].join(", "), hour = r => r.date.toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"});
  const rowH = 92, rows = Math.ceil(kinds.length/2), H = 262+118+58+176+(combos?308:0)+66+rows*(rowH+12)+78;
  const cv = document.createElement("canvas"), S = 2; cv.width = W*S; cv.height = H*S; const c = cv.getContext("2d"); c.scale(S,S);
  const text = (s,x,y,{font=`400 20px ${BODY}`,color=INK,align="left",space=0,max=0}={}) => { c.font=font; c.fillStyle=color; c.textAlign=align; if("letterSpacing" in c) c.letterSpacing=space+"px";
    if(max&&c.measureText(s).width>max){ while(s.length>1&&c.measureText(s+"…").width>max) s=s.slice(0,-1).trimEnd(); s+="…"; } c.fillText(s,x,y); return c.measureText(s).width; };
  const box = (x,y,w,h,edge="rgba(214,190,140,.2)",fill="rgba(0,0,0,.22)") => { c.fillStyle=fill; c.fillRect(x,y,w,h); c.strokeStyle=edge; c.lineWidth=1; c.strokeRect(x+.5,y+.5,w-1,h-1); };
  const icon = (k,x,y,d,edge=GOLD) => { c.beginPath(); c.arc(x+d/2,y+d/2,d/2-1,0,7); c.fillStyle="rgba(217,177,95,.12)"; c.fill(); c.strokeStyle=edge; c.lineWidth=2; c.stroke();
    const im = pics[k]; if(im){ const s=d*.7, r=Math.min(s/im.width,s/im.height), w=im.width*r, h=im.height*r; c.drawImage(im,x+(d-w)/2,y+(d-h)/2,w,h); } else text(initials(k),x+d/2,y+d*.62,{font:`600 ${d*.36}px ${DISP}`,color:GOLD,align:"center"}); };
  /* médaille de record : rubans rouges, couronne dorée dentelée, cœur rouge et étoile */
  const medal = (x,y,r) => { c.save(); c.translate(x,y); const shine = (a,b,...cols) => { const g=c.createLinearGradient(-r*.7,a,r*.7,b); cols.forEach((k,i)=>g.addColorStop(i/(cols.length-1),k)); return g; };
    const poly = (n,out,inn,rot=-Math.PI/2) => { c.beginPath(); for(let i=0;i<n*2;i++){ const a=rot+i*Math.PI/n, d=i%2?inn:out; c.lineTo(Math.cos(a)*d,Math.sin(a)*d); } c.closePath(); };
    [-1,1].forEach(s=>{ c.save(); c.rotate(-s*.3); c.beginPath(); c.moveTo(-r*.3,r*.5); c.lineTo(r*.3,r*.5); c.lineTo(r*.3,r*1.62); c.lineTo(0,r*1.38); c.lineTo(-r*.3,r*1.62); c.closePath(); c.fillStyle=s<0?"#8f1c1c":"#b32424"; c.fill();
      c.fillStyle="#e6bd52"; c.fillRect(-r*.23,r*.5,r*.06,r*.98); c.fillRect(r*.17,r*.5,r*.06,r*.98); c.restore(); });
    c.shadowColor="rgba(0,0,0,.55)"; c.shadowBlur=14; c.shadowOffsetY=4; poly(20,r,r*.88); c.fillStyle=shine(-r,r,"#fff0b8","#e6bd52","#a9761f","#f0cf73"); c.fill(); c.shadowColor="transparent";
    c.beginPath(); c.arc(0,0,r*.74,0,7); c.fillStyle="#7a5314"; c.fill();
    const g=c.createRadialGradient(-r*.25,-r*.3,r*.05,0,0,r*.7); g.addColorStop(0,"#ef5a4a"); g.addColorStop(.55,"#c0241f"); g.addColorStop(1,"#7c1010"); c.beginPath(); c.arc(0,0,r*.69,0,7); c.fillStyle=g; c.fill();
    c.beginPath(); c.arc(0,0,r*.6,0,7); c.strokeStyle="rgba(255,226,140,.65)"; c.lineWidth=r*.03; c.stroke();
    poly(5,r*.46,r*.19); c.fillStyle=shine(-r*.4,r*.4,"#fff4c8","#e6bd52","#c08a2c"); c.fill(); c.restore(); };
  const title = (s,y) => text(s.toUpperCase(),P,y,{font:`500 26px ${DISP}`,color:GOLD,space:3});
  const tier = r => r.t ? {s:"★".repeat(r.t)+" "+TIERS[r.t][0],color:TIERS[r.t][1]} : null;

  const bg = c.createLinearGradient(0,0,0,H); bg.addColorStop(0,"#1d2b24"); bg.addColorStop(.45,"#121a16"); bg.addColorStop(1,"#0f1512"); c.fillStyle=bg; c.fillRect(0,0,W,H);
  c.strokeStyle=GOLD; c.lineWidth=2; c.strokeRect(20,20,W-40,H-40); c.strokeStyle="rgba(217,177,95,.3)"; c.lineWidth=1; c.strokeRect(28.5,28.5,W-57,H-57);
  let y = 92; text("CARNET DU CHASSEUR",P,y,{font:`500 24px ${DISP}`,color:GOLD,space:5});
  const date = new Date(day+"T12:00:00").toLocaleDateString("fr-FR",{weekday:"long",day:"numeric",month:"long",year:"numeric"});
  y += 76; text(date[0].toUpperCase()+date.slice(1),P,y,{font:`600 68px ${DISP}`,max:IN});
  y += 42; text(maps+(rs.length>1?`  ·  de ${hour(rs[0])} à ${hour(rs[rs.length-1])}`:`  ·  ${hour(rs[0])}`),P,y,{font:`400 24px ${BODY}`,color:MUTED,max:IN});
  y = 262;
  const males = rs.filter(r=>r.sex==="M").length, tops = rs.filter(r=>r.t>=3).length;
  [["Prises",rs.length,`♂ ${males}  ·  ♀ ${rs.length-males}`],["Espèces",kinds.length,""],["Poids total",kg(rs.reduce((s,r)=>s+r.w,0)),""],["Trophées ★★★ et +",tops,""]].forEach(([l,v,sub],i)=>{ const w=(IN-36)/4, x=P+i*(w+12);
    box(x,y,w,118); text(l.toUpperCase(),x+18,y+32,{font:`500 17px ${DISP}`,color:MUTED,space:1.5}); text(String(v),x+18,y+80,{font:`600 46px ${DISP}`,max:w-30}); if(sub) text(sub,x+18,y+104,{font:`400 17px ${BODY}`,color:MUTED}); });
  y += 118+58; title("Prise du jour",y-2); y += 16;
  const ht = tier(hero); box(P,y,IN,128,ht?ht.color:GOLD); icon(hero.sp,P+20,y+16,96,ht?ht.color:GOLD);
  text(`${spName(hero.sp)} ${hero.sex==="M"?"♂":"♀"}`,P+140,y+54,{font:`600 40px ${DISP}`,max:IN-420});
  text([kg(hero.w),hero.sex==="M"?`qualité ${fmt(hero.q*100,1)} %`:"",hero.a?`${hero.a} an${hero.a>1?"s":""}`:"",hero.v?RARE[hero.v]||hero.v:""].filter(Boolean).join("  ·  "),P+140,y+92,{font:`400 22px ${BODY}`,color:hero.v?RARE_C:MUTED,max:IN-420});
  if(ht){ text(ht.s,W-P-24,y+54,{font:`600 30px ${DISP}`,color:ht.color,align:"right"}); if(hero.sc) text(`score ${fmt(hero.sc,0)}`,W-P-24,y+92,{font:`400 22px ${BODY}`,color:MUTED,align:"right"}); }
  y += 160;
  if(combos){ y += 40; title(won?`Plus belle tuerie du jour : ${won>1?won+" nouveaux records":"nouveau record"} !`:"Plus belle tuerie du jour",y-2); y += 16; const w=(IN-24)/3;
    recs.forEach(({m,c:b,old,record},i)=>{ const x=P+i*(w+12); box(x,y,w,236,record?GOLD:undefined,record?"rgba(217,177,95,.1)":undefined);
      text(`EN ${m} MINUTE${m>1?"S":""}`,x+18,y+34,{font:`500 19px ${DISP}`,color:record?GOLD:MUTED,space:2});
      if(b){ const sp={}; b.l.forEach(k=>sp[k.r.sp]=(sp[k.r.sp]||0)+1); text(`${b.n} prises`,x+18,y+86,{font:`600 50px ${DISP}`,max:w-(record?150:36)});
        text(`en ${COMBO.dur(b.span)}`,x+18,y+116,{font:`400 20px ${BODY}`,color:MUTED,max:w-(record?150:36)});
        text(Object.entries(sp).sort((p,q)=>q[1]-p[1]).map(([k,n])=>`${n} × ${spName(k)}`).join(", "),x+18,y+166,{font:`400 18px ${BODY}`,max:w-36}); }
      else text("Pas de combo",x+18,y+82,{font:`500 34px ${DISP}`,color:MUTED,max:w-36});
      /* pour battre le record, il faut une prise de plus que lui */
      const miss = old&&!record ? old.n+1-(b?b.n:1) : 0, note = record ? ["Nouveau record !",old?`L'ancien était de ${old.n} prises`:"C'est le tout premier"] : miss ? [`Il manquait ${miss} prise${miss>1?"s":""}`,`pour battre le record de ${old.n}`] : [];
      note.forEach((s,n)=>text(s,x+18,y+196+n*24,{font:`${n?400:500} ${n?17:19}px ${BODY}`,color:n?MUTED:record?GOLD:"#e08a72",max:w-36}));
      if(record) medal(x+w-74,y+64,52); });
    y += 236+16; }
  y += 40; title("Tableau de chasse",y-2); y += 26;
  kinds.forEach(([k,l],i)=>{ const w=(IN-12)/2, x=P+(i%2)*(w+12), yy=y+Math.floor(i/2)*(rowH+12), b=l.reduce((a,r)=>(r.t||0)>(a.t||0)?r:a), bt=tier(b), m=l.filter(r=>r.sex==="M").length, big=Math.max(...l.map(r=>r.w)), rares=[...new Set(l.filter(r=>r.v).map(r=>RARE[r.v]||r.v))];
    box(x,yy,w,rowH,rares.length?RARE_C:undefined); icon(k,x+14,yy+14,64,rares.length?RARE_C:bt?bt.color:GOLD);
    text(`${l.length} × ${spName(k)}`,x+94,yy+40,{font:`600 27px ${DISP}`,max:w-114-(bt?bt.s.split(" ")[0].length*24:0)}); if(bt) text("★".repeat(b.t),x+w-16,yy+39,{font:`500 22px ${BODY}`,color:bt.color,align:"right"});
    text([`♂ ${m}`,`♀ ${l.length-m}`,`max ${kg(big)}`,...rares].join("  ·  "),x+94,yy+68,{font:`400 18px ${BODY}`,color:rares.length?RARE_C:MUTED,max:w-110}); });
  text("Way of the Hunter",W/2,H-46,{font:`500 18px ${DISP}`,color:MUTED,align:"center",space:3});
  const blob = await new Promise((ok,no)=>cv.toBlob(b=>b?ok(b):no(new Error("image vide")),"image/png"));
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `chasse-${day}.png`; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(a.href),10000);
}
/* ===== Panthéon de la honte ===== */
(function(){
  const day = r => r.d ? new Date(r.d).toLocaleDateString("fr-FR") : "", pts = r => r.sc?`score ${fmt(r.sc,0)}`:"";
  const st = n => `<span class="stars">${"★".repeat(n)}</span>`;
  const worst = (a,b) => (b.t||0)-(a.t||0) || scorePart(b.sp,b.sc)-scorePart(a.sp,a.sc) || b.w-a.w;
  /* mâle prometteur tué trop jeune : ce qu'il aurait valu à l'âge maximum, avec la même qualité */
  const young = R.filter(r=>r.sex==="M"&&r.t&&r.sc).map(r=>{ const rule=scoreRule(r.sp); if(!rule||r.a>=rule[1]) return null;
    const top=Math.round(scoreAt(rule,r.q,rule[1])), o=rankOdds(r.sp,top); return {...r,top,o,lost:top-r.sc}; }).filter(x=>x&&x.o.n>=4&&x.o.n>x.t).sort((a,b)=>b.o.n-a.o.n||b.lost-a.lost);
  const C = [
    ["Abandonnés sur place","Tirés mais jamais récupérés : ils ont pourri dans la nature.", LOST.slice().sort(worst), r=>r.t?`${st(r.t)} ${pts(r)}`:"Pas de trophée"],
    ["Tués trop jeunes","Ils promettaient ★★★★ ou ★★★★★, mais tu ne les as pas laissés grandir.", young, r=>`${day(r)} · ${r.a} an${r.a>1?"s":""} · ${st(r.t)} ${pts(r)}<br>Âgé, il aurait fait ${r.top} : ${r.o.p>=.995?"":"sans doute "}${st(r.o.n)}`],
    ["Carnage","0★ au classement de chasse : tu n'as presque rien pu en tirer.", R.filter(r=>r.s===0).sort(worst), r=>`${day(r)} · ${r.t?st(r.t)+" "+pts(r)+" · ":""}vendu ${fmt(r.p,r.p?2:0)}`],
    ["Percutés en voiture","Morts sans un seul tir : le trophée est pour le pare-chocs.", R.filter(r=>r.o===0).sort(worst), r=>`${day(r)} · ${r.t?st(r.t)+" "+pts(r)+" · ":""}vendu ${fmt(r.p,r.p?2:0)}`]
  ];
  document.getElementById("shame").innerHTML = C.map(([t,note,l,txt])=>`<div><h3><span>${t}</span><span>${l.length}</span></h3><div class="note">${note}</div>${l.length?`<ol tabindex="0" aria-label="${t}">${l.map(r=>`<li>${iconHTML(r.sp)}<div><b>${esc(spName(r.sp))} ${r.sex==="M"?"♂":"♀"}</b>${r.v?` <span class="chip rare">${esc(RARE[r.v]||r.v)}</span>`:""}<div class="note">${txt(r)}</div></div></li>`).join("")}</ol>`:`<div class="note" style="margin-top:10px">Rien à te reprocher ici.</div>`}</div>`).join("");
})();
/* ===== Prédictions notées avant le tir, comparées aux prises ===== */
const oddsHTML = o => !o ? "–" : o.p>=.995 ? `<span class="stars">${"★".repeat(o.n)}</span>` : `<span class="odds">≈ <i>${"★".repeat(o.n)}</i> ${oddsTxt(o.p)}</span>`;
(function(){
  const $ = id => document.getElementById(id), C = DATA.checks || {links:[],missed:0}, l = C.links.slice().sort((a,b)=>a.d<b.d?1:-1), s = n => n>1?"s":"";
  $("checkNote").textContent = "Le carnet note sa prédiction pour chaque mâle vivant. Quand tu en prélèves un, il le retrouve dans ton journal grâce à son espèce, son âge et sa qualité, puis il compare. Chaque prise resserre aussi les limites entre trophées."
    + (l.length||C.missed ? "" : " Aucune prise à vérifier pour l'instant : laisse le carnet ouvert en mode direct pendant que tu joues.")
    + (C.missed ? ` ${C.missed} mâle${s(C.missed)} prélevé${s(C.missed)} sans prédiction notée avant, donc non compté${s(C.missed)}.` : "");
  if(!l.length) return;
  const ok = x => x.n===x.t, good = l.filter(ok).length, un = l.filter(x=>x.p<.995), hit = un.filter(ok).length, exp = un.reduce((a,x)=>a+x.p,0);
  const gap = l.reduce((a,x)=>a+Math.abs(x.s-x.sc),0)/l.length;
  const box = (t,b,n) => `<div class="rec"><h4>${t}</h4><div class="l"><b>${b}</b><div class="note">${n}</div></div></div>`;
  $("checkSum").innerHTML = box("Bon trophée",`${good} sur ${l.length}`,`${Math.round(good/l.length*100)} % de réussite`)
    + box("Quand il hésitait",un.length?`${hit} sur ${un.length}`:"–",un.length?`Ses pourcentages annonçaient ${fmt(exp)} bonne${s(exp)} réponse${s(exp)}`:"Aucun cas incertain pour l'instant")
    + box("Écart de score",`${fmt(gap)} point${s(gap)}`,"En moyenne, entre le score prédit et le score réel");
  $("checkBox").hidden = false;
  const show = n => { $("checkRows").innerHTML = l.slice(0,n).map(x=>`<tr><td>${new Date(x.d).toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"})}</td><td>${esc(spName(canonSpecies(x.sp,x.map)))}${x.v?` <span class="chip rare">${esc(RARE[x.v]||x.v)}</span>`:""}</td><td class="num">${x.s}</td><td class="num">${fmt(x.sc,0)}</td><td>${oddsHTML(x)}</td><td>${x.t?`<span class="stars">${"★".repeat(x.t)}</span>`:"Aucun"}</td><td>${ok(x)?"✓ Juste":"✗ Raté"}</td></tr>`).join(""); $("checkMore").hidden = l.length<=n; };
  $("checkMore").addEventListener("click",()=>show(l.length));
  show(10);
})();
/* ===== Animaux vivants ===== */
/* Contours des zones nommées, par carte du jeu, en mètres dans le monde du jeu (relevés sur la carte en jeu, à environ 50 m près). */
const ZONES = {np:{"Diablesse":[[-4949,-3083],[-5064,-3342],[-5043,-3754],[-4899,-4185],[-4473,-4763],[-4170,-5143],[-3658,-5391],[-3229,-5230],[-2705,-5567],[-1877,-5527],[-1883,-4609],[-1199,-4120],[-1206,-3173],[-1335,-2313],[-1655,-1933],[-2077,-1972],[-2267,-1583],[-2941,-1887],[-3540,-1991],[-3554,-2509],[-3938,-2993],[-4414,-3067]],"Verger des Pins blancs":[[-1877,-5527],[-873,-5472],[-27,-5486],[554,-5502],[1204,-5159],[1228,-4463],[1140,-3479],[758,-2704],[1001,-2154],[643,-1445],[-53,-1648],[-512,-1540],[-1216,-1654],[-1655,-1933],[-1335,-2313],[-1206,-3173],[-1199,-4120],[-1883,-4609]],"Côtes de Kaniksu":[[1204,-5159],[1434,-5352],[1841,-5509],[2229,-5604],[3391,-5480],[3317,-4890],[3088,-4439],[3083,-3671],[2877,-3453],[2854,-3103],[2489,-2411],[1975,-1848],[1426,-1464],[1051,-787],[470,-877],[643,-1445],[1001,-2154],[758,-2704],[1140,-3479],[1228,-4463]],"Bassin des chutes":[[3391,-5480],[4219,-5451],[4747,-5277],[5189,-5509],[5662,-5196],[5547,-4836],[5540,-3818],[5637,-3005],[5155,-3076],[4396,-2899],[3788,-2682],[3268,-2941],[2854,-3103],[2877,-3453],[3083,-3671],[3088,-4439],[3317,-4890]],"Brise-lames":[[2854,-3103],[3268,-2941],[3788,-2682],[4396,-2899],[5155,-3076],[5637,-3005],[5443,-2423],[5341,-1885],[5195,-1275],[4880,-1485],[4597,-1355],[3874,-1333],[3343,-988],[2568,-947],[2320,-746],[1598,-817],[1387,-956],[1051,-787],[1426,-1464],[1975,-1848],[2489,-2411]],"Bois de coton":[[470,-877],[1051,-787],[1387,-956],[1598,-817],[2320,-746],[2446,-195],[2191,53],[1908,136],[1429,697],[1443,1180],[1499,1750],[1256,1833],[948,1473],[580,1129],[239,978],[727,298],[763,83],[264,-524]],"Pattes courtes":[[2320,-746],[2568,-947],[3343,-988],[3874,-1333],[4597,-1355],[4880,-1485],[5195,-1275],[5369,-885],[5815,-171],[5273,217],[5471,775],[5221,1172],[4828,953],[3947,996],[3522,1317],[2851,1400],[2550,1644],[1879,1894],[1499,1750],[1443,1180],[1429,697],[1908,136],[2191,53],[2446,-195]],"Source des Épines":[[-2267,-1583],[-2077,-1972],[-1655,-1933],[-1216,-1654],[-512,-1540],[-53,-1648],[643,-1445],[470,-877],[264,-524],[763,83],[727,298],[239,978],[-477,1128],[-975,1855],[-1770,2107],[-2723,2337],[-3003,2002],[-3178,1915],[-2433,1153],[-1845,214],[-1615,-22],[-1613,-254],[-1635,-1218]],"Arête des Sheepeaters":[[-4949,-3083],[-4414,-3067],[-3938,-2993],[-3554,-2509],[-3540,-1991],[-2941,-1887],[-2267,-1583],[-2840,-1234],[-2843,-806],[-3110,-444],[-3657,-310],[-4393,149],[-5261,-195],[-5505,-673],[-5504,-834],[-5301,-1141],[-5286,-1695],[-5601,-2083],[-5695,-2242]],"Diable":[[-5261,-195],[-4393,149],[-3657,-310],[-3110,-444],[-2843,-806],[-2840,-1234],[-2267,-1583],[-1635,-1218],[-1613,-254],[-1615,-22],[-1845,214],[-2433,1153],[-3178,1915],[-3621,2173],[-3904,2302],[-3987,2697],[-3932,2910],[-4885,3069],[-5123,2876],[-5464,2739],[-5507,2293],[-5575,1865],[-5766,1446],[-5428,1005],[-5214,680],[-5494,334],[-5369,164]],"Haliwitch":[[-5464,2739],[-5123,2876],[-4885,3069],[-3932,2910],[-3987,2697],[-3904,2302],[-3621,2173],[-3178,1915],[-3003,2002],[-2723,2337],[-2550,2834],[-2411,3046],[-2698,3819],[-3001,4342],[-2747,4839],[-2737,5446],[-3205,5893],[-4525,5689],[-4756,5961],[-4950,5964],[-5503,5812],[-5613,5010],[-5715,4404]],"Bois des cascades":[[-2723,2337],[-1770,2107],[-975,1855],[-477,1128],[239,978],[-62,2329],[-702,3126],[-1074,3346],[-1418,3709],[-1421,4227],[-1135,4598],[-1564,5480],[-2251,5427],[-2737,5446],[-2747,4839],[-3001,4342],[-2698,3819],[-2411,3046],[-2550,2834]],"Estuaire":[[239,978],[580,1129],[948,1473],[1256,1833],[1073,2240],[1091,2793],[925,3314],[361,3834],[-353,3674],[-760,3813],[-936,3816],[-1418,3709],[-1074,3346],[-702,3126],[-62,2329]],"Plaine du Renard sombre":[[1256,1833],[1499,1750],[1879,1894],[2550,1644],[2851,1400],[3522,1317],[3947,996],[4828,953],[5221,1172],[5800,2038],[5441,3051],[5536,3168],[5111,3432],[4458,3507],[4052,3603],[3647,3645],[2887,3972],[2396,3540],[2059,2867],[1091,2793],[1073,2240]],"Greenacres":[[1091,2793],[2059,2867],[2396,3540],[2887,3972],[2260,4446],[2898,4961],[2191,5330],[1801,5551],[1130,5866],[867,5638],[249,5773],[-101,5485],[-925,5834],[-1088,5544],[-1564,5480],[-1135,4598],[-1421,4227],[-1418,3709],[-936,3816],[-760,3813],[-353,3674],[361,3834],[925,3314]],"Creux de Diamant":[[2887,3972],[3647,3645],[4052,3603],[4458,3507],[5111,3432],[5536,3168],[5661,3827],[5660,4041],[5225,4763],[5373,5339],[4833,5395],[4595,5784],[3739,5627],[3089,5316],[2898,4961],[2260,4446]]}};
const inPoly = (x,y,p) => { let c=false; for(let i=0,j=p.length-1;i<p.length;j=i++){ const [xi,yi]=p[i],[xj,yj]=p[j]; if((yi>y)!==(yj>y) && x<(xj-xi)*(y-yi)/(yj-yi)+xi) c=!c; } return c; };
const polyDist = (x,y,p) => Math.min(...p.map(([ax,ay],i)=>{ const [bx,by]=p[(i+1)%p.length], dx=bx-ax, dy=by-ay, t=Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy||1))); return Math.hypot(ax+t*dx-x,ay+t*dy-y); }));
/* zone où se trouve l'animal ; hors des contours, la plus proche */
const zoneOf = (g,x,y) => { const z=ZONES[g]; if(!z||x==null) return ""; return Object.keys(z).find(n=>inPoly(x,y,z[n])) || Object.keys(z).map(n=>[polyDist(x,y,z[n]),n]).sort((a,b)=>a[0]-b[0])[0][1]; };
(function(){
  const $ = id => document.getElementById(id), live = DATA.alive || {map:"",list:[]}, map = mapName(live.map), g = regionOf(live.map), zoned = !!ZONES[g];
  const L = live.list.map(([sp,sex,v,age,q,x,y])=>{ const k=canonSpecies(sp,live.map), rule=sex==="M"?scoreRule(k):null, s=rule?Math.round(scoreAt(rule,q,age)):0; return {sp:k,sex,v,age,q,s,o:s?rankOdds(k,s):null,zone:zoneOf(g,x,y)||map}; });
  if(!L.length){ $("liveNote").textContent = "Aucun animal vivant lu dans cette sauvegarde."; $("liveMain").hidden = true; return; }
  const name = k => spName(k), byName = (a,b)=>name(a).localeCompare(name(b),"fr"), nb = n => n.toLocaleString("fr-FR");
  $("liveTitle").textContent = "Animaux vivants · " + map;
  $("liveNote").textContent = `${nb(L.length)} animaux sur la carte à la dernière sauvegarde du jeu. Seuls les mâles ont une qualité et un trophée. Le score est calculé avec l'âge et la qualité ; « ≈ ★★★ 70 % » veut dire 70 % de chances d'avoir ce trophée.`;
  const rares = L.filter(a=>a.v);
  $("liveRare").innerHTML = rares.map(a=>`<div class="rcard got">${iconHTML(a.sp)}<div><b>${esc(name(a.sp))} ${a.sex==="M"?"♂":"♀"}</b><span class="chip rare">${esc(RARE[a.v]||a.v)}</span><div class="st">${esc(a.zone)} · ${a.age} an${a.age>1?"s":""}${a.sex==="M"?` · ${fmt(a.q*100,1)} %${a.s?` · score ${a.s}`:""}`:""}</div></div></div>`).join("") || `<div class="note">Aucun animal rare en ce moment.</div>`;
  const count = f => L.reduce((o,a)=>{ o[f(a)]=(o[f(a)]||0)+1; return o; },{}), cs = count(a=>a.sp);
  $("liveSp").innerHTML = `<option value="">Toutes les espèces</option>`+Object.keys(cs).sort(byName).map(k=>`<option value="${k}">${esc(name(k))} (${cs[k]})</option>`).join("");
  const cz = count(a=>a.zone);
  $("liveZone").innerHTML = `<option value="">Toutes les zones</option>`+Object.keys(cz).sort((a,b)=>a.localeCompare(b,"fr")).map(z=>`<option value="${esc(z)}">${esc(z)} (${cz[z]})</option>`).join("");
  $("liveZone").hidden = !zoned; if(zoned) $("liveWhere").textContent = "Zone";
  if(zoned){
    const top = {}; L.filter(a=>a.o&&a.o.top>=.1).forEach(a=>(top[a.zone] ||= []).push(a));
    const zs = Object.entries(top).map(([z,l])=>[z,l,l.reduce((s,a)=>s+a.o.top,0)]).sort((a,b)=>b[2]-a[2]), n = zs.reduce((s,z)=>s+z[1].length,0);
    $("topPanel").hidden = false;
    $("topNote").textContent = n ? `${n} mâle${n>1?"s":""} avec au moins 10 % de chances d'être ★★★★★, rangé${n>1?"s":""} par zone, la plus prometteuse d'abord. C'est leur place à la dernière sauvegarde du jeu : ils ont pu bouger.` : "Aucun mâle avec de vraies chances d'être ★★★★★ en ce moment.";
    $("topZones").innerHTML = zs.map(([z,l])=>`<div class="rec"><h4>${esc(z)} · ${l.length}</h4>${l.sort((a,b)=>b.o.top-a.o.top||scorePart(b.sp,b.s)-scorePart(a.sp,a.s)).map(a=>`<div class="l"><b style="font-size:1rem">${esc(name(a.sp))} ♂</b><div class="note">score ${a.s} · ${a.age} ans · ${oddsTxt(a.o.top)} de chances</div></div>`).join("")}</div>`).join("");
  }
  const saved = prefs.live||{}, F = {sp:$("liveSp"),zone:$("liveZone"),sex:$("liveSex"),sort:$("liveSort")};
  for(const k in F) if([...F[k].options].some(o=>o.value===saved[k])) F[k].value = saved[k];
  let max = 40;
  function render(){
    const l = L.filter(a=>(!F.sp.value||a.sp===F.sp.value)&&(!F.zone.value||a.zone===F.zone.value)&&(!F.sex.value||a.sex===F.sex.value));
    l.sort((a,b)=>F.sort.value==="s" ? (b.o?b.o.n:0)-(a.o?a.o.n:0)||scorePart(b.sp,b.s)-scorePart(a.sp,a.s)||b.q-a.q : F.sort.value==="a" ? b.age-a.age||b.q-a.q : b.q-a.q||b.age-a.age);
    $("liveCount").textContent = `${nb(l.length)} ${l.length>1?"animaux":"animal"}`;
    $("liveRows").innerHTML = l.slice(0,max).map(a=>`<tr><td>${esc(name(a.sp))}${a.v?` <span class="chip rare">${esc(RARE[a.v]||a.v)}</span>`:""}</td><td>${a.sex==="M"?"Mâle":"Femelle"}</td><td class="num">${a.age} an${a.age>1?"s":""}</td><td class="num">${a.sex==="M"?fmt(a.q*100,1)+" %":"–"}</td><td class="num">${a.s||"–"}</td><td>${oddsHTML(a.o)}</td><td>${esc(a.zone)}</td></tr>`).join("") || `<tr><td colspan="7" class="note">Aucun animal avec ces filtres.</td></tr>`;
    $("liveMore").hidden = l.length<=max;
  }
  for(const k in F) F[k].addEventListener("change",()=>{ max=40; prefs.live=Object.fromEntries(Object.entries(F).map(([n,e])=>[n,e.value])); savePrefs(); render(); });
  $("liveMore").addEventListener("click",()=>{ max+=100; render(); });
  render();
})();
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
    <td>${esc(organName(r.o))}</td><td><span class="stars">${stars(r.s)}</span></td><td><span class="stars">${stars(r.t||0)}</span></td><td class="num">${scoreTxt(r)}</td><td class="num">${r.gt}</td><td>${esc(mapName(r.map))}</td></tr>`).join("");
}
fsp.addEventListener("change",()=>{showAll=false;renderRows();});

/* ===== Catalogue des cartes : familles, espèces du jeu (g = code du jeu) et autres espèces ===== */
/* [nom latin, nom français, page Wikipédia (anglais), poids, taille, où il vit, statut UICN, anecdote, code du jeu] */
const FAMILIES = [
 {id:"cervides", name:"Cervidés", emoji:"🦌", color:"#b07a45", desc:"Cerfs, daims, chevreuils et rennes : les seuls animaux dont les bois tombent et repoussent chaque année.", sp:[
  ["Alces alces","Orignal","Moose","380–700 kg","1,7–2,1 m au garrot","Forêts boréales d'Amérique du Nord et d'Eurasie","LC","Il plonge jusqu'à 5 m sous l'eau pour brouter les plantes aquatiques.","AlcesAmericanus"],
  ["Cervus canadensis","Wapiti","Elk","250–450 kg","1,3–1,5 m au garrot","Amérique du Nord, Asie centrale et orientale","LC","Son brame, très aigu, ressemble plus à un sifflement qu'à un rugissement.","CervusCanadensis"],
  ["Odocoileus virginianus","Cerf à queue blanche","White-tailed deer","45–135 kg","0,8–1,1 m au garrot","Du Canada jusqu'au nord de l'Amérique du Sud","LC","Il lève sa queue blanche comme un drapeau pour alerter les autres.","OdocoileusVirginianus"],
  ["Odocoileus hemionus","Cerf mulet","Mule deer","50–150 kg","0,8–1,1 m au garrot","Ouest de l'Amérique du Nord","LC","Pour fuir, il bondit sur ses quatre pattes à la fois, comme un ressort.","OdocoileusHemionus"],
  ["Cervus elaphus","Cerf élaphe","Red deer","100–250 kg","1–1,4 m au garrot","Europe, Afrique du Nord, Asie occidentale","LC","Ses bois peuvent pousser de 2 cm par jour au printemps.","CervusElaphus"],
  ["Dama dama","Daim","Fallow deer","40–100 kg","0,8–1 m au garrot","Europe, introduit dans le monde entier","LC","Ce sont les Romains et les Normands qui l'ont répandu en Europe.","DamaDama"],
  ["Capreolus capreolus","Chevreuil","Roe deer","15–35 kg","0,6–0,8 m au garrot","Toute l'Europe et l'Asie Mineure","LC","Son embryon peut « mettre sa croissance en pause » pendant plusieurs mois.","CapreolusCapreolus"],
  ["Rangifer tarandus","Renne","Reindeer","80–180 kg","0,9–1,4 m au garrot","Toundra et taïga arctiques","VU","C'est le seul cervidé dont les femelles portent aussi des bois.","RangiferTarandusTarandus"],
  ["Cervus nippon","Cerf sika","Sika deer","30–70 kg","0,5–1,1 m au garrot","Asie de l'Est, introduit en Europe","LC","À Nara, au Japon, plus de 1 000 sikas en liberté saluent les touristes.","CervusNippon"],
  ["Axis axis","Cerf axis","Chital","30–75 kg","0,9 m au garrot","Inde, Népal, Sri Lanka","LC","Il suit les singes langurs pour manger les fruits qu'ils font tomber."],
  ["Rusa unicolor","Sambar","Sambar deer","150–320 kg","1–1,6 m au garrot","Inde, Asie du Sud-Est","VU","C'est la proie favorite du tigre.","RusaUnicolor"],
  ["Elaphurus davidianus","Cerf du père David","Père David's deer","150–200 kg","1,2 m au garrot","Chine (réintroduit)","EW","Disparu à l'état sauvage, il a été sauvé grâce à un troupeau anglais."],
  ["Muntiacus reevesi","Muntjac de Reeves","Reeves's muntjac","10–18 kg","0,5 m au garrot","Chine, Taïwan, introduit en Angleterre","LC","On l'appelle « cerf aboyeur » à cause de son cri."],
  ["Hydropotes inermis","Cerf d'eau chinois","Water deer","9–15 kg","0,5 m au garrot","Chine, Corée","VU","Il n'a pas de bois mais de longues canines qui ressemblent à des crocs de vampire."],
  ["Pudu puda","Pudu du Sud","Southern pudú","6–13 kg","0,35–0,45 m au garrot","Chili, Argentine","NT","C'est l'un des plus petits cerfs du monde, à peine plus grand qu'un chat."],
  ["Blastocerus dichotomus","Cerf des marais","Marsh deer","80–125 kg","1,1–1,2 m au garrot","Marais d'Amérique du Sud","VU","Ses sabots s'écartent et sont palmés pour marcher dans la vase."],
  ["Ozotoceros bezoarticus","Cerf des pampas","Pampas deer","25–40 kg","0,7 m au garrot","Prairies d'Amérique du Sud","NT","Les mâles dégagent une odeur d'ail qu'on sent à plus d'un kilomètre."],
  ["Rucervus duvaucelii","Barasingha","Barasingha","170–280 kg","1,3 m au garrot","Inde, Népal","VU","Son nom veut dire « douze cors » en hindi."],
  ["Rucervus eldii","Cerf d'Eld","Eld's deer","95–150 kg","1,2 m au garrot","Asie du Sud-Est","EN","En Inde, il vit sur des îlots de végétation flottante."],
  ["Axis porcinus","Cerf cochon","Indian hog deer","30–50 kg","0,7 m au garrot","Inde, Asie du Sud-Est","EN","Il fuit tête baissée dans les fourrés, comme un sanglier."],
  ["Elaphodus cephalophus","Élaphode","Tufted deer","17–50 kg","0,6 m au garrot","Chine, Birmanie","NT","Une touffe de poils noirs sur le front cache presque ses petits bois."],
  ["Hippocamelus bisulcus","Huemul","South Andean deer","40–100 kg","0,9 m au garrot","Andes du Chili et d'Argentine","EN","Il figure sur les armoiries du Chili, à côté du condor."],
  ["Mazama americana","Daguet rouge","Red brocket","24–48 kg","0,7 m au garrot","Forêts d'Amérique du Sud","DD","Ses bois ne sont que deux petites pointes, comme des dagues."],
  ["Dama mesopotamica","Daim de Mésopotamie","Persian fallow deer","40–100 kg","0,9 m au garrot","Iran, Israël","EN","On le croyait disparu jusqu'à sa redécouverte en Iran en 1956."],
  ["Cervus albirostris","Cerf de Thorold","Thorold's deer","130–230 kg","1,2 m au garrot","Plateau tibétain","VU","Il vit jusqu'à 5 100 m d'altitude, plus haut que tous les autres cerfs."],
  ["Capreolus pygargus","Chevreuil de Sibérie","Siberian roe deer","30–60 kg","0,8–0,9 m au garrot","Sibérie, Mongolie, Chine","LC","Il est presque deux fois plus lourd que notre chevreuil."],
  ["Rusa timorensis","Cerf rusa","Javan rusa","50–115 kg","1 m au garrot","Indonésie, introduit en Australie","VU","Il nage très bien et colonise les îles à la nage."],
  ["Alces americanus gigas","Orignal d'Alaska","Alaska moose","400–720 kg","1,8–2,1 m au garrot","Alaska, Yukon","—","C'est le plus grand cervidé du monde : ses bois dépassent parfois 1,8 m d'envergure.","AlcesAmericanusGigas"],
  ["Alces alces alces","Élan d'Europe","Eurasian elk","270–550 kg","1,7–2,1 m au garrot","Scandinavie, Finlande, pays baltes, Russie","—","Élan en Europe, orignal au Canada : deux noms pour le même géant.","AlcesAlces"],
  ["Rangifer tarandus groenlandicus","Caribou de la toundra","Barren-ground caribou","60–150 kg","0,9–1,2 m au garrot","Toundra du Canada et de l'Alaska","—","Ses hardes parcourent des centaines de kilomètres à chaque migration.","RangiferTarandusGroenlandicus"],
  ["Cervus canadensis roosevelti","Wapiti de Roosevelt","Roosevelt elk","260–500 kg","1,3–1,6 m au garrot","Côte pacifique, îles d'Alaska (introduit)","—","Le plus massif des wapitis porte le nom du président Theodore Roosevelt.","CervusCanadensisRoosevelti"],
  ["Odocoileus hemionus sitkensis","Cerf de Sitka","Sitka deer","35–90 kg","0,7–0,9 m au garrot","Côtes et îles du sud de l'Alaska","—","Bon nageur, il passe d'une île à l'autre entre les fjords.","OdocoileusHemionusSitkensis"],
  ["Cervus elaphus scoticus","Cerf élaphe de Nouvelle-Zélande","Scottish red deer","90–230 kg","1–1,3 m au garrot","Nouvelle-Zélande (introduit)","—","Il a été introduit au XIXe siècle par les colons britanniques, pour la chasse.","CervusElaphusNZ"]]},
 {id:"bovides", name:"Bovidés", emoji:"🐐", color:"#8c8a6a", desc:"Chèvres, moutons, bisons et antilopes : leurs cornes, jamais perdues, poussent toute la vie.", sp:[
  ["Oreamnos americanus","Chèvre des montagnes","Mountain goat","45–140 kg","0,9–1,2 m au garrot","Rocheuses d'Amérique du Nord","LC","Ce n'est pas une vraie chèvre : son plus proche cousin est le chamois.","OreamnosAmericanus"],
  ["Ovis canadensis","Mouflon canadien","Bighorn sheep","55–140 kg","0,8–1 m au garrot","Rocheuses d'Amérique du Nord","LC","Les cornes d'un vieux mâle peuvent peser plus que tout son squelette.","OvisCanadensis"],
  ["Rupicapra rupicapra","Chamois","Chamois","25–60 kg","0,7–0,8 m au garrot","Alpes, Carpates, Balkans","LC","Il peut sauter 2 m de haut et 6 m de long dans les rochers.","RupicapraRupicapra"],
  ["Ovis gmelini","Mouflon","Mouflon","25–55 kg","0,7 m au garrot","Corse, Sardaigne, introduit en Europe","NT","Ce serait l'un des ancêtres de nos moutons domestiques.","OvisAriesMusimon"],
  ["Bison bison","Bison d'Amérique","American bison","400–1 000 kg","1,5–1,9 m au garrot","Grandes Plaines d'Amérique du Nord","NT","Malgré sa masse, il court à 55 km/h."],
  ["Bison bonasus","Bison d'Europe","European bison","300–900 kg","1,6–1,9 m au garrot","Pologne, Biélorussie (réintroduit)","NT","Tous les bisons d'Europe actuels descendent de 12 animaux de zoo."],
  ["Ovibos moschatus","Bœuf musqué","Muskox","200–400 kg","1,1–1,5 m au garrot","Arctique canadien, Groenland","LC","Face aux loups, le troupeau forme un cercle, cornes vers l'extérieur."],
  ["Capra ibex","Bouquetin des Alpes","Alpine ibex","35–120 kg","0,7–1 m au garrot","Alpes","LC","Il escalade des barrages presque verticaux pour lécher le sel des pierres."],
  ["Capra pyrenaica","Bouquetin ibérique","Iberian ibex","35–80 kg","0,7 m au garrot","Espagne, Portugal","LC","Une sous-espèce, le bucardo, a été le premier animal « dé-éteint » par clonage, pendant 7 minutes."],
  ["Ovis ammon","Argali","Argali","65–180 kg","0,9–1,2 m au garrot","Montagnes d'Asie centrale","NT","C'est le plus grand mouton sauvage du monde."],
  ["Ovis dalli","Mouflon de Dall","Dall sheep","45–90 kg","0,9 m au garrot","Alaska, Yukon","LC","Sa toison blanche le camoufle dans la neige."],
  ["Rupicapra pyrenaica","Isard","Pyrenean chamois","25–45 kg","0,7 m au garrot","Pyrénées, Cantabrie, Apennins","LC","C'est le cousin pyrénéen du chamois."],
  ["Saiga tatarica","Saïga","Saiga antelope","25–50 kg","0,7 m au garrot","Steppes du Kazakhstan et de Mongolie","NT","Son gros nez souple filtre la poussière et réchauffe l'air glacé."],
  ["Syncerus caffer","Buffle d'Afrique","African buffalo","300–900 kg","1–1,7 m au garrot","Afrique subsaharienne","NT","Surnommé « la mort noire », il revient souvent sur ses pas pour charger.","SyncerusCaffer"],
  ["Bos gaurus","Gaur","Gaur","650–1 500 kg","1,7–2,2 m au garrot","Inde, Asie du Sud-Est","VU","C'est le plus grand bovin sauvage du monde."],
  ["Taurotragus oryx","Élan du Cap","Common eland","300–950 kg","1,3–1,8 m au garrot","Afrique de l'Est et australe","LC","Ses genoux font un bruit de claquement quand il marche.","TaurotragusOryx"],
  ["Connochaetes taurinus","Gnou bleu","Blue wildebeest","120–290 kg","1,2–1,4 m au garrot","Savanes d'Afrique de l'Est et australe","LC","Plus d'un million de gnous font chaque année la grande migration du Serengeti.","ConnochaetesTaurinus"],
  ["Oryx gazella","Oryx gazelle","Gemsbok","170–240 kg","1,2 m au garrot","Kalahari, Namibie","LC","Il peut laisser sa température monter à 45 °C pour économiser l'eau.","OryxGazella"],
  ["Eudorcas thomsonii","Gazelle de Thomson","Thomson's gazelle","15–35 kg","0,6 m au garrot","Kenya, Tanzanie","NT","Elle fait des bonds sur place, pattes raides, pour montrer aux prédateurs qu'elle est en forme."],
  ["Kobus ellipsiprymnus","Cobe à croissant","Waterbuck","160–260 kg","1,2–1,3 m au garrot","Afrique subsaharienne","LC","Il a un cercle blanc sur les fesses, comme une cible."],
  ["Aepyceros melampus","Impala","Impala","40–75 kg","0,8–0,9 m au garrot","Afrique de l'Est et australe","LC","Il saute jusqu'à 3 m de haut et 10 m de long."],
  ["Budorcas taxicolor","Takin","Takin","250–400 kg","1–1,4 m au garrot","Himalaya oriental, Chine","VU","Sa légende aurait inspiré le mythe de la Toison d'or."],
  ["Capra falconeri","Markhor","Markhor","30–110 kg","0,7–1,1 m au garrot","Pakistan, Afghanistan","NT","Ses cornes en tire-bouchon mesurent jusqu'à 1,6 m."],
  ["Hemitragus jemlahicus","Tahr de l'Himalaya","Himalayan tahr","35–90 kg","0,6–1 m au garrot","Himalaya, introduit en Nouvelle-Zélande","NT","Le mâle porte une grande crinière qui le fait ressembler à un lion.","HemitragusJemlahicus"],
  ["Bison bison athabascae","Bison des bois","Wood bison","540–1 000 kg","1,7–2 m au garrot","Forêts du Canada et d'Alaska","—","C'est le plus lourd animal terrestre d'Amérique du Nord.","BisonBisonAthabascae"],
  ["Connochaetes gnou","Gnou noir","Black wildebeest","110–180 kg","1,1–1,2 m au garrot","Prairies d'Afrique du Sud","LC","Presque exterminé au XIXe siècle, il a été sauvé par quelques fermiers.","ConnochaetesGnou"],
  ["Tragelaphus strepsiceros","Grand koudou","Greater kudu","120–310 kg","1–1,6 m au garrot","Savanes boisées d'Afrique de l'Est et australe","LC","Les cornes en spirale du mâle dépassent souvent 1,2 m.","TragelaphusStrepsiceros"],
  ["Antidorcas marsupialis","Springbok","Springbok","27–42 kg","0,7–0,9 m au garrot","Sud-ouest de l'Afrique","LC","C'est l'emblème de l'équipe de rugby d'Afrique du Sud.","AntidorcasMarsupialis"],
  ["Capra hircus","Chèvre férale","Feral goat","25–60 kg","0,6–0,8 m au garrot","Nouvelle-Zélande, Australie, îles du monde entier","—","Elle descend de chèvres domestiques retournées à la vie sauvage.","CapraHircus"]]},
 {id:"anatides", name:"Anatidés", emoji:"🦆", color:"#4f8f9a", desc:"Canards, oies et cygnes : des oiseaux d'eau aux pattes palmées et au bec plat.", sp:[
  ["Anas platyrhynchos","Canard colvert","Mallard","0,7–1,6 kg","50–65 cm","Tout l'hémisphère Nord","LC","Presque tous les canards domestiques descendent du colvert.","AnasPlatyrhynchos"],
  ["Aythya affinis","Petit fuligule","Lesser scaup","0,5–1,1 kg","38–48 cm","Amérique du Nord","LC","Il plonge à plus de 10 m pour attraper des mollusques.","AythyaAffinis"],
  ["Anser rossii","Oie de Ross","Ross's goose","1,2–1,6 kg","53–66 cm","Arctique canadien, hiverne aux États-Unis","LC","Elle niche dans un seul grand secteur de l'Arctique canadien.","AnserRossii"],
  ["Anser anser","Oie cendrée","Greylag goose","2–4,5 kg","74–91 cm","Europe et Asie","LC","C'est l'ancêtre de la plupart des oies de ferme.","AnserAnser"],
  ["Cygnus olor","Cygne tuberculé","Mute swan","8–14 kg","1,25–1,7 m","Europe, Asie, introduit ailleurs","LC","En Angleterre, les cygnes sauvages appartiennent officiellement au roi."],
  ["Cygnus cygnus","Cygne chanteur","Whooper swan","7–12 kg","1,4–1,65 m","Nord de l'Eurasie","LC","Il vole de l'Islande à l'Écosse d'une seule traite, à 8 000 m d'altitude."],
  ["Branta canadensis","Bernache du Canada","Canada goose","3–6,5 kg","75–110 cm","Amérique du Nord, introduite en Europe","LC","Les couples restent ensemble toute leur vie."],
  ["Branta bernicla","Bernache cravant","Brant (goose)","1,2–2,2 kg","55–66 cm","Arctique, hiverne sur les côtes","LC","Elle se nourrit presque uniquement de zostère, une plante marine."],
  ["Anser albifrons","Oie rieuse","Greater white-fronted goose","1,9–3,3 kg","64–78 cm","Arctique, hiverne en Europe et en Asie","LC","Son cri ressemble à un rire."],
  ["Anser caerulescens","Oie des neiges","Snow goose","2–3 kg","64–79 cm","Arctique nord-américain","LC","Ses vols d'hiver peuvent compter des centaines de milliers d'oiseaux."],
  ["Aix sponsa","Canard branchu","Wood duck","0,45–0,9 kg","47–54 cm","Amérique du Nord","LC","Les canetons sautent d'un trou d'arbre à 15 m de haut dès le lendemain de leur naissance."],
  ["Aix galericulata","Canard mandarin","Mandarin duck","0,4–0,7 kg","41–49 cm","Asie de l'Est, introduit en Europe","LC","En Chine, un couple de mandarins symbolise l'amour fidèle."],
  ["Anas acuta","Canard pilet","Northern pintail","0,5–1,3 kg","51–76 cm","Hémisphère Nord","LC","Le mâle porte une longue queue fine comme une aiguille."],
  ["Anas crecca","Sarcelle d'hiver","Eurasian teal","0,25–0,4 kg","34–38 cm","Eurasie","LC","C'est le plus petit canard d'Europe."],
  ["Spatula clypeata","Canard souchet","Northern shoveler","0,4–1 kg","44–52 cm","Hémisphère Nord","LC","Son bec en spatule filtre l'eau comme une passoire."],
  ["Mareca penelope","Canard siffleur","Eurasian wigeon","0,5–1,1 kg","42–50 cm","Eurasie","LC","Le mâle siffle au lieu de cancaner."],
  ["Mareca strepera","Canard chipeau","Gadwall","0,6–1,3 kg","46–56 cm","Hémisphère Nord","LC","Il vole souvent la nourriture des foulques qui plongent."],
  ["Aythya ferina","Fuligule milouin","Common pochard","0,5–1,2 kg","42–49 cm","Europe et Asie","VU","On reconnaît le mâle à sa tête rousse et ses yeux rouges."],
  ["Aythya fuligula","Fuligule morillon","Tufted duck","0,6–1,4 kg","40–47 cm","Eurasie","LC","Le mâle porte une petite houppe qui pend derrière la tête."],
  ["Somateria mollissima","Eider à duvet","Common eider","1,2–2,8 kg","50–71 cm","Côtes arctiques et nordiques","NT","Son duvet est le plus isolant du monde et sert à faire les couettes les plus chères."],
  ["Mergus merganser","Harle bièvre","Common merganser","0,9–2,1 kg","58–72 cm","Hémisphère Nord","LC","Son bec a de petites dents pour tenir les poissons glissants."],
  ["Bucephala clangula","Garrot à œil d'or","Common goldeneye","0,6–1,4 kg","40–51 cm","Forêts boréales","LC","Ses ailes sifflent si fort en vol qu'on l'entend avant de le voir."],
  ["Tadorna tadorna","Tadorne de Belon","Common shelduck","0,8–1,5 kg","58–67 cm","Côtes d'Europe et d'Asie","LC","Il niche parfois dans des terriers de lapins."],
  ["Dendrocygna bicolor","Dendrocygne fauve","Fulvous whistling duck","0,6–1 kg","45–53 cm","Amériques, Afrique, Inde","LC","Il se perche dans les arbres et siffle au lieu de cancaner."],
  ["Melanitta perspicillata","Macreuse à front blanc","Surf scoter","0,9–1,1 kg","45–60 cm","Côtes et lacs d'Amérique du Nord","LC","Elle plonge pour avaler des moules entières, coquille comprise.","MelanittaPerspicillata"],
  ["Alopochen aegyptiaca","Ouette d'Égypte","Egyptian goose","1,5–2,3 kg","63–73 cm","Afrique, introduite en Europe","LC","Malgré son allure d'oie, elle est plus proche des tadornes.","AlopochenAegyptiaca"]]},
 {id:"leporides", name:"Léporidés", emoji:"🐇", color:"#a88f6a", desc:"Lièvres et lapins : de grandes oreilles, des pattes de sauteur et des dents qui ne s'arrêtent jamais de pousser.", sp:[
  ["Lepus americanus","Lièvre d'Amérique","Snowshoe hare","1–1,8 kg","40–50 cm","Forêts boréales d'Amérique du Nord","LC","Ses grandes pattes velues lui servent de raquettes à neige.","LepusAmericanus"],
  ["Lepus europaeus","Lièvre d'Europe","European hare","3–5 kg","50–70 cm","Europe, Asie occidentale","LC","Au printemps, les femelles « boxent » les mâles trop insistants.","LepusEuropaeus"],
  ["Oryctolagus cuniculus","Lapin de garenne","European rabbit","1,2–2,5 kg","35–45 cm","Europe, introduit dans le monde entier","EN","Tous les lapins domestiques descendent de lui.","OryctolagusCuniculus"],
  ["Lepus timidus","Lièvre variable","Mountain hare","2–5 kg","45–65 cm","Toundra, Alpes, Écosse","LC","Il devient tout blanc en hiver, sauf le bout des oreilles."],
  ["Lepus arcticus","Lièvre arctique","Arctic hare","2,5–5,5 kg","55–70 cm","Arctique canadien, Groenland","LC","Il peut courir debout sur ses pattes arrière, comme un kangourou."],
  ["Lepus californicus","Lièvre de Californie","Black-tailed jackrabbit","1,5–3 kg","47–63 cm","Ouest des États-Unis, Mexique","LC","Ses immenses oreilles lui servent de radiateurs dans le désert."],
  ["Lepus othus","Lièvre d'Alaska","Alaskan hare","4–5 kg","56–70 cm","Ouest de l'Alaska","LC","C'est l'un des plus gros lièvres du monde."],
  ["Lepus townsendii","Lièvre de Townsend","White-tailed jackrabbit","2,5–4,3 kg","56–65 cm","Prairies d'Amérique du Nord","LC","Il atteint 70 km/h et fait des bonds de 5 m."],
  ["Lepus capensis","Lièvre du Cap","Cape hare","1,5–3,5 kg","40–60 cm","Afrique, Moyen-Orient","LC","Il peut vivre sans boire, grâce à l'eau des plantes."],
  ["Lepus granatensis","Lièvre ibérique","Granada hare","2–2,6 kg","45–50 cm","Espagne, Portugal","LC","C'est le seul lièvre de presque toute la péninsule Ibérique."],
  ["Lepus corsicanus","Lièvre italique","Corsican hare","2–3,8 kg","45–60 cm","Italie du Sud, Sicile, Corse","VU","Longtemps confondu avec le lièvre d'Europe, il n'a été reconnu qu'en 1998."],
  ["Lepus nigricollis","Lièvre à col noir","Indian hare","1,8–3,6 kg","33–53 cm","Inde, Sri Lanka","LC","Une bande noire sur la nuque lui a donné son nom."],
  ["Sylvilagus floridanus","Lapin à queue blanche","Eastern cottontail","0,8–1,5 kg","38–48 cm","Amérique du Nord et centrale","LC","Il zigzague jusqu'à 30 km/h pour semer les prédateurs."],
  ["Sylvilagus audubonii","Lapin du désert","Desert cottontail","0,7–1,2 kg","35–42 cm","Déserts du sud-ouest des États-Unis","LC","Il grimpe parfois aux arbres bas pour se mettre à l'abri."],
  ["Sylvilagus aquaticus","Lapin aquatique","Swamp rabbit","1,6–2,7 kg","45–55 cm","Marais du sud des États-Unis","LC","Il nage et plonge pour échapper aux prédateurs."],
  ["Sylvilagus bachmani","Lapin des broussailles","Brush rabbit","0,5–0,9 kg","30–37 cm","Côte ouest des États-Unis","LC","Il ne s'éloigne presque jamais à plus de quelques mètres d'un buisson."],
  ["Brachylagus idahoensis","Lapin pygmée","Pygmy rabbit","0,4–0,5 kg","23–29 cm","Steppes à armoise de l'Idaho et alentours","LC","C'est le plus petit lapin d'Amérique, et il vit dans l'Idaho, comme dans le jeu."],
  ["Romerolagus diazi","Lapin des volcans","Volcano rabbit","0,4–0,6 kg","27–32 cm","Volcans autour de Mexico","EN","Il pousse de petits cris aigus, comme une pika."],
  ["Pentalagus furnessi","Lapin des Amami","Amami rabbit","2–3 kg","42–51 cm","Deux îles du sud du Japon","EN","On le surnomme « fossile vivant » tant il ressemble aux lapins anciens."],
  ["Nesolagus netscheri","Lapin de Sumatra","Sumatran striped rabbit","1,5 kg","37–40 cm","Forêts de montagne de Sumatra","VU","Il est si rare qu'il n'a été photographié que quelques fois."],
  ["Bunolagus monticularis","Lapin des rivières","Riverine rabbit","1,4–1,9 kg","34–47 cm","Karoo, Afrique du Sud","CR","Il ne reste que quelques centaines d'adultes."],
  ["Caprolagus hispidus","Lapin de l'Assam","Hispid hare","1,8–2,5 kg","38–50 cm","Prairies du pied de l'Himalaya","EN","Son pelage est rêche comme une brosse."],
  ["Pronolagus randensis","Lièvre roux de Jameson","Jameson's red rock hare","1,8–3 kg","42–50 cm","Rochers d'Afrique australe","LC","Il vit dans les éboulis et pousse des cris quand on le dérange."]]},
 {id:"canides", name:"Canidés", emoji:"🐺", color:"#7d8794", desc:"Loups, renards, chacals et chiens sauvages : des chasseurs endurants au flair exceptionnel.", sp:[
  ["Canis lupus","Loup gris","Wolf","25–60 kg","0,6–0,9 m au garrot","Hémisphère Nord","LC","Un hurlement de loup s'entend jusqu'à 10 km en terrain dégagé.","CanisLupus"],
  ["Vulpes vulpes","Renard roux","Red fox","3–9 kg","35–50 cm au garrot","Hémisphère Nord, Australie","LC","Il utiliserait le champ magnétique terrestre pour viser sa proie sous la neige.","VulpesVulpes"],
  ["Canis latrans","Coyote","Coyote","7–20 kg","0,5–0,6 m au garrot","Amérique du Nord et centrale","LC","Il vit maintenant au cœur de villes comme Chicago ou Los Angeles."],
  ["Canis aureus","Chacal doré","Golden jackal","6–14 kg","0,45–0,5 m au garrot","Europe du Sud-Est, Moyen-Orient, Inde","LC","Il est arrivé en France pour la première fois en 2017.","CanisAureus"],
  ["Lupulella mesomelas","Chacal à chabraque","Black-backed jackal","6–13 kg","0,4–0,5 m au garrot","Afrique de l'Est et australe","LC","Les couples restent fidèles toute leur vie."],
  ["Canis simensis","Loup d'Éthiopie","Ethiopian wolf","11–19 kg","0,55–0,6 m au garrot","Hauts plateaux d'Éthiopie","EN","C'est le canidé le plus menacé d'Afrique : il en reste environ 500."],
  ["Canis rufus","Loup roux","Red wolf","20–36 kg","0,7 m au garrot","Caroline du Nord","CR","Il ne reste que quelques dizaines de loups roux à l'état sauvage."],
  ["Vulpes lagopus","Renard polaire","Arctic fox","3–8 kg","25–30 cm au garrot","Arctique","LC","Sa fourrure lui permet de supporter −50 °C sans trembler.","VulpesLagopus"],
  ["Vulpes zerda","Fennec","Fennec fox","0,7–1,6 kg","20 cm au garrot","Sahara","LC","Ses oreilles de 15 cm entendent les insectes sous le sable."],
  ["Vulpes velox","Renard véloce","Swift fox","1,6–3 kg","30 cm au garrot","Grandes Plaines d'Amérique du Nord","LC","Il porte bien son nom : il court à plus de 50 km/h."],
  ["Vulpes corsac","Renard corsac","Corsac fox","1,6–3,2 kg","30 cm au garrot","Steppes d'Asie centrale","LC","Il partage parfois le terrier des marmottes."],
  ["Urocyon cinereoargenteus","Renard gris","Gray fox","3–7 kg","35 cm au garrot","Amérique du Nord et centrale","LC","Grâce à ses griffes courbes, il grimpe aux arbres comme un chat."],
  ["Otocyon megalotis","Otocyon","Bat-eared fox","3–5 kg","30–40 cm au garrot","Afrique de l'Est et australe","LC","Il mange surtout des termites et a jusqu'à 50 dents."],
  ["Lycaon pictus","Lycaon","African wild dog","18–36 kg","0,6–0,75 m au garrot","Afrique subsaharienne","EN","Ses chasses réussissent presque 8 fois sur 10, un record chez les grands prédateurs."],
  ["Cuon alpinus","Dhole","Dhole","10–20 kg","0,5 m au garrot","Asie centrale et du Sud-Est","EN","Il communique avec des sifflements, d'où son surnom de « chien siffleur »."],
  ["Chrysocyon brachyurus","Loup à crinière","Maned wolf","20–30 kg","0,9 m au garrot","Savanes d'Amérique du Sud","NT","Ce n'est ni un loup ni un renard, et la moitié de son menu est faite de fruits."],
  ["Speothos venaticus","Chien des buissons","Bush dog","5–8 kg","0,3 m au garrot","Forêts d'Amérique du Sud","NT","Ses pattes palmées en font un excellent nageur."],
  ["Nyctereutes procyonoides","Chien viverrin","Common raccoon dog","4–10 kg","0,4 m au garrot","Asie de l'Est, introduit en Europe","LC","C'est le seul canidé qui hiberne."],
  ["Lycalopex culpaeus","Renard de Magellan","Culpeo","5–13 kg","0,5 m au garrot","Andes d'Amérique du Sud","LC","C'est le deuxième plus grand canidé d'Amérique du Sud."],
  ["Vulpes bengalensis","Renard du Bengale","Bengal fox","2–4 kg","30 cm au garrot","Inde, Népal, Pakistan","LC","Il vit souvent tout près des villages."],
  ["Vulpes ferrilata","Renard du Tibet","Tibetan fox","3–5 kg","30 cm au garrot","Plateau tibétain","LC","Sa tête carrée et son air blasé en ont fait une star d'Internet."],
  ["Canis familiaris dingo","Dingo","Dingo","13–20 kg","0,5–0,6 m au garrot","Australie","—","Il peut tourner ses poignets et ouvrir des portes."]]},
 {id:"ursides", name:"Ursidés", emoji:"🐻", color:"#6e5440", desc:"Les ours : seulement 8 espèces dans le monde, alors on complète avec leurs sous-espèces les plus célèbres.", sp:[
  ["Ursus americanus","Ours noir","American black bear","60–300 kg","1,2–2 m de long","Amérique du Nord","LC","Il grimpe aux arbres très facilement, même adulte.","UrsusAmericanus"],
  ["Ursus arctos arctos","Ours brun d'Europe","Eurasian brown bear","150–400 kg","1,8–2,5 m de long","Europe, Sibérie","LC","Les Carpates roumaines abritent la plus grande population d'ours d'Europe.","UrsusArctos"],
  ["Ursus maritimus","Ours polaire","Polar bear","350–700 kg","2–2,6 m de long","Arctique","VU","Sa peau est noire sous une fourrure en réalité transparente."],
  ["Ailuropoda melanoleuca","Panda géant","Giant panda","70–125 kg","1,2–1,9 m de long","Montagnes du centre de la Chine","VU","Il mange jusqu'à 38 kg de bambou par jour."],
  ["Tremarctos ornatus","Ours à lunettes","Spectacled bear","60–175 kg","1,3–2 m de long","Andes","VU","C'est le seul ours d'Amérique du Sud, et l'ours de Paddington."],
  ["Helarctos malayanus","Ours malais","Sun bear","25–65 kg","1,2–1,5 m de long","Asie du Sud-Est","VU","Sa langue de 25 cm lui sert à vider les nids d'abeilles."],
  ["Melursus ursinus","Ours lippu","Sloth bear","55–145 kg","1,4–1,9 m de long","Inde, Sri Lanka","VU","Il aspire les termites comme un aspirateur, en fermant ses narines."],
  ["Ursus thibetanus","Ours à collier","Asian black bear","50–200 kg","1,2–1,9 m de long","Asie du Sud et de l'Est","VU","Il porte un croissant blanc sur la poitrine."],
  ["Ursus arctos horribilis","Grizzly","Grizzly bear","180–360 kg","2 m de long","Ouest de l'Amérique du Nord","—","Sa bosse sur les épaules est un muscle qui lui sert à creuser."],
  ["Ursus arctos middendorffi","Ours Kodiak","Kodiak bear","300–700 kg","2,4–2,8 m de long","Archipel Kodiak, Alaska","—","Debout, un grand mâle dépasse 3 m de haut.","UrsusArctosMiddendorffi"],
  ["Ursus arctos isabellinus","Ours isabelle","Himalayan brown bear","70–200 kg","1,5–2,2 m de long","Himalaya","—","Certains pensent qu'il est à l'origine de la légende du yéti."],
  ["Ursus arctos pruinosus","Ours bleu du Tibet","Tibetan blue bear","100–250 kg","1,5–2 m de long","Plateau tibétain","—","Il est si discret qu'il n'a presque jamais été filmé."],
  ["Ursus arctos marsicanus","Ours marsicain","Marsican brown bear","100–200 kg","1,6–1,9 m de long","Apennins, Italie","—","Il en reste une soixantaine, dans les Abruzzes."],
  ["Ursus arctos beringianus","Ours du Kamtchatka","Kamchatka brown bear","150–650 kg","2,4 m de long","Kamtchatka, Russie","—","Il pêche le saumon par centaines de kilos chaque été."],
  ["Ursus arctos crowtheri","Ours de l'Atlas","Atlas bear","—","2,7 m de long","Afrique du Nord (disparu)","EX","Les Romains l'utilisaient dans les jeux du cirque."],
  ["Ursus arctos californicus","Grizzly de Californie","California grizzly bear","—","2 m de long","Californie (disparu)","EX","Il est toujours sur le drapeau de la Californie, mais a disparu en 1924."],
  ["Ursus americanus kermodei","Ours esprit","Kermode bear","100–225 kg","1,8 m de long","Colombie-Britannique","—","Sur certaines îles, un ours noir sur dix naît avec une fourrure blanche."],
  ["Ursus americanus emmonsii","Ours glacier","Glacier bear","100–200 kg","1,7 m de long","Sud-est de l'Alaska","—","Sa fourrure est gris-bleu, couleur de glace."],
  ["Ursus thibetanus formosanus","Ours de Formose","Formosan black bear","50–200 kg","1,2–1,8 m de long","Montagnes de Taïwan","—","C'est l'animal symbole de Taïwan."],
  ["Ailuropoda melanoleuca qinlingensis","Panda du Qinling","Qinling panda","70–110 kg","1,5 m de long","Monts Qinling, Chine","—","Son pelage est brun et blanc au lieu de noir et blanc."],
  ["Ursus spelaeus","Ours des cavernes","Cave bear","400–500 kg","3 m de long","Europe (disparu il y a 24 000 ans)","EX","Les hommes préhistoriques l'ont peint sur les murs de la grotte Chauvet."],
  ["Arctodus simus","Ours à face courte","Short-faced bear","700–900 kg","3,4 m debout","Amérique du Nord (disparu)","EX","L'un des plus grands carnivores terrestres ayant jamais existé."]]},
 {id:"mustelides", name:"Mustélidés", emoji:"🦡", color:"#7a6a58", desc:"Blaireaux, loutres, martres et belettes : petits mais redoutables, souvent bien plus forts qu'ils n'en ont l'air.", sp:[
  ["Taxidea taxus","Blaireau d'Amérique","American badger","4–12 kg","60–75 cm","Prairies d'Amérique du Nord","LC","Il chasse parfois en équipe avec le coyote.","TaxideaTaxus"],
  ["Meles meles","Blaireau européen","European badger","7–17 kg","60–90 cm","Europe","LC","Son terrier familial peut être utilisé pendant plus d'un siècle.","MelesMeles"],
  ["Gulo gulo","Glouton","Wolverine","9–25 kg","65–105 cm","Arctique et taïga","LC","Il peut tenir tête à un loup ou à un ours pour garder sa proie.","GuloGulo"],
  ["Lutra lutra","Loutre d'Europe","Eurasian otter","5–12 kg","1–1,3 m avec la queue","Europe, Asie, Afrique du Nord","NT","Elle marque son territoire avec des crottes qui sentent… le jasmin."],
  ["Enhydra lutris","Loutre de mer","Sea otter","14–45 kg","1–1,5 m","Côtes du Pacifique Nord","EN","Elle dort sur le dos en tenant la patte d'une autre loutre pour ne pas dériver."],
  ["Pteronura brasiliensis","Loutre géante","Giant otter","22–32 kg","1,5–1,8 m","Amazonie","EN","On la surnomme « loup des rivières »."],
  ["Lontra canadensis","Loutre de rivière","North American river otter","5–14 kg","0,9–1,3 m","Amérique du Nord","LC","Elle adore glisser sur les berges boueuses ou enneigées."],
  ["Mustela erminea","Hermine","Stoat","0,1–0,4 kg","25–35 cm","Hémisphère Nord","LC","Elle hypnotise les lapins avec une danse folle avant d'attaquer."],
  ["Mustela nivalis","Belette","Least weasel","0,03–0,25 kg","15–25 cm","Hémisphère Nord","LC","C'est le plus petit carnivore du monde."],
  ["Mustela putorius","Putois","European polecat","0,5–1,5 kg","35–50 cm","Europe","LC","C'est l'ancêtre du furet domestique."],
  ["Neogale vison","Vison d'Amérique","American mink","0,5–1,6 kg","35–55 cm","Amérique du Nord, introduit en Europe","LC","Il nage et plonge jusqu'à 5 m."],
  ["Mustela nigripes","Putois à pieds noirs","Black-footed ferret","0,6–1,1 kg","45–60 cm","Grandes Plaines d'Amérique du Nord","EN","Déclaré éteint en 1979, il a été retrouvé grâce à un chien de ferme en 1981."],
  ["Martes martes","Martre des pins","European pine marten","0,9–2,2 kg","45–55 cm","Forêts d'Europe","LC","Elle chasse l'écureuil roux de branche en branche."],
  ["Martes foina","Fouine","Beech marten","1,1–2,3 kg","40–55 cm","Europe, Asie","LC","Elle adore se cacher sous les capots de voiture et ronger les câbles."],
  ["Martes zibellina","Zibeline","Sable","0,7–1,8 kg","35–55 cm","Taïga de Sibérie","LC","Sa fourrure a longtemps été plus chère que l'or."],
  ["Pekania pennanti","Pékan","Fisher (animal)","2–6 kg","75–120 cm","Forêts du Canada et du nord des États-Unis","LC","C'est l'un des rares prédateurs capables de manger un porc-épic."],
  ["Mellivora capensis","Ratel","Honey badger","6–14 kg","55–75 cm","Afrique, Asie du Sud","LC","Il résiste au venin de cobra et pille les ruches.","MellivoraCapensis"],
  ["Arctonyx collaris","Blaireau à gorge blanche","Greater hog badger","7–14 kg","55–70 cm","Asie du Sud-Est","VU","Son groin ressemble à celui d'un cochon."],
  ["Meles anakuma","Blaireau du Japon","Japanese badger","4–11 kg","50–70 cm","Japon","LC","Dans les contes japonais, il peut se transformer."],
  ["Eira barbara","Tayra","Tayra","2,7–7 kg","55–70 cm","Forêts d'Amérique tropicale","LC","Elle cueille des fruits encore verts et les cache pour qu'ils mûrissent."],
  ["Ictonyx striatus","Zorille commun","Striped polecat","0,6–1,4 kg","28–38 cm","Afrique subsaharienne","LC","Comme la mouffette, il projette un liquide puant."],
  ["Vormela peregusna","Putois marbré","Marbled polecat","0,3–0,7 kg","29–35 cm","Steppes d'Europe de l'Est et d'Asie","VU","Menacé, il dresse la queue et montre son pelage tacheté pour effrayer."]]},
 {id:"phasianides", name:"Phasianidés", emoji:"🦃", color:"#b0563f", desc:"Faisans, dindons, tétras et perdrix : des oiseaux qui préfèrent courir que voler.", sp:[
  ["Phasianus colchicus","Faisan de Colchide","Common pheasant","0,9–1,5 kg","50–90 cm","Asie, introduit en Europe et en Amérique","LC","Surpris, il décolle presque à la verticale dans un grand bruit d'ailes.","PhasianusColchicus"],
  ["Meleagris gallopavo","Dindon sauvage","Wild turkey","2,5–11 kg","1–1,25 m","Amérique du Nord","LC","Benjamin Franklin le trouvait plus digne que l'aigle d'être l'oiseau national américain.","MeleagrisGallopavoSilvestris"],
  ["Pavo cristatus","Paon bleu","Indian peafowl","2,7–6 kg","1–2,3 m avec la traîne","Inde, Sri Lanka","LC","Sa traîne compte environ 200 plumes à « yeux »."],
  ["Gallus gallus","Coq bankiva","Red junglefowl","0,5–1,4 kg","40–75 cm","Asie du Sud-Est","LC","C'est l'ancêtre de toutes les poules du monde."],
  ["Chrysolophus pictus","Faisan doré","Golden pheasant","0,5–0,7 kg","90–105 cm","Montagnes de Chine","LC","Le mâle peut déployer sa collerette comme un éventail."],
  ["Chrysolophus amherstiae","Faisan de Lady Amherst","Lady Amherst's pheasant","0,6–0,8 kg","1–1,5 m","Chine, Birmanie","LC","Sa queue fait plus de deux fois la longueur de son corps."],
  ["Lophophorus impejanus","Lophophore resplendissant","Himalayan monal","1,9–2,4 kg","70 cm","Himalaya","LC","Ses plumes brillent de reflets métalliques arc-en-ciel."],
  ["Tetrao urogallus","Grand tétras","Western capercaillie","1,8–6,5 kg","60–90 cm","Forêts de conifères d'Europe","LC","Pendant sa parade, il devient sourd quelques secondes."],
  ["Lyrurus tetrix","Tétras lyre","Black grouse","0,8–1,4 kg","40–55 cm","Nord de l'Eurasie, Alpes","LC","Les mâles se réunissent au printemps sur une « arène » pour parader."],
  ["Tetrastes bonasia","Gélinotte des bois","Hazel grouse","0,3–0,5 kg","35–40 cm","Forêts d'Eurasie","LC","Les couples restent ensemble toute l'année."],
  ["Lagopus muta","Lagopède alpin","Rock ptarmigan","0,4–0,6 kg","34–36 cm","Arctique, Alpes, Pyrénées","LC","Il devient blanc en hiver et ses pattes ont des plumes comme des chaussons."],
  ["Centrocercus urophasianus","Tétras des armoises","Greater sage-grouse","1–3 kg","55–75 cm","Steppes de l'ouest des États-Unis, Idaho","NT","Le mâle gonfle deux poches jaunes sur sa poitrine qui font « ploc »."],
  ["Perdix perdix","Perdrix grise","Grey partridge","0,3–0,45 kg","28–32 cm","Europe, introduite en Amérique","LC","Une couvée peut compter plus de 20 œufs, un record chez les oiseaux."],
  ["Alectoris rufa","Perdrix rouge","Red-legged partridge","0,4–0,55 kg","32–34 cm","France, Espagne, Portugal","NT","La femelle pond parfois deux nids : un pour elle, un pour le mâle."],
  ["Coturnix coturnix","Caille des blés","Common quail","0,07–0,15 kg","16–18 cm","Europe, Asie, Afrique","LC","Ce minuscule oiseau migre jusqu'en Afrique chaque hiver."],
  ["Tympanuchus cupido","Tétras des prairies","Greater prairie chicken","0,7–1,2 kg","43 cm","Prairies d'Amérique du Nord","VU","Son chant ressemble au son d'une bouteille dans laquelle on souffle."],
  ["Argusianus argus","Argus géant","Great argus","1,6–2,7 kg","1,6–2 m avec la queue","Forêts de Bornéo et de Malaisie","VU","Ses ailes ouvertes montrent des centaines de faux « yeux »."],
  ["Syrmaticus reevesii","Faisan vénéré","Reeves's pheasant","0,9–1,5 kg","1,5–2,1 m avec la queue","Montagnes du centre de la Chine","VU","Sa queue peut dépasser 1,5 m, l'une des plus longues des oiseaux."],
  ["Tragopan satyra","Tragopan satyre","Satyr tragopan","1,4–2,1 kg","60–70 cm","Himalaya","NT","Le mâle déploie une bavette bleue et deux cornes de chair pour séduire."],
  ["Meleagris ocellata","Dindon ocellé","Ocellated turkey","3–5 kg","70–120 cm","Péninsule du Yucatán","NT","Sa tête bleue est couverte de boutons orange."],
  ["Pucrasia macrolopha","Faisan koklass","Koklass pheasant","0,9–1,4 kg","52–64 cm","Forêts de l'Himalaya","LC","Son nom vient de son cri : « kok-kok-kokras »."],
  ["Bonasa umbellus","Gélinotte huppée","Ruffed grouse","0,45–0,75 kg","40–50 cm","Forêts d'Amérique du Nord","LC","Le mâle bat des ailes si vite qu'il fait un bruit de tambour."],
  ["Numida meleagris","Pintade de Numidie","Helmeted guineafowl","1–1,6 kg","53–63 cm","Savanes d'Afrique, introduite ailleurs","LC","Cette cousine des faisans est l'ancêtre de la pintade de ferme.","NumidaMeleagris"]]},
 {id:"felides", name:"Félidés", emoji:"🐆", color:"#c9a24a", desc:"Les félins : des chasseurs à l'affût, silencieux, aux griffes rétractiles.", sp:[
  ["Puma concolor","Cougar","Cougar","30–100 kg","1–1,6 m sans la queue","Des Rocheuses aux Andes","LC","Il ne rugit pas : il miaule, siffle et pousse des cris perçants.","PumaConcolorCouguar"],
  ["Panthera leo","Lion","Lion","120–250 kg","1,4–2,5 m sans la queue","Afrique, forêt de Gir en Inde","VU","Son rugissement porte jusqu'à 8 km.","PantheraLeo"],
  ["Panthera tigris","Tigre","Tiger","90–300 kg","1,5–2,9 m sans la queue","Asie","EN","Les rayures sont aussi dessinées sur sa peau, pas seulement sur sa fourrure."],
  ["Panthera pardus","Léopard","Leopard","30–90 kg","0,9–1,9 m sans la queue","Afrique, Asie","VU","Il hisse des proies plus lourdes que lui en haut des arbres."],
  ["Panthera onca","Jaguar","Jaguar","55–150 kg","1,1–1,9 m sans la queue","Amérique centrale et du Sud","NT","Il tue en perçant le crâne de sa proie, une morsure unique chez les félins."],
  ["Panthera uncia","Panthère des neiges","Snow leopard","25–55 kg","0,9–1,3 m sans la queue","Montagnes d'Asie centrale","VU","Elle s'enroule dans sa longue queue comme dans une écharpe."],
  ["Neofelis nebulosa","Panthère nébuleuse","Clouded leopard","11–23 kg","0,7–1,1 m sans la queue","Asie du Sud-Est","VU","Ses canines sont les plus longues des félins par rapport à sa taille."],
  ["Acinonyx jubatus","Guépard","Cheetah","20–65 kg","1,1–1,5 m sans la queue","Afrique, Iran","VU","Il passe de 0 à 100 km/h en environ 3 secondes."],
  ["Lynx lynx","Lynx boréal","Eurasian lynx","15–30 kg","0,8–1,3 m","Europe, Sibérie","LC","Les pinceaux sur ses oreilles l'aideraient à mieux entendre.","LynxLynx"],
  ["Lynx canadensis","Lynx du Canada","Canada lynx","8–17 kg","0,7–1 m","Canada, Alaska","LC","Sa population monte et descend tous les 10 ans, au rythme des lièvres."],
  ["Lynx rufus","Lynx roux","Bobcat","6–18 kg","0,6–1 m","Amérique du Nord","LC","On le trouve dans l'Idaho, mais pas dans le jeu."],
  ["Lynx pardinus","Lynx pardelle","Iberian lynx","9–15 kg","0,7–0,8 m","Espagne, Portugal","VU","Il était le félin le plus menacé du monde, il en reste maintenant plus de 2 000."],
  ["Felis silvestris","Chat forestier","European wildcat","3–8 kg","45–65 cm","Europe","LC","Sa queue est épaisse et se termine par des anneaux noirs."],
  ["Caracal caracal","Caracal","Caracal","8–19 kg","60–90 cm","Afrique, Moyen-Orient, Inde","LC","Il saute à 3 m de haut pour attraper des oiseaux en vol."],
  ["Leptailurus serval","Serval","Serval","9–18 kg","60–90 cm","Afrique subsaharienne","LC","Il a les plus longues pattes des félins par rapport à son corps."],
  ["Leopardus pardalis","Ocelot","Ocelot","8–15 kg","55–100 cm","Amérique tropicale","LC","Salvador Dalí se promenait avec un ocelot en laisse."],
  ["Otocolobus manul","Chat de Pallas","Pallas's cat","2,5–4,5 kg","45–65 cm","Steppes d'Asie centrale","LC","Ses pupilles sont rondes et il a l'air toujours grognon."],
  ["Felis margarita","Chat des sables","Sand cat","1,5–3,5 kg","40–55 cm","Déserts d'Afrique et d'Asie","LC","Des poils sous ses pattes le protègent du sable brûlant."],
  ["Herpailurus yagouaroundi","Jaguarondi","Jaguarundi","3–9 kg","55–80 cm","Amérique centrale et du Sud","LC","Il ressemble plus à une loutre qu'à un chat."],
  ["Felis nigripes","Chat à pieds noirs","Black-footed cat","1–2 kg","35–50 cm","Afrique australe","VU","Il réussit 60 % de ses chasses : le félin le plus efficace du monde."],
  ["Prionailurus bengalensis","Chat-léopard","Leopard cat","0,5–7 kg","40–65 cm","Asie","LC","Il nage très bien et a colonisé de nombreuses îles."],
  ["Crocuta crocuta","Hyène tachetée","Spotted hyena","45–80 kg","1–1,6 m sans la queue","Afrique subsaharienne","LC","Elle ressemble à un chien, mais elle est plus proche des félins.","CrocutaCrocuta"]]},
 {id:"suides", name:"Suidés", emoji:"🐗", color:"#7b5a4a", desc:"Sangliers, phacochères et babiroussas : un groin puissant pour fouiller la terre.", sp:[
  ["Sus scrofa","Sanglier","Wild boar","50–150 kg","0,6–1 m au garrot","Eurasie, introduit en Amérique et en Australie","LC","Son odorat est si fin qu'on l'utilise pour chercher les truffes.","SusScrofa"],
  ["Phacochoerus africanus","Phacochère commun","Common warthog","50–150 kg","0,6–0,85 m au garrot","Savanes d'Afrique","LC","Il broute à genoux, grâce à des callosités sur les pattes.","PhacochoerusAfricanus"],
  ["Phacochoerus aethiopicus","Phacochère du désert","Desert warthog","45–75 kg","0,6 m au garrot","Kenya, Somalie, Éthiopie","LC","Ses « verrues » sont en fait des coussinets qui protègent son visage."],
  ["Potamochoerus porcus","Potamochère roux","Red river hog","45–115 kg","0,55–0,8 m au garrot","Forêts d'Afrique centrale et de l'Ouest","LC","Avec ses pinceaux blancs aux oreilles, c'est le plus coloré des cochons."],
  ["Potamochoerus larvatus","Potamochère d'Afrique","Bushpig","45–150 kg","0,65–1 m au garrot","Afrique de l'Est et australe, Madagascar","LC","Il est l'un des rares mammifères sauvages arrivés à Madagascar."],
  ["Hylochoerus meinertzhageni","Hylochère","Giant forest hog","100–275 kg","0,8–1,1 m au garrot","Forêts d'Afrique centrale","LC","C'est le plus grand cochon sauvage du monde."],
  ["Babyrousa celebensis","Babiroussa des Célèbes","North Sulawesi babirusa","60–100 kg","0,65–0,8 m au garrot","Sulawesi","VU","Les canines du mâle traversent son museau et poussent vers son front."],
  ["Babyrousa babyrussa","Babiroussa des Moluques","Buru babirusa","60–100 kg","0,7 m au garrot","Îles Buru et Sula","VU","Son nom veut dire « cochon-cerf » en malais."],
  ["Babyrousa togeanensis","Babiroussa des Togian","Togian babirusa","60–90 kg","0,7 m au garrot","Îles Togian, Indonésie","EN","Il ne vit que sur quelques petites îles indonésiennes."],
  ["Porcula salvania","Sanglier nain","Pygmy hog","6–12 kg","0,25 m au garrot","Assam, Inde","EN","C'est le plus petit cochon du monde, il tiendrait dans un sac à dos."],
  ["Sus barbatus","Sanglier à barbe","Bornean bearded pig","60–150 kg","0,7–0,9 m au garrot","Bornéo, Malaisie, Sumatra","VU","Il suit les singes pour manger les fruits qu'ils font tomber."],
  ["Sus verrucosus","Sanglier de Java","Javan warty pig","40–110 kg","0,7–0,9 m au garrot","Java, Indonésie","EN","Le mâle porte trois paires de verrues sur la face."],
  ["Sus cebifrons","Sanglier des Visayas","Visayan warty pig","20–40 kg","0,6 m au garrot","Îles Visayas, Philippines","CR","Le mâle porte une crête de poils qu'il hérisse comme un punk."],
  ["Sus celebensis","Sanglier des Célèbes","Celebes warty pig","40–70 kg","0,6 m au garrot","Sulawesi","NT","Il est peint dans une grotte vieille de 45 000 ans, la plus ancienne peinture animale connue."],
  ["Sus philippensis","Sanglier des Philippines","Philippine warty pig","35–60 kg","0,6 m au garrot","Philippines","VU","Ses petites verrues faciales le protègent pendant les combats."],
  ["Sus oliveri","Sanglier de Mindoro","Oliver's warty pig","30–50 kg","0,6 m au garrot","Île de Mindoro, Philippines","VU","Il n'a été décrit comme espèce à part qu'en 1997."],
  ["Sus scrofa meridionalis","Sanglier de Sardaigne","Sus scrofa meridionalis","40–70 kg","0,6 m au garrot","Sardaigne, Corse","—","Il est plus petit que les sangliers du continent, effet des îles."],
  ["Sus scrofa riukiuanus","Sanglier des Ryūkyū","Ryukyu boar","25–50 kg","0,55 m au garrot","Îles Ryūkyū, Japon","—","C'est l'une des plus petites formes de sanglier."],
  ["Sus scrofa ussuricus","Sanglier de l'Oussouri","Ussuri boar","150–300 kg","1–1,1 m au garrot","Extrême-Orient russe, Mandchourie","—","C'est le plus grand des sangliers, proie favorite du tigre de Sibérie."],
  ["Sus scrofa cristatus","Sanglier d'Inde","Indian boar","70–140 kg","0,8–0,9 m au garrot","Inde, Asie du Sud-Est","—","Il porte une grande crête de poils sur le dos."],
  ["Sus scrofa domesticus","Cochon domestique","Domestic pig","50–350 kg","0,6–1,1 m au garrot","Partout où vivent les humains","—","Il sait se servir d'un miroir pour trouver de la nourriture cachée."],
  ["Sus scrofa (féral)","Cochon féral","Feral pig","45–110 kg","0,6–0,9 m au garrot","Nouvelle-Zélande, Australie, Amérique","—","En Nouvelle-Zélande, on l'appelle « Captain Cooker », en souvenir du capitaine Cook.","SusScrofaFeral"]]}
];
/* Fourrures rares du jeu : cartes en plus dans la famille de l'animal */
const RARE_FURS = [["OdocoileusVirginianus","Albino"],["OdocoileusHemionus","Melanistic"],["OdocoileusHemionus","Hollywood"],["OreamnosAmericanus","Melanistic"],
  ["CanisLupus","Melanistic"],["CervusElaphus","Albino"],["RupicapraRupicapra","Albino"],["DamaDama","Melanistic"],["CapreolusCapreolus","Melanistic"],["OvisCanadensis","Melanistic"],
  /* DLC */ ["AlcesAmericanusGigas","Melanistic"],["RangiferTarandusGroenlandicus","Melanistic"],["RusaUnicolor","Albino"],["BisonBisonAthabascae","Albino"],
  ["SyncerusCaffer","Albino"],["OryxGazella","Albino"],["AntidorcasMarsupialis","Albino"],["PantheraLeo","Leucistic"]];

/* ===================== Cartes à collectionner ===================== */
const VERS = [null,["Pierre","#9b9384"],["Bronze","#c0814f"],["Argent","#c3cad2"],["Or","#e6bd52"],["Diamant","#7fd8ec"]];
/* Chances (%) d'obtenir chaque version (Pierre → Diamant), selon la note de chasse de l'animal */
const ODDS = [null,[78,18,3.5,.5,0],[60,28,9,2.5,.5],[42,34,17,6,1],[28,36,24,10,2],[15,33,32,15,5]];
/* Rareté des espèces : animaux du jeu courants, espèces du monde rares, fourrures rares ultra rares */
const RARITY = {game:["Commune","●","#b9c1b5",50], world:["Rare","◆","#5fa8e8",47], dlc:["Exclu DLC","⬢","#4fd1b5",50], fur:["Ultra rare","✦","#ff9a5c",3]};
/* Boosters DLC : un par DLC, gagnés uniquement en chassant sur sa carte */
const DLC_PACKS = {au:["🏔️","#6fb3d9"], ti:["🌍","#d9953f"], ma:["🌿","#5fb56a"], li:["❄️","#9fb8e8"], el:["🌲","#4fd1b5"]};
const GAME_SHARE = 12;                        /* % de cartes communes par animal du jeu de la famille (max 50 %) */
const rarOf = c => c.fur ? "fur" : !c.game ? "world" : isDlc(c.game) ? "dlc" : "game";
const isDlcCard = c => !!c.game && isDlc(c.game);
const inDlc = (c,g) => !!c.game && isDlc(c.game) && (g==="dlc" || regionsOf(c.game).includes(g));
const MAX_COPIES = 1;                          /* au-delà, un doublon est détruit en fragments */
const FRAG_GAIN = [0,1,1,2,4,8];
const MEGA_COST = 400;                         /* prix du Méga pack en fragments (à régler) */
const MEGA_TIER = 3, MEGA_CARDS = 8, PACK_CARDS = 3;
const WELCOME = 20;
const UICN = {LC:["Préoccupation mineure","#7cc576"],NT:["Quasi menacé","#c6d35b"],VU:["Vulnérable","#f2c443"],EN:["En danger","#f28c3c"],CR:["En danger critique","#e5533d"],EW:["Éteint à l'état sauvage","#b085d6"],EX:["Éteint","#8a8a8a"],DD:["Données insuffisantes","#a0a0a0"],"—":["Sous-espèce","#8fa0a8"]};
const TCG_STORE = "carnet_du_chasseur_cartes_v2", PHOTO_STORE = "carnet_du_chasseur_photos_v2";
let tcg = {opened:[], coll:{}, frags:0, known:-1, start:null, megaBought:0, megaOpened:0};
try { Object.assign(tcg, JSON.parse(localStorage.getItem(TCG_STORE)||"{}")); } catch(e) {}
const saveTcg = () => { try { localStorage.setItem(TCG_STORE, JSON.stringify(tcg)); } catch(e) {} };
let openedSet = new Set(tcg.opened);

/* Cartes : une par espèce, plus une par fourrure rare des animaux du jeu */
const CARDS = [], CARD = {}, FAM = {};
FAMILIES.forEach(f=>{ FAM[f.id]=f; f.cards=[];
  f.sp.forEach(([lat,fr,wiki,poids,taille,zone,uicn,fact,game])=>{
    const c = {id:lat, fam:f.id, lat, fr, wiki, poids, taille, zone, uicn, fact, game:game||""};
    f.cards.push(c); CARDS.push(c); CARD[c.id]=c;
    RARE_FURS.filter(([g])=>game && g===game).forEach(([g,fur])=>{
      const v = {...c, id:lat+"|"+fur, fur, fact:`Une robe ${(RARE[fur]||fur).toLowerCase()} : un animal rarissime, la fierté d'un chasseur.`};
      f.cards.push(v); CARDS.push(v); CARD[v.id]=v; });
  });
});
CARDS.forEach((c,i)=>c.num=i+1);
/* Espèces de la sauvegarde absentes de la liste du Carnet (ex. Transylvanie) : nom français depuis le catalogue */
const pad = n => String(n).padStart(3,"0");
const cardName = c => c.fr + (c.fur ? " " + (RARE[c.fur]||c.fur).toLowerCase() : "");

/* Matières et ornements des cartes, dessinés ici une seule fois : grain, facettes, étincelles, coins, emblèmes de famille */
(function(){
  const svg = (w,h,s) => `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${s}</svg>`)}")`;
  const noise = (f,o,a) => svg(240,240,`<filter id="n" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency="${f}" numOctaves="${o}" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 ${a}"/></filter><rect width="240" height="240" filter="url(#n)"/>`);
  let s = 7; const rnd = () => (s = s*16807%2147483647)/2147483647;
  /* facettes de diamant : pavage de triangles de gris variés */
  let fc = ""; for(let y=0;y<4;y++) for(let x=-1;x<8;x++){ const X=x*20, Y=y*35, up=(x+y)%2===0, g=()=>Math.round(60+rnd()*190), k=x<0?null:g(); if(k===null) continue;
    const pt = dx => up ? `${X+dx},${Y+35} ${X+20+dx},${Y} ${X+40+dx},${Y+35}` : `${X+dx},${Y} ${X+40+dx},${Y} ${X+20+dx},${Y+35}`;
    fc += [0,-160].map(d=>`<polygon points="${pt(d)}" fill="rgb(${k},${k},${k})" stroke="#fff" stroke-opacity=".5" stroke-width=".6"/>`).join(""); }
  /* étincelles à quatre branches */
  let sp = ""; for(let i=0;i<26;i++){ const x=10+rnd()*180, y=10+rnd()*180, r=i%5?1+rnd()*2.2:5+rnd()*4; sp += `<path d="M${x} ${y-r}Q${x} ${y} ${x+r} ${y}Q${x} ${y} ${x} ${y+r}Q${x} ${y} ${x-r} ${y}Q${x} ${y} ${x} ${y-r}" fill="#fff" fill-opacity="${.5+rnd()*.5}"/>`; }
  const corners = (n,path) => ["a","b"].map((k,i)=>`--${n}${k}:${svg(100,100,`<g${i?' transform="translate(100 0) scale(-1 1)"':""}>${path}</g>`)};`).join("");
  const EMB = {cervides:"OdocoileusHemionus",bovides:"OvisCanadensis",anatides:"AnasPlatyrhynchos",leporides:"LepusAmericanus",canides:"CanisLupus",ursides:"UrsusAmericanus",mustelides:"TaxideaTaxus",phasianides:"PhasianusColchicus",felides:"PumaConcolorCouguar",suides:"SusScrofa"};
  const st = document.createElement("style");
  st.textContent = `:root{--grain:${noise(".55",4,"0 0 0 .9 -.28")};--brush:${noise(".006 .7",3,"0 0 0 1.1 -.36")};--facet:${svg(160,140,fc)};--spark:${svg(200,200,sp)};`
    + corners("c",'<path fill-rule="evenodd" d="M0 0H78L0 78ZM22 22H46L22 46Z"/>')
    + corners("o",'<path fill-rule="evenodd" d="M0 0H92Q90 14 78 17A62 62 0 0 0 17 78Q14 90 0 92ZM66 14A70 70 0 0 0 14 66L18 66A66 66 0 0 1 66 18ZM20 20L38 24L30 30L24 38Z"/>')
    + "}" + Object.entries(EMB).map(([f,k])=>`.fm-${f}{--em:url("${ICONS[k]}")}`).join("");
  document.head.append(st);
})();
const emb = f => `<i class="emb fm-${f}"></i>`;

/* Retrouver l'espèce du catalogue d'après le nom de l'animal dans la sauvegarde */
const GAME = CARDS.filter(c=>c.game && !c.fur);
const KNOWN_CODES = new Set(Object.keys(SPECIES));
const norm = s => s.replace(/[^a-z]/gi,"").toLowerCase();
const matchCache = {};
function speciesCard(code){
  if(code in matchCache) return matchCache[code];
  const n = norm(code);
  let c = GAME.find(x=>x.game===code)
    || GAME.filter(x=>{ const l=norm(x.lat); return n.startsWith(l)||l.startsWith(n); }).sort((a,b)=>b.lat.length-a.lat.length)[0]
    || GAME.find(x=>!KNOWN_CODES.has(x.game) && n.startsWith(norm(x.lat.split(" ")[0])))
    || null;
  return matchCache[code] = c;
}

/* Hasard reproductible : chaque prise donne toujours le même booster */
function hashStr(s){ let h=1779033703^s.length; for(let i=0;i<s.length;i++){ h=Math.imul(h^s.charCodeAt(i),3432918353); h=h<<13|h>>>19; } return h>>>0; }
function rng(seed){ return ()=>{ seed|=0; seed=seed+0x6D2B79F5|0; let t=Math.imul(seed^seed>>>15,1|seed); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; }

if(!tcg.start){ tcg.start = DATA.generated; saveTcg(); }
const packKey = r => `${r.d}|${r.raw}|${r.w}|${r.q}`;
const oldR = R.filter(r=>r.d<=tcg.start);
/* DLC où l'animal a été chassé ("" pour le jeu de base) */
const packDlc = r => { const g=regionOf(r.map); return g ? (REGIONS[g][1] ? g : "") : isDlc(r.sp) ? regionsOf(r.sp)[0] : ""; };
function buildPacks(){
  /* Après une remise à zéro (tcg.all), tout le journal donne des boosters ; sinon les 20 dernières prises d'avant l'installation */
  const list = (tcg.all ? R : [...oldR.slice(-WELCOME), ...R.filter(r=>r.d>tcg.start)]).map(r=>{ const c=speciesCard(r.sp);
    const dlc=packDlc(r);
    return {key:packKey(r), r, fam:!dlc&&c?c.fam:null, tier:Math.max(1,r.s||0), dlc}; });
  for(let i=0;i<tcg.megaBought;i++) list.push({key:"mega|"+i, fam:null, tier:MEGA_TIER, mega:true});
  return list;
}
Object.keys(bySp).forEach(k=>{ if(!SPECIES[k]){ const c=speciesCard(k); if(c) SPECIES[k]=[c.fr,c.lat]; } });
let PACKLIST = buildPacks();
/* Pile du booster (DLC, famille ou Méga pack) et son habillage */
const pileOf = p => p.mega ? "mega" : p.dlc || p.fam || "mega";
const packLook = p => p.dlc ? {name:REGIONS[p.dlc][0], emoji:DLC_PACKS[p.dlc][0], color:DLC_PACKS[p.dlc][1]} : p.fam ? FAM[p.fam] : {name:"Méga pack", emoji:"✦", color:"#8fd3ff"};
const unopened = () => PACKLIST.filter(p=>!openedSet.has(p.key));

function drawPack(p){
  const rand = rng(hashStr(p.key)), odds = ODDS[p.tier];
  /* Booster DLC : les animaux de la carte du DLC. Ailleurs (familles, Méga packs), jamais de carte DLC */
  const pool = p.dlc ? CARDS.filter(c=>c.game && regionsOf(c.game).includes(p.dlc) && (!c.fur || isDlcCard(c))) : (p.fam ? FAM[p.fam].cards : CARDS).filter(c=>!isDlcCard(c));
  const byR = {game:[],world:[],dlc:[],fur:[]}; pool.forEach(c=>byR[rarOf(c)].push(c));
  const w = {game:p.fam ? Math.min(RARITY.game[3], GAME_SHARE*byR.game.length) : RARITY.game[3], fur:RARITY.fur[3], dlc:p.dlc ? RARITY.dlc[3] : 0};
  w.world = p.dlc ? 0 : 100 - w.game - w.fur;
  const cats = Object.keys(byR).filter(k=>byR[k].length), tot = cats.reduce((s,k)=>s+w[k],0);
  const pickCat = () => { let y = rand()*tot; for(const k of cats){ y-=w[k]; if(y<0) return k; } return cats[cats.length-1]; };
  const pickV = () => { let x = rand()*100; for(let i=0;i<5;i++){ x-=odds[i]; if(x<0) return i+1; } return 1; };
  const n = p.mega ? MEGA_CARDS : PACK_CARDS;
  const out = [...Array(n)].map((_,i)=>{
    let cat = pickCat(), v = pickV();
    if(p.mega && i===n-1){ if(cat==="game") cat="world"; if(v<4) v=4; }   /* Méga pack : au moins une Rare en Or ou mieux */
    let list = byR[cat];
    if(i===0 && p.dlc) list = byR.dlc;   /* au moins une exclu DLC */
    const c = list[Math.floor(rand()*list.length)];
    return {id:c.id, v};
  });
  return out.sort((a,b)=>a.v-b.v);
}
/* ===== Ultra secrets : 20 créatures de jeux vidéo par famille =====
   Elles ne sortent d'un booster qu'une fois toutes ses cartes classiques trouvées (une brillance suffit).
   nom, jeu, année, type, texte, dessin (voir pixelArt). L'identifiant dépend du rang : n'ajouter qu'à la fin d'une liste.
   Dessins originaux en pixel art : aucun visuel officiel. */
const SECRETS = {
cervides:[
["Xerneas","Pokémon X / Y",2013,"Cerf légendaire","Quand sa vie s'achève, il s'endort mille ans sous la forme d'un arbre.","deer 2b4a9b 1d2333 5fd0ff antler:ffd84a eyes:7ff glow"],
["Haydaim","Pokémon Noir / Blanc",2010,"Cerf des saisons","Ses bois fleurissent, verdissent, roussissent ou gèlent selon la saison.","deer a9794f f1dfb8 5dbb4a antler:6a4a2c leaves:5dbb4a"],
["Cerf sans yeux","Don't Starve Together",2017,"Cerf aveugle","Il n'a pas d'yeux, mais son bois ouvre le butin caché de Klaus.","deer 8a7050 c8ae84 333 mini:d8d0b8 fur:6a5238 hair:5a4630"],
["Rodolphe","Animal Crossing",2001,"Renne en tournée","Il distribue les cadeaux dans tout le village, et il lui faut un peu d'aide.","deer c8803a f5e0b8 d03a3a antler:ffd84a rednose robe:d03a3a cheeks"],
["L'esprit du mont","Zelda: Breath of the Wild",2017,"Esprit lumineux","Si le mont Satori brille la nuit, il est là. Approche sans bruit.","deer 8fe8e0 e8fff8 5fd0c8 antler:f0e08a eyes:fff glow mane:d8fff5"],
["Lillia","League of Legends",2020,"Faon des rêves","Timide à l'extrême, elle endort ses ennemis avec les rêves des autres.","human ffd9c0 e58ab5 7ad0c0 ears:leaf hair:e58ab5 mini:8a5a78 flower:7ad0c0 staff:7ad0c0"],
["Enchantress","Dota 2",2013,"Dryade à corps de biche","Elle convainc les bêtes de la forêt de se battre pour elle.","human e8b98a c47a3a 6fae4a ears:leaf hair:e0903a leaves:6fae4a staff:8a5a2c"],
["Cénarius","Warcraft III",2002,"Demi-dieu cerf","Seigneur de la forêt, il a enseigné le druidisme aux elfes de la nuit.","human 8fb07a 3f7a4a 6fae4a antler:c9a46a hair:3f7a4a beard:3f7a4a ears:leaf"],
["Kirin","Monster Hunter",2004,"Dragon ancien","Rapide comme l'éclair, il fait tomber la foudre autour de lui.","deer dfe9f5 fff 7fd0ff unicorn:9fe0ff mane:fff bolt:ffe95a eyes:f55"],
["Esprit ancestral","Elden Ring",2022,"Cerf spectral","Ses bois lumineux portent la mémoire de ceux qui dorment sous terre.","deer 5a5d66 8a8f99 7fe8ff antler:7fe8ff eyes:7fe8ff glow mane:3d4048"],
["Hircine","The Elder Scrolls",1996,"Prince de la chasse","Le dieu de la chasse, père des loups-garous. Il aurait sa place dans ce carnet.","skull e9e0c8 3a2a20 7a2f22 antler:cbb98a hood:4a3222 eyes:f64 spear:9a7a4a"],
["Kelbi","Monster Hunter",2004,"Petit cerf bondissant","Sa corne est un ingrédient de remède très recherché.","deer 7fae8a e9f0d8 4a7a5a mini:e8dcb0 spots:d8ecc8"],
["Deerclops","Don't Starve",2013,"Cerf cyclope","Il arrive en plein hiver et piétine ton campement.","deer 6a6f86 9aa0b5 333 antler:cfc8b8 cyclops:fff fur:4c5066"],
["Gwen","Spiritfarer",2020,"Biche élégante","La première amie à monter à bord. Prévois un mouchoir.","deer c98f6a f5e2cc 8a4a8f hair:5a2f3a scarf:8a4a8f lashes"],
["Bambi","Kingdom Hearts",2002,"Faon invoqué","Appelé en renfort, il gambade autour de Sora et sème de la magie.","deer b8683a f0d8b0 333 spots:f5ecd8 lashes flower:e58ab0"],
["Noelle","Deltarune",2018,"Biche timide","Elle adore Noël, les histoires qui font peur et une certaine camarade de classe.","deer e8c48a fff0cc d03a3a mini:8a5a34 hair:f2d14a scarf:3a9a4a rednose"],
["Gyftrot","Undertale",2015,"Renne farceur malgré lui","Des ados ont décoré ses bois sans lui demander. Retire tout, il t'en remerciera.","deer 9a9a9a eee d03a3a antler:ddd orbs:d03a3a cat:f0f0f0 angry"],
["Cerf légendaire","Red Dead Redemption II",2018,"Cerf de légende","Son trophée améliore la qualité de toutes les peaux. La proie de rêve.","deer e5e0d2 fff 8a7a5a antler:b59a6a scar:a55 fur:cfc8b4"],
["Cernunnos","SMITE",2017,"Dieu cornu","Le dieu celte de la forêt fait tourner les saisons avec sa roue.","human b88a6a 6a4a2c 4f8a3a antler:7a5a34 hair:6a3a20 beard:6a3a20 leaves:d0742a"],
["Le cerf","DEEEER Simulator",2021,"Cerf ordinaire, paraît-il","Son cou s'allonge, ses bois tirent, et la police arrive avec des moutons.","deer c08a50 f5e6c8 333 antler:7a5530 neck shades:111 gun:888"]],
bovides:[
["Beefalo","Don't Starve",2013,"Bison laineux","Tonds-le la nuit pendant qu'il dort. En plein jour, il le prend mal.","bull 7a6248 c8b088 333 horns:e8e0cc afro:5a4632"],
["Écrémeuh","Pokémon Or / Argent",1999,"Vache laitière","Celle de Blanche a traumatisé toute une génération de dresseurs.","bull f09ab0 ffe3c8 333 mini:e8e0c8 patch:333 bell:ffd84a"],
["La chèvre de Toal","Zelda: Twilight Princess",2006,"Chèvre de ranch","Link la ramène à l'étable, et l'arrête à mains nues quand elle charge.","goat 4a5a5a a8b0a0 8a7a4a ramhorns:9a8a5a beard:8a948a"],
["Moumouton","Pokémon Épée / Bouclier",2019,"Mouton rouleur","Au moindre danger, il se met en boule et roule loin des ennuis.","sheep 4a4a55 f5f3ea ddd ramhorns:c8b48a braid:fff"],
["Alistar","League of Legends",2009,"Minotaure","Un coup de tête, un coup de poing au sol, et toute l'équipe vole.","bull 7a5aa0 b99ad0 a03a3a horns:e8d8b0 nosering:ffd84a angry armor:8a6a4a"],
["Ornn","League of Legends",2017,"Dieu forgeron","Cette divinité mi-bélier forge des objets en pleine bataille.","goat 5a4a44 a08a74 ff8a2a ramhorns:d8b070 beard:e8782a fire:ff8a2a hammer:888"],
["Cairne Sabot-de-Sang","Warcraft III",2002,"Chef tauren","Vieux chef des Taurens, fidèle ami de Thrall.","bull 8a7466 cdbca8 9a3a2a horns:e8dcc0 braid:e8e8e8 nosering:ccc totem:8a5a2c feather:d03a3a"],
["Pilgor","Goat Simulator",2014,"Chèvre du chaos","Elle lèche tout, elle casse tout, et les bugs font partie du jeu.","goat e8e4da fff e04a6a goathorns:8a7a62 tongue:f06a8a beard:fff"],
["L'Agneau","Cult of the Lamb",2022,"Gourou laineux","Sauvé du sacrifice, il dirige maintenant sa propre secte. Mignon, mais inquiétant.","sheep f5f0ea fff e03a3a crown:c22 cape:c22 eyes:111 bell:ffd84a"],
["Toriel","Undertale",2015,"Gardienne des Ruines","Elle t'offre une tarte caramel-cannelle et refuse que tu partes.","goat f7f3ee fff 6a4aa8 mini:e8dcc0 flop robe:6a4aa8 fire:ff8a3a lashes"],
["Asgore","Undertale",2015,"Roi des monstres","Un roi redoutable, qui préférerait boire une tasse de thé.","goat f5f0e6 fff 8a3aa8 goathorns:e8dcc0 flop hair:f2c43a beard:f2c43a crown:ffd84a cape:8a3aa8 trident:e33"],
["Ralsei","Deltarune",2018,"Prince à lunettes","Il propose de régler tous les combats avec des câlins.","goat f7f3f5 fff 3aa86a flop wizard:2f7a4a glasses:e86a9a scarf:e86aa8"],
["Astérios","Hades",2020,"Minotaure d'Élysée","Le Minotaure et Thésée font équipe. Il est le plus poli des deux.","bull 5a4038 c8a080 d0a83a horns:f0d890 nosering:ffd84a armor:d0a83a axe:ccc eyes:fd6"],
["Démon Capra","Dark Souls",2011,"Démon à crâne de chèvre","Une petite pièce, deux chiens, deux machettes : bonne chance.","skull e8dfc6 6a4a34 8a3a2a goathorns:8a7452 machete:aaa eyes:f42 fur:6a4a34"],
["Barathrum","Dota 2",2013,"Taureau de l'espace","Il te repère à l'autre bout de la carte et charge sans s'arrêter.","bull 4a9ac8 a8e0f0 333 horns:d8d0b8 nosering:ffd84a braid:8ad0f0 eyes:f53 angry"],
["Le démon taureau","Dark Souls",2011,"Démon des remparts","Il t'attend sur un rempart étroit. Grimpe à la tour et laisse-toi tomber.","bull 4a3a30 8a7462 a22 horns:c8b898 fur:3a2c24 eyes:f64 angry hammer:777"],
["Champimeuh","Minecraft",2011,"Vache champignon","Un bol suffit pour traire de la soupe aux champignons.","cube b02a2a 555 ddd mini:ccc shroom:e33"],
["Le mouton","Worms",1995,"Arme de destruction massive","Il gambade, il bêle, puis il explose.","sheep f0c8b0 fff ff4a3a bomb:333 eyes:fff"],
["La chèvre","Minecraft",2021,"Chèvre des sommets","Elle charge sans prévenir et perd une corne si elle percute de la roche.","goat e8e4dc fff 999 goathorns:8a8478 beard:d8d4cc"],
["La vache","Mario Kart World",2025,"Figurante devenue star","Longtemps simple décor des Prairies Meuh Meuh, elle a enfin pris le volant.","bull fff f0b8b0 4a8ad0 mini:d8c8a0 patch:333 bell:ffd84a wheel:333"]],
anatides:[
["Psykokwak","Pokémon Rouge / Bleu",1996,"Canard migraineux","Plus il a mal à la tête, plus ses pouvoirs psychiques sont puissants.","duck f8d04a f5e8b8 333 tuft:222 daze"],
["L'oie-élan","Don't Starve",2014,"Géante du printemps","Elle arrive avec le printemps, et ses petits électriques avec elle.","goose 6a5a48 e8dcc0 333 antler:a88a62 collar:f0ead8"],
["Canarticho","Pokémon Rouge / Bleu",1996,"Canard au poireau","Il ne quitte jamais son poireau, à la fois arme et casse-croûte.","duck a8845c f5ead0 333 brow:222 leek"],
["Flagada Jones","DuckTales",1989,"Pilote de Picsou","Si ça vole, il peut l'écraser. Il s'en vante, en plus.","duck fafafa fff a83a2a goggles:c83 scarf:f0e08a jacket:8a4a2a hair:c8502a"],
["Howard le canard","Howard the Duck",1986,"Maître du Quack-Fu","Venu d'une planète de canards, il est coincé chez les singes sans plumes.","duck f5f2e4 fff 8a2a2a hat:4a3a3a tie:c33 robe:8a2a2a cigar"],
["Daffy Duck","The Marvin Missions",1993,"Canard mal embouché","Il affronte Marvin le Martien dans l'espace, en postillonnant.","duck 222228 4a4a52 ff9a2a collar:fff angry gun:888"],
["Ketchup","Animal Crossing: New Horizons",2020,"Canette tomate","Une feuille verte sur la tête, une bouille rouge : on dirait le potager.","duck e8402a f5a08a ffb02a leaf:4a9a3a cheeks lashes robe:fafafa"],
["L'Oie","Untitled Goose Game",2019,"Terreur du village","Une belle journée, un village paisible, et une oie abominable. HONK.","goose f7f7f0 ff8a2a 333 honk knife:ccc"],
["Le canard","Duck Hunt",1984,"Cible historique","Le premier canard que des millions de chasseurs ont raté.","duck 5a3a2a d8c0a0 333 head:2a7a3a collar:fff target:f33"],
["Le duelliste","Duck Game",2014,"Canard armé","Une touche du jeu sert uniquement à faire coin-coin.","duck f5f5f0 fff 333 cap:d03a3a gun:777"],
["Donald","Kingdom Hearts",2002,"Magicien de la cour","Le magicien royal qui oublie de te soigner au pire moment.","duck fafafa fff 2f5ad0 cap:3a5ad0 robe:2f5ad0 staff:ffd84a angry"],
["Picsou","DuckTales",1989,"Milliardaire à ressort","Sa canne sert de bâton sauteur, même sur la Lune.","duck fafafa fff c22 tophat:223 glasses:ffd84a robe:c22 coin:ffd84a"],
["Myster Mask","Darkwing Duck",1992,"Justicier masqué","La terreur qui bat des ailes dans la nuit, façon Capcom.","duck fafafa fff 6a3aa8 hat:6a3aa8 mask:5a2a98 cape:6a3aa8 gun:c9a"],
["Dux","Mutant Year Zero",2018,"Canard mutant","Tireur au sarcasme facile, il survole les ruines à l'arbalète.","duck 6a7a5a c8c0a0 4a4a3a goggles:c83 scarf:7a5a3a armor:5a5a4a gun:654"],
["Eugene McQuacklin","Duck Detective",2024,"Canard détective","Fauché, divorcé et accro au pain, il résout tout par la dé-canard-tion.","duck e8c050 f5e2a0 8a6a4a hat:8a6a4a robe:a08a62 magnifier"],
["Le canard placide","Placid Plastic Duck Simulator",2022,"Canard en plastique","Il flotte. C'est tout le jeu, et c'est très bien ainsi.","duck ffd92a ffe97a 4ac0f0 buoy:f55 shades:222"],
["Le champion","Duck Life",2007,"Canard de course","Entraîné à courir, nager et voler pour racheter la ferme.","duck ffe04a fff0a0 e33 bandana:e33 medal:ffd84a"],
["Le fugitif","Escape from Duckov",2025,"Canard survivaliste","Pille, tire, dandine-toi jusqu'à la sortie.","duck f2d24a f8e8a8 4a5a3a helm:4a5a3a armor:4a5a3a gun:444"],
["L'oie du vaisseau","Goose Goose Duck",2021,"Oie très suspecte","Dans l'équipage, certaines oies sont en réalité des canards.","goose fafafa ffa23a 4ab0e0 bubblehelm:aee suit:4ab0e0"],
["Maui Mallard","Donald in Maui Mallard",1995,"Détective et ninja","Détective en chemise hawaïenne, il se change en ninja quand il faut.","duck fafafa fff d03a5a bandana:222 robe:e0593a flower:ffd84a staff:a5723a"]],
leporides:[
["Lockpin","Pokémon Diamant / Perle",2006,"Lapin élégant","Ses oreilles sont fragiles : si on les tire trop fort, il répond à coups de pied.","rabbit a8764a f5e3b8 e58 brow:f5e3b8 fluff:f5e3b8 lashes"],
["Pyrobut","Pokémon Épée / Bouclier",2019,"Lapin buteur","Il transforme un caillou en ballon de feu et vise la lucarne.","rabbit fafafa ffd84a e8402a eartip:e8402a bandana:e8402a ball fire:ff8a2a"],
["Albin","Animal Crossing",2008,"Lapin de Pâques louche","Il cache des œufs partout. Ne parle surtout pas de sa fermeture éclair.","rabbit ffd84a fff0b0 5ac0e8 zip overalls:5ac0e8 cheeks grin"],
["Ravio","A Link Between Worlds",2013,"Marchand masqué","Il s'installe chez toi sans loyer, puis il te loue ses armes.","rabbit d85a9a f0d84a 7a3a8a eyes:4ad teeth robe:a84a8a belt:7a3a2a"],
["Peppy Hare","Star Fox",1993,"Pilote vétéran","« Fais un tonneau ! » Le conseil le plus célèbre de l'espace.","rabbit b8a68a f0e6d0 d04a3a glasses:ddd bandana:d04a3a suit:5a6a7a headset:888"],
["Cream","Sonic Advance 2",2002,"Lapine bien élevée","Elle vole en battant des oreilles, avec Cheese, son petit Chao.","rabbit f5dcb0 fff e8782a flopear eartip:e8a040 robe:e8782a bow:4a8ad0 lashes"],
["Les Lapins Crétins","Rayman contre les lapins crétins",2006,"Envahisseurs","BWAAAAH ! Ils devaient jouer les méchants, ils ont volé la vedette.","rabbit fafafa f8e0e8 e33 wide scream plunger"],
["Jazz","Jazz Jackrabbit",1994,"Lapin mercenaire","Lapin vert, bandana rouge, gros pistolet : les années 90 sur PC.","rabbit 4ac03a c8f0a0 e33 bandana:e33 gun:4a8ad0 angry"],
["Reisen","Touhou 8 : Imperishable Night",2004,"Lapine de la Lune","Regarder ses yeux rouges rend fou.","human ffe0cc b8a0e8 3a3a5a ears:long:f5f0f5 hair:b8a0e8 eyes:f33 tie:e33 robe:3a3a5a"],
["Max","Sam & Max Hit the Road",1993,"Machin lapinoïde hyperactif","Police freelance, zéro patience et beaucoup trop de dents.","rabbit fafafa eee 333 teeth angry gun:666"],
["Vibri","Vib-Ribbon",1999,"Lapine en fil de fer","Glisse ton propre CD dans la console, elle dansera dessus.","wire fff fff fff"],
["Fran","Final Fantasy XII",2006,"Viéra","Archère, mécano et copilote : le vrai cerveau du Strahl.","human c08a62 f0f0f5 333 ears:long:e8e0e0 hair:f5f5fa helm2:445 bow2:a8763a eyes:d44"],
["Robbie","Silent Hill 3",2003,"Mascotte du parc","Un lapin rose plein de sang. Aucun rapport avec Pâques.","rabbit f0a0b8 f8d8e0 4a7ad0 blood overalls:4a7ad0 xeyes"],
["Turner","Overgrowth",2017,"Lapin rebelle","Du kung-fu entre lapins, loups et beaucoup d'os cassés.","rabbit 8a7a68 d8ccb8 6a4a30 robe:6a4a30 sword:ccc angry"],
["Le lapin tueur","Minecraft",2014,"Lapin aux yeux rouges","Il ne vient jamais tout seul : il faut une commande pour l'invoquer.","cube f5f5f5 f0c0c8 fff cubeears:f5f5f5 eyes:e22"],
["Miyamoto Usagi","Samurai Warrior",1988,"Rônin errant","Sabre au côté, il salue d'abord et ne dégaine qu'ensuite.","rabbit fafafa f0e8e0 4a6ab0 robe:4a6ab0 sword:ccd scar:a66"],
["Bonnie","Five Nights at Freddy's",2014,"Lapin animatronique","S'il n'est plus sur la scène, ferme la porte de gauche.","rabbit 6a5ab0 b8a8e0 d33 bow:d33 guitar:d33 robot eyes:f4a"],
["Rayton","F.I.S.T.",2021,"Lapin au poing d'acier","Un vétéran grognon, un énorme poing mécanique au dos.","rabbit 9a8a78 d8c8b0 6a4a30 jacket:6a4a30 mechfist:c08a3a scar:744 angry"],
["Hopus Pocus","Cuphead",2017,"Lapin prestidigitateur","Un des invités du Roi Dé. Son tour préféré, c'est toi qui disparais.","rabbit e8e4dc fff 8a3aa8 tophat:222 bow:c33 cards mustache"],
["Marquis de Hoto","The Night of the Rabbit",2013,"Lapin magicien","Il fait d'un jeune garçon son apprenti marcheur entre les arbres.","rabbit f2efe8 fff b03a3a tophat:7a2a2a robe:b03a3a monocle staff:c9a24a"]],
canides:[
["Amaterasu","Ōkami",2006,"Déesse louve","Elle rend ses couleurs au monde à coups de pinceau céleste.","wolf fafafa f0f0f0 d22 marks:d22 disc:3aa88a fire:ff7a3a"],
["Tails","Sonic the Hedgehog 2",1992,"Renard à deux queues","Il vole en faisant tourner ses queues et répare des avions.","fox f5a82a fff 4a8ad0 twotails bang:f5a82a"],
["Fox McCloud","Star Fox",1993,"Chef d'escadrille","À bord de son Arwing, il protège le système Lylat.","fox c8803a fff d03a3a headset:ccc jacket:eee scarf:d03a3a visor:4f8"],
["Wolf O'Donnell","Star Fox 64",1997,"Rival borgne","« Pas question que je te laisse faire ça, Star Fox ! »","wolf 8a8a96 e0e0e6 6a4a8a eyepatch:222 jacket:4a3a5a spikes:ccc angry"],
["Link loup","Zelda: Twilight Princess",2006,"Héros maudit","Le royaume du crépuscule change le héros en bête, et l'aventure continue.","wolf 4a5a4a d8d8c8 5ad0c8 marks:d8d8c8 earring:4ac eyes:4af chain:999"],
["Lucario","Pokémon Diamant / Perle",2006,"Maître de l'aura","Il sent l'aura de tous les êtres, même les yeux fermés.","wolf 3a72c8 222 f0e08a mask:222 chest:f0e08a eyes:e33 aura:5ac8ff"],
["Feunard","Pokémon Rouge / Bleu",1996,"Renard à neuf queues","Attrape une de ses queues, et tu es maudit pour mille ans.","fox f5e4a8 fff2cc e8a83a ninetails eyes:e33 tuft:f5e4a8"],
["Fenrir","SMITE",2014,"Loup du Ragnarök","Les dieux l'ont enchaîné par peur de la fin du monde. Il s'est libéré.","wolf 5a4a5a b8a0a0 f73 chain:999 eyes:f73 fur:3a2e3a angry fire:ff7a2a"],
["PaRappa","PaRappa the Rapper",1996,"Chien rappeur","« I gotta believe! » Le papa des jeux de rythme.","dog f5e0c0 fff e85a2a beanie:e8602a mic robe:3a8ad0"],
["Tom Nook","Animal Crossing",2001,"Tanuki promoteur","Un prêt sans intérêts, mais un prêt quand même.","tanuki a8764a f0dcb8 3a8a5a mask:5a3a24 robe:3a8a5a leaf:6fc04a coin:ffd84a"],
["Marie","Animal Crossing: New Leaf",2012,"Shih tzu secrétaire","Elle fait tourner la mairie pendant que le maire pêche.","dog f5d858 fff 4a8a6a topknot:f5d858 redband robe:4a8a6a cheeks lashes"],
["Sif","Dark Souls",2011,"Grande louve grise","Elle garde la tombe de son maître Artorias, son épée dans la gueule.","wolf 7a808a d0d4da 9ab swordmouth fur:5a606a scar:a55"],
["Gregg","Night in the Woods",2017,"Renard punk","Couteaux, vélo, guitare et petits délits entre amis.","fox d8703a f5e0c8 222 jacket:222 guitar:c33 wink"],
["Sam","Sam & Max Hit the Road",1993,"Chien détective","Costume, chapeau et phrases interminables : la tête du duo.","dog b5763a f0d8b0 4a5a8a hat:4a5a7a robe:4a5a8a tie:d33"],
["D-Dog","Metal Gear Solid V",2015,"Chien loup de Snake","Recueilli chiot en Afghanistan, il repère ennemis et otages à l'odeur.","wolf 6a6460 c8c0b4 555 eyepatch:222 armor:4a4a3a scarf:5a5a3a"],
["Canigou","Fallout",1997,"Chien des Terres désolées","Le meilleur ami de l'homme, même après la bombe.","dog a8743a 3a2a20 5a7a9a saddle:3a2a20 goggles:b83 bandana:c33"],
["Ahri","League of Legends",2011,"Renarde à neuf queues","Son charme attire les invocateurs droit sous la tour.","human ffe0cc 222 d33 ears:ptr:222 hair:222 ninetails:fff eyes:fc3 robe:d33 orb:6af cheeks"],
["Blaidd","Elden Ring",2022,"Demi-loup","Le frère d'armes de Ranni, loyal jusqu'au bout.","wolf 7a7470 cfc8be 4a5a7a armor:6a7078 cape:3a4a6a sword:bcd fur:5a5450"],
["Le chien","Duck Hunt",1984,"Moqueur professionnel","Tu rates le canard, il rigole. Aucun fusil ne marche contre lui.","dog a8683a f0d0a0 5a3018 flopear2:5a3018 laugh grass"],
["Le renardeau","Tunic",2022,"Petit aventurier","Une tunique, un bâton, et un manuel illisible à reconstituer page par page.","fox f08a3a fff 4ab05a robe:4ab05a sword:cde shield:4a7ad0"]],
ursides:[
["Banjo","Diddy Kong Racing",1997,"Ours au sac à dos","Avant sa grande aventure avec Kazooie, il pilotait déjà un kart.","bear a8683a f0d0a0 ffd84a overalls:ffd84a pack:4a7ad0 bird:d33"],
["Kuma","Tekken",1994,"Ours karatéka","Le garde du corps de Heihachi. Oui, un vrai ours.","bear 6a4630 b8926a c33 scarf:c33 angry scar:c88 bracelets"],
["Panda","Tekken 3",1997,"Garde du corps","Elle veille sur Xiaoyu et repousse les avances de Kuma.","panda fafafa 222 e58ab0 bow:e58ab0 bracelets lashes"],
["Bearger","Don't Starve",2014,"Ours-blaireau géant","Il débarque en automne et dévore toutes tes provisions.","badger 3a3430 e8e0d0 a33 fur:2a2420 angry teeth"],
["Goss Harag","Monster Hunter Rise",2021,"Ours des neiges","Il souffle du givre sur ses bras pour en faire des lames de glace.","bear d8e0e8 a86a6a 5ab0e8 icebeard:9fe0ff snow angry fur:b8c4d0"],
["Cheeseburger","Far Cry 5",2018,"Grizzly diabétique","Trop de cheeseburgers dans sa vie. Il se bat à tes côtés quand même.","bear 8a5a34 c8986a 3a5a8a collar:3a5a8a medal:ffd84a"],
["Chelours","Pokémon Soleil / Lune",2016,"Câlin mortel","Son étreinte affectueuse brise les os. Refuse poliment.","bear f08ab0 222 fff mascot:222"],
["Ursaking","Légendes Pokémon : Arceus",2022,"Ours des tourbières","La tourbe de Hisui lui fait une armure.","bear 5a4438 a88a6a e0b04a moon:f0d080 fur:3a2c26 angry"],
["Ursa","Dota 2",2013,"Ours guerrier","Plus il griffe la même cible, plus ça fait mal.","bear 8a3a2a 5a4a6a f0d8b0 eyes:f84 angry scar:c88 toothneck"],
["Volibear","League of Legends",2011,"Ours de l'orage","Demi-dieu de la foudre, il déteste tout ce qui ressemble à la civilisation.","bear b8c8e0 fff 5ab0ff bolt:ffe95a armor:5a6a8a eyes:6df glow scar:88a"],
["Tibbers","League of Legends",2009,"Peluche enflammée","L'ours en peluche d'Annie. Ne le lance pas sur tes amis.","bear 7a4a2c c8935a ff7a2a stitch eyes:fa3 glow fire:ff7a2a"],
["Chen Brune d'Orage","Warcraft III: The Frozen Throne",2003,"Maître brasseur","Ce panda voyage à la recherche de la bière parfaite.","panda f5f0e8 2a2422 c8602a straw:d8b060 keg robe:c8602a"],
["Freddy Fazbear","Five Nights at Freddy's",2014,"Ours animatronique","Vedette de la pizzeria le jour, cauchemar du veilleur la nuit.","bear 8a5a34 c8935a 222 tophat:222 bow:222 mic robot eyes:6cf"],
["Angus","Night in the Woods",2017,"Ours tranquille","Calme, sceptique et excellent cuisinier.","bear 6a4a3a a88a70 b03a3a glasses:222 hat:6a3a3a tie:b03a3a"],
["Naughty Bear","Naughty Bear",2010,"Peluche rancunière","Personne ne l'a invité à l'anniversaire. Mauvaise idée.","bear b8864a e0b880 a33 stitch eartear knife:ccc scar:844 angry"],
["Monokuma","Danganronpa",2010,"Proviseur machiavélique","Moitié ours, moitié désespoir. Puhuhuhu !","bear fafafa fff e22 half:222 eyes:222 redeye grin"],
["Arzuros","Monster Hunter Portable 3rd",2010,"Ours à miel","Si tu portes du miel, il viendra te le demander.","bear 3f8a8a c8b080 e8b03a spikesback:2a5a5a honey"],
["Teddie","Persona 4",2008,"Mascotte creuse","À l'intérieur du costume, il n'y a rien. Enfin, au début.","bear 3a72d0 fafafa d33 robe:d33 buttons zip cheeks"],
["Hank","Bear and Breakfast",2022,"Ours aubergiste","Il ouvre des chambres d'hôtes en forêt et héberge des humains.","bear 7a5a44 c8a888 4a9a7a bandana:4a9a7a key:ffd84a"],
["Bark","Sonic the Fighters",1996,"Ours polaire boxeur","Il ne dit jamais un mot, ses poings parlent pour lui.","bear f5f0d8 fff 4a9a4a beanie:c33 scarf:4a9a4a gloves:e8a83a"]],
mustelides:[
["Mustébouée","Pokémon Diamant / Perle",2006,"Belette à bouée","La collerette de son cou se gonfle comme une bouée.","otter f08a3a f8e0a8 ffd84a buoy:ffd84a"],
["Marotter","Don't Starve Together",2024,"Loutre voleuse","Elle vit au bord de l'eau et te chipe ton poisson.","otter 2e2a2c e0d0b0 333 eyes:fff fang"],
["Moustillon","Pokémon Noir / Blanc",2010,"Loutre au coquillage","Son coupillage lui sert de couteau et d'assiette.","otter 6ac0e8 fff f0d8a0 headwhite:fff shell:f0d8a0 freckles"],
["Lou","Animal Crossing",2015,"Loutre décoratrice","Elle travaille avec son oncle et rêve de belles maisons.","otter f09aa8 fff0e8 d84a4a flower:ffd84a robe:d84a5a cheeks lashes"],
["L'ottuk","World of Warcraft",2022,"Loutre de monte","Aux îles aux Dragons, les Rohart la sellent pour aller pêcher.","otter 7a5238 e8d8b8 4a6a8a crest:4a6a8a spikesback:4a6a8a saddle:a83a2a"],
["Sly Cooper","Sly Raccoon",2002,"Raton cambrioleur","Issu d'une longue lignée de voleurs, il ne vole que les voleurs.","tanuki 8a8a92 d8d4cc 3a6ad0 mask:222 cap:3a6ad0 robe:3a6ad0 staff:ffd84a"],
["Le blaireau","Far Cry Primal",2016,"Compagnon teigneux","Une fois apprivoisé, il fait reculer même les plus gros prédateurs.","badger 5a4a3e d8ccb8 333 angry claws grass"],
["Rocket Raccoon","Marvel vs. Capcom 3",2011,"Raton artilleur","Ne le traite pas de raton laveur : il a toujours un plus gros pistolet.","tanuki 9a6a42 e8d8c0 d8702a mask:3a2a22 gun:889 armor:d8702a angry"],
["Catcoon","Don't Starve",2014,"Mi-chat, mi-raton","Offre-lui un cadeau, il te rendra quelque chose. Parfois utile.","tanuki 8a8e9a d0d4dc 333 mask:2a2a32 eyes:fff"],
["Les fouines","Roger Rabbit",1988,"Patrouille véreuse","Elles pourchassent les Toons. Leur point faible : le fou rire.","otter a87a5a e8d0b0 d88ab0 hat:d88ab0 jacket:d88ab0 tie:222 fang"],
["Le glouton","Far Cry 5",2018,"Teigne du Montana","Il pèse trois fois rien et fonce sur toi comme un ours.","badger 4a3226 b8946a 333 angry teeth claws fur:3a261c"],
["La moufette","Red Dead Redemption",2010,"Rayée et redoutée","Dans l'Ouest, personne ne dégaine plus vite qu'elle.","badger 222226 fafafa 8aca5a stink:8aca5a"],
["Daxter","Jak and Daxter",2001,"Loutre-belette bavarde","Tombé dans l'éco noire, il est devenu loutrelette et n'a plus arrêté de parler.","otter f0902a ffe0a0 3a7ad0 goggles:4a7ab0 longears:f0902a grin"],
["Nack la fouine","Sonic: Triple Trouble",1994,"Voleur de gemmes","Tireur et chasseur de primes, il a aussi pour nom Fang.","otter 8a6ab8 f0e0d0 a8703a hat:8a5a2c gun:888 fang belt:a8703a"],
["La mère blaireau","Shelter",2013,"Mère courage","Cinq petits à nourrir, un aigle dans le ciel et l'hiver qui approche.","badger 6a6a6a fafafa 222 grass cubs"],
["L'hermine","Inscryption",2021,"Carte qui parle","Une carte très bavarde. Elle te demande d'éviter de la sacrifier.","otter c8904a f8f0d8 8a2a1a cardframe eyes:111 angry"],
["Wolverine","X-Men: Children of the Atom",1994,"Le glouton, version mutant","Son nom anglais désigne le glouton, le plus féroce des mustélidés.","human f0c0a0 222 ffd020 cowl:ffd020 clawsmetal robe:ffd020 angry"],
["Le ratel","Far Cry 4",2014,"Boule de rage","Tigres, rhinocéros, soldats... et c'est lui que les joueurs redoutent.","badger 2a2624 e8e4da a33 honeycap angry teeth eyes:f42"],
["Kamaitachi","Nioh 2",2020,"Belette aux faucilles","Un yokai du vent : tu es coupé avant même de l'avoir vu.","otter b8c0a0 f0ecd8 6ad0a0 scythes wind eyes:fd4 angry"],
["Pascal","Animal Crossing: Wild World",2005,"Loutre philosophe","Une coquille Saint-Jacques contre une pensée profonde, mec.","otter 9a5a3a f0d8b8 e8a0b0 shell:f0a0b0 mustache2:f0d8b8 chill"]],
phasianides:[
["Chica","Five Nights at Freddy's",2014,"Poule animatronique","Si tu entends des casseroles dans la cuisine, c'est elle.","chicken e8c83a f5e08a ff8a2a robot eyes:c4f teeth bandana:fafafa"],
["Braségali","Pokémon Rubis / Saphir",2002,"Coq kickboxeur","Il saute par-dessus un immeuble de trente étages.","chicken d8302a f0dca0 f0dca0 hair:f0dca0 fire:ff8a2a angry"],
["Dindou","Animal Crossing",2001,"Dindon chef cuisinier","Invité à la fête de la moisson, il a vite compris qu'il était au menu.","chicken e07ab0 8a8ac8 fafafa wattle:7a8ae0 tophat:fafafa robe:fafafa tired"],
["Ho-Oh","Pokémon Or / Argent",1999,"Phénix arc-en-ciel","Un arc-en-ciel se forme derrière lui quand il vole.","bird d83a2a fafafa ffd84a crest:ffd84a rainbow ring:fafafa"],
["La Cocotte","Zelda: A Link to the Past",1991,"Vengeance à plumes","Frappe-la une fois de trop et tout le poulailler te tombe dessus.","chicken fafafa fff e33 swarm angry"],
["Chocobo","Final Fantasy II",1988,"Monture à plumes","Kweh ! On le monte, on l'élève, on le fait courir.","bird ffd22a ffe98a 4a8ad0 crest:ffd22a neck"],
["Yian Kut-Ku","Monster Hunter",2004,"Wyverne à gros bec","Un bruit trop fort l'assomme. Au réveil, il est furieux.","chicken d87a6a f0c8a0 5a7ac8 crest:e89a8a wings:c86a5a scales:b85a4a"],
["Le dindon","Don't Starve",2013,"Voleur de baies","Il surgit d'un buisson, mange toutes tes baies et détale.","chicken 6a4a30 c8a878 d33 wattle:d33 fan:8a6a48"],
["Billy Hatcher","Billy Hatcher and the Giant Egg",2003,"Garçon en costume de coq","Il fait rouler des œufs géants pour ramener le matin.","human ffd8b8 a8683a e33 roosterhood:fafafa egg robe:e33"],
["Le poulet","Crossy Road",2014,"Piéton imprudent","Pourquoi le poulet traverse-t-il la route ? Pour battre ton record.","cube fafafa ffa23a e33 cubechicken"],
["Le poulet bricoleur","Ultimate Chicken Horse",2016,"Constructeur de pièges","Rends le niveau impossible pour tes amis, mais pas pour toi.","chicken f5f0e0 fff e33 saw glasses:333"],
["Moorhuhn","Moorhuhn",1999,"Lagopède effronté","Quatre-vingt-dix secondes pour le tirer : il a vidé tous les bureaux d'Allemagne.","chicken 9a6a3a e8d0a0 e33 tongue:f58 brow:e33 target:f33 daze"],
["Le cavalier poulet","Minecraft",2013,"Bébé zombie monté","Petit, rapide, rarissime, et bien plus dangereux qu'il n'en a l'air.","cube fafafa ffa23a e33 cubechicken rider:4a8a4a"],
["Le poulet","Counter-Strike: GO",2012,"Civil innocent","Il ne gêne personne, et pourtant tout le monde lui tire dessus.","chicken f0e8dc fff d33 crosshair:3f5 bandana:5a6a4a"],
["Le poulet à shooter","Fable",2004,"Ballon d'Albion","Un concours récompense le plus beau coup de pied. Pauvre bête.","chicken c8803a f0d8a8 c33 daze feathersfly"],
["Richard","Hotline Miami",2012,"Masque de coq","« Aimes-tu faire du mal aux gens ? » Il pose les questions.","chicken f5f0e0 ffd84a e23 jacket:f5e6c8 letter neon eyes:111"],
["Sonny Featherland","Chicken Police",2020,"Coq détective","Un vieux flic à plumes dans un polar en noir et blanc.","chicken c8c8c8 eee 888 hat:444 robe:555 tie:222 cigar"],
["Le poulet mural","Castlevania",1986,"Rôti de château","Caché dans un mur depuis des siècles, et pourtant il soigne.","roast c8782a f0c070 fafafa bricks"],
["Le poulet de Rivebois","Skyrim",2011,"Intouchable","Frappe cette poule et tout le village sort les épées.","chicken a8583a e8c8a0 c33 dragonhelm swordsback"],
["Kulu-Ya-Ku","Monster Hunter World",2018,"Voleur d'œufs","Il ramasse un rocher et s'en sert comme bouclier.","bird c8b06a f0e4b8 e0603a crest:e0603a rock spots:7a6a3a"]],
felides:[
["Miaouss","Pokémon Rouge / Bleu",1996,"Chat porte-bonheur","Il adore tout ce qui brille. Celui de la télé parle, en plus.","cat f5e8c0 fff ffd84a coinhead:ffd84a whisk"],
["Félinferno","Pokémon Soleil / Lune",2016,"Catcheur tigré","Sa ceinture crache du feu, et il assure le spectacle.","cat 3a3a42 8a8a92 e0402a stripes:e0402a belt:ffb02a fire:ff7a2a angry eyes:fd4"],
["Le lynel","The Legend of Zelda",1986,"Centaure à tête de lion","Croise-le trop tôt en montagne et la partie s'arrête là.","cat 4a5ac8 a8b0f0 d83a2a mane:d8402a sword:ccc shield:c83 angry eyes:fd4"],
["Orin","Touhou 11",2008,"Chatte des enfers","Elle promène des cadavres dans sa brouette, tout sourire.","human ffe0cc c22a2a 2a4a3a ears:ptr:222 hair:c22a2a robe:2a4a3a braid:c22a2a grin"],
["Blinx","Blinx: The Time Sweeper",2002,"Balayeur du temps","Il aspire le temps et le recrache. Rembobine, accélère, recommence.","cat f0902a fff 3a6ad0 goggles:4ac8f0 jacket:3a6ad0 vacuum"],
["Big","Sonic Adventure",1998,"Gros matou pêcheur","Il cherche Froggy, sa grenouille. Encore.","cat 7a5ab8 f0e0f0 a8703a big belly:f0e8f0 rod froggy sleepy"],
["Blaze","Sonic Rush",2005,"Princesse de feu","Elle vient d'une autre dimension et garde les Sol Emeralds.","cat a87ad0 f8e8e0 e8407a robe:7a3a9a fire:ff7a2a gem:e33 ponytail lashes"],
["M'aiq le Menteur","Morrowind",2002,"Khajiit philosophe","M'aiq en sait beaucoup et en dit un peu. Il est de tous les épisodes.","cat b8925a e8d8b0 8a6a3a hood:c89a3a spots:7a5a2c robe:a8762a"],
["King","Tekken",1994,"Catcheur au masque de jaguar","Il se bat pour financer un orphelinat.","cat e0a83a fff0c8 4a7ad0 spots:5a3a1a muscle:d89a6a angry cape:4a5ad0"],
["Felyne","Monster Hunter",2004,"Chat compagnon","Il cuisine, il se bat, et il vole ton butin. Miaou !","cat f0dcb0 fff a8703a eartip:8a5a34 pawclub armor:7a8a5a"],
["Morgana","Persona 5",2016,"Voleur fantôme","Ce n'est PAS un chat. Et il voudrait que tu ailles te coucher.","cat 2a2a32 fafafa ffd84a mask:1a1a20 bandana:ffd84a eyes:4af sword:dde whitemouth"],
["Rengar","League of Legends",2012,"Chasseur de trophées","Il bondit des buissons et porte ses trophées en collier.","cat c8c0b4 f0ece4 a83a2a mane:f0ece4 eyepatch:5a3a2a toothneck knife:ccd angry"],
["Yuumi","League of Legends",2019,"Chatte magique","Elle s'accroche à un allié et le laisse faire tout le travail.","cat a8b4d8 fff 8a5ad0 book moongem:9fe0ff cheeks lashes"],
["Nargacuga","Monster Hunter Freedom Unite",2008,"Wyverne panthère","Dans le noir, on ne voit que la traînée rouge de ses yeux.","cat 22242e 3a3e4c e22 eyes:f22 glow trails wings:2a2c38"],
["Mae","Night in the Woods",2017,"Chatte désabusée","Elle a quitté la fac et marche sur les fils électriques.","cat 4a5a78 5a6a88 e0603a bangs:c04a3a bigeyes:f8f0e0 robe:e8903a"],
["Le chat","Stray",2022,"Chat errant","Une touche pour miauler, un drone sur le dos, une ville à sauver.","cat e0903a fff5e0 4ae0d0 stripes:b0621a drone neon"],
["Taokaka","BlazBlue",2008,"Chasseuse affamée","Sous la capuche : deux yeux rouges, un sourire et un ventre vide.","hoodcat d8b88a 2a1a1a c33 eyes:f33 grin claws"],
["Felicia","Darkstalkers",1994,"Femme-chat","Elle rêve de devenir une star de comédie musicale.","human ffdcc0 4a8ae0 fff ears:ptr:4a8ae0 hair:4a8ae0 bell:ffd84a whisk pawgloves"],
["Red XIII","Final Fantasy VII",1997,"Fauve à la queue de feu","Son vrai nom est Nanaki, et il est bien plus jeune qu'il n'en a l'air.","cat d0502a f0a05a 222 hair:2a1a1a eyepatch:a22 feather:f5e6c8 marks:222 fire:ff8a2a"],
["Bubsy","Bubsy",1993,"Lynx à jeux de mots","« Qu'est-ce qui pourrait mal tourner ? » Un peu tout, en fait.","cat e8963a fff8e8 e33 robe:fafafa bang2:e33 tufts:8a4a1a grin"]],
suides:[
["Ganon","The Legend of Zelda",1986,"Roi démon porcin","Il lui faut une flèche d'argent pour rester au tapis.","pig 3a7a8a 8ac0b0 e08a2a tusks:f0e8d0 bighorns:e8d8b0 trident:ddd cape:7a2a2a eyes:fd3 angry"],
["Pumbaa","Le Roi lion",1994,"Phacochère sans souci","Dans l'étage bonus, il gobe tous les insectes qui tombent. Hakuna matata.","boar b05a3a e0a880 2a1a1a tusks:f0e8d0 mane:2a1a1a bug grin"],
["Porkrind","Cuphead",2017,"Marchand borgne","Il échange des atouts contre tes pièces. Sourire non compris.","pig d8a07a f0c8a8 5a4a42 eyepatch:222 overalls:5a4a42 angry"],
["Roitiflam","Pokémon Noir / Blanc",2010,"Cochon lutteur","Sa barbe de feu grandit avec sa colère.","pig d8502a 4a3a3a ffb02a tusks:fff firebeard bighorns:4a3a3a belt:ffd84a angry"],
["Le Moblin","The Legend of Zelda",1986,"Sbire de Ganon","Lance au poing et groin au vent, il garde les forêts d'Hyrule.","pig c8702a f0b870 4a8a3a tusks:fff spear:9a7a4a armor:6a4a2a angry"],
["Gourmelet","Pokémon Écarlate / Violet",2022,"Cochon parfumé","Il renifle toute la journée. L'ennemi croit qu'il se bat, il cherche à manger.","pig 5a6460 8a9890 e8c84a tuft:3a4440 leaf:6ab04a cheeks"],
["Le sanglier blindé","Dark Souls",2011,"Cochon en armure","Il barre la route de la paroisse. Attire-le dans le feu.","boar 5a5a62 a8a8b0 888 tusks:e8e0d0 armor:9a9aa4 helm:9a9aa4 angry eyes:f64"],
["Zhu Bajie","Black Myth: Wukong",2024,"Compagnon de voyage","Glouton, vantard et mi-cochon, il suit le Prédestiné vers l'Ouest.","pig c89a82 e8c0a8 6a3a2a rake robe:6a3a2a beads hat3:2a2222"],
["Bebop","Teenage Mutant Ninja Turtles",1989,"Phacochère punk","Le premier grand boss du jeu d'arcade, avec Rocksteady jamais loin.","boar 8a5a3a c89a72 8a3ab0 mohawk:8a3ab0 shades:c3f tusks:fff gun:889 vest:c33"],
["Bormin","Mutant Year Zero",2018,"Sanglier mutant","Il charge les ennemis tête baissée, le fusil à pompe en main.","boar 6a5a4a a8947c 4a5a4a tusks:f0e8d0 armor:5a5e54 gun:555 scar:a66"],
["Le cochon","Minecraft",2009,"Monture à carotte","Une selle, une carotte au bout d'un bâton, et c'est parti.","cube f0a0a8 e07a8a fff cubepig carrot"],
["Piglin","Minecraft",2020,"Marchand du Nether","Porte de l'or sur toi ou prépare-toi à courir.","cube e8a890 d08870 ffd84a cubepig tuskcube robe:6a4a2a"],
["Le Roi cochon","Angry Birds",2009,"Voleur d'œufs","Il n'a jamais mangé un seul œuf, mais ne le répète pas.","pig 6ac83a 9ae05a ffd84a crown:ffd84a round smug"],
["Chopper","Overwatch",2016,"Masque de cochon","Un crochet, une chaîne, et te voilà nez à groin avec son fusil.","human d8a888 888 5a4a3a pigmask:9a8a80 hook ponytail armor:4a4a44 big"],
["Pey'j","Beyond Good & Evil",2003,"Oncle mécano","Il a élevé Jade, il répare tout, et il est plutôt gaz.","pig d8a888 f0ccb0 4a7a5a goggles:c83 robe:4a7a5a wrench mustache"],
["Bristleback","Dota 2",2013,"Bagarreur à piquants","Il se bat de dos, et c'est toi qui as mal.","boar a87a4a e0c090 7a3a2a quills:e8d8b0 tusks:fff mace angry"],
["Le chevaucheur de cochon","Clash of Clans",2012,"Cavalier à crête","HOOOOG RIDER ! Les remparts, son cochon les saute.","human 8a5a3a 2a1a14 d8a83a mohawk:2a1a14 beard:2a1a14 hammer:888 pigmount"],
["Bullfango","Monster Hunter",2004,"Sanglier sournois","Il te charge toujours quand tu combats autre chose.","boar 5a4030 a8886a 333 tusks:f0ead8 fur:3a281e angry dust"],
["Le huran","World of Warcraft",2004,"Homme-sanglier","Son clan vit dans les ronces des Tarides et n'aime pas la visite.","boar 7a5238 c8a07a a33 tusks:f0e8d0 mane:3a2a20 spear:9a7a4a angry"],
["Le cochon maléfique","Tomba!",1997,"Sorcier porcin","Tomba doit capturer les sept cochons maléfiques pour lever leur sort.","pig b86ac8 e8b0e0 f0c03a wizard:5a2a8a robe:5a2a8a staff:ffd84a swirl angry"]]
};
/* Image de chaque carte secrète, dans l'ordre des listes : page Wikipédia « personnage > jeu » (jaquette), ou adresse directe (voir directImage).
   Seules les adresses sont ici, jamais les images. Vide = pixel art */
const SEC_WIKI = {
cervides:["#716", "#586", "~dontstarve|No-Eyed Deer|dont-starve-game/images/8/8f/No-Eyed_Deer.png", "~animalcrossing|Jingle|animalcrossing/images/a/a6/Jingle_NH.png", "~zelda|Lord of the Mountain|zelda_gamepedia_en/images/8/81/BotW_Lord_of_the_Mountain_Model.png", "lol:Lillia", "dota:enchantress", "~wowpedia|Cenarius|wowpedia/images/7/71/Cenarius_TCG.jpg", "~monsterhunter|Kirin|monsterhunter/images/f/f5/MHW-Kirin_Render_001.png", "~eldenring|Regal Ancestor Spirit|eldenring/images/e/e3/ER_Regal_Ancestor_Spirit.png", "~elderscrolls|Hircine|elderscrolls/images/7/76/Hircine_ESO.png", "~monsterhunter|Kelbi|monsterhunter/images/f/f1/MHW-Kelbi_Render_001.png", "~dontstarve|Deerclops|dont-starve-game/images/8/85/Deerclops.png", "~spiritfarer|Gwen|spiritfarer/images/5/5e/Gwen_Full.png", "~disney|Bambi (character)|disney/images/c/ce/Profile_-_Bambi.png", "~deltarune|Noelle Holiday|deltarune/images/8/8c/Noelle_Holiday_artwork_LINE_sticker.png", "~undertale|Gyftrot|undertale/images/a/af/Gyftrot_battle_idle.gif", "~reddead|Legendary Buck \"Obie\"|reddeadredemption/images/3/3e/Legendarybuck.jpg", "~smite|Cernunnos|smite_gamepedia/images/8/85/T_Cernunnos_Default_Card.png", ">Deeeer Simulator"],
bovides:["~dontstarve|Beefalo|dont-starve-game/images/e/e4/Beefalo.png", "#241", "~zelda|Ordon Goat|zelda_gamepedia_en/images/b/b5/TP_Ordon_Goat_Model.png", "#831", "lol:Alistar", "lol:splash/Ornn", "~wowpedia|Cairne Bloodhoof|wowpedia/images/d/db/Cairne_Wei.jpg", "~goatsimulator|Goat|goatsimulator_gamepedia/images/b/b3/NormalGoat.png", "~villains|Lamb (Cult of the Lamb)|villains/images/4/43/Lamb_artp1.png", "Toriel", "Asgore Dreemurr", "~deltarune|Ralsei|deltarune/images/1/1f/Ralsei_artwork_Famitsu.png", "~hades|Asterius|hades_gamepedia_en/images/5/50/Asterius.png", "~darksouls|Capra Demon|darksouls/images/7/71/Capra_Demon_Render.png", "dota:spirit_breaker", "~darksouls|Taurus Demon|darksouls/images/b/b4/Taurus_Demon_Render.png", "~minecraft|Mooshroom|minecraft_gamepedia/images/1/1c/Red_Mooshroom_JE4.png", "~worms|Sheep|worms/images/f/fc/W4_Sheep.png", "~minecraft|Goat|minecraft_gamepedia/images/f/f8/Goat_JE1_BE1.png", "!Cow (Mario)"],
anatides:["#54", "~dontstarve|Moose/Goose|dont-starve-game/images/d/dd/Goose.png", "#83", "~disney|Launchpad McQuack|disney/images/9/9b/Croppedimage318436-jetmcquackintera.png", "~hero|Howard the Duck (Marvel)|p__/images/4/4a/Howard_the_Duck.png|protagonist", "~hero|Daffy Duck (Looney Tunes)|p__/images/f/f5/DaffyDuckPose.png|protagonist", "~animalcrossing|Ketchup|animalcrossing/images/4/42/Ketchup_NH.png", "~villains|Goose (Untitled Goose Game)|villains/images/c/c5/Goose_CharacterArt.png", "~nintendo|Duck (Duck Hunt)|nintendo/images/2/2d/Duck.jpg|en", "steam:312530", "Donald Duck", "Scrooge McDuck", "~disney|Darkwing Duck (character)|disney/images/f/fc/Darkwing_Duck_keyart.png", "~mutantyearzero|Dux|mutant-year-zero-road-to-eden/images/9/9b/Dux_Portrait.png", "steam:2637990", "steam:1999360", "~ducklife|The Duck|ducklife/images/5/54/Baby_Duck_(DL_Flash).png", "steam:3167020", "~goose-goose-duck|Goose|goose-goose-duck/images/d/dd/Goose.png", "!Maui Mallard in Cold Shadow"],
leporides:["#428", "#815", "~animalcrossing|Zipper T. Bunny|animalcrossing/images/e/e3/Zipper_NH.png", "~zelda|Ravio|zelda_gamepedia_en/images/c/ce/ALBW_Ravio_Model.png", "~starfox|Peppy Hare|starfox/images/9/93/Peppy_Hare_2026.png", "~sonic|Cream the Rabbit|sonic/images/2/28/SRCWCream.png", "~hero|Rabbids|p__/images/b/ba/Rabbids.png|protagonist", "~jazzjackrabbit|Jazz Jackrabbit|jazzjackrabbit/images/2/27/Jazz.png", "~touhou|Reisen Udongein Inaba|touhou/images/0/02/Th155Reisen.png", "~samandmax|Max|samandmax/images/8/8a/MaxBasicPhoto_2_(STW_REM)_(FIXED).png", "~vibribbon|Vibri|vibribbon/images/8/8a/Vibri.png", "Fran (Final Fantasy)", "~silenthill|Robbie the Rabbit|silent/images/1/13/Robbie.png", "steam:25000", "~minecraft|Rabbit|minecraft_gamepedia/images/d/df/Killer_Bunny_JE3.png", "~hero|Miyamoto Usagi|p__/images/3/3d/Usagi_yojimbo_png_by_trainboy452_dhxfjjc.png|protagonist", "~freddy-fazbears-pizza|Bonnie the Rabbit|freddy-fazbears-pizza/images/2/2a/ClassicBonnie_Infobox.png", "steam:1330470", "~cuphead|Hopus Pocus|cuphead/images/1/15/HopusPocus.png", "~gamicus|Marquis de Hoto|gamia_gamepedia_en/images/b/bb/Marquis_de_Hoto.png"],
canides:["Amaterasu (Ōkami)>Ōkami", "Tails (Sonic the Hedgehog)", "Fox McCloud", "~starfox|Wolf O'Donnell|starfox/images/6/6d/Wolf_O'Donnell_2026.png", "~zelda|Wolf Link|zelda_gamepedia_en/images/a/a4/TPHD_Wolf_Link_and_Midna_Artwork.png", "#448", "#38", "~smite|Fenrir|smite_gamepedia/images/4/46/T_Fenrir_Default_Card.png", "PaRappa>PaRappa the Rapper", "Tom Nook", "Isabelle (Animal Crossing)", "~darksouls|Great Grey Wolf Sif|darksouls/images/3/38/Sif.png", "~nightinthewoods|Gregg Lee|nightinthewoods/images/5/55/Gregg_Harfest_Die_00000.png", "~samandmax|Sam|samandmax/images/7/7b/SamBasicPhoto_1_(STW_REM).png", "~metalgear|DD|metalgear/images/0/0e/1411184745704.jpg", "Dogmeat (Fallout)", "lol:Ahri", "~eldenring|Blaidd the Half-Wolf|eldenring/images/7/7f/ER_NPC_Closeup_Blaidd.png", "~supersmashbros|Duck Hunt|ssb/images/9/9d/DuckHuntDuo.png", "steam:553420"],
ursides:["Banjo (Banjo-Kazooie)", "~tekken|Kuma II|tekken/images/8/80/Kuma_TK8_render.jpg|en", "~tekken|Panda|tekken/images/e/eb/Panda_TK8_render_(High_Resolution).jpg|en", "~dontstarve|Bearger|dont-starve-game/images/8/88/Bearger.png", "~monsterhunter|Goss Harag|monsterhunter/images/7/77/MHRise-Goss_Harag_Render_001.png", "~farcry|Cheeseburger|farcry/images/6/62/Fc5_cheeseburger_roster.png", "#760", "#901", "dota:ursa", "lol:Volibear", "lol:splash/Annie", "~wowpedia|Chen Stormstout|wowpedia/images/6/6b/Chen_Stormstout_by_Wei_Wang.jpg", "~freddy-fazbears-pizza|Freddy Fazbear|freddy-fazbears-pizza/images/b/b5/Freddy_Fazbear_Render.png", "~nightinthewoods|Angus Delaney|nightinthewoods/images/7/7a/Angus_bod_00000.png", "~villains|Naughty Bear|villains/images/6/64/AccentLeft.png", "!Monokuma", "~monsterhunter|Arzuros|monsterhunter/images/e/ed/MHRise-Arzuros_Render_001.png", "~megamitensei|Teddie|megamitensei/images/9/90/P4_Teddie_Full.png", "steam:1136370", "~sonic|Bark the Polar Bear|sonic/images/5/55/SonicBlitzBarkRender.png"],
mustelides:["#418", "~dontstarve|Marotter|dont-starve-game/images/5/5b/Marotter.png", "#501", "~animalcrossing|Lottie|animalcrossing/images/c/c5/Lottie_NH.png", "~wowpedia|Ottuk|wowpedia/images/4/4e/Ottuk_concept.jpg", "~hero|Sly Cooper|p__/images/2/26/Sly_Cooper.png|protagonist", "~farcry|Badger|farcry/images/f/f8/022516-23223938-big.jpg", "~hero|Rocket Raccoon (Marvel)|p__/images/f/f4/Rocket_Raccon_.png|protagonist", "~dontstarve|Catcoon|dont-starve-game/images/5/5e/Catcoon.png", "~disney|Toon Patrol|disney/images/7/7d/Profile_-_Toon_Patrol.jpg", "~farcry|Wolverine|farcry/images/f/fb/700px-Wolverine.jpg", "~reddead|Skunk|reddeadredemption/images/3/35/Mofeta.png", "~hero|Daxter|p__/images/e/ef/Daxter.png|protagonist", "~sonic|Fang the Hunter|sonic/images/c/c3/Fang.png", "steam:244710", "~inscryption|Stoat|inscryption/images/6/62/Stoat_talking.png", "Wolverine (character)", "~farcry|Honey Badger|farcry/images/a/ae/FC4_Animal_(16).png", "~nioh|Kamaitachi|nioh/images/4/4c/Kamaitachi.png", "~animalcrossing|Pascal|animalcrossing/images/0/03/Pascal_NH.png"],
phasianides:["~freddy-fazbears-pizza|Chica the Chicken|freddy-fazbears-pizza/images/1/10/ClassicChica_Infobox.png", "#257", "~animalcrossing|Franklin|animalcrossing/images/c/c3/Franklin_NLa.png", "#250", "~zelda|Cucco|zelda_gamepedia_en/images/6/6f/SSBU_Cucco_Model.png", "Chocobo", "~monsterhunter|Yian Kut-Ku|monsterhunter/images/7/7e/YianKutKuWilds.png", "~dontstarve|Gobbler|dont-starve-game/images/7/77/Gobbler.png", "~sonic|Billy Hatcher|sonic/images/d/d1/ASR_Billy.png", ">Crossy Road", "steam:386940", "steam:2093590", "~minecraft|Chicken Jockey|minecraft_gamepedia/images/d/d3/Chicken_Jockey.png", "~counterstrike|Chicken|cswikia/images/e/e2/Chicken_Brown_2021_CSGO.png", "~fable|Chicken|fable/images/4/41/Chicken.jpg", "~hotlinemiami|Richard|hotline-miami/images/7/7c/RichardLight.png", "steam:1084640", "~castlevania|Meat|castlevania/images/c/cc/RoB_Pot_Roast.png", "~elderscrolls|Chicken (Skyrim)|elderscrolls/images/2/29/Chicken_Skyrim.png", "~monsterhunter|Kulu-Ya-Ku|monsterhunter/images/0/0e/MHRise-Kulu-Ya-Ku_Render_001.png"],
felides:["#52", "#727", "~zelda|Lynel|zelda_gamepedia_en/images/7/7c/Lynel_Echo.png", "~touhou|Rin Kaenbyou|touhou/images/b/b2/RinSubAni.png", "~blinx|Blinx|blinx/images/4/4c/Blinx.jpg", "Big the Cat", "~sonic|Blaze the Cat|sonic/images/6/6c/SRCWBlaze.png", "~elderscrolls|M'aiq the Liar (Skyrim)|elderscrolls/images/b/b0/M'aiqTheLiarCC.png", "King (Tekken)", "Felyne", "Morgana (Persona 5)", "lol:Rengar", "lol:Yuumi", "~monsterhunter|Nargacuga|monsterhunter/images/2/23/MHRise-Nargacuga_Render_001.png", "~nightinthewoods|Mae Borowski|nightinthewoods/images/2/2e/Mae_Borowski_Sprite_Idle.png", "~hero|The Cat (Stray)|p__/images/6/60/Cat_(Stray).png|protagonist", "~blazblue|Taokaka|blazblue/images/c/c9/Taokaka_(Centralfiction,_Character_Select_Artwork).png", "Felicia (Darkstalkers)", "~finalfantasy|Red XIII|finalfantasy/images/5/55/Red_XIII_from_FFVII_Revelation_promo_render.png", "~bubsy|Bubsy (character)|bubsy/images/8/84/Bubsy1_with_yarn_ball.png"],
suides:["~zelda|Ganon|zelda_gamepedia_en/images/4/4f/OoT_Ganon_Artwork.png", "Timon and Pumbaa", "~cuphead|Porkrind|cuphead/images/a/a8/Pig_shopkeeper.png", "#500", "~zelda|Moblin|zelda_gamepedia_en/images/4/47/EoW_Spear_Moblin.png", "#915", "~darksouls|Fang Boar|darksouls/images/a/ae/Armored_Tusk.png", "~blackmythwukong|Zhu Bajie|blackmythwukong/images/6/6a/Zhu_Bajie.jpg", "Bebop and Rocksteady", "~mutantyearzero|Bormin|mutant-year-zero-road-to-eden/images/8/82/Bormin_Portrait_Characther.png", "~minecraft|Pig|minecraft_gamepedia/images/1/1a/Pig_JE3_BE2.png", "~minecraft|Piglin|minecraft_gamepedia/images/6/6c/Piglin.png", "~angrybirds|King Pig|angrybirds/images/e/e1/KPSprite.png", "Roadhog (Overwatch)", "~beyondgoodandevil|Pey'j|theirisnetwork/images/4/4b/Peyj.jpg", "dota:bristleback", "~clashofclans|Hog Rider|clashofclans/images/4/45/Hog_rider_old.png", "~monsterhunter|Bullfango|monsterhunter/images/f/f3/MHRise-Bullfango_Render_001.png", "~wowpedia|Quilboar|wowpedia/images/9/91/BTNQuillBoar.png", "~tomba|Evil Pigs|tomba/images/e/ed/Fire_Evil_Pig.png"]};
/* Portraits en pixel art, dessinés par le Carnet à partir d'une petite description :
   « forme couleur1 couleur2 couleur3 accessoire:couleur … ». Grille de 56 × 56, contour et ombres ajoutés tout seuls. */
const PX = 56, pixCache = {};
function pixelArt(spec, hue, scene){
  const key = spec+"|"+hue+"|"+scene; if(pixCache[key]) return pixCache[key];
  const [kind,ca,cb,cc,...ex] = spec.split(" "), X = {};
  const hx = c => { c = c.length===3 ? [...c].map(q=>q+q).join("") : c; return [0,2,4].map(i=>parseInt(c.slice(i,i+2),16)); };
  ex.forEach(t=>{ const q=t.split(":"); X[q[0]] = q[1]||cc; if(q[2]) X[q[0]+"C"]=q[2]; });
  const img = new Uint8ClampedArray(PX*PX*4), C = PX/2-.5;
  const put = (x,y,c,a=1)=>{ if(x<0||y<0||x>=PX||y>=PX) return; const i=(y*PX+x)*4; for(let k=0;k<3;k++) img[i+k]=img[i+k]*(1-a)+c[k]*a; img[i+3]=255; };
  const hsl = (h,s,l)=>{ const f=n=>{ const k=(n+h/30)%12, a=s*Math.min(l,1-l); return 255*(l-a*Math.max(-1,Math.min(k-3,9-k,1))); }; return [f(0),f(8),f(4)]; };
  /* Décor */
  const rnd = rng(hashStr(key)), H2 = (hue+55)%360;
  for(let y=0;y<PX;y++) for(let x=0;x<PX;x++){ const t=Math.floor(y/4)/13; put(x,y,hsl(hue+t*45,.62,.10+t*.17)); }
  for(let i=0;i<26;i++) put(Math.floor(rnd()*PX),Math.floor(rnd()*30),[255,255,255],.3+rnd()*.5);
  if(scene===0){ for(let y=8;y<42;y++) for(let x=0;x<PX;x++) if((x-C)**2+(y-25)**2<290 && !(y>24&&y%4===0)) put(x,y,hsl(H2-(y-8)*1.4,.9,.62-y*.004)); }
  if(scene===0||scene===3) for(let y=42;y<PX;y++) for(let x=0;x<PX;x++){ put(x,y,hsl(hue,.7,.09)); const s=(x-C)/(y-36); if([42,45,49,54].includes(y)||Math.abs(s-Math.round(s))<.55/(y-36)) put(x,y,hsl(H2,.9,.55)); }
  if(scene===1){ for(let x=0;x<PX;x++){ const a=36+Math.round(4*Math.sin(x/5+hue)), b=44+Math.round(3*Math.sin(x/3.5)); for(let y=a;y<PX;y++) put(x,y,hsl(hue+20,.5,y<b?.24:.16)); } for(let y=5;y<15;y++) for(let x=38;x<50;x++) if((x-44)**2+(y-10)**2<22) put(x,y,hsl(H2,.8,.85)); }
  if(scene===2) for(let y=0;y<PX;y++) for(let x=0;x<PX;x++){ const a=Math.atan2(y-26,x-C)*8/Math.PI; if(Math.floor(a+16)%2) put(x,y,hsl(H2,.75,.45),.5); }
  if(scene===3) for(let i=0;i<7;i++){ const w=8,h=10+Math.floor(rnd()*20); for(let y=42-h;y<42;y++) for(let x=i*8;x<i*8+w-1;x++) put(x,y,x%3===1&&y%4===1&&rnd()<.6?hsl(H2,.9,.65):hsl(hue,.5,.16)); }
  const done = ()=>{ const cv=document.createElement("canvas"); cv.width=cv.height=PX; cv.getContext("2d").putImageData(new ImageData(img,PX,PX),0,0); return pixCache[key]=cv.toDataURL(); };
  if(kind==="decor") return done();
  /* Calques */
  let L; const P=(x,y,c)=>{ x=Math.round(x); y=Math.round(y); if(x>=0&&y>=0&&x<PX&&y<PX) L[y*PX+x]=c; };
  const box=(x0,y0,x1,y1,c,f)=>{ const q=hx(c); for(let y=Math.max(0,Math.floor(y0));y<=Math.min(PX-1,Math.ceil(y1));y++) for(let x=Math.max(0,Math.floor(x0));x<=Math.min(PX-1,Math.ceil(x1));x++) if(f(x,y)) L[y*PX+x]=q; };
  const e=(x,y,rx,ry,c)=>box(x-rx,y-ry,x+rx,y+ry,c,(u,v)=>((u-x)/(rx+.1))**2+((v-y)/(ry+.1))**2<=1);
  const r=(x,y,w,h,c)=>box(x,y,x+w-1,y+h-1,c,()=>true);
  const l=(x1,y1,x2,y2,w,c)=>{ const d=(x2-x1)**2+(y2-y1)**2||1; box(Math.min(x1,x2)-w,Math.min(y1,y2)-w,Math.max(x1,x2)+w,Math.max(y1,y2)+w,c,(u,v)=>{ const t=Math.max(0,Math.min(1,((u-x1)*(x2-x1)+(v-y1)*(y2-y1))/d)); return (u-x1-t*(x2-x1))**2+(v-y1-t*(y2-y1))**2<=(w/2)**2+.05; }); };
  const p=(a,c)=>{ const xs=a.filter((_,i)=>!(i%2)), ys=a.filter((_,i)=>i%2); box(Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys),c,(u,v)=>{ let s=false; for(let i=0,j=xs.length-1;i<xs.length;j=i++) if((ys[i]>v)!==(ys[j]>v)&&u<(xs[j]-xs[i])*(v-ys[i])/(ys[j]-ys[i])+xs[i]) s=!s; return s; }); };
  const M=x=>2*C-x;
  const eM=(x,y,rx,ry,c)=>{ e(x,y,rx,ry,c); e(M(x),y,rx,ry,c); }, lM=(a,b,c,d,w,k)=>{ l(a,b,c,d,w,k); l(M(a),b,M(c),d,w,k); },
    pM=(a,c)=>{ p(a,c); p(a.map((v,i)=>i%2?v:M(v)),c); };
  const lay=(f,flat)=>{ L=new Array(PX*PX); f(); const has=(x,y)=>x>=0&&y>=0&&x<PX&&y<PX&&L[y*PX+x];
    for(let y=0;y<PX;y++) for(let x=0;x<PX;x++){ const c=L[y*PX+x];
      if(c){ const k=flat?1:!has(x,y-1)?1.18:(!has(x,y+2)||!has(x+2,y))&&y<PX-2?.76:1; put(x,y,k>1?c.map(v=>v+(255-v)*.3):c.map(v=>v*k)); }
      else if(!flat){ const n=has(x-1,y)||has(x+1,y)||has(x,y-1)||has(x,y+1); if(n) put(x,y,n.map(v=>v*.16)); } } };
  const on=(...k)=>k.find(q=>X[q]!==undefined), when=(k,f,flat)=>{ const q=on(...[].concat(k)); if(q) lay(()=>f(X[q]),flat); };
  const K = {deer:[24,8,9,5.5,23],bull:[24,10,9,6,22],goat:[24,8,9,5.5,22],sheep:[26,8,8,5,25],duck:[22,10,10,4.5,19],goose:[14,7,6,3.5,12],swan:[14,7,6,3.5,12],rabbit:[27,10,9,5,25],
    wolf:[25,10,9,5,23],fox:[25,10,9,5,23],dog:[25,10,10,5,22],tanuki:[25,11,9,5.5,23],cat:[25,11,9,5.5,24],hoodcat:[25,11,10,5,25],bear:[24,11,10,5,22],panda:[24,11,10,5.5,22],otter:[24,10,9,5,22],badger:[24,10,9,5,22],
    pig:[25,11,10,5.5,21],boar:[25,11,10,6,21],chicken:[21,8,8,4,19],bird:[19,8,8,4,17],chick:[30,14,14,5,25],human:[25,8,9,3.8,25],skull:[23,8,9,4,22],cube:[24,10,10,6,23],wire:[25,9,9,4,24],roast:[25,9,9,4,24]}[kind];
  const [hy,rx,ry,ex_,ey] = K, top = hy-ry, cx=C, dk="1a1418", bird=/duck|goose|swan|chick|bird/.test(kind), long=/goose|swan/.test(kind);
  const glowC = X.aura||X.eyes||cc;
  /* Derrière */
  if(X.aura||on("glow","neon")) for(let y=0;y<PX;y++) for(let x=0;x<PX;x++){ const d=Math.hypot(x-C,y-27); if(d<26) put(x,y,hx(glowC),.4*(1-Math.floor(d/4)*4/26)); }
  when("rainbow",()=>["e33","f93","fe4","5c5","4af","a6e"].forEach((c,i)=>{ for(let a=0;a<3.2;a+=.03) l(C+Math.cos(a)*(27-i*2),34-Math.sin(a)*(27-i*2),C+Math.cos(a)*(27-i*2),34-Math.sin(a)*(27-i*2),2,c); }),true);
  when("ninetails",c=>[-4,-3,-2,-1,0,1,2,3,4].forEach(i=>{ const a=i*.36; l(C,46,C+Math.sin(a)*25,36-Math.cos(a)*24+Math.abs(i)*2,5,c); e(C+Math.sin(a)*25,36-Math.cos(a)*24+Math.abs(i)*2,2,2,"fff"); }));
  when("twotails",()=>[-1,1].forEach(s=>{ l(C+s*8,50,C+s*20,34,8,ca); e(C+s*21,31,4,4,"fff"); }));
  when(["quills","spikesback","wings","fan"],c=>{ const w=X.wings; for(let i=-5;i<=5;i++){ const a=i*.3; p([C+Math.sin(a-.12)*12,34-Math.cos(a-.12)*12,C+Math.sin(a)*26,32-Math.cos(a)*(w?18:25),C+Math.sin(a+.12)*12,34-Math.cos(a+.12)*12],c); } });
  when("disc",c=>{ e(C,17,15,15,c); e(C,17,10,10,"1d2030"); });
  when("ring",c=>{ e(C,34,24,15,c); e(C,33,20,12,"2a1a4a"); });
  when("sunmane",c=>{ for(let i=0;i<14;i++){ const a=i*Math.PI/7; p([C+Math.cos(a-.2)*14,25+Math.sin(a-.2)*14,C+Math.cos(a)*24,25+Math.sin(a)*24,C+Math.cos(a+.2)*14,25+Math.sin(a+.2)*14],c); } e(C,25,16,16,"fff"); });
  when("cape",c=>pM([C-9,38,C-22,56,C+1,56,C+1,38],c));
  when("cardframe",()=>{ r(9,3,38,53,"b89a62"); r(12,6,32,48,"d8c08a"); });
  when("bricks",()=>{ for(let y=0;y<14;y++) for(let x=-1;x<8;x++) r(x*8+(y%2)*4,y*4,7,3,(x+y)%3?"5a4a6a":"4a3c5a"); },true);
  when(["pack","vacuum","keg"],c=>r(C-19,34,9,18,X.keg?"9a6234":c));
  when("mechfist",c=>{ l(C-12,48,C-20,30,4,"777"); e(C-20,20,7,7,c); [0,1,2].forEach(i=>r(C-26+i*4,10,3,8,c)); });
  when("swordsback",()=>{ l(8,50,47,6,3,"ccd"); l(47,50,8,6,3,"ccd"); });
  when(["swarm","cubs"],()=>[[7,44],[48,44],[5,25],[50,25]].forEach(([x,y])=>{ e(x,y,4,4,X.cubs?"777":"fafafa"); r(x-1,y-6,2,2,X.cubs?"222":"e33"); P(x-1,y,hx("111")); P(x+1,y,hx("111")); }));
  /* Corps */
  const suit = X.robe||X.armor||X.jacket||X.suit||X.vest||X.overalls||X.pigmount;
  if(!/chick$|roast|wire|cube/.test(kind)) lay(()=>{ const c=suit||(kind==="human"?cc:kind==="panda"?cb:X.head?ca:ca), big=X.big?5:0;
    e(C,55,14+big,15+big*.4,c);
    if(long) l(C,18,C,48,7,ca); else l(C,hy+4,C,48,kind==="human"||bird?8:12,kind==="hoodcat"||kind==="skull"?cb:ca);
    if(X.neck) l(C,28,C,48,9,ca);
    if(!suit&&kind!=="human"&&kind!=="panda") e(C,55,8+big,11,X.belly||(bird?ca:cb));
    if(X.overalls){ e(C,44,9,4,ca); }
    if(X.jacket||X.vest||X.armor){ p([C-5,39,C+5,39,C,54],X.jacket||X.vest?"f0ece0":cb); }
    if(X.robe) p([C-4,39,C+4,39,C,46],kind==="human"?ca:cb);
  });
  when("armor",c=>eM(C-13,45,6,5,c)); when("spikes",c=>[-1,1].forEach(s=>p([C+s*17-3,43,C+s*20,34,C+s*17+3,43],c)));
  when("fur",c=>{ for(let i=-4;i<=4;i++) p([C+i*4-4,38,C+i*4,49-Math.abs(i),C+i*4+4,38],c); e(C,38,17,3,c); });
  when("ringbelly",c=>{ e(C,49,8,7,c); e(C,49,5,4,ca); });
  when(["stripes","scales"],c=>{ [-1,1].forEach(s=>[44,48,52].forEach(y=>l(C+s*13,y,C+s*7,y+1,1.6,c))); },true);
  when("muscle",c=>{ e(C,52,15,12,c); l(C,44,C,56,1,"8a5a3a"); });
  when(["buoy","fluff"],c=>{ e(C,41,14,4.5,c); });
  when(["scarf","collar"],c=>{ e(C,long?32:38,long?5:10,2.6,c); if(X.scarf) p([C+4,38,C+11,38,C+10,52,C+5,50],c); });
  if(X.bandana&&!/duck/.test(kind)) lay(()=>p([C-10,37,C+10,37,C,48],X.bandana));
  when(["tie","zip"],c=>{ p([C-2,40,C+2,40,C+3,50,C,54,C-3,50],c); });
  when(["bow"],c=>{ pM([C,41,C-8,37,C-8,46],c); e(C,41.5,1.6,1.6,c); });
  when(["bell","medal","coin","toothneck","beads","key","egg","bomb","letter","chain"],c=>{ if(X.toothneck||X.beads||X.chain) for(let i=-4;i<=4;i++){ e(C+i*2.6,43-Math.abs(i),1,X.toothneck?2:1.2,X.toothneck?"fff":X.chain?"999":"c08a4a"); }
    else if(X.egg||X.bomb){ e(C,48,7,7,X.egg?"fafafa":"333"); if(X.egg) eM(C-3,47,1.5,1.5,"4ad"); else l(C+4,42,C+8,38,1.4,"fc4"); } else { e(C,45,3.4,3.4,c); r(C,44,1,3,"7a5a10"); } });
  when("belt",c=>{ r(C-13,48,27,4,c); e(C,50,3,3,"fff3b0"); });
  when("bolt",c=>[[6,8],[43,6]].forEach(([x,y])=>p([x+4,y,x,y+9,x+3,y+9,x+1,y+18,x+8,y+7,x+4,y+7,x+7,y],c)));
  when(["wind","trails","stink"],c=>[14,24,34].forEach((y,i)=>{ l(1,y,11-i,y-2,1.6,c); l(PX-2,y+3,PX-12+i,y+1,1.6,c); }),true);
  when("fire",c=>[-1,1].forEach(s=>{ p([C+s*20-5,44,C+s*20-4,34,C+s*20-1,38,C+s*20,28,C+s*20+3,37,C+s*20+5,34,C+s*20+5,44],c); e(C+s*20,42,2,3,"ffe98a"); }));
  /* Oreilles et cornes */
  const E = X.ears||({deer:"leaf",bull:"leaf",goat:X.flop?"none":"leaf",sheep:"leaf",rabbit:"long",wolf:"ptr",fox:"ptr",cat:"ptr",tanuki:"rnd",bear:"rnd",panda:"rnd",otter:"small",badger:"small",dog:"flop",pig:"pig",boar:"pig"})[kind];
  const ec = X.earsC||(kind==="panda"?cb:ca), ei = kind==="human"?"e8a8a0":kind==="fox"?"2a2020":cb;
  const antlers=c=>{ lay(()=>{ lM(C-4,top+3,C-10,top-7,2.4,c); lM(C-10,top-7,C-15,top-12,2,c); lM(C-10,top-7,C-7,top-14,2,c); lM(C-8,top-3,C-16,top-4,2,c); lM(C-13,top-10,C-19,top-9,1.8,c); }); };
  const defA = kind==="deer"&&!X.antler&&!X.mini&&!X.unicorn&&!X.flower; if(X.antler) antlers(X.antler); else if(defA&&!X.scarf) antlers("8a6a40");
  when("orbs",c=>{ eM(C-15,top-12,3,3,c); eM(C-7,top-14,2.4,2.4,c); eM(C-19,top-8,2.2,2.2,c); });
  when("leaves",c=>{ eM(C-15,top-11,3.4,2.6,c); eM(C-7,top-13,2.6,2.4,c); eM(C-17,top-4,3,2,c); });
  when("horns",c=>{ lM(C-8,top+4,C-17,top+2,4,c); lM(C-17,top+2,C-20,top-6,3,c); });
  when("bighorns",c=>{ lM(C-8,top+3,C-15,top-3,4.4,c); lM(C-15,top-3,C-12,top-11,3,c); });
  when(["goathorns","dragonhorns","dragonhelm"],c=>{ if(X.dragonhelm) c="e8e0d0"; lM(C-4,top+2,C-8,top-7,3.6,c); lM(C-8,top-7,C-15,top-11,2.6,c); });
  when("ramhorns",c=>{ eM(C-12,hy-3,6,6.4,c); eM(C-12,hy-2,2.6,2.8,"3a2a20"); });
  when(["mini"],c=>{ pM([C-7,top+3,C-7,top-6,C-3,top+2],c); });
  when("unicorn",c=>{ p([C-3,top+3,C,top-15,C+3,top+3],c); });
  if(E&&E!=="none") lay(()=>{
    if(E==="leaf"){ pM([C-6,hy-5,C-18,hy-9,C-17,hy-3,C-7,hy],ec); pM([C-9,hy-4,C-16,hy-7,C-15,hy-4],ei); }
    if(E==="ptr"){ const h=kind==="fox"?12:9; pM([C-rx,hy-2,C-rx-1,top-h+4,C-2,top+2],ec); pM([C-rx+2,hy-5,C-rx+1,top-h+8,C-4,top+2],ei); }
    if(E==="rnd"){ eM(C-9,top+2,4.6,4.6,ec); eM(C-9,top+2.5,2.4,2.4,kind==="panda"?cb:cb); }
    if(E==="small"){ eM(C-8,top+3,3,3,ec); eM(C-8,top+3.5,1.3,1.3,cb); if(X.rabbitears) pM([C-8,top+4,C-10,top-7,C-3,top+2],ec); if(X.longears) pM([C-6,top,C-23,top-6,C-7,hy+3],ec); }
    if(E==="pig"){ pM([C-3,top+2,C-13,top-5,C-13,hy-2],ec); pM([C-6,top+3,C-11,top-1,C-11,hy-4],cb); }
    if(E==="flop"){ const f=X.flopear2||(kind==="dog"?(X.topknot?cb==="fff"?"e8c040":cb:ec):ec); eM(C-11,hy+1,4,8,f); }
    if(E==="long"){ if(X.flopear){ lM(C-7,top+2,C-15,hy,5,ec); lM(C-15,hy,C-16,hy+14,6,ec); if(X.eartip) eM(C-16,hy+14,3,4,X.eartip); }
      else{ lM(C-5,top+3,C-8,top-14,6,ec); lM(C-5,top+1,C-8,top-12,2,ei); if(X.eartip) eM(C-8,top-13,2.8,4,X.eartip); if(X.eartear) r(C+5,top-14,7,5,ca); } }
  });
  when("flop",()=>eM(C-11,hy+3,3.6,9,ca));
  when("mane",c=>{ if(/cat/.test(kind)) for(let i=0;i<16;i++){ const a=i*Math.PI/8; e(C+Math.cos(a)*12,27+Math.sin(a)*11,4.5,4.5,c); } else { e(C,top+1,8,4,c); eM(C-9,hy+8,4,8,c); } });
  if(kind==="sheep") lay(()=>{ const w=cb; for(let i=0;i<12;i++){ const a=i*Math.PI/6; e(C+Math.cos(a)*11,24+Math.sin(a)*10,4.6,4.6,w); } for(let i=-3;i<=3;i++) e(C+i*5,46+Math.abs(i),5,5,w); r(C-14,48,29,8,w); });
  if(X.hair&&kind==="human") lay(()=>{ e(C,hy,11,12,X.hair); r(C-11,hy,23,15,X.hair); });
  /* Tête */
  if(kind==="human") lay(()=>{ e(C,hy,rx,ry,ca); });
  else if(kind==="cube") lay(()=>{ const chick=on("cubechicken"); r(C-12,37,25,19,X.robe||ca); if(on("cubeears")) [-1,1].forEach(s=>r(C+s*6-2,3,5,13,ca)); r(C-10,14,21,21,ca);
      if(chick){ r(C-5,26,11,5,"ffa23a"); r(C-2,31,5,5,"e33"); } else if(on("cubepig")){ r(C-5,26,11,7,cb); r(C-3,28,2,3,"7a3a3a"); r(C+3,28,2,3,"7a3a3a"); } else { r(C-6,27,13,8,cb); r(C-3,29,2,2,dk); r(C+3,29,2,2,dk); }
      if(X.robe===undefined&&!chick&&X.shroom){ r(C-9,16,5,4,"eee"); r(C+5,20,4,4,"eee"); r(C-8,46,6,5,"eee"); } });
  else if(kind==="roast") lay(()=>{ e(C,46,22,5,cc); e(C,36,16,12,ca); e(C-4,31,7,4,cb); lM(C-14,40,C-21,28,5,ca); eM(C-22,25,3,3,"f5ecd8"); });
  else if(kind==="wire") lay(()=>{ const w=(a,b,c,d)=>l(a,b,c,d,1.6,"fff"); w(18,20,37,18);w(37,18,39,33);w(39,33,17,35);w(17,35,18,20); w(20,20,15,3);w(15,3,24,19);w(31,18,38,2);w(38,2,36,18); w(28,35,28,48);w(28,40,16,36);w(28,40,42,46);w(28,48,20,55);w(28,48,37,55); w(23,25,23,28);w(33,24,33,27);w(24,31,33,30); w(2,52,54,52); w(44,52,47,45);w(47,45,50,52); });
  else if(kind==="hoodcat") lay(()=>{ e(C,hy,13,13,ca); pM([C-13,hy-2,C-13,top-7,C-2,top],ca); e(C,hy+2,9,8,cb); });
  else if(kind==="skull") lay(()=>{ e(C,hy-2,rx,ry-2,ca); p([C-6,hy,C+6,hy,C+4,hy+15,C-4,hy+15],ca); eM(C-1.6,hy+11,.8,1.6,dk); r(C-3,hy+15,7,1,"8a7a60"); });
  else lay(()=>{ if(kind==="chick") e(C,34,17,17,ca); else e(C,hy,rx,ry,X.head||ca);
      if(X.headwhite) e(C,hy-1,rx,ry-1,X.headwhite); if(X.half) box(C+.5,0,PX,hy+ry,X.half,(x,y)=>((x-C)/(rx+.1))**2+((y-hy)/(ry+.1))**2<=1);
      if(/wolf|fox|tanuki/.test(kind)) pM([C-rx,hy-1,C-rx-4,hy+6,C-3,hy+10],kind==="wolf"?ca:cb);
      if(kind==="cat"&&!X.whitemouth) eM(C-4,hy+5,5,3.6,ca);
      if(kind==="deer"||kind==="goat"){ e(C,hy+8,5.4,6,X.head||ca); }
      if(kind==="badger"){ p([C-3,top,C+3,top,C+4,hy+8,C-4,hy+8],cb); eM(C-8.5,hy+2,1.8,5,cb); }
      if(kind==="chick") e(C,44,9,7,cb); });
  /* Marques du pelage */
  when("mask",c=>{ if(kind==="duck"||kind==="chicken"){ r(C-rx+1,ey-3,rx*2-1,6,c); } else eM(C-ex_,ey+.5,4,3.2,c); });
  if(kind==="panda") lay(()=>eM(C-ex_-.5,ey+1,4,4.4,cb),true);
  when("spots",c=>{ eM(C-6,top+3,1.3,1.3,c); e(C,top+2,1.4,1.4,c); eM(C-9,hy+3,1.3,1.6,c); eM(C-8,49,1.6,1.6,c); eM(C-3,45,1.4,1.4,c); },true);
  if(X.stripes&&!/otter/.test(kind)) lay(()=>{ l(C,top,C,top+5,1.8,X.stripes); lM(C-4,top+1,C-3,top+5,1.6,X.stripes); lM(C-10,hy,C-6,hy+1,1.6,X.stripes); lM(C-10,hy+4,C-6,hy+4,1.6,X.stripes); },true);
  when("marks",c=>{ p([C-2,top+1,C+2,top+1,C,top+7],c); lM(C-9,hy+3,C-6,hy+5,1.8,c); lM(C-7,top+3,C-5,top+5,1.6,c); },true);
  when("patch",c=>{ e(C-5,ey,4.4,5,c); e(C+10,48,5,5,c); },true);
  when("honeycap",()=>{ e(C,top+4,9,4.4,"e8e4da"); },true);
  /* Museau, bec */
  const nose=(y,c)=>{ e(C,y,2,1.3,c||dk); };
  const bill="ffa02a";
  lay(()=>{
    if(kind==="deer"){ e(C,hy+10,4.4,4,cb); nose(hy+8.5,X.rednose?"e33":0); }
    if(kind==="bull"){ e(C,hy+8.5,8,5,cb); eM(C-3.4,hy+8,1,1.2,dk); l(C-3,hy+11.5,C+3,hy+11.5,1,dk); }
    if(kind==="goat"){ e(C,hy+9,4.6,4.6,cb); nose(hy+7); l(C,hy+9,C,hy+11,1,dk); }
    if(kind==="sheep"){ nose(hy+3,"c88"); l(C,hy+4,C,hy+6,1,"633"); }
    if(kind==="duck"){ e(C,hy+7,9.5,3.4,bill); e(C,hy+9.4,6.5,2.4,"d97a1a"); eM(C-2,hy+5.6,.6,.6,"8a4a10"); }
    if(long){ e(C,hy+5,4.4,2.6,X.honk||kind==="goose"?cb:"ffb03a"); if(X.honk) e(C,hy+7,2.6,1.8,"a02a2a"); }
    if(kind==="rabbit"){ eM(C-2.4,hy+5,3,2.4,cb); nose(hy+3,"d67a8a"); r(C-1,hy+7,1,3,"fff"); r(C+1,hy+7,1,3,"fff"); }
    if(/wolf|fox|dog|tanuki/.test(kind)){ e(C,hy+6,5,4.4,cb); nose(hy+4); l(C,hy+5,C,hy+8,1,dk); }
    if(kind==="cat"){ eM(C-2.2,hy+5.5,3,2.4,cb); nose(hy+3.6,"d6707a"); }
    if(/bear|panda/.test(kind)){ e(C,hy+5.5,5.4,4.4,kind==="panda"?"fff":cb); nose(hy+3.6); l(C,hy+5,C,hy+7,1,dk); }
    if(/otter|badger/.test(kind)){ eM(C-2.6,hy+5,3.4,2.8,kind==="badger"?"f0ece4":cb); nose(hy+3); }
    if(/pig|boar/.test(kind)){ e(C,hy+5,5.6,4.2,cb); eM(C-2,hy+5,1,1.8,"5a2a2a"); }
    if(/chicken|^bird/.test(kind)){ p([C-4,hy+1,C+5,hy+1,C+.5,hy+9],"ffb52a"); l(C-2,hy+4,C+3,hy+4,1,"b86a10"); }
    if(kind==="chick") p([C-3,hy-1,C+4,hy-1,C+.5,hy+5],"ff9a2a");
  });
  if(kind==="chicken"&&!X.mask||X.wattle) lay(()=>{ e(C-1.6,hy+11,1.8,3,X.wattle||"e33"); e(C+2.4,hy+11,1.8,3,X.wattle||"e33"); });
  if(kind==="chicken"&&!on("hair","dragonhelm","hat","mane")||X.roosterhood){ lay(()=>{ if(X.roosterhood){ e(C,hy-4,11,8,X.roosterhood); e(C,hy+2,7,6,ca); p([C-3,hy-6,C+3,hy-6,C,hy-1],"ffa23a"); } const t=X.roosterhood?hy-11:top; [-4,0,4].forEach((d,i)=>e(C+d,t-1-(i===1?2:0),2.6,3.4,"e33")); }); }
   /* Yeux */
  if(!/wire|roast/.test(kind)) lay(()=>{ const y=ey, c=X.eyes;
    if(X.cyclops){ e(C,y,4.6,4.4,"fff"); e(C,y+.5,2,2,dk); return; }
    if(X.xeyes){ lM(C-ex_-2,y-2,C-ex_+2,y+2,1.4,dk); lM(C-ex_-2,y+2,C-ex_+2,y-2,1.4,dk); return; }
    if(X.cowl){ pM([C-6,y-2,C-1,y,C-5,y+1.6],"fff"); return; }
    if(on("sleepy","chill","tired","smug")){ eM(C-ex_,y,2.2,2.2,"fff"); eM(C-ex_,y+1,1,1,dk); lM(C-ex_-3,y-1.4,C-ex_+3,y-1.4,1.8,X.cube?ca:"5a4a4a"); return; }
    if(X.laugh){ lM(C-ex_-2,y+1,C-ex_,y-1,1.4,dk); lM(C-ex_,y-1,C-ex_+2,y+1,1.4,dk); return; }
    if(kind==="cube"){ [-1,1].forEach(s=>{ r(C+s*6-1.5,y-1,4,3,"fff"); r(C+s*6+(s<0?.5:-1.5),y-1,2,3,c||dk); }); return; }
    if(kind==="skull"){ eM(C-ex_,y,2.6,3,dk); eM(C-ex_,y,1,1,c||"f64"); return; }
    if(on("wide","bigeyes")){ e(C-ex_,y,4,4.4,"fff"); e(C+ex_,y,4,4.4,"fff"); eM(C-ex_+1.5,y,1.2,1.2,X.wide?"3a5ad0":dk); return; }
    const w=X.big||/duck/.test(kind)?2.8:2.3; eM(C-ex_,y,w,w+.3,X.glow&&c?c:"fff"); if(X.glow&&c) eM(C-ex_,y,1,1,"fff"); else { eM(C-ex_+(X.daze?1.5:.3),y+.3,1.3,1.6,c||dk); if(c) eM(C-ex_+.3,y+.3,.4,.8,dk); }
    if(X.wink){ r(C+ex_-3,y-3,7,6,ca); l(C+ex_-2,y,C+ex_+2,y,1.4,dk); }
    if(X.redeye){ l(C+ex_-3,y-2,C+ex_+3,y+2,2.4,"f22"); }
  },true);
  if(X.angry) lay(()=>lM(C-ex_-3.4,ey-4,C-ex_+3,ey-1.6,2,kind==="skull"?"5a4a34":hx(ca)[0]+hx(ca)[1]<140?"0a0a10":"2a1a16"),true);
  when("lashes",()=>{ lM(C-ex_-4.6,ey-3,C-ex_-2.6,ey-1,1,dk); lM(C-ex_-5,ey-.6,C-ex_-2.8,ey-.2,1,dk); },true);
  when("brow",c=>{ if(c==="222") p([C-7,ey-6,C,ey-3,C+7,ey-6,C+6,ey-3,C,ey-1,C-6,ey-3],c); else eM(C-ex_-1,ey-5,3.4,1.6,c); });
  when("cheeks",()=>eM(C-ex_-3,ey+4.5,1.6,1.2,"f58a9a"),true); when("freckles",()=>eM(C-ex_-2,ey+4.5,.6,.6,"a8683a"),true);
  when("tired",()=>lM(C-ex_-2,ey+3,C-ex_+2,ey+3,1,"5a4a3a"),true);
  if(/cat|otter|hoodcat/.test(kind)||X.whisk) lay(()=>{ lM(C-8,hy+5,C-15,hy+3,1,"e8e8e8"); lM(C-8,hy+7,C-15,hy+8,1,"e8e8e8"); },true);
  if(kind==="human"&&!X.pigmask) lay(()=>{ l(C-2,hy+5.5,C+2,hy+5.5,1.2,"8a3a3a"); },true);
  when(["mustache","mustache2"],c=>{ lM(C-1,hy+7,C-8,hy+(X.mustache2?14:6),2.2,X.mustache2||"e8e4da"); });
  when(["beard","icebeard","firebeard"],c=>{ if(X.firebeard) c="ff8a2a"; const w=kind==="human"||X.firebeard||X.icebeard||X.crown?8:3.4; for(let i=-2;i<=2;i++) p([C+i*w/2-w/2.6,hy+(kind==="human"?6:9),C+i*w/2,hy+20-Math.abs(i)*3,C+i*w/2+w/2.6,hy+(kind==="human"?6:9)],c); });
  when(["grin","teeth","scream","laugh"],()=>{ if(X.scream){ e(C,hy+6,5,5,"7a1a2a"); r(C-2,hy+2,4,3,"fff"); } else { e(C,hy+(kind==="hoodcat"?6:8),5,2.4,"7a1a2a"); for(let i=-4;i<5;i+=2) r(C+i,hy+(kind==="hoodcat"?5:7),1,X.teeth?3:2,"fff"); } });
  when("tongue",c=>{ r(C-1.5,hy+10,4,7,c); });
  when(["tusks","bigtusks","fang","tuskcube"],c=>{ const b=X.bigtusks, q=X.fang||X.tuskcube?"fff":c; if(X.fang) p([C+2,hy+7,C+5,hy+7,C+4,hy+12],q); else { lM(C-6,hy+9,C-(b?14:9),hy+(b?9:6),b?4:2.4,q); if(b) lM(C-14,hy+9,C-17,hy-2,3.4,q); } });
  when("nosering",c=>{ e(C,hy+12,3,2.6,c); e(C,hy+11.5,1.4,1.4,cb); });
  when("scar",()=>{ l(C+3,ey-5,C+7,ey+5,1.4,"b04a4a"); },true); when("stitch",()=>{ l(C-9,top+4,C-3,top+7,1,dk); [0,1,2].forEach(i=>l(C-8+i*2.4,top+3+i,C-9+i*2.4,top+6+i,1,dk)); l(C,42,C,55,1,dk); },true);
  when("blood",()=>{ e(C+4,hy+7,2.4,1.4,"b01020"); r(C+4,hy+8,1,5,"b01020"); e(C-6,48,3,3,"b01020"); },true);
  when("robot",()=>{ l(C-rx+1,hy+1,C+rx-1,hy+1,.8,"2a1a2a"); eM(C-9,hy+4,.6,.6,"222"); },true);
  /* Cheveux, chapeaux, lunettes */
  const hc = X.hair||X.topknot||X.bang;
  if(hc) lay(()=>{ if(kind==="human"){ p([C-9,hy-1,C-8,top-2,C+8,top-2,C+9,hy-1,C+4,hy-5,C+1,hy-2,C-3,hy-5],hc); } else { e(C-1,top+1,6,3.4,hc); p([C-5,top+2,C+5,top+2,C+1,top+(X.bang?5:8)],hc); if(X.topknot) e(C,top-4,5,4,hc); } });
  when("bangs",c=>p([C-9,top+4,C+9,top+4,C+5,top+7,C,top+4,C-6,top+8],c)); when("redband",()=>r(C-3,top-1,7,2,"e33"));
  when(["tuft","crest","bang2","tufts"],c=>{ [-1,0,1].forEach(i=>{ l(C+i*2,top+2,C+i*4,top-(i?3:5),3,c); l(C+i*4,top-(i?3:5),C+i*7,top-(i?5:8),1.8,c); }); });
  when("mohawk",c=>{ for(let i=-2;i<=2;i++) p([C+i*2-3,top+3,C+i*3,top-9+Math.abs(i),C+i*2+3,top+3],c); });
  when("braid",c=>{ lM(C-9,hy+2,C-11,hy+16,3.4,c); eM(C-11,hy+13,2,1.2,"d8a83a"); });
  when("ponytail",c=>{ if(kind==="human") l(C,top+1,C+2,top-7,5,"999"); else { l(C,top+1,C+4,top-7,4,ca); l(C+4,top-7,C+11,top-4,4,ca); } });
  when("afro",c=>{ e(C,top,13,9,c); }); when("flower",c=>{ [[0,-2.4],[2.4,0],[0,2.4],[-2.4,0]].forEach(([a,b])=>e(C+6+a,top+1+b,1.7,1.7,c)); e(C+6,top+1,1.2,1.2,"fff"); });
  when("feather",c=>{ p([C+5,top+3,C+14,top-9,C+10,top+5],c); if(X.fan||kind==="otter") p([C-5,top+3,C-14,top-9,C-10,top+5],c); });
  when("shroom",c=>[[-12,6],[8,4],[-3,1]].forEach(([d,y])=>{ r(C+d+2,y+5,2,5,"eee"); r(C+d,y+1,6,4,c); r(C+d+1,y+2,1,1,"fff"); }));
  when(["leaf","twig"],c=>{ if(X.twig){ l(C+2,hy+8,C+13,hy+5,1.4,"6a4a2a"); e(C+14,hy+4,3,2,c); } else { p([C-4,top+1,C+1,top-8,C+7,top-5,C+3,top+1],c); } });
  when("crown",c=>{ p([C-7,top+3,C-8,top-6,C-4,top-1,C,top-8,C+4,top-1,C+8,top-6,C+7,top+3],c); e(C,top,1.2,1.2,"fff"); });
  when("tiara",()=>{ p([C-6,top+3,C,top-6,C+6,top+3],"bfe6ff"); e(C,top,1.2,1.2,"4a8af0"); });
  when("tophat",c=>{ r(C-6,Math.max(1,top-11),13,12,c); r(C-10,top+1,21,3,c); r(C-6,top-2,13,2,"c33"); });
  when(["hat","straw","hat3"],c=>{ if(X.straw) p([C-15,top+4,C,top-9,C+15,top+4],c); else { e(C,top-1,8,6,c); e(C,top+3,14,2.4,c); r(C-7,top,15,2,"2a1a1a"); } });
  when(["cap","beanie"],c=>{ e(C,top+1,9,5.4,c); if(X.cap) e(C+6,top+4,7,1.8,c); else { r(C-9,top+3,19,3,"fff"); e(C,top-5,2.2,2.2,"fff"); } });
  when("wizard",c=>{ p([C-9,top+4,C+3,0,C+9,top+4],c); e(C,top+4,14,2.4,c); });
  when(["helm","helm2","dragonhelm"],c=>{ if(X.dragonhelm) c="8a8a90"; e(C,top+2,rx,5.4,c); r(C-rx,top+3,rx*2+1,3,c); });
  when("helmhorn",c=>{ e(C,top+2,8,4,c); p([C-3,top+1,C,top-13,C+4,top+1],c); });
  when("hood",c=>{ e(C,top+3,rx+3,6,c); lM(C-rx-2,top+5,C-rx-3,hy+12,4,c); });
  when("cowl",c=>{ e(C,hy-4,9,7,c); pM([C-3,hy-8,C-17,top-8,C-9,hy+3],"222"); pM([C-7,ey-2,C-1.5,ey,C-6,ey+2],"fff"); });
  when("bubblehelm",()=>{ for(let a=0;a<6.3;a+=.04) P(C+Math.cos(a)*12,14+Math.sin(a)*12,hx("bff")); e(C-6,8,1,2,"fff"); },true);
  if(X.bandana&&/duck|rabbit|dog|bear/.test(kind)) lay(()=>{ r(C-rx,top+3,rx*2+1,3,X.bandana); p([C+rx-1,top+4,C+rx+8,top+1,C+rx+6,top+9],X.bandana); });
  when("glasses",c=>{ [-1,1].forEach(s=>{ for(let a=0;a<6.3;a+=.1) P(C+s*ex_+Math.cos(a)*3.8,ey+Math.sin(a)*3.8,hx(c)); }); l(C-1,ey,C+1,ey,1,c); },true);
  when(["shades","visor","goggles"],c=>{ if(X.goggles){ r(C-rx,top+3,rx*2+1,2,"4a3a2a"); eM(C-4,top+3,3.6,3,"888"); eM(C-4,top+3,2.2,1.8,c); } else if(X.shades){ [-1,1].forEach(s=>r(C+s*ex_-3.5,ey-2,8,5,c)); r(C-3,ey-2,7,1.6,c); } else r(C+1,ey-2,9,4,c); });
  when("monocle",()=>{ for(let a=0;a<6.3;a+=.1) P(C+ex_+Math.cos(a)*3.8,ey+Math.sin(a)*3.8,hx("fd4")); l(C+ex_+4,ey+2,C+ex_+5,ey+12,1,"fd4"); },true);
  when("eyepatch",c=>{ e(C+ex_,ey,3.4,3.2,c); l(C-rx+1,top+4,C+ex_+4,ey+1,1.2,c); });
  when("headset",c=>{ lM(C-rx,hy,C-rx+1,top+3,2,c); e(C-rx,hy+1,2.4,3,c); l(C-rx,hy+3,C-4,hy+9,1.2,c); });
  when(["gem","moon","coinhead","moongem"],c=>{ e(C,top+4,X.coinhead?2.6:2,X.coinhead?4:2,c); e(C-.6,top+3.4,.5,.5,"fff"); });
  when("pigmask",c=>{ e(C,hy+3,9,9,c); e(C,hy+6,4.4,3.4,"c89a90"); eM(C-1.6,hy+6,.8,1.4,"3a2a2a"); eM(C-4,hy,2.4,2.4,"1a1a1a"); pM([C-5,hy-5,C-11,hy-9,C-8,hy],c); });
  when("pearls",c=>{ e(C,top+3,2.6,2.6,c); eM(C-6,47,2.6,2.6,c); }); when("mascot",()=>{ eM(C-9,top+2,3,3,"fff"); r(C-9,top+4,19,2,"fff"); });
  when("saddle",c=>{ e(C-6,hy-2,5,7,c); },false); when("earring",()=>eM(C-rx-1,top+3,1.2,1.4,"4ad"));
  when("chest",c=>e(C,48,5,5,c)); when("shell",c=>{ e(C,47,5,4.6,c); [-2,0,2].forEach(i=>l(C,51,C+i*1.8,44,.8,"a87a5a")); });
  when("buttons",()=>[44,49,54].forEach(y=>e(C,y,1.4,1.4,"fff"))); when("crosshair",c=>{ for(let a=0;a<6.3;a+=.03) P(C+Math.cos(a)*14,hy+Math.sin(a)*14,hx(c)); l(C-18,hy,C-9,hy,1,c); l(C+9,hy,C+18,hy,1,c); l(C,hy-18,C,hy-9,1,c); },true);
  when("target",()=>{ e(46,10,6,6,"f33"); e(46,10,4,4,"fff"); e(46,10,2,2,"f33"); });
  /* Objets tenus, à droite */
  const hx0=46, hand=()=>e(hx0,46,3.8,3.6,X.gloves||(kind==="human"?ca:suit?ca:ca));
  const items = {
    sword:c=>{ p([hx0-2,38,hx0-2,16,hx0,11,hx0+2,16,hx0+2,38],c); r(hx0-5,38,11,2,"c9a24a"); l(hx0,40,hx0,48,2.4,"6a4a2a"); },
    knife:c=>{ p([hx0-2,42,hx0-2,30,hx0+2,27,hx0+2,42],c); l(hx0,42,hx0,49,2.6,"4a3a2a"); }, machete:c=>{ p([hx0-3,42,hx0-4,20,hx0+3,16,hx0+2,42],c); l(hx0,42,hx0,50,2.6,"4a3a2a"); p([M(hx0)-2,42,M(hx0)-3,16,M(hx0)+4,20,M(hx0)+3,42],c); },
    staff:c=>{ l(hx0,55,hx0,18,2,"8a5a2c"); e(hx0,15,3.6,3.6,c); }, spear:c=>{ l(hx0,55,hx0,18,2,c); p([hx0-3,18,hx0,7,hx0+3,18],"dde"); }, trident:c=>{ l(hx0,55,hx0,16,2,c); [-4,0,4].forEach(d=>l(hx0+d,17,hx0+d,8,1.8,c)); l(hx0-4,17,hx0+4,17,2,c); },
    rake:()=>{ l(hx0,55,hx0,14,2,"8a5a2c"); r(hx0-7,12,14,3,"999"); [-6,-3,0,3,5].forEach(d=>r(hx0+d,15,1,5,"ccc")); }, axe:c=>{ l(hx0,55,hx0,14,2.2,"7a4a2a"); p([hx0,14,hx0+8,10,hx0+8,27,hx0,23],c); p([hx0,14,hx0-7,11,hx0-7,26,hx0,23],c); },
    hammer:c=>{ l(hx0,55,hx0,22,2.4,"7a4a2a"); r(hx0-7,13,15,10,c); }, totem:c=>{ r(hx0-3,12,7,44,c); [16,26,36].forEach(y=>{ r(hx0-2,y,2,2,"fff"); r(hx0+1,y,2,2,"fff"); r(hx0-2,y+4,5,1,"c33"); }); },
    mace:()=>{ l(hx0,54,hx0,28,2.4,"7a4a2a"); e(hx0,22,5,6,"999"); [[-6,20],[6,20],[0,14],[-5,26],[5,26]].forEach(([d,y])=>e(hx0+d,y,1.2,1.2,"eee")); }, pawclub:()=>{ l(hx0,54,hx0,28,2.4,"9a6a3a"); e(hx0,22,5,5,"e8c8a0"); e(hx0,23,2,2,"e58"); }, wrench:()=>{ l(hx0,52,hx0,24,3.4,"aab"); e(hx0,21,5,5,"aab"); r(hx0-1,14,3,7,"2a2a44"); },
    gun:c=>{ r(hx0-1,12,3,18,c); r(hx0-3,28,7,14,c); r(hx0-7,30,4,7,"333"); r(hx0+3,20,2,6,"222"); r(hx0-2,42,5,9,"4a3a2a"); }, bow2:c=>{ for(let a=-1.3;a<1.3;a+=.04) e(hx0-3+Math.cos(a)*9,32+Math.sin(a)*19,.9,.9,c); l(hx0,14,hx0,50,.8,"eee"); },
    guitar:c=>{ l(hx0-4,46,hx0+4,16,2.6,"7a4a2a"); e(hx0-5,47,7,6,c); e(hx0-3,42,4.4,4,c); e(hx0-4,45,1.6,1.6,"222"); r(hx0+2,12,5,5,"333"); }, mic:()=>{ l(hx0,50,hx0-2,40,2.4,"333"); e(hx0-2.6,37,3.4,3.4,"999"); },
    leek:()=>{ l(hx0,52,hx0,28,4,"eaf5da"); l(hx0,28,hx0-4,12,3,"5aa84a"); l(hx0,28,hx0+4,10,3,"4a9a3a"); }, carrot:()=>{ l(hx0-2,54,hx0+2,16,1.4,"8a5a2c"); l(hx0+2,16,hx0-6,18,1,"eee"); p([hx0-9,20,hx0-4,20,hx0-6,33],"f08a2a"); r(hx0-7,17,2,3,"4a4"); },
    hook:()=>{ [20,25,30,35,40].forEach(y=>e(hx0,y,1.8,2.4,"999")); l(hx0,18,hx0,11,2.4,"ccc"); l(hx0,11,hx0-6,9,2.4,"ccc"); l(hx0-6,9,hx0-7,15,2.4,"ccc"); }, rod:()=>{ l(hx0-3,54,hx0+6,8,1.6,"8a5a2c"); l(hx0+6,8,hx0+6,30,.8,"eee"); }, plunger:()=>{ l(hx0,52,hx0,22,2,"d8a868"); e(hx0,19,6,4,"d33"); },
    scythes:()=>[1,-1].forEach(s=>{ const x=s>0?hx0:M(hx0); l(x,52,x,20,2,"7a5a3a"); p([x,18,x+s*8,22,x+s*8,34,x+s*4,25,x,23],"dde"); }), magnifier:()=>{ l(hx0,52,hx0-1,34,2.6,"7a4a2a"); e(hx0-1,27,6,6,"c9a24a"); e(hx0-1,27,4.4,4.4,"bfe8ff"); }, saw:()=>{ for(let i=0;i<10;i++){ const a=i*.63; e(hx0+Math.cos(a)*7,36+Math.sin(a)*7,1.6,1.6,"ccc"); } e(hx0,36,6.4,6.4,"aab"); e(hx0,36,1.8,1.8,"c33"); },
    ball:()=>{ e(hx0-1,47,6,6,"fff"); e(hx0-1,47,2.2,2.2,"e8402a"); }, orb:c=>{ e(hx0,36,5,5,c); e(hx0-1.5,34.5,1.2,1.2,"fff"); }, book:()=>{ r(hx0-9,42,18,12,"7a4ab0"); r(hx0-7,43,7,9,"f5ecd8"); r(hx0+1,43,7,9,"f5ecd8"); }, wheel:c=>{ e(C,50,10,8,c); e(C,50,7,5.4,"4a8ad0"); r(C-7,49,15,2,c); },
    rock:()=>{ e(C,49,13,8,"8a8a92"); e(C-4,46,4,2.4,"a8a8b0"); }, honey:()=>{ r(hx0-5,38,11,12,"f0b02a"); r(hx0-6,36,13,3,"8a5a2c"); }, cards:()=>{ [["c33",-4],["fff",0],["fff",4]].forEach(([c,d])=>r(hx0+d-3,34+Math.abs(d),6,10,c)); r(hx0,38,2,2,"c33"); }, froggy:()=>{ e(M(hx0),48,5,4,"5aba4a"); eM(hx0+2,44,1.4,1.4,"fff"); },
    drone:()=>{ r(hx0-4,12,9,7,"cfe8e4"); r(hx0-2,14,5,3,"2ad"); l(hx0-6,10,hx0+6,10,1.4,"888"); }, cigar:()=>{ l(C+3,hy+9,C+10,hy+10,2.2,"7a4a2a"); r(C+10,hy+9,2,2,"f63"); }, bug:()=>{ e(hx0,32,2.6,3.6,"4aba6a"); l(hx0-4,30,hx0+4,34,.8,"222"); }, swordmouth:()=>{ l(3,36,52,30,3.4,"cde"); l(3,36,16,34.4,4,"d8a83a"); r(15,30,2,9,"8a6a2a"); }, bird:()=>{ e(C+17,36,4,5,"d33"); p([C+13,35,C+13,38,C+9,37],"fc3"); P(C+16,34,hx("fff")); },
    rider:c=>{ r(C-4,2,9,9,c); r(C-2,5,2,2,"111"); r(C+2,5,2,2,"111"); r(C-4,11,9,4,"3a8a9a"); }, pigmount:()=>{ e(C,53,18,7,"d8a07a"); e(C,51,6,4,"c08060"); eM(C-2,51,1,1.4,"4a2a1a"); lM(C-7,54,C-11,48,2.4,"fff"); }
  };
  Object.keys(items).forEach(k=>{ if(X[k]!==undefined){ lay(()=>items[k](X[k])); if(/sword$|knife|machete|staff|spear|trident|rake|axe|hammer|mace|pawclub|wrench|gun|bow2|guitar|mic|leek|hook|rod|plunger|magnifier/.test(k)) lay(hand); } });
  when("shield",c=>{ p([3,34,15,34,15,46,9,54,3,46],c); l(9,37,9,49,2,"fff"); l(5,41,13,41,2,"fff"); });
  when(["claws","clawsmetal","gloves","pawgloves","bracelets","sleeves"],c=>{ [-1,1].forEach(s=>{ e(C+s*17,47,X.sleeves?5:4.4,X.sleeves?8:4.4,X.gloves||(X.sleeves?c:X.pawgloves?"fff":X.bracelets?(kind==="panda"?cb:ca):ca)); if(on("claws","clawsmetal")) [-3,0,3].forEach(d=>l(C+s*17+d,44,C+s*17+d,X.clawsmetal?31:37,1.6,X.clawsmetal?"dde":"fff")); if(X.bracelets) r(C+s*17-4,50,9,3,"c9a24a"); }); });
  when("snow",()=>{ for(let i=0;i<22;i++) P(rnd()*PX,rnd()*PX,hx("fff")); },true); when("bubbles",()=>[[6,12],[48,18],[10,34],[50,36],[44,6]].forEach(([x,y],i)=>{ e(x,y,2+i%2,2+i%2,"9fe0ff"); P(x-1,y-1,hx("fff")); }));
  when(["feathersfly","dust","swirl"],()=>{ for(let i=0;i<9;i++) e(4+rnd()*48,4+rnd()*22,1.8,.8,X.swirl?"e8a0ff":"fff"); },true);
  when("grass",()=>{ for(let x=0;x<PX;x+=3) p([x-1,56,x+1,46+(x*7)%5,x+4,56],"3a9a3a"); });
  return done();
}
/* Une carte secrète n'a pas de brillance : version unique, notée 6 */
const SEC = {}, SEC_ODDS = [0,10,12,15,20,25], SEC_MEGA = 50;   /* % de chances par booster selon la note de chasse, et par Méga pack */
VERS[6] = ["Ultra secret","#ff4fd8"];
FAMILIES.forEach((f,fi)=>f.secrets = SECRETS[f.id].map(([fr,jeu,an,type,fact,art],i)=>{
  const id=`secret|${f.id}|${i+1}`; return SEC[id] = {id, fam:f.id, num:i+1, fr, jeu, an, type, fact, art, wiki:SEC_WIKI[f.id][i], hue:(fi*61+i*47)%360, scene:(fi+i)%4}; }));
const SEC_TOTAL = Object.keys(SEC).length;
const hasSec = id => !!(tcg.sec && tcg.sec[id]);
const secGot = f => f.secrets.filter(c=>hasSec(c.id)).length;
/* L'extension s'ouvre quand chaque carte classique de la famille (hors DLC) est possédée, dans n'importe quelle brillance */
const classicLeft = f => f.cards.filter(c=>!isDlcCard(c) && !ownedV(c.id).length).length;
const secOpen = f => !classicLeft(f);
function drawSecret(p){
  if(p.dlc) return null;
  const pool = (p.fam ? [FAM[p.fam]] : FAMILIES).filter(secOpen).flatMap(f=>f.secrets).filter(c=>!hasSec(c.id));
  const rand = rng(hashStr(p.key+"|secret"));
  return pool.length && rand()*100 < (p.mega ? SEC_MEGA : SEC_ODDS[p.tier]) ? pool[Math.floor(rand()*pool.length)] : null;
}
const ownedV = id => [1,2,3,4,5].filter(v=>tcg.coll[id+"#"+v]);
const bestV = id => Math.max(0,...ownedV(id));
function openPack(p){
  const sec = drawSecret(p), wasOpen = FAMILIES.filter(secOpen), draw = drawPack(p);
  if(sec) draw.shift();                      /* la carte secrète remplace la moins brillante */
  const res = draw.map(({id,v})=>{ const k=id+"#"+v, n=tcg.coll[k]||0;
    const isNew = !ownedV(id).length, newV = !n;
    if(n>=MAX_COPIES){ tcg.frags+=FRAG_GAIN[v]; return {id,v,isNew,newV,frag:FRAG_GAIN[v]}; }
    tcg.coll[k]=n+1; return {id,v,isNew,newV,frag:0}; });
  if(sec){ (tcg.sec ||= {})[sec.id]=1; res.push({id:sec.id,v:6,isNew:true,newV:true,frag:0}); }
  res.unlocked = FAMILIES.filter(f=>secOpen(f) && !wasOpen.includes(f));
  tcg.opened.push(p.key); openedSet.add(p.key); if(p.mega) tcg.megaOpened++; saveTcg();
  return res;
}

/* Photos Wikipédia (chargées une fois, puis gardées en mémoire du navigateur) */
let photos = {}; try { photos = JSON.parse(localStorage.getItem(PHOTO_STORE)||"{}"); } catch(e) {}
const savePhotos = () => { try { localStorage.setItem(PHOTO_STORE, JSON.stringify(photos)); } catch(e) {} };
const photoWait = {}, photoErr = {};
async function wikiSummary(title){
  const r = await fetch("https://en.wikipedia.org/api/rest_v1/page/summary/"+encodeURIComponent(title.replace(/ /g,"_")));
  if(!r.ok) throw new Error("Wikipédia a répondu " + r.status); const j = await r.json(); if(!j.thumbnail) throw new Error("pas de photo sur la page « " + title + " »"); return j;
}
function getPhoto(c){
  const key = c.lat;
  if(photos[key]) return Promise.resolve(photos[key]);
  return photoWait[key] ||= (async()=>{
    for(const t of [c.wiki, c.lat, c.lat.split(" ").slice(0,2).join(" ")]){
      try{
        const j = await wikiSummary(t);
        const src = j.thumbnail.source;
        const file = decodeURIComponent((j.originalimage||j.thumbnail).source.split("?")[0].split("/").pop()).replace(/^\d+px-/,"");
        const p = {src, page:(j.content_urls&&j.content_urls.desktop.page)||"", file, artist:"", lic:""};
        try{
          const m = await (await fetch("https://commons.wikimedia.org/w/api.php?action=query&format=json&origin=*&prop=imageinfo&iiprop=extmetadata&titles=File:"+encodeURIComponent(file))).json();
          const md = Object.values(m.query.pages)[0].imageinfo[0].extmetadata;
          p.artist = (md.Artist?md.Artist.value:"").replace(/<[^>]+>/g,"").trim(); p.lic = md.LicenseShortName?md.LicenseShortName.value:"";
        }catch(e){}
        photos[key]=p; savePhotos(); return p;
      }catch(e){ photoErr[key] = (e && e.message) || String(e); }
    }
    return null;
  })();
}
function fillPhotos(root){
  fillSecrets(root);
  root.querySelectorAll(".tc-photo[data-lat]:not([data-done])").forEach(el=>{
    el.dataset.done=1; const c = CARD[el.dataset.id];
    getPhoto(c).then(p=>{ if(!p) return; const img=new Image(); img.alt=""; img.src=p.src; if(c.fur) img.className="f-"+c.fur;
      img.onload=()=>{ const ph=el.querySelector(".ph"); if(ph) ph.remove(); el.prepend(img);
        /* la fiche affiche la carte en grand : photo plus fine si Wikimedia en a une */
        const big = p.src.replace(/\/\d+px-/,"/960px-"); if(el.closest(".zoom") && big!==p.src){ const hd=new Image(); hd.onload=()=>{ img.onload=null; img.src=big; }; hd.src=big; } };
      img.onerror=()=>{ photoErr[c.lat]="l'image n'a pas pu être téléchargée ("+p.src.split("/").pop()+")"; delete photos[c.lat]; savePhotos(); }; });
  });
}

/* Image du personnage sur Wikipédia (ou jaquette de son jeu), chargée par le navigateur et jamais copiée dans le Carnet.
   Une redirection vers une liste ou une page sans rapport est refusée : la carte garde alors son pixel art. */
const secWait = {}; let secQueue = Promise.resolve();   /* une demande à la fois, pour ménager Wikipédia */
async function wikiImage(titles, ok){
  for(const t of titles){
    const r = await fetch("https://en.wikipedia.org/w/api.php?action=query&format=json&origin=*&redirects=1&prop=pageimages%7Cdescription&piprop=thumbnail&pithumbsize=500&pilicense=any&titles="+encodeURIComponent(t));
    if(!r.ok) throw new Error("Wikipédia a répondu "+r.status);
    const j = await r.json(), q = j.query; if(!q) throw new Error("réponse illisible");
    const p = Object.values(q.pages||{})[0], rd = (q.redirects||[]).slice(-1)[0], w = norm(t.split(" ")[0]);
    if(!p || p.missing!==undefined || !p.thumbnail || rd && (rd.tofragment || /^List of|^Characters /.test(p.title) || !norm(p.title).includes(w)) || !ok.test(p.description||"")) continue;
    return {src:p.thumbnail.source, page:"https://en.wikipedia.org/wiki/"+encodeURIComponent(p.title.replace(/ /g,"_"))};
  }
  return null;
}
/* Adresse directe d'une image officielle : « #n° » Pokémon, « lol: », « dota: », « steam: » ou « ~wiki|page|fichier|langue » pour un wiki Fandom */
function directImage(w){
  if(w[0]==="#") return {src:`https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/${w.slice(1)}.png`, page:"https://pokeapi.co/", site:"PokéAPI"};
  if(w[0]==="~"){ const [wiki,page,file,lang] = w.slice(1).split("|");
    return {src:`https://static.wikia.nocookie.net/${file.split("/").map(encodeURIComponent).join("/")}/revision/latest/scale-to-width-down/500${lang?"?path-prefix="+lang:""}`, page:`https://${wiki}.fandom.com/wiki/${encodeURIComponent(page.replace(/ /g,"_"))}`, site:"le wiki Fandom du jeu"}; }
  const m = /^(lol|dota|steam):(.+)$/.exec(w); if(!m) return null;
  if(m[1]==="lol") return {src:`https://ddragon.leagueoflegends.com/cdn/img/champion/${m[2].includes("/")?m[2]:"loading/"+m[2]}_0.jpg`, page:"https://www.leagueoflegends.com/", site:"Riot Games"};
  if(m[1]==="dota") return {src:`https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/heroes/${m[2]}.png`, page:"https://www.dota2.com/hero/"+m[2], site:"Dota 2"};
  return {src:`https://cdn.cloudflare.steamstatic.com/steam/apps/${m[2]}/library_600x900.jpg`, page:"https://store.steampowered.com/app/"+m[2], site:"Steam"};
}
function getSecret(c){
  if(!c.wiki) return Promise.resolve(null);
  const direct = directImage(c.wiki); if(direct) return Promise.resolve(direct);
  const key = c.id, old = photos[key];
  if(old && (old.src || old.w===c.wiki && Date.now()-old.t < 30*864e5)) return Promise.resolve(old.src ? old : null);   /* « pas d'image » : revérifié chaque mois */
  return secWait[key] ||= secQueue = secQueue.then(async()=>{
    const sure = c.wiki[0]==="!", [who,game] = c.wiki.slice(sure?1:0).split(">");   /* « ! » : page vérifiée à la main */
    try{
      const p = (who && await wikiImage([who], sure ? /./ : /charact|pok[eé]mon|fiction|mascot|superhero/i)) || (game && await wikiImage(game.split("|"), /video game|video-game|media franchise/i));
      photos[key] = p || {src:"", t:Date.now(), w:c.wiki}; savePhotos(); return p || null;
    }catch(e){ delete secWait[key]; return null; }      /* hors ligne ou trop de demandes : nouvel essai au prochain affichage */
  });
}
/* Une image sans transparence remplit toute la carte ; un personnage détouré se pose devant le fond holographique */
function isOpaque(im, src){
  try { const n=24, cv=document.createElement("canvas"); cv.width=cv.height=n; const g=cv.getContext("2d"); g.drawImage(im,0,0,n,n); const d=g.getImageData(0,0,n,n).data;
    let clear=0; for(let i=3;i<d.length;i+=4) if(d[i]<128) clear++; return clear < n*n*.06;
  } catch(e) { return /\.jpe?g|steamstatic/i.test(src); }      /* le site refuse la lecture des pixels */
}
function fillSecrets(root){
  root.querySelectorAll(".sec-pic[data-sec]:not([data-done])").forEach(el=>{ el.dataset.done=1; const c=SEC[el.dataset.sec];
    getSecret(c).then(p=>{ if(!p) return;
      const show = im => { const full = isOpaque(im,p.src); im.className = "sec-wiki"+(full?" full"+(im.naturalWidth>im.naturalHeight*1.3?" wide":""):""); el.classList.toggle("op",full);
        el.querySelector(".sec-art").src = pixelArt("decor 000 000 000",c.hue,c.scene); el.append(im); };
      const load = cors => { const im=new Image(); im.alt=""; im.referrerPolicy="no-referrer"; if(cors) im.crossOrigin="anonymous"; im.onload=()=>show(im);
        im.onerror=()=>{ if(cors) return load(false); delete photos[c.id]; delete secWait[c.id]; savePhotos(); }; im.src=p.src; };
      load(true); }); });
}
const longName = n => n.length>26 ? " lg xl" : n.length>16 ? " lg" : "";
function secretHTML(c, missing){
  const f = FAM[c.fam], n = String(c.num).padStart(2,"0");
  if(missing) return `<div class="tc sec missing"><span class="q">?</span><span class="lab">Secret<b>S-${n}</b></span></div>`;
  return `<div class="tc sec" style="--h:${c.hue};--sx:${20+c.num*37%60}%"><div class="sec-in">
    <div class="sec-pic" data-sec="${c.id}"><img class="sec-art" src="${pixelArt(c.art,c.hue,c.scene)}" alt=""><i class="sec-holo"></i></div>
    <div class="sec-top"><b>ULTRA SECRET</b>${emb(f.id)}</div>
    <div class="sec-box"><div class="sec-name${longName(c.fr)}">${esc(c.fr)}</div><div class="sec-game">${esc(c.jeu)} · ${c.an}</div><div class="sec-type">${esc(c.type)}</div><div class="sec-txt">${esc(c.fact)}</div>
      <div class="sec-foot"><span>✦ ${esc(f.name)}</span><span>S-${n}/${f.secrets.length}</span></div></div>
    <i class="sec-hud"></i></div><i class="tc-glare"></i></div>`;
}
function cardHTML(id, v, missing=false){
  if(SEC[id]) return secretHTML(SEC[id], missing);
  const c = CARD[id], f = FAM[c.fam], rr = RARITY[rarOf(c)];
  if(missing) return `<div class="tc missing" style="--vc:${VERS[v][1]}"><i class="ph fm-${f.id}"></i><span class="lab">${VERS[v][0]}<b>#${pad(c.num)}</b></span></div>`;
  const u = UICN[c.uicn]||UICN["—"], uicn = `<span class="uicn" style="background:${u[1]}" title="${u[0]}">${c.uicn==="—"?"SS-ESP.":c.uicn}</span>`;
  return `<div class="tc v${v}${c.fur?" fur f"+c.fur:""}" style="--vc:${VERS[v][1]};--fc:${f.color};--sx:${18+c.num*37%64}%"><div class="tc-in">
    <div class="tc-photo" data-lat="${esc(c.lat)}" data-id="${esc(c.id)}"><i class="ph fm-${f.id}"></i></div>
    ${!c.game?"":isDlc(c.game)?`<span class="tc-tag dl">DLC ${esc(regionsOf(c.game).map(x=>REGIONS[x][0].split(" ")[0]).join(" · "))}</span>`:`<span class="tc-tag ig">Dans le jeu</span>`}
    <div class="tc-body"><span class="tc-seal" title="${esc(f.name)}">${emb(f.id)}</span>
      ${c.fur?`<span class="tc-fur">✦ ${esc((RARE[c.fur]||c.fur).split(" (")[0])}</span>`:""}
      <div class="tc-name${longName(c.fr)}" title="${esc(cardName(c))}">${esc(c.fr)}</div>
      <div class="tc-lat">${esc(c.lat)}</div>
      <div class="tc-info"><span>Poids</span><b>${esc(c.poids)}</b><span>Taille</span><b>${esc(c.taille)}</b><span>Habitat</span><b title="${esc(c.zone)}">${esc(c.zone)}</b><span>Statut</span><b>${uicn}</b></div>
      <div class="tc-txt">${esc(c.fact)}</div><div class="tc-mini"><span>${esc(c.poids)}</span>${uicn}</div></div>
    <div class="tc-foot"><span>${VERS[v][0]}</span><span class="st">${"★".repeat(v)}</span><span class="rar" style="--rr:${rr[2]}" title="${rr[0]}">${rr[1]} ${pad(c.num)}</span></div>
    <i class="tc-foil"></i></div><i class="tc-glare"></i></div>`;
}
/* Reflet et inclinaison qui suivent la souris (ou le doigt dans la fiche) */
(function(){
  let cur = null, ev = null;
  const off = () => { if(!cur) return; cur.classList.remove("live"); ["--mx","--my","--an","--rx","--ry"].forEach(k=>cur.style.removeProperty(k)); cur = null; };
  const calm = matchMedia("(prefers-reduced-motion:reduce)");
  addEventListener("pointermove", e=>{
    const first = !ev; ev = e; if(!first) return;
    requestAnimationFrame(()=>{ const e = ev; ev = null;
      const el = e.target.closest && e.target.closest(".tc:not(.missing)"), ok = el && !calm.matches && (e.pointerType!=="touch" || el.closest(".zoom")) && (!el.closest(".flip") || el.closest(".flip.on"));
      if(!ok) return off(); if(el!==cur){ off(); cur = el; }
      const b = el.getBoundingClientRect(), x = Math.min(1,Math.max(0,(e.clientX-b.left)/b.width)), y = Math.min(1,Math.max(0,(e.clientY-b.top)/b.height)), s = el.style;
      s.setProperty("--mx",x*100+"%"); s.setProperty("--my",y*100+"%"); s.setProperty("--an",x*220+y*60+"deg"); s.setProperty("--ry",(x-.5)*22+"deg"); s.setProperty("--rx",(.5-y)*18+"deg"); el.classList.add("live"); });
  },{passive:true});
  ["pointerup","pointercancel"].forEach(t=>addEventListener(t,e=>{ if(e.pointerType==="touch") off(); }));
  document.addEventListener("pointerleave",off);
})();

/* Progression : cartes possédées, chaque brillance comptée à part */
const progOf = l => ({got:l.reduce((s,c)=>s+ownedV(c.id).length,0), tot:l.length*5});
const secHTML = f => { const left=classicLeft(f), tot=f.cards.filter(c=>!isDlcCard(c)).length, got=secGot(f);
  return left ? `<span class="pg sl">🔒 ${tot-left} / ${tot} différentes</span>` : `<span class="pg sl on"><div class="track"><div class="fill" style="width:${got/f.secrets.length*100}%"></div></div>✦ <b>${got}</b> / ${f.secrets.length} ultra secrets</span>`; };
const progHTML = (l,lab) => { const p=progOf(l); return `<span class="pg"><div class="track"><div class="fill" style="width:${p.got/p.tot*100}%"></div></div><b>${p.got}</b> / ${p.tot} ${lab}</span>`; };
function renderShelf(){
  const un = unopened(); const by = {}; un.forEach(p=>{ const k=pileOf(p); by[k]=(by[k]||0)+1; });
  document.getElementById("shelf").innerHTML = FAMILIES.map(f=>`<button class="pile${secOpen(f)?" ultra":""}" data-fam="${f.id}" style="--pc:${f.color}" ${by[f.id]?"":"disabled"}>
    <div class="mini-pack">${emb(f.id)}</div><span class="nb">${by[f.id]||0}</span><span class="lb">${esc(f.name)}</span>${progHTML(f.cards.filter(c=>!isDlcCard(c)),"cartes")}${secHTML(f)}</button>`).join("")
    + `<button class="pile mega" data-fam="mega" ${by.mega?"":"disabled"}><div class="mini-pack"><span>✦</span></div><span class="nb">${by.mega||0}</span><span class="lb">Méga pack</span><span class="st">${MEGA_CARDS} cartes, toutes familles</span>${progHTML(CARDS.filter(c=>!isDlcCard(c)),"cartes")}</button>`
    + `<button class="pile mega" id="buyMega" ${tcg.frags<MEGA_COST?"disabled":""}><div class="mini-pack"><span>＋</span></div><span class="lb">Acheter</span><span class="st">Méga pack · ${MEGA_COST} ◆</span></button>`;
  document.getElementById("shelfDlc").innerHTML = DLCS.map(g=>`<button class="pile" data-fam="${g}" style="--pc:${DLC_PACKS[g][1]}" ${by[g]?"":"disabled"}>
    <div class="mini-pack"><span>${DLC_PACKS[g][0]}</span></div><span class="nb">${by[g]||0}</span><span class="lb">${esc(REGIONS[g][0])}</span>${progHTML(CARDS.filter(c=>inDlc(c,g)),"exclus")}</button>`).join("");
  document.getElementById("openAll").hidden = !un.length;
  document.getElementById("t-cartes").textContent = un.length ? `Cartes (${un.length})` : "Cartes";
}
let albumObs = null;
const DLCS = Object.keys(REGIONS).filter(k=>REGIONS[k][1]);
const inSet = (c,g) => !g || (g==="base" ? !!c.game && !isDlc(c.game) : inDlc(c,g));
function renderAlbum(){
  /* Les cartes DLC ont leurs propres barres : la collection principale reste terminable sans DLC */
  const main = CARDS.filter(c=>!isDlcCard(c)), own = main.filter(c=>bestV(c.id)).length, ownV = main.reduce((s,c)=>s+ownedV(c.id).length,0);
  document.getElementById("collTitle").textContent = `Collection · ${ownV} / ${main.length*5}`;
  document.getElementById("collFill").style.width = (ownV/(main.length*5)*100)+"%";
  document.getElementById("collSub").textContent = `${own} espèces sur ${main.length}, hors DLC · chaque carte existe en 5 brillances : Pierre, Bronze, Argent, Or, Diamant · ✦ ${Object.keys(SEC).filter(hasSec).length} / ${SEC_TOTAL} ultra secrets`;
  document.getElementById("frags").innerHTML = `◆ ${tcg.frags}<small>fragments</small>`;
  const ff = cfFam.value, ow = cfOwn.value, fv = +cfVer.value;
  document.getElementById("dlcBar").innerHTML = DLCS.map(g=>{ const l=CARDS.filter(c=>inDlc(c,g)), got=l.reduce((s,c)=>s+ownedV(c.id).length,0);
    return `<button data-dlc="${g}" aria-pressed="${cfDlc.value===g}">${esc(REGIONS[g][0])}<span class="note">${got} / ${l.length*5} cartes</span><div class="track"><div class="fill" style="width:${got/(l.length*5)*100}%"></div></div></button>`; }).join("");
  const html = FAMILIES.filter(f=>!ff||f.id===ff).map(f=>{
    const slots = ow==="sec" ? [] : f.cards.filter(c=>(ow!=="game"||c.game) && inSet(c,cfDlc.value)).flatMap(c=>[1,2,3,4,5].filter(v=>!fv||v===fv).map(v=>({c,v,has:!!tcg.coll[c.id+"#"+v]})))
      .filter(s=>!ow || ow==="game" || (ow==="own"&&s.has) || (ow==="miss"&&!s.has));
    const open = secOpen(f), secs = cfDlc.value||fv||ow==="game" ? [] : f.secrets.filter(c=>ow==="own" ? hasSec(c.id) : (open||hasSec(c.id)) && (ow!=="miss"||!hasSec(c.id)));
    const sealed = !open && (!ow||ow==="sec") && !cfDlc.value && !fv, left = classicLeft(f);
    if(!slots.length && !secs.length && !sealed) return "";
    const base = progOf(f.cards.filter(c=>!isDlcCard(c))), dl = progOf(f.cards.filter(isDlcCard));
    return `<div class="fam-head" style="--fc:${f.color}"><h3>${f.emoji} ${esc(f.name)}</h3><span class="note">${base.got} / ${base.tot} cartes${dl.tot?` · DLC ${dl.got} / ${dl.tot}`:""}</span></div>
    <div class="album">${slots.map(({c,v,has})=>
      `<button class="slot-c" data-id="${esc(c.id)}" data-v="${v}" aria-label="${esc((has?cardName(c):"Carte manquante n° "+c.num)+" "+VERS[v][0])}">${cardHTML(c.id,v,!has)}</button>`).join("")}</div>`
    + (secs.length ? `<div class="sec-head"><b>✦ Extension ultra secrète</b><span>${secGot(f)} / ${f.secrets.length}</span></div><div class="album">${secs.map(c=>
      `<button class="slot-c" data-id="${c.id}" data-v="6" aria-label="${esc(hasSec(c.id)?c.fr+", ultra secret":"Carte ultra secrète non trouvée n° "+c.num)}">${secretHTML(c,!hasSec(c.id))}</button>`).join("")}</div>` : "")
    + (sealed ? `<div class="sec-lock">🔒 <b>Extension ultra secrète</b><span>Encore ${left} ${left>1?"cartes":"carte"} à trouver chez les ${esc(f.name)} pour l'ouvrir, dans n'importe quelle brillance.</span></div>` : "");
  }).join("");
  const al = document.getElementById("album");
  al.innerHTML = html || `<div class="empty">Aucune carte ici pour l'instant.</div>`;
  if(albumObs) albumObs.disconnect();
  if("IntersectionObserver" in window){
    albumObs = new IntersectionObserver(es=>es.forEach(e=>{ if(e.isIntersecting){ albumObs.unobserve(e.target); fillPhotos(e.target); } }),{rootMargin:"300px"});
    al.querySelectorAll(".slot-c").forEach(s=>albumObs.observe(s));
  } else fillPhotos(al);
}
function renderTcg(){ renderShelf(); renderAlbum(); }

const cfFam = document.getElementById("cfFam"), cfOwn = document.getElementById("cfOwn"), cfDlc = document.getElementById("cfDlc"), cfVer = document.getElementById("cfVer");
cfVer.innerHTML += [1,2,3,4,5].map(v=>`<option value="${v}">${VERS[v][0]}</option>`).join("");
cfFam.innerHTML += FAMILIES.map(f=>`<option value="${f.id}">${f.emoji} ${esc(f.name)}</option>`).join("");
cfDlc.innerHTML += `<option value="base">Jeu de base</option><option value="dlc">Tous les DLC</option>` + DLCS.map(k=>`<option value="${k}">${esc(REGIONS[k][0])} (DLC)</option>`).join("");
document.getElementById("dlcBar").addEventListener("click",e=>{ const b=e.target.closest("[data-dlc]"); if(b){ cfDlc.value = cfDlc.value===b.dataset.dlc ? "" : b.dataset.dlc; renderAlbum(); } });
[cfFam,cfOwn,cfVer,cfDlc].forEach(s=>s.addEventListener("change",renderAlbum));

function showPack(p){
  const f = packLook(p);
  dlgBody.innerHTML = `<div class="top"><div class="title"><div class="eyebrow">${p.mega?"Toutes les familles":p.dlc?"Booster DLC":"Booster de famille"}</div><h2 id="dlgTitle">${esc(f.name)}</h2>
    <div class="note">${p.r?`${esc(spName(p.r.sp))} prélevé le ${p.r.date.toLocaleString("fr-FR",{dateStyle:"long",timeStyle:"short"})} · note de chasse ${"★".repeat(p.r.s||0)||"aucune"}`:"Acheté avec tes fragments"}</div></div>
    <button class="close" id="dlgClose" aria-label="Fermer">✕</button></div>
    <div class="opening" id="opening"><button class="bigpack" id="bigpack" style="--pc:${f.color};--sc:${VERS[p.tier][1]}"><span class="em">${p.fam&&!p.dlc&&!p.mega?emb(p.fam):f.emoji}</span><b>${esc(f.name)}</b><span class="st">${"★".repeat(p.tier)}</span></button>
    <div class="note">Clique sur le booster pour l'ouvrir</div></div>`;
  document.getElementById("dlgClose").onclick = ()=>dlg.close();
  document.getElementById("bigpack").onclick = e=>{ const res = openPack(p); e.currentTarget.classList.add("tear"); setTimeout(()=>revealCards(res, p), 520); };
  if(!dlg.open) dlg.showModal();
}
function nextPackFor(p){ const un=unopened(); return un.find(x=>pileOf(x)===pileOf(p)) || un[0]; }
/* Annoncée une fois les cartes retournées, pour garder la surprise */
const unlockHTML = l => l.length ? `<div class="sec-unlock" id="secUnlock"><b>✦ Extension ultra secrète débloquée</b>${l.map(f=>f.emoji+" "+esc(f.name)).join(" · ")}. Tes prochains boosters peuvent cacher l'une de ses 20 cartes.</div>` : "";
function revealCards(res, p){
  const op = document.getElementById("opening");
  op.innerHTML = `<div class="reveal${res.length>4?" many":""}">${res.map((x,i)=>
    `<button class="flip ${x.v>=3?"glow":""}${x.v>=4?" burst":""}${x.v===6?" secret":""}" style="--gc:${VERS[x.v][1]};animation-delay:${i*.08}s" aria-label="Retourner la carte"><div class="inner"><div class="back"><span class="rd">${x.v===6?"?":emb(p.fam||"cervides")}</span><span class="tt">${x.v===6?"Secret":"Carnet<br>du chasseur"}</span></div><div class="front">${cardHTML(x.id,x.v)}</div></div>
      ${x.v===6?`<span class="tag s">Ultra secret !</span>`:x.isNew?`<span class="tag n">Nouvelle !</span>`:x.frag?`<span class="tag f">+${x.frag} ◆</span>`:x.newV?`<span class="tag d">Nouvelle version</span>`:""}</button>`).join("")}</div>
    ${unlockHTML(res.unlocked)}
    <div class="toolbar" style="justify-content:center"><button class="btn" id="flipAll">Tout retourner</button><button class="btn solid" id="nextPack" hidden>Booster suivant</button><button class="btn" id="donePack" hidden>Terminer</button></div>`;
  fillPhotos(op);
  const flips = [...op.querySelectorAll(".flip")];
  const check = ()=>{ if(flips.every(f=>f.classList.contains("on"))){ document.getElementById("flipAll").hidden=true; const su=document.getElementById("secUnlock"); if(su) su.classList.add("on");
    document.getElementById("nextPack").hidden=!unopened().length; document.getElementById("donePack").hidden=false; } };
  flips.forEach(f=>f.onclick=()=>{ f.classList.add("on"); check(); });
  document.getElementById("flipAll").onclick = ()=>{ flips.forEach((f,i)=>setTimeout(()=>{f.classList.add("on");check();},i*140)); };
  document.getElementById("nextPack").onclick = ()=>{ const nx=nextPackFor(p); if(nx) showPack(nx); };
  document.getElementById("donePack").onclick = ()=>dlg.close();
  renderTcg();
}
function openAllPacks(){
  const un = unopened(); if(!un.length) return;
  const news = [], f0 = tcg.frags, unl = [];
  un.forEach(p=>{ const res=openPack(p); unl.push(...res.unlocked); res.forEach(x=>{ if(x.isNew && !news.find(n=>n.id===x.id)) news.push(x); }); });
  news.sort((a,b)=>b.v-a.v);
  dlgBody.innerHTML = `<div class="top"><div class="title"><div class="eyebrow">${un.length} booster${un.length>1?"s":""} ouvert${un.length>1?"s":""}</div><h2 id="dlgTitle">${news.length} nouvelle${news.length>1?"s":""} carte${news.length>1?"s":""}</h2>
    <div class="note">${un.reduce((s,p)=>s+(p.mega?MEGA_CARDS:PACK_CARDS),0)} cartes tirées · +${tcg.frags-f0} fragments</div></div>
    <button class="close" id="dlgClose" aria-label="Fermer">✕</button></div>
    ${unlockHTML(unl).replace('"sec-unlock"','"sec-unlock on"')}
    <div class="album">${news.map(x=>`<div class="slot-c">${cardHTML(x.id,x.v)}<span class="new">Nouvelle</span></div>`).join("")||`<div class="empty">Pas de nouvelle espèce cette fois.</div>`}</div>`;
  document.getElementById("dlgClose").onclick = ()=>dlg.close();
  fillPhotos(dlgBody); dlg.showModal(); renderTcg();
}
function showSecret(c){
  const f = FAM[c.fam], has = hasSec(c.id), n = String(c.num).padStart(2,"0");
  dlgBody.innerHTML = `<div class="top"><div class="title"><div class="eyebrow" style="color:#ff7be3">✦ Ultra secret · ${f.emoji} ${esc(f.name)} · S-${n}</div><h2 id="dlgTitle">${has?esc(c.fr):"???"}</h2>${has?`<div class="latin">${esc(c.jeu)} · ${c.an}</div>`:""}</div>
    <button class="close" id="dlgClose" aria-label="Fermer">✕</button></div>
    <div class="zoom"><div class="tcbox">${secretHTML(c,!has)}</div><div class="side">
      ${has?`<div><b>${esc(c.type)}</b></div><div>${esc(c.fact)}</div>`:`<div>Cette carte se cache dans les boosters ${f.emoji} ${esc(f.name)} et dans les Méga packs.</div>`}
      <div class="note">Chances par booster selon ta note de chasse : ${SEC_ODDS.slice(1).map((o,i)=>`${i+1}★ ${o} %`).join(" · ")}. Méga pack : ${SEC_MEGA} %. Jamais de doublon.</div>
      ${has?`<div class="credit" id="secCredit">Portrait en pixel art dessiné pour le Carnet. Le personnage appartient à ses créateurs.</div>`:""}
    </div></div>`;
  document.getElementById("dlgClose").onclick = ()=>dlg.close();
  if(has){ fillPhotos(dlgBody); getSecret(c).then(p=>{ const el=document.getElementById("secCredit"); if(p && el && dlgBody.querySelector(`[data-sec="${c.id}"]`))
    el.innerHTML = `Image : <a href="${esc(p.page)}" target="_blank" rel="noopener">${esc(p.site||"Wikipédia")}</a>, © ses ayants droit. Elle est affichée depuis ce site, sans copie dans le Carnet.`; }); }
  if(!dlg.open) dlg.showModal();
}
function showCard(id, v){
  if(SEC[id]) return showSecret(SEC[id]);
  const c = CARD[id], f = FAM[c.fam], ov = ownedV(id); v = v || bestV(id) || 1;
  const owned = ov.includes(v), n = tcg.coll[id+"#"+v]||0;
  dlgBody.innerHTML = `<div class="top"><div class="title"><div class="eyebrow" style="color:${f.color}">${f.emoji} ${esc(f.name)} · #${pad(c.num)}</div><h2 id="dlgTitle">${esc(cardName(c))}</h2><div class="latin">${esc(c.lat)}</div></div>
    <button class="close" id="dlgClose" aria-label="Fermer">✕</button></div>
    <div class="zoom"><div class="tcbox">${cardHTML(id,v,!ov.length)}</div><div class="side">
      <div class="vers">${[1,2,3,4,5].map(x=>`<button data-v="${x}" class="${ov.includes(x)?"own":""}" style="--vc:${VERS[x][1]}" aria-pressed="${x===v}">${VERS[x][0]}${tcg.coll[id+"#"+x]>1?" ×"+tcg.coll[id+"#"+x]:""}</button>`).join("")}</div>
      <div class="note">${ov.length?(owned?`Tu as ${n} exemplaire${n>1?"s":""} de cette version. Au-delà de ${MAX_COPIES}, les doublons sont détruits en fragments.`:"Tu n'as pas encore cette version."):isDlcCard(c)?"Tu n'as pas encore cette carte. Elle se gagne uniquement en chassant dans "+esc(regionsOf(c.game).map(x=>REGIONS[x][0]).join(" ou "))+" (DLC).":"Tu n'as pas encore cette carte. Prélève un animal de la famille des "+esc(f.name)+" pour avoir une chance de la tirer."}</div>
      <div class="note"><b style="color:${RARITY[rarOf(c)][2]}">${RARITY[rarOf(c)][1]} ${RARITY[rarOf(c)][0]}</b> · ${c.fur?(isDlc(c.game)?"fourrure rare d'un animal DLC":"fourrure rare d'un animal du jeu"):c.game?(isDlc(c.game)?"se chasse avec "+esc(regionsOf(c.game).map(x=>REGIONS[x][0]).join(" ou "))+" (DLC)":"cet animal se chasse dans le jeu"):"espèce du monde, absente du jeu"}</div>
      ${ov.length?`<div class="credit" id="credit">Photo en cours de chargement…</div>`:""}
    </div></div>`;
  document.getElementById("dlgClose").onclick = ()=>dlg.close();
  dlgBody.querySelectorAll(".vers button").forEach(b=>b.onclick=()=>showCard(id,+b.dataset.v));
  if(ov.length){ fillPhotos(dlgBody); getPhoto(c).then(p=>{ const el=document.getElementById("credit"); if(!el) return;
    el.innerHTML = photoErr[c.lat] ? "Photo indisponible : " + esc(photoErr[c.lat]) : p ? `Photo : ${esc(p.artist||"auteur inconnu")}${p.lic?" · "+esc(p.lic):""} · <a href="https://commons.wikimedia.org/wiki/File:${encodeURIComponent(p.file)}" target="_blank" rel="noopener">Wikimedia Commons</a>${p.page?` · <a href="${esc(p.page)}" target="_blank" rel="noopener">Wikipédia</a>`:""}`
      : "Photo indisponible : " + esc(photoErr[c.lat]||"pas de réponse de Wikipédia"); }); }
  if(!dlg.open) dlg.showModal();
}
["shelf","shelfDlc"].forEach(id=>document.getElementById(id).addEventListener("click",e=>{ const b=e.target.closest(".pile"); if(!b||b.disabled) return;
  if(b.id==="buyMega"){ if(tcg.frags<MEGA_COST) return; tcg.frags-=MEGA_COST; tcg.megaBought++; saveTcg(); PACKLIST=buildPacks(); renderTcg();
    showPack(unopened().find(p=>p.mega)); return; }
  const fam = b.dataset.fam; const p = unopened().find(p=>pileOf(p)===fam); if(p) showPack(p); }));
document.getElementById("album").addEventListener("click",e=>{ const b=e.target.closest(".slot-c"); if(b) showCard(b.dataset.id,+b.dataset.v); });
document.getElementById("openAll").addEventListener("click",openAllPacks);

/* Remise à zéro : collection vidée, un booster par prise du journal. L'ancienne collection reste récupérable */
const TCG_BACKUP = TCG_STORE + "_avant";
function loadTcg(t){ tcg = t; openedSet = new Set(tcg.opened); PACKLIST = buildPacks(); tcg.known = PACKLIST.filter(p=>!p.mega).length; saveTcg(); renderTcg(); }
function askReset(){
  let old = null; try { old = JSON.parse(localStorage.getItem(TCG_BACKUP)); } catch(e) {}
  const dl = R.filter(packDlc).length, had = Object.keys(tcg.coll).length + Object.keys(tcg.sec||{}).length;
  dlgBody.innerHTML = `<div class="top"><div class="title"><div class="eyebrow">Collection</div><h2 id="dlgTitle">Repartir de zéro ?</h2></div>
    <button class="close" id="dlgClose" aria-label="Fermer">✕</button></div>
    <div class="note">Tes ${had} cartes, tes ${tcg.frags} fragments et tes Méga packs sont effacés. En échange, chaque prise de ton journal te redonne un booster : <b>${R.length} boosters</b>, dont ${dl} DLC. Ton journal, tes trophées et ton bestiaire ne changent pas.</div>
    <div class="toolbar"><button class="btn" id="resetGo">Vider et recevoir ${R.length} boosters</button>${old?`<button class="btn" id="resetUndo">Remettre mon ancienne collection (${Object.keys(old.coll).length+Object.keys(old.sec||{}).length} cartes)</button>`:""}</div>`;
  document.getElementById("dlgClose").onclick = ()=>dlg.close();
  document.getElementById("resetGo").onclick = ()=>{
    try { localStorage.setItem(TCG_BACKUP, JSON.stringify(tcg)); } catch(e) {}
    loadTcg({opened:[], coll:{}, frags:0, known:-1, start:tcg.start, megaBought:0, megaOpened:0, all:true});
    dlg.close(); document.getElementById("p-cartes").scrollIntoView(); };
  if(old) document.getElementById("resetUndo").onclick = ()=>{ localStorage.removeItem(TCG_BACKUP); loadTcg(old); dlg.close(); };
  dlg.showModal();
}
document.getElementById("resetTcg").addEventListener("click",askReset);

/* Nouveau booster gagné depuis la dernière visite */
(function(){
  const nat = PACKLIST.filter(p=>!p.mega), tot = nat.length;
  if(tcg.known>=0 && tot>tcg.known){
    const n = tot-tcg.known, last = nat[tot-1], f = last.dlc||last.fam ? packLook(last) : null;
    const t = document.createElement("div"); t.className="toast"; t.setAttribute("role","status");
    t.innerHTML = `<b>+${n} booster${n>1?"s":""} !</b> ${f?f.emoji+" "+esc(f.name):""} · ${esc(spName(last.r.sp))} ${"★".repeat(last.tier)}`;
    t.onclick = ()=>{ t.remove(); showTab("cartes"); };
    document.body.appendChild(t); setTimeout(()=>t.remove(), 9000);
  }
  tcg.known = tot; saveTcg();
})();
renderTcg();

refreshGunList(); renderCards(); renderRows(); showTab(["bestiaire","chasse","vivants","trophees","stats","journal","cartes"].includes(prefs.tab)?prefs.tab:"bestiaire");
</script>
'''

BASE = datetime.datetime(1, 1, 1)

# Mise à jour automatique : au lancement, le carnet compare sa version avec celle en ligne.
VERSION = '2026.12.27.3'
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
            'a': struct.unpack_from('<I', rec, 12)[0],                 # âge
            'sc': round(f(24), 1),                                     # score de trophée exact
            'p': round(f(29), 2),                                      # prix de vente
            'tr': round((struct.unpack_from('<q', rec, 81)[0] - struct.unpack_from('<q', rec, 67)[0]) / 1e7),  # secondes du jeu entre le tir et la récupération
            'gk': round(struct.unpack_from('<q', rec, 67)[0] / 1e7, 1),        # heure du tir, en secondes du jeu depuis le début de la partie
            'fl': round(f(49) / 100, 1),                               # mètres parcourus après le tir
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


def living(d, names, end):
    """Animaux vivants du monde en cours : [espèce, sexe, variante, âge, qualité, x, y] (x, y en mètres)."""
    world = next((m.group(1) for m in (re.search(r'/Maps/([^/]+)/', n) for n in names.values()
                                       if n.startswith('SpawnAreaData ')) if m), '')
    out = []
    for h, n in names.items():
        m = re.search(r'\.BP_([A-Za-z]+)_([MF])(?:_(\w+))?_C$', n)
        if not m or '/Animals/' not in n:
            continue
        i = d.find(h, 0, end)
        while i != -1:
            if i + 45 <= end:
                age, q, sex, _id, x, y, _z = struct.unpack_from('<IfBI3f', d, i + 20)
                if 0 < age < 100 and 0 <= q <= 1 and sex in (1, 2) and abs(x) < 2e6 and abs(y) < 2e6:
                    out.append([m.group(1), m.group(2), m.group(3) or '', age, round(q, 4),
                                round(x / 100), round(y / 100)])
            i = d.find(h, i + 8, end)
    return {'map': world, 'list': out}


# Score de trophée des mâles = min + (500 - min) x qualité x âge / âge maximum : [min, âge maximum], vérifié sur de vraies prises.
SCORE_MAX = 500
SCORE = {'AnserRossii': [127, 20], 'OdocoileusHemionus': [139, 12], 'AnasPlatyrhynchos': [180, 10],
         'AlcesAmericanus': [101, 12], 'AythyaAffinis': [210, 18], 'OdocoileusVirginianus': [118, 8],
         'TaxideaTaxus': [212, 10], 'CervusCanadensis': [160, 12], 'PhasianusColchicus': [225, 6],
         'UrsusAmericanus': [357, 39], 'VulpesVulpes': [296, 6], 'PumaConcolorCouguar': [344, 20],
         'CanisLupus': [336, 13], 'MeleagrisGallopavoSilvestris': [188, 5]}
# Débuts exacts de 2, 3, 4 et 5 étoiles (tableau « Rangs de trophée » de l'encyclopédie du jeu).
RANKS = {'MeleagrisGallopavoSilvestris': [300, 373, 411, 468], 'CanisLupus': [400, 436, 461, 483]}
# Où commencent d'habitude ces rangs, en part du chemin entre le score min et 500 : [moyenne, écart].
RANK_PRIOR = {2: [.375, .025], 3: [.58, .03], 4: [.735, .03], 5: [.895, .03]}


class Oracle:
    """Prédit le score et le trophée d'un mâle à partir des prises du journal (mêmes calculs que la page)."""

    def __init__(self, recs):
        self.by, self.rules, self.cuts = {}, dict(SCORE), {}
        for r in recs:
            if r['sex'] == 'M' and r['t'] and r['sc']:
                self.by.setdefault(r['sp'], []).append(r)
        self.prior = {n: self.fit(n) for n in RANK_PRIOR}

    def rule(self, sp):
        """[min, âge maximum], retrouvé avec au moins 3 mâles si l'espèce n'est pas connue."""
        if sp not in self.rules:
            l, sol = self.by.get(sp, []), []
            if len(l) >= 3:
                for top in range(max(2, max(r['a'] for r in l)), 61):
                    for lo in range(50, int(min(r['sc'] for r in l)) + 1):
                        err = 0
                        for r in l:
                            e = lo + (SCORE_MAX - lo) * r['q'] * min(1, r['a'] / top) - r['sc']
                            if abs(e) > .6:
                                break
                            err += e * e
                        else:
                            sol.append((err, lo, top))
            sol.sort()
            one = sol and all(s[2] == sol[0][2] and abs(s[1] - sol[0][1]) <= 1 for s in sol)
            self.rules[sp] = [sol[0][1], sol[0][2]] if one else None
        return self.rules[sp]

    def bounds(self, sp, n):
        """Début du rang n : [au plus tôt, au plus tard] d'après les prises."""
        if sp in RANKS:
            return RANKS[sp][n - 2], RANKS[sp][n - 2]
        l = self.by.get(sp, [])
        return (max([self.rule(sp)[0] + 1] + [int(r['sc']) + 1 for r in l if r['t'] < n]),
                min([SCORE_MAX] + [int(r['sc']) for r in l if r['t'] >= n]))

    def fit(self, n):
        """Réajuste la position habituelle du rang n avec les fourchettes de toutes les espèces."""
        cdf = lambda z: .5 * (1 + math.erf(z / 2 ** .5))
        base, spans = RANK_PRIOR[n][0], []
        for sp in SCORE:
            lo, hi = self.bounds(sp, n)
            low = SCORE[sp][0]
            spans.append(((lo - .5 - low) / (SCORE_MAX - low), (hi + .5 - low) / (SCORE_MAX - low)))
        best = None
        for i in range(-20, 21):
            mu = base + i * .005
            for sd in (.03, .035, .04, .05, .06):
                v = (sum(math.log(max(1e-12, cdf((b - mu) / sd) - cdf((a - mu) / sd))) for a, b in spans)
                     - abs(sd - .03) * 5 - ((mu - base) / .05) ** 2 / 2)
                if best is None or v > best[0]:
                    best = (v, round(mu, 4), sd)
        return [best[1], best[2]]

    def reach(self, sp, n, s):
        """Chance qu'un score s atteigne le rang n."""
        if (sp, n) not in self.cuts:
            lo, hi = self.bounds(sp, n)
            low = self.rule(sp)[0]
            mu, sd = (x * (SCORE_MAX - low) for x in self.prior[n])
            e = [((t - low - mu) / sd) ** 2 / 2 for t in range(lo, hi + 1)]
            w = [math.exp(min(e) - x) for x in e]
            tot, c, cum = sum(w), 0, []
            for x in w:
                c += x
                cum.append(c / tot)
            self.cuts[sp, n] = lo, hi, cum
        lo, hi, cum = self.cuts[sp, n]
        return 0 if s < lo else 1 if s >= hi else cum[s - lo]

    def predict(self, sp, age, q):
        """[score, étoiles les plus probables, chance], ou None si le barème de l'espèce est inconnu."""
        rule = self.rule(sp)
        if not rule:
            return None
        s = math.floor(rule[0] + (SCORE_MAX - rule[0]) * q * min(1, age / rule[1]) + .5)
        at = [1]
        for n in range(2, 6):
            at.append(min(at[-1], self.reach(sp, n, s)))
        at.append(0)
        p, n = max((at[i] - at[i + 1], -i) for i in range(5))
        return [s, 1 - n, round(p, 4)]


def check_predictions(path, recs, alive, oracle):
    """Note la prédiction de chaque mâle vivant, puis la compare quand il arrive dans le journal.

    La prédiction comparée est toujours celle écrite lors d'une lecture précédente, donc avant la prise."""
    try:
        with open(path, encoding='utf-8') as fh:
            old = json.load(fh)
    except FileNotFoundError:
        old = None
    except ValueError:                    # fichier abîmé : on le garde de côté et on repart
        os.replace(path, path + '.abime')
        old = None
    key = lambda sp, v, age, q: '%s|%s|%d|%.4f' % (sp, v, age, q)
    now = max((r['d'] for r in recs if r['d']), default='')
    out = {'last': now, 'missed': 0, 'links': [], 'seen': {}}
    if old:
        out['missed'], out['links'] = old['missed'], old['links']
        if now < old['last']:             # sauvegarde plus ancienne que la dernière lue : on ne touche à rien
            return out
        for r in recs:
            if not r['d'] or r['d'] <= old['last'] or r['sex'] != 'M' or not r['sc']:
                continue
            guess = old['seen'].get(key(r['sp'], r['v'], r['a'], r['q']))
            if guess:
                out['links'].append({'d': r['d'], 'sp': r['sp'], 'v': r['v'], 'map': r['map'], 'a': r['a'], 'q': r['q'],
                                     's': guess[0], 'n': guess[1], 'p': guess[2], 'sc': r['sc'], 't': r['t']})
            else:
                out['missed'] += 1
    for sp, sex, v, age, q, _x, _y in alive['list']:
        guess = oracle.predict(sp, age, q) if sex == 'M' else None
        if guess:
            out['seen'][key(sp, v, age, q)] = guess
    with open(path + '.tmp', 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False)
    os.replace(path + '.tmp', path)
    return out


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
    try:
        alive = living(d, names, end)
    except Exception as e:                # le reste du carnet doit s'afficher quand même
        print("Animaux vivants illisibles :", e)
        alive = {'map': '', 'list': []}
    out_dir = os.path.dirname(os.path.abspath(__file__))
    oracle = Oracle(recs)
    try:
        checks = check_predictions(os.path.join(out_dir, 'predictions.json'), recs, alive, oracle)
    except Exception as e:
        print("Prédictions non vérifiées :", e)
        checks = {'links': [], 'missed': 0}
    page = dict(data, alive=alive, checks={'links': checks['links'], 'missed': checks['missed']},
                rules={'score': SCORE, 'ranks': RANKS, 'prior': oracle.prior})
    html = TEMPLATE.replace('/*__DATA__*/', json.dumps(page, ensure_ascii=False))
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
    me = os.path.abspath(__file__)
    pidfile = os.path.join(os.path.dirname(me), 'carnet.pid')
    try:
        with open(pidfile, 'w') as fh:            # les anciennes surveillances s'arretent en voyant ce fichier
            fh.write(str(os.getpid()))
    except OSError:
        pass
    if '--restarted' not in sys.argv:
        webbrowser.open('file:///' + out.replace('\\', '/'))
    my_mtime = os.path.getmtime(me)
    last = os.path.getmtime(path)
    seen_game, gone_since = False, None
    while True:
        time.sleep(5)
        try:                                       # une autre surveillance a pris le relais
            with open(pidfile) as fh:
                if fh.read().strip() != str(os.getpid()):
                    print("Autre surveillance lancee, arret de celle-ci.")
                    return
        except OSError:
            pass
        try:                                       # woth_stats.py remplace : on relance la nouvelle version
            if os.path.getmtime(me) != my_mtime:
                time.sleep(2)
                compile(open(me, 'rb').read(), me, 'exec')
                import subprocess
                subprocess.Popen([sys.executable, me] + [a for a in sys.argv[1:] if a != '--restarted'] + ['--no-update', '--restarted'])
                print("Nouvelle version du fichier detectee, redemarrage.")
                return
        except Exception as e:
            print("redemarrage impossible :", e)
            my_mtime = os.path.getmtime(me)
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
