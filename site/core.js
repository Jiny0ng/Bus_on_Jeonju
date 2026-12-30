// 네트워크 구성, 경로 탐색, 도달 범위 계산 (브라우저와 node 공용)
(function(root){
const D=root.D, S=D.stops, NS=S.length, P=D.params;
const CX=Math.cos(35.83*Math.PI/180), M_LAT=110950, M_LON=111320*CX;
const WALK=P.detour/(P.walk*1000/60), RIDE=60/(P.speed*1000), PEN=P.pen, WCAP=P.wcap;
// 구간 형상 복원과 길이
const EG={}, EL={};
for(const k in D.edges){const f=D.edges[k];let x=f[0],y=f[1];const p=[x/1e5,y/1e5];let L=0;
  for(let i=2;i<f.length;i+=2){const nx=x+f[i],ny=y+f[i+1];L+=Math.hypot((nx-x)/1e5*M_LON,(ny-y)/1e5*M_LAT);x=nx;y=ny;p.push(x/1e5,y/1e5)}
  EG[k]=p;EL[k]=Math.max(L,30)}
const dist=(a,b)=>Math.hypot((S[a][2]-S[b][2])*M_LON,(S[a][1]-S[b][1])*M_LAT);
// 걸어갈 수 있는 이웃 정류장 (격자 색인)
const CELL=300, grid=new Map(), gk=(i)=>Math.floor(S[i][2]*M_LON/CELL)+','+Math.floor(S[i][1]*M_LAT/CELL);
for(let i=0;i<NS;i++){const k=gk(i);(grid.get(k)||grid.set(k,[]).get(k)).push(i)}
const NB=[];for(let i=0;i<NS;i++){const cx=Math.floor(S[i][2]*M_LON/CELL),cy=Math.floor(S[i][1]*M_LAT/CELL),o=[];
  for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++)for(const j of grid.get((cx+dx)+','+(cy+dy))||[])if(j!==i){const d=dist(i,j);if(d<=300)o.push([j,d])}
  NB.push(o.sort((a,b)=>a[1]-b[1]))}
const G=D.groups;
function mkNet(routes){
  const at=Array.from({length:NS},()=>[]);
  routes.forEach((r,ri)=>{const c=[0];for(let i=1;i<r.s.length;i++)c.push(c[i-1]+(EL[r.s[i-1]+','+r.s[i]]||30)*RIDE);r.cum=c;r.wait=Math.min(r.h/2,WCAP);
    r.s.forEach((s,i)=>{if(i<r.s.length-1)at[s].push([ri,i])})});
  return {routes,at};
}
const cur=mkNet(D.opts.filter(o=>o.m===0).map(o=>({no:G[o.g].no,g:o.g,s:o.s,h:o.h,kind:'bus',se:o.se})));
const nw=mkNet(Object.keys(D.newH).map(i=>{const o=D.opts[i];return {no:G[o.g].no,g:o.g,s:o.s,h:D.newH[i],kind:o.m?'feeder':'bus',se:o.se}})
  .concat(D.trunks.map((t,i)=>({no:t.no,g:-1-(i>>1),s:t.s,h:D.trunkH[i],kind:'trunk'}))));
// 최소 힙
function Heap(){const a=[];return {push(c,v){a.push([c,v]);let i=a.length-1;while(i>0){const p=(i-1)>>1;if(a[p][0]<=a[i][0])break;[a[p],a[i]]=[a[i],a[p]];i=p}},
  pop(){const t=a[0],l=a.pop();if(a.length){a[0]=l;let i=0;for(;;){let m=i,x=2*i+1,y=x+1;if(x<a.length&&a[x][0]<a[m][0])m=x;if(y<a.length&&a[y][0]<a[m][0])m=y;if(m===i)break;[a[m],a[i]]=[a[i],a[m]];i=m}}return t},get size(){return a.length}}}
// 출발 정류장 o에서 도착 정류장 d까지: 일반화비용 최소 경로와 실제 시간 구성
function journey(net,o,d){
  const cost=new Float64Array(NS).fill(Infinity),pred=new Array(NS).fill(null),done=new Uint8Array(NS),hp=Heap();
  cost[o]=0;hp.push(0,o);
  for(const [j,m] of NB[o])if(m<=150){cost[j]=2*m*WALK;pred[j]={t:'w',from:o,min:m*WALK};hp.push(cost[j],j)}
  const goal=new Map([[d,0]]);for(const [j,m] of NB[d])if(m<=150)goal.set(j,m*WALK);
  while(hp.size){const [c,u]=hp.pop();if(done[u])continue;done[u]=1;
    for(const [j,m] of NB[u])if(m<=250){const nc=c+2*m*WALK;if(nc<cost[j]-1e-9){cost[j]=nc;pred[j]={t:'w',from:u,min:m*WALK};hp.push(nc,j)}}
    for(const [ri,i] of net.at[u]){const r=net.routes[ri],b=c+2*r.wait+PEN;
      for(let j=i+1;j<r.s.length;j++){const v=r.s[j],nc=b+r.cum[j]-r.cum[i];if(nc<cost[v]-1e-9){cost[v]=nc;pred[v]={t:'r',from:u,ri,i,j};hp.push(nc,v)}}}}
  let best=Infinity,end=-1,tail=0;for(const [v,w] of goal){const c=cost[v]+2*w;if(c<best){best=c;end=v;tail=w}}
  const dm=dist(o,d),wOnly=dm*WALK;
  if(end<0||best-PEN>=2*wOnly) return {ok:true,walkOnly:true,walk:wOnly,wait:0,ride:0,transfers:0,total:wOnly,legs:[{t:'w',from:o,to:d,min:wOnly}]};
  const legs=[];if(tail>0&&end!==d)legs.push({t:'w',from:end,to:d,min:tail});
  for(let v=end;pred[v];v=pred[v].from){const p=pred[v];if(p.t==='w')legs.push({t:'w',from:p.from,to:v,min:p.min});else{const r=net.routes[p.ri];legs.push({t:'r',from:p.from,to:v,no:r.no,kind:r.kind,ri:p.ri,i:p.i,j:p.j,min:r.cum[p.j]-r.cum[p.i],wait:r.wait,h:r.h})}}
  legs.reverse();let walk=0,wait=0,ride=0,nb=0;for(const l of legs){if(l.t==='w')walk+=l.min;else{ride+=l.min;wait+=l.wait;nb++}}
  if(!nb) return {ok:true,walkOnly:true,walk,wait:0,ride:0,transfers:0,total:walk,legs};
  return {ok:true,walk,wait,ride,transfers:nb-1,total:walk+wait+ride,legs};
}
// 정류장 o에서 60분 안에 직통(t1) 또는 1회 환승(t2)으로 닿는 정류장
function reach(net,o,lim){
  lim=lim||60;const t1=new Float32Array(NS).fill(Infinity),t2=new Float32Array(NS).fill(Infinity),r1=new Int32Array(NS).fill(-1),used=new Set();
  const src=[[o,0]].concat(NB[o].filter(x=>x[1]<=300).map(x=>[x[0],x[1]*WALK]));
  for(const [u,w] of src)for(const [ri,i] of net.at[u]){const r=net.routes[ri],b=w+r.wait;used.add(ri);
    for(let j=i+1;j<r.s.length;j++){const t=b+r.cum[j]-r.cum[i];if(t>lim)break;const v=r.s[j];if(t<t1[v]){t1[v]=t;r1[v]=ri}}}
  for(let v=0;v<NS;v++){if(t1[v]===Infinity)continue;const g1=net.routes[r1[v]].g;
    for(const [u,w] of [[v,0]].concat(NB[v].filter(x=>x[1]<=200).map(x=>[x[0],x[1]*WALK])))for(const [ri,i] of net.at[u]){const r=net.routes[ri];if(r.g===g1)continue;const b=t1[v]+w+r.wait;
      for(let j=i+1;j<r.s.length;j++){const t=b+r.cum[j]-r.cum[i];if(t>lim)break;const x=r.s[j];if(t<t2[x])t2[x]=t}}}
  let nd=0,nt=0;const cls=new Uint8Array(NS);
  for(let v=0;v<NS;v++){if(v===o)continue;if(t1[v]<Infinity){cls[v]=1;nd++}else if(t2[v]<Infinity){cls[v]=2;nt++}}
  return {t1,t2,cls,nd,nt,routes:[...used].map(ri=>net.routes[ri])};
}
// 구간별 겹치는 노선 수
function overlap(net){const m=new Map();net.routes.forEach(r=>{for(let i=1;i<r.s.length;i++){const k=r.s[i-1]+','+r.s[i];if(!EG[k])continue;(m.get(k)||m.set(k,new Set()).get(k)).add(r.no)}});return m}
// 정류장별 평균 대기(분): 지나는 노선의 배차를 합쳐 계산
function waits(net){const w=new Float32Array(NS).fill(Infinity);for(let s=0;s<NS;s++){let f=0;for(const [ri] of net.at[s])f+=1/net.routes[ri].h;if(f>0)w[s]=0.5/f}return w}
root.C={S,NS,EG,EL,NB,dist,cur,nw,journey,reach,overlap,waits,mkNet,WALK,M_LAT,M_LON,CX};
})(typeof window!=='undefined'?window:globalThis);
