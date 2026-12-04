// fan-out: reach filter and column highlight
const FXL=__FXL__,fxr=$$('#fxt tbody tr');let fxk='';
function fxapply(){let n=0;fxr.forEach(tr=>{const ok=fxk===''||tr.dataset.m.split(',').includes(fxk);tr.hidden=!ok;if(ok)n++});$('#fxc').textContent=n+' OF '+fxr.length+' DICV FIGURES SHOWN'+(fxk!==''?' · REACHING '+FXL[+fxk]:'')}
$$('#fxf button').forEach(bt=>bt.addEventListener('click',()=>{$$('#fxf button').forEach(b=>b.classList.toggle('on',b===bt));fxk=bt.dataset.k;fxapply()}));fxapply();
$$('#fxt [data-c]').forEach(c=>{c.addEventListener('mouseenter',()=>$$('#fxt [data-c="'+c.dataset.c+'"]').forEach(x=>x.classList.add('hl')));c.addEventListener('mouseleave',()=>$$('#fxt .hl').forEach(x=>x.classList.remove('hl')))});
// risks: pillar filter and click-through
const RD=__RD__,rbs=$$('.rb'),PCOL={E:'#2EB28F',S:'#9B8AD8',G:'#4DA9C9'},PN={E:'ENVIRONMENTAL',S:'SOCIAL',G:'GOVERNANCE'};let rkp='';
$$('#rkf button').forEach(bt=>bt.addEventListener('click',()=>{$$('#rkf button').forEach(b=>b.classList.toggle('on',b===bt));rkp=bt.dataset.k;$$('[data-p]').forEach(e=>e.classList.toggle('off',rkp!==''&&e.dataset.p!==rkp))}));
function rdetail(r){const row=(k,v)=>v?'<tr><th scope="row">'+k+'</th><td>'+esc(v)+'</td></tr>':'';$('#rkd').innerHTML='<span class="tag" style="background:'+PCOL[r.p]+';color:#222">'+esc(r.id)+'</span> <span class="lbl">'+PN[r.p]+' · '+esc(r.lv)+'</span><h4>'+esc(r.n)+'</h4><span class="pill" style="background:'+PCOL[r.p]+';border-color:'+PCOL[r.p]+'">SCORE '+esc(r.s)+' = LIKELIHOOD '+esc(r.l)+' × IMPACT '+esc(r.i)+' × CERTAINTY '+esc(String(r.c).toUpperCase())+'</span> <span class="pill">'+esc(String(r.cat).toUpperCase())+'</span> <span class="pill">'+esc(String(r.h).toUpperCase())+'</span><table class="kv"><tbody>'+row('Money at stake',r.size)+row('Feeds',r.topic+' · '+r.iro+' · '+r.dr)+row('Datapoints',r.dps)+row('Also reaches',[r.gri,r.ifrs,r.fw].filter(Boolean).join(' · '))+row('DICV data needed',r.need)+row('Note',r.cm)+'</tbody></table>'}
rbs.forEach(b=>b.addEventListener('click',()=>{rbs.forEach(o=>o.classList.remove('sel'));b.classList.add('sel');rdetail(RD[+b.dataset.r])}));
if(rbs.length){rbs[0].classList.add('sel');rdetail(RD[0])}
