// 40초 장면: 사람 → 움직임 → 문제 → AI가 다시 그린다 → 전과 후 → 시민 의견
(function(){
const D=window.D,C=window.C,S=C.S,NS=C.NS,ST=D.stats,POPD=window.POP||[];
const $=id=>document.getElementById(id);
const LON0=127.12,LAT0=35.83,TILT=.64;
const NIGHT='#0c1430',AMBER='#ffb627',EMBER='#ff4b2b',JADE='#2fe6b8',PAPER='#f5f0e6';
const X=lon=>(lon-LON0)*C.M_LON,Y=lat=>-(lat-LAT0)*C.M_LAT;
const SX=new Float32Array(NS),SY=new Float32Array(NS);for(let i=0;i<NS;i++){SX[i]=X(S[i][2]);SY[i]=Y(S[i][1])}
const ease=t=>t<0?0:t>1?1:t*t*(3-2*t),clamp=(t,a,b)=>Math.max(a,Math.min(b,t)),seg=(p,a,b)=>clamp((p-a)/(b-a),0,1);
// 경로를 Path2D로 미리 만든다(미터 좌표)
function pathOf(stops){const p=new Path2D();for(let i=1;i<stops.length;i++){const k=stops[i-1]+','+stops[i],g=C.EG[k];if(g){p.moveTo(X(g[0]),Y(g[1]));for(let j=2;j<g.length;j+=2)p.lineTo(X(g[j]),Y(g[j+1]))}else{p.moveTo(SX[stops[i-1]],SY[stops[i-1]]);p.lineTo(SX[stops[i]],SY[stops[i]])}}return p}
const NG=D.groups.length,last=D.gens[D.gens.length-1].mode;
const curPath=Array.from({length:NG},()=>new Path2D()),newPath=Array.from({length:NG},()=>new Path2D());
D.opts.forEach(o=>{const p=pathOf(o.s);if(o.m===0)curPath[o.g].addPath(p);if(+last[o.g]===o.m||(+last[o.g]===1&&!D.groups[o.g].canT&&o.m===0))newPath[o.g].addPath(p)});
const isNewG=new Uint8Array(NG).fill(1);D.opts.forEach(o=>{if(o.m===0)isNewG[o.g]=0});
const removed=[],trimmed=[],kept=[];for(let g=0;g<NG;g++){if(isNewG[g])continue;(last[g]==='2'?removed:last[g]==='1'&&D.groups[g].canT?trimmed:kept).push(g)}
const basePath=new Path2D();curPath.forEach(p=>basePath.addPath(p));
const order=[...Array(NG).keys()].sort((a,b)=>(a*7919)%NG-(b*7919)%NG);
// 이유 문구: 대기가 전체 평균보다 짧은 동은 인구밀도만 앞세운다
const WHY=r=>{const d=(r.dongs||[])[0];if(!d)return String(r.reason||'').split('. ')[0];const den=Math.round(d.density).toLocaleString('ko-KR');return d.wait>ST.cur.wait?d.n+': 1km²에 '+den+'명, 지금 평균 대기 '+d.wait.toFixed(1)+'분':d.n+': 1km²에 '+den+'명 동네를 한 번에 연결'};
// 새로 그은 노선(계산 결과가 있으면 쓴다): [{no, s:[정류장], why}]
const NEW=(D.newRoutes||[]).filter(r=>r&&Array.isArray(r.optIdx)&&last[r.g]==='3').map(r=>{const p=new Path2D();r.optIdx.forEach(i=>{if(D.opts[i])p.addPath(pathOf(D.opts[i].s))});const d=(r.dongs||[])[0];
  return {no:String(r.no||'신설'),why:WHY(r),path:p,mid:D.opts[r.optIdx[0]]?D.opts[r.optIdx[0]].s[Math.floor(D.opts[r.optIdx[0]].s.length/2)]:-1}});
const CASES=(D.feedbackCases||[]).slice(0,2);
const CASE0=CASES.find(c=>c.kind==='reroute'&&Array.isArray(c.beforeOptIdx)&&Array.isArray(c.optIdx));const casePath=ix=>{const p=new Path2D();ix.forEach(i=>{if(D.opts[i])p.addPath(pathOf(D.opts[i].s))});return p};const CB=CASE0?casePath(CASE0.beforeOptIdx):null,CA=CASE0?casePath(CASE0.optIdx):null;
// 폐지 이유: BRT 축과 겹치는 정류장 비율
const brtShare=g=>{let n=0,k=0;D.opts.forEach(o=>{if(o.g===g&&o.m===0)o.s.forEach(s=>{n++;if(C.BRT.has(s))k++})});return n?k/n:0};
const reasons=removed.map(g=>({g,sh:brtShare(g)})).sort((a,b)=>b.sh-a.sh).slice(0,3).map(x=>({cls:'x',b:D.groups[x.g].no+'번 폐지',t:'정류장의 '+Math.round(x.sh*100)+'%가 BRT 축과 중복'}))
  .concat(trimmed.slice(0,1).map(g=>({cls:'',b:D.groups[g].no+'번 단축',t:'BRT 정거장까지만 운행, 이후 환승'})))
  .concat(NEW.slice(0,3).map(r=>({cls:'n',b:r.no,t:r.why||'버스가 부족한 동네 연결'})));
if(NEW.length>1)reasons.splice(1,2);
// 행정동: 밀도, 중심, 평균 대기
const W=C.waits(C.cur);
const inRing=(g,x,y)=>{let c=false;for(let i=0,j=g.length-2;i<g.length;j=i,i+=2)if((g[i+1]>y)!==(g[j+1]>y)&&x<(g[j]-g[i])*(y-g[i+1])/(g[j+1]-g[i+1])+g[i])c=!c;return c};
const DONG=POPD.map(d=>{const m=d.r.map(r=>{const g=new Float32Array(r.length);for(let i=0;i<r.length;i+=2){g[i]=X(r[i]);g[i+1]=Y(r[i+1])}return g});let big=m[0];m.forEach(g=>{if(g.length>big.length)big=g});
  let cx=0,cy=0;for(let i=0;i<big.length;i+=2){cx+=big[i];cy+=big[i+1]}cx/=big.length/2;cy/=big.length/2;let s=0,n=0;for(let i=0;i<NS;i++)if(W[i]!==Infinity&&m.some(g=>inRing(g,SX[i],SY[i]))){s+=W[i];n++}
  return {n:d.n,den:d.p/d.a,m,cx,cy,w:n?s/n:NaN}}).sort((a,b)=>a.cy-b.cy);
const maxDen=Math.max(1,...DONG.map(d=>d.den));
const hot=DONG.filter(d=>d.den>=8000&&isFinite(d.w)).sort((a,b)=>b.w-a.w).slice(0,3),dense=DONG.slice().sort((a,b)=>b.den-a.den).slice(0,3);
// 추정 이동: 이용 비중이 큰 정류장 묶음 사이의 중력모형 상위 쌍
const zones=new Map();for(let i=0;i<NS;i++){const z=S[i][4],e=zones.get(z);if(!e||S[e][3]<S[i][3])zones.set(z,i)}
const top=[...zones.values()].sort((a,b)=>S[b][3]-S[a][3]).slice(0,60),FLOW=[];
for(let a=0;a<top.length;a++)for(let b=a+1;b<top.length;b++){const i=top[a],j=top[b],d=Math.hypot(SX[i]-SX[j],SY[i]-SY[j])/1000;if(d<1)continue;FLOW.push({i,j,v:S[i][3]*S[j][3]*Math.exp(-d/3)})}
FLOW.length=0;const HUB=(()=>{const m=new Map();S.forEach((st,i)=>{const w=st[3]||0;if(!w)return;const k=Math.round(SX[i]/1700)+','+Math.round(SY[i]/1700);const c=m.get(k)||m.set(k,{x:0,y:0,w:0}).get(k);c.x+=SX[i]*w;c.y+=SY[i]*w;c.w+=w});return [...m.values()].map(c=>({x:c.x/c.w,y:c.y/c.w,w:c.w})).sort((a,b)=>b.w-a.w).slice(0,14)})();
for(let a=0;a<HUB.length;a++)for(let b=a+1;b<HUB.length;b++){const d=Math.hypot(HUB[a].x-HUB[b].x,HUB[a].y-HUB[b].y)/1000;FLOW.push({a:HUB[a],b:HUB[b],v:HUB[a].w*HUB[b].w*Math.exp(-d/3)})}
const hmax=HUB.length?HUB[0].w:1;FLOW.length=0;HUB.forEach((h,n)=>{if(!n)return;let best=null;for(let m=0;m<n;m++){const d=Math.hypot(h.x-HUB[m].x,h.y-HUB[m].y)/1000,v=h.w*HUB[m].w*Math.exp(-d/3);if(!best||v>best.v)best={a:HUB[m],b:h,v}}FLOW.push(best)});FLOW.sort((a,b)=>b.v-a.v);const fmax=FLOW.length?FLOW[0].v:1;FLOW.forEach((f,k)=>{f.w=Math.sqrt(f.v/fmax);f.ph=(k*0.618)%1});
let maxOv=0;for(const s of C.overlap(C.cur).values())if(s.size>maxOv)maxOv=s.size;

const SC=[{k:'사람',t:6},{k:'움직임',t:6},{k:'문제',t:8},{k:'AI',t:10},{k:'달라지는 점',t:7},{k:'시민',t:6}];
let acc=0;SC.forEach(s=>{s.a=acc;acc+=s.t});const TOTAL=acc;
const CAP=[['사람이 사는 곳','행정동 인구밀도. 기둥이 높을수록 1km²당 인구가 많은 동네.'],['사람이 움직이는 길','정류장 이용량으로 추정한 이동. 실제 이동 자료는 비공개.'],
 ['같은 길에 몰린 버스','노선 116개 중 최대 '+maxOv+'개가 한 구간에 중복. 인구는 많은데 대기가 긴 동네 발생.'],
 ['AI가 다시 그린 노선','기린대로·백제대로 BRT 신설, 겹치는 노선 '+removed.length+'개 정리, 남는 버스는 배차 강화.'+(NEW.length?' 새 노선 '+NEW.length+'개 신설.':'')],
 ['동네별 달라지는 시간','주황 선은 새 노선. 초록이 진할수록 평균 이동시간 감소 폭이 큰 동네(추정).'],['시민이 고치는 노선','지도에 남긴 의견은 다음 개편 계산의 근거.']];
const el=$('story'),cv=$('st-cv'),ctx=cv.getContext('2d');let Wd=1,Ht=1,k=1,ox=0,oy=0,dpr=1;
function size(){const r=el.getBoundingClientRect();dpr=window.devicePixelRatio||1;Wd=r.width;Ht=r.height;cv.width=Wd*dpr;cv.height=Ht*dpr;
  let a=1e9,b=1e9,c=-1e9,d=-1e9;D.trunks.forEach(t=>t.s.forEach(i=>{a=Math.min(a,SX[i]);c=Math.max(c,SX[i]);b=Math.min(b,SY[i]);d=Math.max(d,SY[i])}));a-=3000;c+=3000;b-=2200;d+=2200;
  k=Math.min(Wd/(c-a),(Ht-170)/((d-b)*TILT));ox=Wd/2-(a+c)/2*k;oy=(Ht-60)/2-(b+d)/2*k*TILT+20}
const px=(x,y)=>[ox+x*k,oy+y*k*TILT];
const world=()=>ctx.setTransform(dpr*k,0,0,dpr*k*TILT,dpr*ox,dpr*oy),screen=()=>ctx.setTransform(dpr,0,0,dpr,0,0);
function strokeP(p,color,w,alpha,comp){ctx.globalCompositeOperation=comp||'source-over';ctx.globalAlpha=alpha;ctx.strokeStyle=color;ctx.lineWidth=w/k;ctx.lineJoin='round';ctx.lineCap='round';ctx.stroke(p);ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over'}
function label(t,x,y,size,color,align){ctx.font=(size||14)+'px "Gowun Dodum",sans-serif';ctx.textAlign=align||'center';ctx.textBaseline='middle';ctx.lineJoin='round';ctx.save();ctx.shadowColor='rgba(0,0,0,.9)';ctx.shadowBlur=10;ctx.shadowOffsetY=2;ctx.lineWidth=6;ctx.strokeStyle='#050916';ctx.strokeText(t,x,y);ctx.restore();ctx.fillStyle=color||PAPER;ctx.fillText(t,x,y)}
function ground(dim,flat){screen();const g=ctx.createLinearGradient(0,0,0,Ht);g.addColorStop(0,'#0c1430');g.addColorStop(1,'#17204a');ctx.fillStyle=g;ctx.fillRect(0,0,Wd,Ht);world();
  for(const d of DONG){ctx.beginPath();for(const r of d.m){ctx.moveTo(r[0],r[1]);for(let i=2;i<r.length;i+=2)ctx.lineTo(r[i],r[i+1]);ctx.closePath()}ctx.fillStyle='rgba(255,182,39,'+(flat||0.06)*dim+')';ctx.fill();ctx.strokeStyle='rgba(170,176,207,.16)';ctx.lineWidth=1/k;ctx.stroke()}
  strokeP(basePath,'#8f9bd6',1,.13)}
function columns(p){screen();DONG.forEach((d,n)=>{const h=p>=1?d.den/maxDen*Math.min(150,Ht*.2):d.den/maxDen*Math.min(150,Ht*.2)*ease(seg(p,n/DONG.length*.5,n/DONG.length*.5+.4));if(h<1)return;
  const ring=o=>{ctx.beginPath();for(const r of d.m){for(let i=0;i<r.length;i+=2){const q=px(r[i],r[i+1]);i?ctx.lineTo(q[0],q[1]-o):ctx.moveTo(q[0],q[1]-o)}ctx.closePath()}};
  const q=d.den/maxDen,mix=(a,b)=>Math.round(a+(b-a)*q),top='rgb('+mix(96,255)+','+mix(84,150)+','+mix(74,0)+')',side='rgb('+mix(52,140)+','+mix(48,66)+','+mix(52,0)+')';ctx.fillStyle=side;for(let o=0;o<h;o+=2){ring(o);ctx.fill()}ring(h);ctx.fillStyle=top;ctx.fill();ctx.strokeStyle='rgba(12,20,48,.5)';ctx.lineWidth=1;ctx.stroke()});
  if(p>.55)dense.forEach(d=>{const q=px(d.cx,d.cy),h=d.den/maxDen*Math.min(150,Ht*.2);ctx.globalAlpha=ease(seg(p,.55,.75));label(d.n+' '+Math.round(d.den).toLocaleString('ko-KR')+'명',q[0],q[1]-h-14,15);ctx.globalAlpha=1})}
function flows(p,t){screen();const a=ease(seg(p,0,.2));ctx.lineCap='round';
  FLOW.forEach((f,n)=>{const A=px(f.b.x,f.b.y),C0=px(f.a.x,f.a.y),L=Math.hypot(A[0]-C0[0],A[1]-C0[1]);if(L<40)return;
    const w=2+26*Math.pow(f.w,1.5),hd=Math.max(6,w*.96),ux=(C0[0]-A[0])/L,uy=(C0[1]-A[1])/L,gap=10,B=[C0[0]-ux*(gap+hd),C0[1]-uy*(gap+hd)];
    const mx=(A[0]+B[0])/2-uy*L*.1,my=(A[1]+B[1])/2+ux*L*.1,grow=ease(seg(p,.05+n*.035,.4+n*.035));if(grow<=0)return;
    const q=u=>{const v=1-u;return [v*v*A[0]+2*v*u*mx+u*u*B[0],v*v*A[1]+2*v*u*my+u*u*B[1]]},E=q(grow),E0=q(Math.max(0,grow-.05)),ang=grow>=1?Math.atan2(C0[1]-E[1],C0[0]-E[0]):Math.atan2(E[1]-E0[1],E[0]-E0[0]);
    ctx.globalAlpha=(.6+.35*f.w)*a;ctx.fillStyle=PAPER;
    const N=28;ctx.beginPath();const Ls=[],Rs=[];for(let s2=0;s2<=N;s2++){const u=grow*s2/N,P0=q(u),P1=q(Math.min(1,u+.01)),d=Math.hypot(P1[0]-P0[0],P1[1]-P0[1])||1,nx=-(P1[1]-P0[1])/d,ny=(P1[0]-P0[0])/d,h=w*(.12+.38*s2/N);Ls.push([P0[0]+nx*h,P0[1]+ny*h]);Rs.push([P0[0]-nx*h,P0[1]-ny*h])}
    ctx.moveTo(Ls[0][0],Ls[0][1]);Ls.forEach(P=>ctx.lineTo(P[0],P[1]));Rs.reverse().forEach(P=>ctx.lineTo(P[0],P[1]));ctx.closePath();ctx.fill();
    ctx.beginPath();ctx.moveTo(E[0]+Math.cos(ang)*hd,E[1]+Math.sin(ang)*hd);ctx.lineTo(E[0]+Math.cos(ang+1.95)*hd*.8,E[1]+Math.sin(ang+1.95)*hd*.8);ctx.lineTo(E[0]+Math.cos(ang-1.95)*hd*.8,E[1]+Math.sin(ang-1.95)*hd*.8);ctx.closePath();ctx.fill();ctx.globalAlpha=1})}
const HB=[new Path2D(),new Path2D(),new Path2D(),new Path2D()];(()=>{const m=new Map();D.opts.forEach(o=>{if(o.m!==0)return;for(let i=1;i<o.s.length;i++){const k=o.s[i-1]+','+o.s[i];(m.get(k)||m.set(k,new Set()).get(k)).add(o.g)}});m.forEach((v,k)=>{const n=v.size,b=n>=11?3:n>=6?2:n>=3?1:0;HB[b].addPath(pathOf(k.split(',').map(Number)))})})();
const HC=['#aeb3c2','#e3a596','#f2674a','#ff2a12'],HWd=[1.1,2,3.4,5.2];
function heatNet(p,alpha){world();strokeP(HB[0],HC[0],HWd[0],.55*alpha*ease(seg(p,0,.2)));for(let b=1;b<4;b++){const a=ease(seg(p,.12+b*.14,.3+b*.14));strokeP(HB[b],HC[0],HWd[0],.55*alpha*ease(seg(p,0,.2))*(1-a));if(a>0){if(b===3)strokeP(HB[b],HC[3],12,.18*alpha*a,'lighter');strokeP(HB[b],HC[b],HWd[b],alpha*a)}}}
function curNet(n,alpha){heatNet(n/NG,alpha)}
function newNet(alpha){world();kept.forEach(g=>strokeP(newPath[g],'#7fd9ff',1.3,.3*alpha,'lighter'));trimmed.forEach(g=>strokeP(newPath[g],JADE,2,.8*alpha));NEW.forEach(r=>{strokeP(r.path,AMBER,8,.2*alpha,'lighter');strokeP(r.path,AMBER,3,alpha)});brt(1,alpha);screen();ctx.globalAlpha=alpha;NEW.forEach(r=>{if(r.mid>=0){const q=px(SX[r.mid],SY[r.mid]);label(r.no,q[0],q[1]-12,15,'#ffe2a0')}});ctx.globalAlpha=1}
const TR=D.trunks.map(t=>({t,keys:t.s.slice(1).map((s,i)=>pathOf([t.s[i],s]))}));
function brt(p,alpha){world();TR.forEach(o=>{const n=Math.ceil(o.keys.length*p);for(let i=0;i<n;i++){strokeP(o.keys[i],JADE,9,.22*alpha,'lighter');strokeP(o.keys[i],'#eafff9',3.4,alpha)}});
  screen();ctx.globalAlpha=alpha;TR.forEach(o=>{const n=Math.ceil(o.t.s.length*p);for(let i=0;i<n;i++){const q=px(SX[o.t.s[i]],SY[o.t.s[i]]);ctx.beginPath();ctx.arc(q[0],q[1],3.2,0,6.2832);ctx.fillStyle=NIGHT;ctx.fill();ctx.strokeStyle=JADE;ctx.lineWidth=1.6;ctx.stroke()}});
  if(p>=1)[0,2].forEach(i=>{const t=D.trunks[i];if(!t)return;const m=t.s[Math.floor(t.s.length*(i?.3:.2))],q=px(SX[m],SY[m]);label(t.no,q[0]+(i?64:-64),q[1],16,'#eafff9')});ctx.globalAlpha=1}
function blink(p,t){screen();hot.forEach((d,n)=>{const a=ease(seg(p,.55+n*.08,.7+n*.08));if(a<=0)return;const q=px(d.cx,d.cy),r=14+10*(.5+.5*Math.sin(t*5+n));ctx.beginPath();ctx.arc(q[0],q[1],r,0,6.2832);ctx.strokeStyle=PAPER;ctx.globalAlpha=a;ctx.lineWidth=2.5;ctx.stroke();
  label(d.n+' 평균 대기 '+d.w.toFixed(1)+'분',q[0],q[1]-r-14,15);ctx.globalAlpha=1})}
let split=.5,drag=false;
const DG=new Map((D.dongs||[]).filter(d=>isFinite(d.time)&&isFinite(d.timeNew)).map(d=>[d.n,d.time-d.timeNew]));
const gainOf=d=>{if(DG.has(d.n))return DG.get(d.n);const m=d.n.match(/^(.+?)1·2·3동$/);if(m){const v=['1동','2동','3동'].map(x=>DG.get(m[1]+x)).filter(x=>x!=null);if(v.length)return v.reduce((a,b)=>a+b,0)/v.length}return null};
const GAIN=DONG.map(d=>({d,g:gainOf(d)})).filter(x=>x.g!=null),gmax=Math.max(1,...GAIN.map(x=>x.g)),GTOP=GAIN.slice().sort((a,b)=>b.g-a.g).slice(0,6),GBAD=GAIN.filter(x=>x.g<-1).sort((a,b)=>a.g-b.g).slice(0,2);
function gainView(p){world();const a=ease(seg(p,0,.35));for(const x of GAIN){if(x.g<=0.2)continue;ctx.beginPath();for(const r of x.d.m){ctx.moveTo(r[0],r[1]);for(let i=2;i<r.length;i+=2)ctx.lineTo(r[i],r[i+1]);ctx.closePath()}ctx.fillStyle='rgba(47,230,184,'+(.1+.75*Math.min(1,x.g/gmax))*a+')';ctx.fill();ctx.strokeStyle='rgba(12,20,48,.6)';ctx.lineWidth=1/k;ctx.stroke()}
  kept.forEach(g=>strokeP(newPath[g],NIGHT,1,.28*a));TR.forEach(o=>o.keys.forEach(kk=>strokeP(kk,NIGHT,8,.9*a)));brt(1,a);
  NEW.forEach((r,n)=>{const h=ease(seg(p,.2+n*.08,.6+n*.08));world();strokeP(r.path,NIGHT,7.5,.9*a);strokeP(r.path,'#ffe7b0',4,a*(1-h));strokeP(r.path,'#ff8a00',4+1.5*h,a*h);});world();
  screen();GTOP.forEach((x,n)=>{const b=ease(seg(p,.3+n*.07,.5+n*.07));if(b<=0)return;const q=px(x.d.cx,x.d.cy);if(q[1]>Ht*.52)return;ctx.globalAlpha=b;label(x.d.n,q[0],q[1]-13,14);ctx.font='22px "Black Han Sans",sans-serif';ctx.lineWidth=5;ctx.strokeStyle=NIGHT;ctx.strokeText('−'+x.g.toFixed(1)+'분',q[0],q[1]+9);ctx.fillStyle=PAPER;ctx.fillText('−'+x.g.toFixed(1)+'분',q[0],q[1]+9);ctx.globalAlpha=1});
  GBAD.forEach(x=>{const b=ease(seg(p,.7,.9));if(b<=0)return;const q=px(x.d.cx,x.d.cy);ctx.globalAlpha=b;label(x.d.n+' +'+(-x.g).toFixed(1)+'분',q[0],q[1],14,'#ffb9a8');ctx.globalAlpha=1})}
function splitView(sp){const x=Wd*sp;ctx.save();screen();ctx.beginPath();ctx.rect(0,0,x,Ht);ctx.clip();curNet(NG,1);ctx.restore();ctx.save();screen();ctx.beginPath();ctx.rect(x,0,Wd-x,Ht);ctx.clip();newNet(1);ctx.restore();
  screen();ctx.fillStyle=PAPER;ctx.fillRect(x-1.5,56,3,Ht-150);ctx.beginPath();ctx.arc(x,Ht*.5,16,0,6.2832);ctx.fill();ctx.fillStyle=NIGHT;ctx.font='16px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText('⇆',x,Ht*.5+1);
  const tg=$('st-tags').children;if(tg.length){tg[0].style.left=Math.max(40,x/2)+'px';tg[1].style.left=Math.min(Wd-50,(x+Wd)/2)+'px'}}
function pins(p){const ops=(window.__app&&window.__app.getOps?window.__app.getOps():[]).filter(o=>isFinite(o.lat)&&isFinite(o.lon)).slice(0,12);screen();
  ops.forEach((o,n)=>{const a=ease(seg(p,n*.07,n*.07+.2));if(a<=0)return;const q=px(X(o.lon),Y(o.lat)),y=q[1]-(1-a)*120;ctx.globalAlpha=a;ctx.beginPath();ctx.moveTo(q[0],y);ctx.lineTo(q[0]-8,y-18);ctx.arc(q[0],y-22,9,Math.PI*.85,Math.PI*.15);ctx.closePath();ctx.fillStyle='#ff7fb0';ctx.fill();ctx.strokeStyle=NIGHT;ctx.lineWidth=2;ctx.stroke();
    if(n<3&&a>=1)label(o.name+': '+o.type,q[0],y-44,14);ctx.globalAlpha=1});return ops.length}
// 화면 글자
let scene=-1;
function setScene(i){if(i===scene)return;scene=i;$('st-title').textContent=CAP[i][0];$('st-sub').textContent=CAP[i][1];[...$('st-rail').querySelectorAll('button')].forEach((b,n)=>b.classList.toggle('on',n<=i));
  const side=$('st-side');side.textContent='';side.classList.remove('log');const st=$('st-stats');st.textContent='';const tg=$('st-tags');tg.textContent='';
  if(i>=4){const c=ST.cur,n=ST.new,add=(kk,a,b,u)=>{const d=document.createElement('div'),v=document.createElement('div');v.className='v';const x=document.createElement('i');x.textContent=a;const y=document.createElement('u');y.textContent=b;v.append(x,' → ',y,u);const l=document.createElement('div');l.className='k';l.textContent=kk;d.append(v,l);st.appendChild(d)};
    add('평균 이동시간(추정)',c.time.toFixed(1),n.time.toFixed(1),'분');add('평균 대기(추정)',c.wait.toFixed(1),n.wait.toFixed(1),'분');add('노선 수',c.nroute,n.nroute,'개 + BRT 2');
    }
  if(i===5)CASES.forEach(c=>{const d=document.createElement('div'),b=document.createElement('b');d.className='n';b.textContent='예시 의견';d.append(b,String(c.opinion||c.title||'').slice(0,90));if(c.note||c.title){const e=document.createElement('div');e.style.cssText='background:none;border:0;padding:4px 0 0;color:#2fe6b8';e.textContent='반영하면: '+String(c.note||c.title).slice(0,110);d.appendChild(e)}side.appendChild(d)})}
function sideReasons(p){const side=$('st-side'),N=reasons.length,life=3/SC[3].t;side.classList.add('log');
  for(let k=0;k<N;k++){const pk=.12+k/N*.73,on=p>=pk&&p<pk+life;let d=side.querySelector('[data-k="'+k+'"]');
    if(on&&!d){const r=reasons[k],b=document.createElement('b');d=document.createElement('div');d.className=r.cls;d.dataset.k=k;b.textContent=r.b;d.append(b,r.t);const nx=[...side.children].find(c=>+c.dataset.k>k);side.insertBefore(d,nx||null)}
    if(!on&&d)d.remove();if(on&&d){const u=(p-pk)/life;d.style.opacity=Math.min(1,u*8,(1-u)*5)}}}
function frame(T){const t=clamp(T,0,TOTAL-.001);let i=SC.findIndex(s=>t<s.a+s.t);if(i<0)i=SC.length-1;const p=(t-SC[i].a)/SC[i].t;setScene(i);
  ground(i===0?ease(seg(p,0,.3)):1,i===1?.06+.2*ease(seg(p,0,.25)):i===0?.06:.05);
  if(i===0)columns(p);
  else if(i===1){const f=ease(seg(p,0,.25));if(f<1)columns(1-f);flows(p,T)}
  else if(i===2){curNet(Math.ceil(NG*ease(seg(p,0,.6))),1);blink(p,T);screen();label('노선 '+Math.ceil(ST.cur.nroute*ease(seg(p,0,.6)))+'개',Wd-90,Ht-150,20,'#ffb9a8')}
  else if(i===3){world();const fade=ease(seg(p,.05,.4));
    const cool=ease(seg(p,.3,.75));if(cool<1)heatNet(1,1-cool);world();kept.forEach(g=>strokeP(newPath[g],'#7fd9ff',1.3,.3*cool,'lighter'));trimmed.forEach(g=>strokeP(newPath[g],JADE,2,.8*cool));
    brt(ease(seg(p,.25,.65)),1);NEW.forEach((r,n)=>{const a=ease(seg(p,.6+n*.08,.75+n*.08));if(a>0){world();strokeP(r.path,AMBER,8,.2*a,'lighter');strokeP(r.path,AMBER,3.2,a);if(r.mid>=0){screen();ctx.globalAlpha=a;const q=px(SX[r.mid],SY[r.mid]);label(r.no,q[0],q[1]-12,15,'#ffe2a0');ctx.globalAlpha=1}}});sideReasons(p)}
  else if(i===4){gainView(p)}
  else{gainView(1);const n=pins(p);if(CASE0){const a=ease(seg(p,.45,.8));if(a>0){world();strokeP(CA,'#ffffff',9,.9*a);strokeP(CA,'#ff7fb0',5,a);if(CASE0.stopIdx!=null){screen();const q=px(SX[CASE0.stopIdx],SY[CASE0.stopIdx]);ctx.globalAlpha=a;label(CASE0.route+', 의견 반영으로 '+CASE0.stop+' 경유(예시)',q[0],q[1]-26,16,'#ffd0e2');ctx.globalAlpha=1}}}if(scene===5)$('st-sub').textContent=n?'지도에 남긴 의견 '+n+'건, 다음 개편 계산의 근거.':CAP[5][1]}
  const f=t/TOTAL*100;$('st-rail').querySelector('.fill').style.width=f+'%';$('st-rail').querySelector('.bus').style.left=f+'%'}
// 재생
let T=0,playing=false,prev=0,raf=0;
function loop(now){raf=0;if(el.hidden)return;if(playing){T+=Math.min(.1,(now-prev)/1000);if(T>=TOTAL){T=TOTAL;playing=false;btn()}}prev=now;frame(T);if(playing||scene===1||drag)raf=requestAnimationFrame(loop)}
const kick=()=>{if(!raf){prev=performance.now();raf=requestAnimationFrame(loop)}};
const btn=()=>{$('st-play').textContent=playing?'멈춤':T>=TOTAL?'다시 보기':'재생'};
function play(from){if(from!=null)T=from;if(T>=TOTAL)T=0;playing=true;btn();kick()}
SC.forEach((s,i)=>{const b=document.createElement('button');b.textContent=s.k;b.style.left=(s.a/TOTAL*100)+'%';b.setAttribute('aria-label',(i+1)+'번째 장면: '+s.k);b.onclick=()=>{scene=-1;play(s.a+.01)};$('st-rail').appendChild(b)});
$('st-play').onclick=()=>{if(playing){playing=false;btn()}else play()};$('st-replay').onclick=()=>{scene=-1;play(0)};
function open(){el.hidden=false;size();scene=-1;if(matchMedia('(prefers-reduced-motion: reduce)').matches){T=TOTAL;playing=false;btn();kick()}else play(0)}
function close(){el.hidden=true;playing=false}
$('story-open').onclick=open;$('st-close').onclick=close;addEventListener('keydown',e=>{if(!el.hidden&&e.key==='Escape')close()});
addEventListener('resize',()=>{if(!el.hidden){size();kick()}});
const at=e=>{const r=cv.getBoundingClientRect();return (e.clientX-r.left)/r.width};
cv.addEventListener('pointerdown',e=>{if(false){drag=true;playing=false;btn();cv.setPointerCapture(e.pointerId);split=clamp(at(e),.05,.95);kick()}});
cv.addEventListener('pointermove',e=>{if(drag){split=clamp(at(e),.05,.95);kick()}});
{const rail=$('st-rail'),bus=rail.querySelector('.bus');let sc=false;const tt=e=>{const r=rail.getBoundingClientRect();return clamp((e.clientX-r.left)/r.width,0,.999)*TOTAL};
bus.addEventListener('pointerdown',e=>{sc=true;bus.setPointerCapture(e.pointerId);e.preventDefault()});bus.addEventListener('pointermove',e=>{if(sc)window.__story.seek(tt(e))});const up=()=>{sc=false};bus.addEventListener('pointerup',up);bus.addEventListener('pointercancel',up);
rail.querySelector('.line').addEventListener('pointerdown',e=>window.__story.seek(tt(e)));rail.querySelector('.fill').addEventListener('pointerdown',e=>window.__story.seek(tt(e)))}
const end=()=>{drag=false};cv.addEventListener('pointerup',end);cv.addEventListener('pointercancel',end);
setTimeout(()=>{try{if(!/nofilm/.test(location.search))open()}catch(e){}},350);
window.__story={open,seek:t=>{el.hidden=false;size();scene=-1;T=t;playing=false;btn();frame(T)}};
})();
