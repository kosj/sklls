// ---------- 장면 만들기: 각 함수는 (u, d, t)를 받는 장면 함수를 돌려준다 ----------
// u = 장면 안에서 지난 초, d = 장면 길이, t = 영상 전체 시각
// 사진 자리는 [가운데x, 가운데y, 폭] 비율. 폭 1 = 사진 전체 폭. 사진별 자르기는 film.json의 crop.
const Bt=n=>n*PERIOD;                                   // 박 -> 초
const cropOf=n=>FILM.photos[n].crop||[0,0,1,1];
const ratio=n=>{const c=cropOf(n),im=IM[n];return(c[2]*im.width)/(c[3]*im.height)};
const flash=(a,c='255,255,255')=>{if(a>0){g.fillStyle=`rgba(${c},${a})`;g.fillRect(0,0,W,H)}};
const kick=(t,amt,fn,every=2)=>{const s=1+amt*pulse(t,every,0,5);g.save();g.translate(W/2,H/2);g.scale(s,s);g.translate(-W/2,-H/2);fn();g.restore()};
const slam=(s,x,y,size,q,o={})=>{if(q<=0)return;const z=lerp(o.from||2.3,1,E.outQ(q));g.save();g.translate(x,y);g.scale(z,z);g.rotate(o.rot||0);txt(g,s,0,0,size+'px BHS',o.col||'#fff',{st:o.st,lw:o.lw});g.restore()};
function burst(x,y,t0,u,c=YEL,n=18){const q=pr(u,t0,t0+.55);if(q<=0||q>=1)return;g.save();g.translate(x,y);g.strokeStyle=c;g.lineCap='round';for(let i=0;i<n;i++){const a=i/n*Math.PI*2+.1,r0=lerp(120,560,E.outQ(q)),r1=r0+lerp(190,0,q);g.lineWidth=lerp(20,2,q);g.beginPath();g.moveTo(Math.cos(a)*r0,Math.sin(a)*r0);g.lineTo(Math.cos(a)*r1,Math.sin(a)*r1);g.stroke()}g.restore()}
// 색종이는 화면 위쪽에서 사라진다: 얼굴(대개 높이 40% 아래)을 가리지 않게
function confetti(u,n){g.save();const C=[RED,YEL,'#fff',BLUE,'#3FB58A'];for(let i=0;i<n;i++){const x=rnd(i)*W+Math.sin(u*2+i)*30,y=-60-rnd(i+3)*420+u*(150+rnd(i+2)*170),al=1-pr(y,250,390);if(al<=0||y<-30)continue;g.save();g.globalAlpha=al;g.translate(x,y);g.rotate(u*(3+rnd(i)*4)+i);g.scale(1,Math.cos(u*7+i));g.fillStyle=C[i%5];g.fillRect(-12,-8,24,16);g.restore()}g.restore()}

// 큰 제목이 글자마다 쿵 박히고 말이 앞을 지나간다
const title=o=>(u,d,t)=>{const k=pulse(t,1),L=[...o.text],gap=Math.min(428,1712/L.length),size=Math.min(470,gap*1.1);track(RED,'rgba(255,255,255,.20)',t,{sp:.5});streaks(t,26,'#fff',.35);
  L.forEach((c,i)=>{const at=i*.07,q=pr(u,at,at+.26);if(q<=0)return;const s=lerp(2.5,1,E.outQ(q))*(1+.018*k);g.save();g.globalAlpha=clamp(q*3);g.translate(W/2+(i-(L.length-1)/2)*gap,438);g.scale(s,s);txt(g,c,10,14,size+'px BHS',RED2);txt(g,c,0,0,size+'px BHS','#fff');g.restore()});
  const hp=pr(u,Bt(1),d+.3);if(hp>0)horse(lerp(-420,2350,hp*.5+E.io(hp)*.5),560,3.9,gallop(t),{body:INK,dark:'#000',mane:YEL,hoof:YEL,eye:'#fff'});
  if(o.tag)tagText(o.tag,W/2,750,94,pr(u,Bt(2),Bt(2)+.45));
  const p=E.out(pr(u,Bt(4),Bt(4)+.5));if(o.sub&&p>0){g.save();g.globalAlpha=p;txt(g,o.sub,W/2,872+18*(1-p),'50px DH','#fff');g.restore()}};
// 구호: 목소리 시각(at, 영상 시각)에 맞춰 낱말이 하나씩. hits=[{at,text,photo,view,color}]
const shout=hits=>(u,d,t)=>{const i=Math.max(0,hits.filter(h=>t>=h.at).length-1),h=hits[i],v=t-h.at;
  if(h.photo){const a=h.view||[.5,.5,1];kick(t,.02,()=>shot(g,h.photo,a,[a[0],a[1],a[2]*.94],pr(v,0,.6)),1);g.save();g.globalCompositeOperation='multiply';g.globalAlpha=.8;fill(h.color||BLUE);g.restore()}
  else{track(h.color||RED,'rgba(255,255,255,.22)',t,{sp:.6});streaks(t,20,'#fff',.4)}
  slam(h.text,W/2,H/2+20,h.size||Math.min(900,1650/h.text.length),pr(v,0,.18),{from:1.6,rot:h.photo?(i%2?.04:-.04):0});flash((1-pr(v,0,.1))*.7)};
// 한 장을 화면 가득. a에서 b로 천천히 움직인다
const full=(n,a,b,o={})=>(u,d,t)=>{kick(t,o.kick??.015,()=>shot(g,n,a,b,(o.ease||E.io)(pr(u,0,d))));scrim();if(o.confetti)confetti(u,o.confetti);if(o.label)stopLabel(u,o.label)};
function stopLabel(u,s,at=.3){const p=pr(u,at,at+.35);if(p>0)tagText(s,90,118,92,p,RED,'#fff','left')}
// 모자이크가 풀리며 사진이 나타난다. 도트 그림 다음에 쓰면 '옛날 → 지금'이 된다
const depix=(n,a,b,o={})=>(u,d,t)=>{const draw=c=>shot(c,n,a,b,pr(u,0,d)),q=pr(u,0,.9);if(q<1)pixelate(draw,[18,32,56,100,190,340,620][Math.min(6,Math.floor(q*7))]);else draw(g);scrim();if(o.flash)flash(1-pr(u,0,.5));if(o.label)stopLabel(u,o.label,.6)};
// 도트 단체 사진: 3·2·1 세고 흰 섬광. 바로 뒤에 depix(...,{flash:1})를 둔다
const pxSnap=()=>(u,d)=>{pxGroup(u);blit(lerp(1,1.12,pr(u,0,d)),240,150);const f0=d-Bt(1),s0=Math.min(Bt(3),f0*.5);if(u>s0&&u<f0)txt(g,String(3-Math.floor((u-s0)/((f0-s0)/3))),W/2,400,'300px G11B','#fff',{st:INK,lw:30});
  g.strokeStyle='#fff';g.lineWidth=8;[[90,80,1,1],[W-90,80,-1,1],[90,H-150,1,-1],[W-90,H-150,-1,-1]].forEach(([x,y,a,b])=>{g.beginPath();g.moveTo(x+a*110,y);g.lineTo(x,y);g.lineTo(x,y+b*90);g.stroke()});flash(pr(u,f0,f0+.12))};
// 손글씨가 달린 사진 두 장. 카드 아래 끝이 자막(높이 905~) 위에서 끝나도록 자리가 잡혀 있다
const twoCards=o=>(u,d,t)=>{(o.bg||(t=>{track(NAVY,'rgba(120,160,255,.20)',t);snow(t,60,.7)}))(t);const at2=Bt(3),ht=n=>Math.min(640,820/ratio(n));
  const cam=[[0,600,505,1.06],[at2,1335,507,1.06],[Bt(6),985,513,.93]];let i=0;while(i<2&&u>=cam[i+1][0])i++;const a=cam[Math.max(0,i-1)],b=cam[i],p=i==0?1:E.outQ(pr(u,b[0],b[0]+.85)),z=lerp(a[3],b[3],p)*(1+.012*pulse(t,2));
  g.save();g.translate(W/2,H/2);g.scale(z,z);g.translate(-lerp(a[1],b[1],p)-(u-b[0])*8,-lerp(a[2],b[2],p));
  [[o.left,540,450,0,-.045,-900],[o.right,1425,457,at2,.045,900]].forEach(([c,x,y,at,r,fx])=>{const q=pr(u,at,at+.5);if(q<=0)return;const e=E.outQ(q);card(g,{img:c.photo,crop:cropOf(c.photo),h:ht(c.photo),cap:c.cap,x:x+fx*(1-e),y:y+500*(1-e),rot:r+(1-e)*Math.sign(fx)*.5,s:1+.1*(1-e)})});g.restore()};
// 세로 칸 셋이 위아래에서 들어오고 낱말이 터진다. hit = 낱말이 나오는 박
const split3=(L,word,hitBeat=4.6)=>(u,d,t)=>{fill(INK);const hit=Bt(hitBeat),bump=u>hit?Math.exp(-(u-hit)*8):0;
  L.forEach(([n,[cx,cy,wf]],i)=>{const q=E.outQ(pr(u,i*Bt(.5),i*Bt(.5)+.45)),im=IM[n],z=1+.06*pr(u,0,d)+.05*bump,sh=Math.min(im.height,im.width*wf/z*H/632),sw=sh*632/H;g.drawImage(im,clamp(cx*im.width-sw/2,0,im.width-sw),clamp(cy*im.height-sh/2,0,im.height-sh),sw,sh,i*644+Math.sin(i-1)*-26*bump,(i%2?1:-1)*H*(1-q),632,H)});
  scrim();if(u>hit){burst(W/2,430,hit,u);slam(word,W/2,430,Math.min(360,1000/word.length),pr(u,hit,hit+.22),{st:RED,lw:44,rot:-.06})}};
// 큰 글자(연도 등) 안에 사진
let MASK;const photoText=(s,n,a,b)=>(u,d,t)=>{track(RED,'rgba(255,255,255,.22)',t,{sp:.5});const f=Math.min(760,3040/[...s].length)+'px BHS';if(!MASK)MASK=new OffscreenCanvas(W,H);const c=MASK.getContext('2d');c.globalCompositeOperation='source-over';c.clearRect(0,0,W,H);txt(c,s,W/2,462,f,'#000');c.globalCompositeOperation='source-in';shot(c,n,a,b,pr(u,0,d));
  const z=lerp(1.5,1,E.outQ(pr(u,0,.5)))*(1+.02*pulse(t,1));g.save();g.translate(W/2,462);g.scale(z,z);g.translate(-W/2,-462);txt(g,s,W/2+14,480,f,RED2);txt(g,s,W/2,462,f,null,{st:'#fff',lw:20});g.drawImage(MASK,0,0);g.restore()};
// 장면 안에서 같은 간격으로 컷. list=[[사진,a,b],...]. 단체 사진은 얼굴이 반쪽으로 잘리지 않는 경계로 나눈다
const punch=list=>(u,d,t)=>{const n=list.length,i=Math.min(n-1,Math.floor(u/d*n)),v=u-i*d/n,[nm,a,b]=list[i];kick(t,.012,()=>shot(g,nm,a,b,E.out(pr(v,0,d/n))));scrim();if(i>0)flash((1-pr(v,0,.14))*.55)};
// 사진 줄이 옆으로 흐른다
const slide=(L,color=BLUE)=>(u,d,t)=>{track(color,'rgba(255,255,255,.20)',t,{sp:.4});let x=190-u*430;L.forEach((n,i)=>{const h=600,w=h*ratio(n);card(g,{img:n,crop:cropOf(n),h,x:x+w/2,y:450+(i%2?26:-26)+Math.sin(u*2+i)*8,rot:i%2?.035:-.035});x+=w+90})};
// 사진이 박자마다 쌓인다
const pile=(L,color='#0F7A5C')=>(u,d,t)=>{track(color,'rgba(255,255,255,.20)',t);const P=[[420,360],[1500,330],[1010,300],[560,620],[1420,600],[420,480],[960,470],[1180,520]];L.slice(0,8).forEach((n,i)=>{const at=i*Bt(.86),q=pr(u,at,at+.3);if(q<=0)return;const e=E.outQ(q);card(g,{img:n,crop:cropOf(n),h:Math.min(470,640/ratio(n)),x:P[i][0],y:P[i][1]-700*(1-e),rot:(rnd(i+4)-.5)*.34+(1-e)*.4,s:1+.25*(1-e)})})};
// 말이 사진 빨랫줄을 끌고 달린다
const rope=(L,hey=[])=>(u,d,t)=>{track(RED,'rgba(255,255,255,.22)',t,{sp:.75});streaks(t,34,'#fff',.4);const hx=lerp(-300,1500,E.out(pr(u,0,1.3)))+Math.sin(u*1.3)*40+E.in(pr(u,d-1.1,d))*2600,hy=470+Math.sin(u*2)*10,ry=x=>lerp(hy-78,262+Math.sin((x+t*640)/300)*34,E.io(clamp((hx+50-x)/420)));
  g.strokeStyle='#fff';g.lineWidth=8;g.beginPath();g.moveTo(hx+50,hy-78);for(let x=hx+40;x>-760&&x>hx-L.length*500-300;x-=20)g.lineTo(x,ry(x));g.stroke();
  L.forEach((n,i)=>{const x=hx-610-i*500;if(x<-460||x>W+460)return;const ar=ratio(n),h=Math.min(400,430/ar);g.save();g.translate(x,ry(x));g.rotate(Math.atan((ry(x+40)-ry(x-40))/80)+Math.sin(t*5+i)*.02);card(g,{img:n,crop:cropOf(n),h,x:0,y:h/2+10,border:13});for(const k of[-1,1]){g.fillStyle=YEL;g.fillRect(k*(h*ar/2-30)-8,-18,16,40)}g.restore()});
  horse(hx,hy,3.1,gallop(t),{body:INK,dark:'#000',mane:YEL,hoof:YEL,eye:'#fff'});
  hey.forEach(([at,s],i)=>{const o=1-pr(t,at+.75,at+.9);if(t<at||o<=0)return;g.save();g.globalAlpha=o;slam(s,[430,960,1470][i%3],782,190,pr(t,at,at+.16),{from:1.8,col:YEL,st:INK,lw:32,rot:[-.1,.05,-.05][i%3]});g.restore()})};
// 모든 사진 벽: 한 장에서 물러나며 전체가 보인다. 가운데 줄 빈자리에 제목이 들어간다
function wallCells(){const N=Object.keys(FILM.photos),G=12,RH=(H-4*G)/3,mid=N.slice(0,2),rest=N.slice(2),h=Math.ceil(rest.length/2),out=[];const row=(L,j)=>{const tw=W-G*(L.length+1),s=L.reduce((a,n)=>a+ratio(n),0);let x=G;L.forEach(n=>{const w=ratio(n)/s*tw;out.push({n,x,y:G+j*(RH+G),w,h:RH});x+=w+G})};
  if(h)row(rest.slice(0,h),0);if(rest.length>h)row(rest.slice(h),2);const w=mid.map(n=>Math.min(ratio(n)*RH,440));out.push({n:mid[0],x:G,y:2*G+RH,w:w[0],h:RH});if(mid[1])out.push({n:mid[1],x:W-G-w[1],y:2*G+RH,w:w[1],h:RH});const tx=w[0]+2*G;out.push({n:null,x:tx,y:2*G+RH,w:W-tx-(mid[1]?w[1]+2*G:G),h:RH});return out}
const wall=o=>(u,d,t)=>{const C=wallCells(),c=C.find(c=>c.n==o.start)||C[0],p=E.io(pr(u,Bt(1),Bt(8))),Z=Math.max(W/c.w,H/c.h),z=lerp(Z,1,p),q=(z-1)/(Z-1);fill('#17141C');g.save();g.translate(W/2,H/2);g.scale(z,z);g.translate(-lerp(W/2,c.x+c.w/2,q),-lerp(H/2,c.y+c.h/2,q));
  C.forEach((c,i)=>{if(!c.n){g.fillStyle=RED;g.fillRect(c.x,c.y,c.w,c.h);const m=Math.min(210,c.w*.95/[...o.title].length);txt(g,o.title,c.x+c.w/2,c.y+c.h*(o.sub?.42:.52),m+'px BHS','#fff');if(o.sub)txt(g,o.sub,c.x+c.w/2,c.y+c.h*.82,m*.3+'px BHS',INK);return}cover(g,IM[c.n],cropOf(c.n),c.x,c.y,c.w,c.h);const k=pulse(t,4,i%4,3);if(k>.02){g.fillStyle=`rgba(255,255,255,${.16*k})`;g.fillRect(c.x,c.y,c.w,c.h)}});g.restore();scrim(.4,300);
  const hp=pr(u,Bt(9),d+.1);if(hp>0)horse(lerp(-500,2450,hp),640,3.6,gallop(t),{body:RED,dark:RED2,mane:INK,hoof:INK,eye:'#fff'})};
// 끝인사. lines=[작은 줄, 큰 줄, 마지막 줄]
const ending=lines=>(u,d,t)=>{track(RED,'rgba(255,255,255,.20)',t,{sp:lerp(.5,.12,pr(u,1,5))});snow(t,90,.9);const S=[['76px DH',350,'#fff'],[Math.min(170,1700/[...lines[1]].length)+'px BHS',500,'#fff'],['60px BHS',668,INK]];
  lines.forEach((s,i)=>{const at=Bt(.6+i*2),p=E.out(pr(u,at,at+.7));if(p<=0)return;g.save();g.globalAlpha=p;txt(g,s,W/2,S[i][1]+24*(1-p),S[i][0],S[i][2]);g.restore()});horse(W/2+lerp(-1300,0,E.out(pr(u,0,Bt(5)))),812,1.2,gallop(t),{body:INK,dark:'#000',mane:YEL,hoof:YEL,eye:'#fff'});flash(pr(u,d-.9,d-.05),'10,8,14')};

// ---------- 재생기: TL = [[시작 박, 장면, 전환, 전환색], ..., [끝 박, null]] ----------
// 전환: cut | flash | circle | band(전환색). circle·band는 앞 장면 위에 겹쳐 그린다.
let TL=[];const startOf=i=>i==0?0:bt(TL[i][0]);
const drawScene=(i,t)=>{const a=startOf(i);TL[i][1](t-a,startOf(i+1)-a,t)};
function frame(t){let i=0;while(i<TL.length-2&&t>=startOf(i+1))i++;g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';
  const u=t-startOf(i),tr=TL[i][2],td=i&&tr=='band'?.46:i&&tr=='circle'?.5:0;
  if(u<td){const p=E.io(u/td);drawScene(i-1,t);g.save();
    if(tr=='band'){const k=420,x=lerp(-k-260,W+k,p),edge=o=>{g.beginPath();g.moveTo(-10,0);g.lineTo(x+o+k/2,0);g.lineTo(x+o-k/2,H);g.lineTo(-10,H)};for(const[o,c]of[[200,TL[i][3]||YEL],[90,INK]]){g.fillStyle=c;edge(o);g.fill()}edge(0);g.clip()}
    else{const r=p*1180;g.fillStyle='#fff';g.beginPath();g.arc(W/2,H*.46,r+34*(1-p)+1,0,7);g.fill();g.beginPath();g.arc(W/2,H*.46,r,0,7);g.clip()}
    drawScene(i,t);g.restore()}else drawScene(i,t);
  if(tr=='flash')flash(.85*(1-pr(u,0,.3)));
  const l=FILM.runline;if(l)runline(t,bt(l.startBeat),bt(l.endBeat),Math.min(pr(t,bt(l.startBeat),bt(l.startBeat+1)),1-pr(t,bt(l.endBeat-1),bt(l.endBeat))),l.from,l.to);
  lyrics(t)}
window.ready=(async()=>{await loadAll();LY=await(await fetch('lyrics.json')).json();TL=timeline();
  const n=TL.length-1;return{fps:FILM.fps||30,dur:startOf(n),scenes:TL.slice(0,n).map((s,i)=>({start:startOf(i),trans:s[2]||'cut'}))}})();
window.snap=(t,q)=>{frame(t);return cv.toDataURL('image/jpeg',q||.93)};
