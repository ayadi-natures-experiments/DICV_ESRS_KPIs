(function(){
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
document.documentElement.classList.add('js');
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const X=__XD__,FK=__FK__,PER=['CY2024','CY2025','2026 JAN-MAY','FY2024-25','FY2025-26'],DS=__DS__,RD=__RD__,FXL=__FXL__,STC=__STC__,MC=__MC__;
/* ---------- tooltip ---------- */
const tip=$('#tip');
function show(e,parts){tip.innerHTML='<b>'+esc(parts[0])+'</b>'+parts.slice(1).map(esc).join('<br>');tip.style.display='block';const w=tip.offsetWidth,h=tip.offsetHeight;let x=e.clientX+16,y=e.clientY+16;if(x+w>innerWidth-8)x=e.clientX-w-12;if(y+h>innerHeight-8)y=e.clientY-h-12;tip.style.left=Math.max(4,x)+'px';tip.style.top=Math.max(4,y)+'px'}
const hide=()=>tip.style.display='none';
function bindTip(el){el.addEventListener('mousemove',e=>{if(el.classList.contains('pin'))return;show(e,el.dataset.tip.split('|'));el.classList.add('hi')});el.addEventListener('mouseleave',()=>{hide();el.classList.remove('hi')})}
$$('[data-tip]').forEach(bindTip);const FKD=__FKD__;
// legend items: hover previews a series, click pins it, double click (legend or chart) returns the chart to its full state
function paintLegend(f, s){
  if (s == null) { f.classList.remove('dim'); f.querySelectorAll('.b.lit').forEach(b => b.classList.remove('lit')); }
  else { f.classList.add('dim'); f.querySelectorAll('.b').forEach(b => b.classList.toggle('lit', b.dataset.s === s)); }
}
function clearPin(f){
  delete f.dataset.pin; paintLegend(f, null);
  f.querySelectorAll('.lg span.pin').forEach(x => { x.classList.remove('pin'); x.setAttribute('aria-pressed', 'false'); });
}
window.dashClearPin = clearPin;
$$('.lg span[data-s]').forEach(sp => {
  const f = sp.closest('.panel,.card'); if (!f) return;
  sp.setAttribute('role', 'button'); sp.setAttribute('tabindex', '0'); sp.setAttribute('aria-pressed', 'false');
  const pin = () => {
    f.dataset.pin = sp.dataset.s; paintLegend(f, sp.dataset.s);
    f.querySelectorAll('.lg span.pin').forEach(x => { x.classList.remove('pin'); x.setAttribute('aria-pressed', 'false'); });
    sp.classList.add('pin'); sp.setAttribute('aria-pressed', 'true');
  };
  sp.addEventListener('mouseenter', () => paintLegend(f, sp.dataset.s));
  sp.addEventListener('mouseleave', () => paintLegend(f, f.dataset.pin === undefined ? null : f.dataset.pin));
  sp.addEventListener('click', pin);
  sp.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pin(); } else if (e.key === 'Escape') clearPin(f); });
  sp.addEventListener('dblclick', e => { e.preventDefault(); clearPin(f); });
});
$$('.panel svg, .card svg').forEach(sv => sv.addEventListener('dblclick', () => { const f = sv.closest('.panel,.card'); if (f && f.dataset.pin !== undefined) clearPin(f); }));
/* ---------- period toggle ---------- */
$$('.seg[data-per] button').forEach(b=>b.addEventListener('click',()=>{document.body.dataset.per=b.dataset.k;$$('.seg[data-per] button').forEach(o=>{o.classList.toggle('on',o===b);o.setAttribute('aria-pressed',o===b)});$$('.kpi').forEach(k=>k.classList.add('in'))}));
/* ---------- tabs ---------- */
$$('.tabs[data-for]').forEach(t=>t.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const c=document.getElementById(t.dataset.for);t.querySelectorAll('button').forEach(o=>o.classList.toggle('on',o===b));c.querySelectorAll(':scope > .tp').forEach(p=>p.classList.toggle('on',p.dataset.p===b.dataset.t))}));
/* ---------- csv ---------- */
function parseCSV(t){t=t.replace(/^﻿/,'');const rows=[];let r=[],f='',q=false;for(let i=0;i<t.length;i++){const c=t[i];if(q){if(c=='"'){if(t[i+1]=='"'){f+='"';i++}else q=false}else f+=c}else if(c=='"')q=true;else if(c==','){r.push(f);f=''}else if(c=='\n'){r.push(f);rows.push(r);r=[];f=''}else if(c!='\r')f+=c}if(f!==''||r.length){r.push(f);rows.push(r)}return rows}
const toCSV=rows=>rows.map(r=>r.map(v=>{v=String(v==null?'':v);return /[",\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v}).join(',')).join('\r\n');
function save(name,text){const b=new Blob(['﻿'+text],{type:'text/csv;charset=utf-8'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=name;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},600)}
function dl(id,pred){const m=DS[id];let t=document.getElementById('csv-'+id).textContent.replace(/^﻿/,'');let name=m.file;if(pred){const rows=parseCSV(t),h=rows[0];t=toCSV([h].concat(rows.slice(1).filter(r=>r.length>1&&pred(r,h))));name=name.replace('.csv','_filtered.csv')}save(name,t)}
let fs='',ff='',fm='',rkp='',fn='';
const col=(h,n)=>h.indexOf(n);
const PRED={
 shown:(r,h)=>{const s=new Set($$('.dp:not(.off)').map(d=>X[+d.dataset.i].id));return s.has(r[col(h,'efrag_id')].replace('ESRS26_',''))},
 pillar:(r,h)=>rkp===''||r[col(h,'pillar')]===rkp,
};
$$('[data-dl]').forEach(b=>b.addEventListener('click',()=>{const k=b.dataset.filter;if(k==='fw'){dl(b.dataset.dl,(r,h)=>r[col(h,'framework')]===b.dataset.fw)}else if(k==='ids'){const ids=b.closest('.tp').dataset.ids.split(',');dl(b.dataset.dl,(r,h)=>ids.includes(r[col(h,'metric_id')]))}else dl(b.dataset.dl,k?PRED[k]:null);const o=b.innerHTML;b.textContent='Downloaded';setTimeout(()=>b.innerHTML=o,1400)}));
const menu=$('#dlpop');$('#dlbtn').addEventListener('click',e=>{e.stopPropagation();menu.classList.toggle('open')});document.addEventListener('click',e=>{if(!e.target.closest('.menu'))menu.classList.remove('open')});
/* ---------- drawer ---------- */
const dr=$('#kb'),sc=$('#scrim');let last=null;
function openKB(t){last=document.activeElement;dr.classList.add('open');sc.classList.add('open');dr.setAttribute('aria-hidden','false');menu.classList.remove('open');if(t){const b=dr.querySelector('.tabs button[data-t="'+t+'"]');if(b)b.click()}$('#kbx').focus()}
function closeKB(){dr.classList.remove('open');sc.classList.remove('open');dr.setAttribute('aria-hidden','true');if(last)last.focus()}
$$('[data-kb]').forEach(b=>b.addEventListener('click',()=>openKB(b.dataset.kb)));$('#kbx').addEventListener('click',closeKB);sc.addEventListener('click',closeKB);document.addEventListener('keydown',e=>{if(e.key==='Escape'){closeKB();menu.classList.remove('open')}});
/* ---------- explorer (kept) ---------- */
const dps=$$('.dp');dps.forEach((d,i)=>d.style.setProperty('--d',i));
const SK={Quantified:'q','Partly quantified':'p','Narrative evidence':'n','No DICV data':'x'};
function apply(){let n=0,wd=0;dps.forEach(d=>{const x=X[+d.dataset.i],ok=(!fs||SK[x.st]===fs)&&(!fm||x.m===fm)&&(!fn||x.nw)&&(ff===''||x.f.includes(+ff));d.classList.toggle('off',!ok);if(ok){n++;if(x.st!=='No DICV data')wd++}});$('#xn').textContent=n+' ESRS datapoints shown · '+wd+' with DICV data or evidence'+(fn?' · added by the new files':'')+(fm?' · scope filter on':'')+(ff!==''?' · feeding '+FK[+ff]:'')}
[['#xnw',v=>fn=v],['#xst',v=>fs=v],['#xmt',v=>fm=v],['#xfw',v=>ff=v]].forEach(([id,set])=>$$(id+' button').forEach(bt=>bt.addEventListener('click',()=>{$$(id+' button').forEach(b=>b.classList.toggle('on',b===bt));set(bt.dataset.k);apply()})));apply();
function detail(x){const rows=x.h.map(h=>'<tr><td>'+esc(h.s)+' <span class="pill">'+esc(h.fit)+'</span>'+(h.b?' <span class="pill">'+esc(h.b)+'</span>':'')+'</td>'+h.v.map(v=>'<td class="r">'+(v===''?'—':Number(v).toLocaleString('en-US',{maximumFractionDigits:0})+' '+esc(h.u))+'</td>').join('')+'</tr><tr><td colspan="6" style="font-size:12.5px">'+esc(h.note)+'</td></tr>').join('');
 $('#xd').innerHTML='<span class="tag">'+esc(x.id)+'</span> <span class="ov">'+esc(x.dr)+'</span><h4>'+esc(x.n)+'</h4><span class="pill" style="background:'+STC[x.st][0]+';border-color:'+STC[x.st][0]+';color:'+STC[x.st][1]+'">'+esc(x.st)+'</span> <span class="pill">'+esc(x.c)+'</span> <span class="pill">'+esc(x.t)+'</span>'+(x.nw?' <span class="pill" style="border-color:var(--or)">Added by the production, waste and water files</span>':'')+' <span class="pill" style="background:'+MC[x.m][0]+';border-color:'+MC[x.m][0]+';color:'+MC[x.m][1]+'">'+esc(x.mt)+'</span><p style="margin:8px 0 0;font-size:12.5px">'+esc(x.mb)+'</p>'+(rows?'<div class="tw"><table><thead><tr><th>DICV source</th>'+PER.map(p=>'<th class="r">'+p+'</th>').join('')+'</tr></thead><tbody>'+rows+'</tbody></table></div>':'<p style="margin:10px 0 0">Nothing in the DICV files reaches this datapoint.</p>')+'<div class="fw"><span class="ov" style="align-self:center">Feeds</span>'+(x.f.length?x.f.map(i=>'<span class="pill ft" data-tip="'+esc(FKD[i])+'">'+FK[i]+'</span>').join(''):'<span class="ov">No other framework</span>')+'</div>';$$('#xd [data-tip]').forEach(bindTip)}
dps.forEach(d=>{const x=X[+d.dataset.i];d.addEventListener('mousemove',e=>show(e,[x.id,x.n,x.st].concat(x.h.length&&x.h[0].v[1]!==''?[Number(x.h[0].v[1]).toLocaleString('en-US',{maximumFractionDigits:0})+' '+x.h[0].u+' · 2025']:[])));d.addEventListener('mouseleave',hide);d.addEventListener('click',()=>{dps.forEach(o=>o.classList.remove('sel'));d.classList.add('sel');detail(x)})});
function pin(id){const d=dps.find(o=>X[+o.dataset.i].id===id);if(d){d.click();$('#datapoints').scrollIntoView({behavior:'smooth'})}}
const pin0=dps.find(d=>X[+d.dataset.i].id==='E1-8_01');if(pin0){pin0.classList.add('sel');detail(X[+pin0.dataset.i])}
$$('.gap[data-id]').forEach(g=>g.addEventListener('click',()=>pin(g.dataset.id)));
/* ---------- frameworks ---------- */
$$('.fwall').forEach(b=>b.addEventListener('click',()=>{const d=b.closest('.fwd');d.classList.toggle('all');b.textContent=d.classList.contains('all')?'Only rows with DICV data':'Show all '+b.dataset.n}));
const fxr=$$('#fxt tbody tr');let fxk='';
function fxapply(){let n=0;fxr.forEach(tr=>{const ok=fxk===''||tr.dataset.m.split(',').includes(fxk);tr.hidden=!ok;if(ok)n++});$('#fxc').textContent=n+' of '+fxr.length+' DICV figures shown'+(fxk!==''?' · reaching '+FXL[+fxk]:'')}
$$('#fxf button').forEach(bt=>bt.addEventListener('click',()=>{$$('#fxf button').forEach(b=>b.classList.toggle('on',b===bt));fxk=bt.dataset.k;fxapply()}));fxapply();
$$('#fxt [data-c]').forEach(c=>{c.addEventListener('mouseenter',()=>$$('#fxt [data-c="'+c.dataset.c+'"]').forEach(x=>x.classList.add('hl')));c.addEventListener('mouseleave',()=>$$('#fxt .hl').forEach(x=>x.classList.remove('hl')))});
/* ---------- risks ---------- */
const rbs=$$('.rb'),PCOL={E:'#14405A',S:'#DF5900',G:'#8B8B8B'},PN={E:'Environmental',S:'Social',G:'Governance'};
$$('#rkf button').forEach(bt=>bt.addEventListener('click',()=>{$$('#rkf button').forEach(b=>b.classList.toggle('on',b===bt));rkp=bt.dataset.k;$$('[data-p]').forEach(e=>e.classList.toggle('off',rkp!==''&&e.dataset.p!==rkp))}));
function rdetail(r){const row=(k,v)=>v?'<tr><th scope="row">'+k+'</th><td>'+esc(v)+'</td></tr>':'';$('#rkd').innerHTML='<span class="tag" style="background:'+PCOL[r.p]+';color:'+(r.p==='G'?'#222':'#fff')+'">'+esc(r.id)+'</span> <span class="ov">'+PN[r.p]+' · '+esc(r.lv)+'</span><h4>'+esc(r.n)+'</h4><span class="pill" style="background:'+PCOL[r.p]+';border-color:'+PCOL[r.p]+';color:'+(r.p==='G'?'#222':'#fff')+'">Score '+esc(r.s)+' = likelihood '+esc(r.l)+' × impact '+esc(r.i)+' × certainty '+esc(r.c)+'</span> <span class="pill">'+esc(r.cat)+'</span> <span class="pill">'+esc(r.h)+'</span><table class="kv"><tbody>'+row('Money at stake',r.size)+row('Feeds',r.topic+' · '+r.iro+' · '+r.dr)+row('Datapoints',r.dps)+row('Also reaches',[r.gri,r.ifrs,r.fw].filter(Boolean).join(' · '))+row('DICV data needed',r.need)+row('Note',r.cm)+'</tbody></table>'}
rbs.forEach(b=>b.addEventListener('click',()=>{rbs.forEach(o=>o.classList.remove('sel'));b.classList.add('sel');rdetail(RD[+b.dataset.r])}));if(rbs.length){rbs[0].classList.add('sel');rdetail(RD[0])}
/* ---------- quality ---------- */
$$('#sevf button').forEach(bt=>bt.addEventListener('click',()=>{$$('#sevf button').forEach(b=>b.classList.toggle('on',b===bt));$$('.dq').forEach(d=>d.hidden=bt.dataset.sev&&d.dataset.sev!==bt.dataset.sev)}));
let dqo=false;$('#dqall').addEventListener('click',function(){dqo=!dqo;$$('.dq').forEach(d=>d.open=dqo);this.textContent=dqo?'Collapse all':'Expand all'});
/* ---------- reveal + scroll spy ---------- */
const links=$$('.nav a');
if('IntersectionObserver' in window){const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{threshold:.04});$$('.card,.kpi').forEach(s=>io.observe(s));
 const sp=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)links.forEach(a=>a.classList.toggle('on',a.getAttribute('href')==='#'+e.target.id))}),{rootMargin:'-30% 0px -60% 0px'});$$('main > [id]').forEach(s=>sp.observe(s))}else $$('.card,.kpi').forEach(s=>s.classList.add('in'));
setTimeout(()=>$$('.card,.kpi').forEach(s=>{if(s.getBoundingClientRect().top<innerHeight)s.classList.add('in')}),60);
(function(){const w=$('#famchart');if(!w)return;const D=JSON.parse(w.dataset.d),sw=$('#famsw');const on=new Set([0,1,7,8]);
function sync(){[...w.querySelectorAll('.fs')].forEach(g=>{g.style.display=on.has(+g.dataset.s)?'':'none'});[...sw.querySelectorAll('.pillb')].forEach(b=>{const o=on.has(+b.dataset.s);b.classList.toggle('on',o);b.setAttribute('aria-pressed',o)})}
[...sw.querySelectorAll('.pillb')].forEach(b=>{b.addEventListener('click',()=>{const k=+b.dataset.s;on.has(k)?on.delete(k):on.add(k);sync()});b.addEventListener('mouseenter',()=>{[...w.querySelectorAll('.fs')].forEach(g=>{g.style.opacity=g.dataset.s===b.dataset.s?1:.18})});b.addEventListener('mouseleave',()=>{[...w.querySelectorAll('.fs')].forEach(g=>{g.style.opacity=''})})});
$('#famall').addEventListener('click',()=>{D.s.forEach((_,i)=>on.add(i));sync()});$('#famnone').addEventListener('click',()=>{on.clear();sync()});
[...w.querySelectorAll('.fh')].forEach(r=>{r.addEventListener('mousemove',e=>{const i=+r.dataset.mi,l=[D.m[i]];D.s.forEach((s,k)=>{if(!on.has(k))return;const v=s.v[i];l.push(s.n+': '+(v===null?'no records':Number(v).toLocaleString('en-US',{maximumFractionDigits:0})+' '+s.u))});if(l.length===1)l.push('No line shown');show(e,l)});r.addEventListener('mouseleave',hide)});sync()})();

/* ---------- foldable sections ---------- */
(function(){const open=(c,o)=>{c.classList.toggle('shut',!o);const h=c.querySelector('.foldh');if(h)h.setAttribute('aria-expanded',o)};
document.querySelectorAll('.card.fold').forEach(c=>{const h=c.querySelector('.foldh');const t=()=>open(c,c.classList.contains('shut'));h.addEventListener('click',e=>{if(e.target.closest('.ca'))return;t()});h.addEventListener('keydown',e=>{if(e.target===h&&(e.key==='Enter'||e.key===' ')){e.preventDefault();t()}})});
const go=id=>{const c=id&&document.getElementById(id);if(c&&c.classList.contains('fold'))open(c,true)};
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>go(a.getAttribute('href').slice(1))));
addEventListener('hashchange',()=>go(location.hash.slice(1)));go(location.hash.slice(1))})();

(function(){const w=$('#bmwrap'),sw=$('#bmsw');if(!w)return;[...sw.querySelectorAll('.pillb')].forEach(b=>b.addEventListener('click',()=>{w.dataset.bm=b.dataset.m;[...sw.querySelectorAll('.pillb')].forEach(o=>o.classList.toggle('on',o===b))}))})();
})();

document.addEventListener('click', e => {
  const b = e.target.closest('[data-kf]'); if (!b) return;
  const w = b.closest('.kfw,.sfw'); if (!w) return;
  w.querySelectorAll('[data-kf]').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
  w.dataset.f = b.dataset.kf;
});

document.addEventListener('click', e => {
  const b = e.target.closest('.pillb[data-yr],.pillb[data-bd]'); if (!b) return;
  const tp = b.closest('.tp'); if (!tp) return;
  const key = b.dataset.yr ? 'yr' : 'bd';
  tp.dataset[key] = b.dataset[key];
  tp.querySelectorAll('[data-' + key + ']').forEach(x => { if (x.classList.contains('pillb')) { const on = x === b || x.dataset[key] === b.dataset[key]; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); } });
  tp.querySelectorAll('.yv').forEach(v => { v.style.display = ''; });
  tp.querySelectorAll('.panel').forEach(f => { if (f.dataset.pin !== undefined && window.dashClearPin) window.dashClearPin(f); });
});

// status map: open the tab that holds the metric and scroll to its card
document.addEventListener('click', e => {
  const t = e.target.closest('a.tm[data-go]'); if (!t) return;
  e.preventDefault();
  const w = document.querySelector('#sow .sfw'); if (!w) return;
  w.dataset.f = t.dataset.go; w.querySelectorAll('[data-kf]').forEach(x => { const on = x.dataset.kf === t.dataset.go; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  const c = document.querySelector(t.getAttribute('href')); if (!c) return;
  c.scrollIntoView({ behavior: 'smooth', block: 'center' }); c.classList.add('flash'); setTimeout(() => c.classList.remove('flash'), 1600);
});

(function(){document.addEventListener('click',function(e){const b=e.target.closest('.pillb[data-mt]');if(!b)return;const w=b.closest('.mtw');if(!w)return;w.dataset.mt=b.dataset.mt;w.querySelectorAll('.pillb[data-mt]').forEach(o=>{const on=o===b;o.classList.toggle('on',on);o.setAttribute('aria-pressed',on?'true':'false')})})})();

/* info icons: hover shows the text; a click keeps it open until the icon is clicked again */
(function(){
  const pops = new Map(); const tipEl = document.getElementById('tip'); const hide = () => { if (tipEl) tipEl.style.display = 'none'; };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  function place(i, pop){ const r = i.getBoundingClientRect(); pop.style.left = '0px'; pop.style.top = '0px'; const w = pop.offsetWidth; let x = r.left + scrollX - 8; if (x + w > scrollX + innerWidth - 12) x = scrollX + innerWidth - w - 12; if (x < 8) x = 8; pop.style.left = x + 'px'; pop.style.top = (r.bottom + scrollY + 8) + 'px'; }
  function close(i){ const p = pops.get(i); if (p) { p.remove(); pops.delete(i); } i.classList.remove('pin'); i.setAttribute('aria-expanded', 'false'); }
  document.addEventListener('click', e => {
    const i = e.target.closest('.info'); if (!i || !i.dataset.tip) return;
    e.preventDefault(); e.stopPropagation();
    if (pops.has(i)) { close(i); return; }
    hide(); const parts = i.dataset.tip.split('|'); const pop = document.createElement('div'); pop.className = 'ipop'; pop.setAttribute('role', 'note');
    pop.innerHTML = '<b>' + esc(parts[0]) + '</b>' + parts.slice(1).map(t => '<p>' + esc(t) + '</p>').join('') + '<span class="ipx">Click the i again to close</span>';
    document.body.appendChild(pop); i.classList.add('pin'); i.setAttribute('aria-expanded', 'true'); pops.set(i, pop); place(i, pop);
  }, true);
  document.addEventListener('keydown', e => { const i = e.target.closest && e.target.closest('.info'); if (i && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); i.click(); } });
  addEventListener('resize', () => pops.forEach((p, i) => place(i, p)));
})();

/* jump: a tile or bullet that opens the figure it talks about */
(function(){
  function openAll(el){ for (let n = el; n && n !== document.body; n = n.parentElement) { if (n.tagName === 'DETAILS') n.open = true; if (n.classList && n.classList.contains('fold') && n.classList.contains('shut')) { n.classList.remove('shut'); const h = n.querySelector('.foldh'); if (h) h.setAttribute('aria-expanded', 'true'); } } }
  function flash(c){ c.scrollIntoView({ behavior: 'smooth', block: 'center' }); c.classList.add('flash'); setTimeout(() => c.classList.remove('flash'), 1600); }
  function sowTab(c){ const sp = c.closest('.sp'); const w = c.closest('.sfw'); if (!sp || !w) return; w.dataset.f = sp.dataset.s; w.querySelectorAll('[data-kf]').forEach(x => { const on = x.dataset.kf === sp.dataset.s; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); }); }
  function go(v){
    let c = null;
    if (v.startsWith('kpi:')) { c = document.getElementById('kc-' + v.slice(4)); if (c) { openAll(c); sowTab(c); } }
    else if (v.startsWith('sow:')) { c = document.getElementById('sowm-' + v.slice(4)); if (c) { openAll(c); sowTab(c); } }
    else if (v.startsWith('mt:')) { const t = document.querySelector('.tabs[data-for=mt]'); if (t) { openAll(t); const b = t.querySelector('button[data-t="' + v.slice(3) + '"]'); if (b) b.click(); c = t; } }
    else if (v.startsWith('#')) { c = document.getElementById(v.slice(1)); if (c) openAll(c); }
    if (c) setTimeout(() => flash(c), 60);
  }
  document.addEventListener('click', e => { const j = e.target.closest('[data-jump]'); if (!j || e.target.closest('.info')) return; e.preventDefault(); go(j.dataset.jump); });
  document.addEventListener('keydown', e => { const j = e.target.closest && e.target.closest('[data-jump]'); if (j && !e.target.closest('.info') && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); go(j.dataset.jump); } });
})();

/* industry average toggle on the metric cards */
document.addEventListener('click', e => { const b = e.target.closest('.pillb[data-bmt]'); if (!b) return; document.body.dataset.bm = b.dataset.bmt; document.querySelectorAll('.pillb[data-bmt]').forEach(o => { const on = o.dataset.bmt === b.dataset.bmt; o.classList.toggle('on', on); o.setAttribute('aria-pressed', on ? 'true' : 'false'); }); });

/* ---------- top navigation: scroll to the section without changing the page address (links with a # break inside an embedded preview) ---------- */
(function(){const bar=document.querySelector('header.bar');
document.querySelectorAll('.nav a[data-nav]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();const t=document.getElementById(a.dataset.nav);if(!t)return;
 if(t.classList.contains('fold')&&t.classList.contains('shut')){const h=t.querySelector('.foldh');if(h)h.click()}
 const y=t.getBoundingClientRect().top+window.scrollY-(bar?bar.offsetHeight:0)-12;window.scrollTo({top:Math.max(0,y),behavior:'smooth'})}))})();
