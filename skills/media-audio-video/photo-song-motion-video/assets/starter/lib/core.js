// ---------- core helpers: 그리기 도구, 박자, 노래방 자막 ----------
// 모든 그림은 시간 t만의 함수여야 한다. Math.random·Date·상태 누적 금지(구간별 렌더링이 어긋난다). 난수는 rnd(씨앗).
const W=1920,H=1080;
const INK='#14131A',RED='#E03A1E',RED2='#B92A12',BLUE='#2A45DB',YEL='#FFD23F',PAPER='#F1F3F5',NAVY='#0F1D3D',PINE='#0B3A31';
const cv=document.getElementById('c');cv.width=W;cv.height=H;const g=cv.getContext('2d',{alpha:false});
let FILM={beat:{period:.5,offset:0}},PERIOD=.5,B0=0;      // film.json, 곡의 박자 격자 (scripts/beatgrid.py)
const bt=n=>B0+n*PERIOD, beatOf=t=>(t-B0)/PERIOD;
const clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x, lerp=(a,b,p)=>a+(b-a)*p;
const pr=(t,a,b)=>clamp((t-a)/(b-a));
const E={out:p=>1-Math.pow(1-p,3),outQ:p=>1-Math.pow(1-p,5),io:p=>p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2,in:p=>p*p*p,
  back:p=>{const c=1.9;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)}};
const pulse=(t,every=1,off=0,k=6)=>{const b=(beatOf(t)-off)/every;const f=b-Math.floor(b);return Math.exp(-f*every*PERIOD*k)};
function rnd(s){const x=Math.sin(s*127.1+311.7)*43758.5453;return x-Math.floor(x)}
const IM={};
async function loadAll(){
  const fonts=[['BHS','BlackHanSans-Regular'],['DH','DoHyeon-Regular'],['PEN','NanumPenScript-Regular'],['G11','Galmuri11'],['G11B','Galmuri11-Bold'],['G14','Galmuri14']];
  for(const[n,f]of fonts){const ff=new FontFace(n,`url(fonts/${f}.ttf)`);await ff.load();document.fonts.add(ff);}
  FILM=await(await fetch('film.json')).json();PERIOD=FILM.beat.period;B0=FILM.beat.offset;
  const names=Object.keys(FILM.photos);
  await Promise.all(names.map(n=>new Promise((r,j)=>{const i=new Image();i.onload=async()=>{try{await i.decode()}catch(e){}IM[n]=await createImageBitmap(i);r()};i.onerror=()=>j(new Error('사진을 못 읽음: '+n));i.src=`img/${n}.jpg`;})));
  makeShadow();
}
let SH;
function makeShadow(){SH=new OffscreenCanvas(400,400);const c=SH.getContext('2d');c.filter='blur(22px)';c.fillStyle='rgba(0,0,0,.62)';c.fillRect(60,60,280,280);}
function shadow(c,x,y,w,h,a=1){ // 9-slice-ish stretch of a blurred square
  c.globalAlpha*=a;const m=60,s=SH,b=m;
  const sx=[0,120,280,400],dx=[x-b,x+60,x+w-60,x+w+b],dy=[y-b,y+60,y+h-60,y+h+b];
  for(let i=0;i<3;i++)for(let j=0;j<3;j++)c.drawImage(s,sx[i],sx[j],sx[i+1]-sx[i],sx[j+1]-sx[j],dx[i],dy[j],dx[i+1]-dx[i],dy[j+1]-dy[j]);
  c.globalAlpha/=a||1;}
function fill(c){g.fillStyle=c;g.fillRect(0,0,W,H)}
// crop = [x,y,w,h] fractions -> draws into dst box (already matching aspect or cover)
function cover(c,im,crop,x,y,w,h){const iw=im.width,ih=im.height;let[cx,cy,cw,ch]=crop||[0,0,1,1];let sx=cx*iw,sy=cy*ih,sw=cw*iw,sh=ch*ih;
  const ar=w/h;if(sw/sh>ar){const n=sh*ar;sx+=(sw-n)/2;sw=n}else{const n=sw/ar;sy+=(sh-n)/2;sh=n}
  c.drawImage(im,sx,sy,sw,sh,x,y,w,h);}
// full-bleed shot; a,b=[cx,cy,widthFraction]; p 0..1
function shot(c,name,a,b,p,x=0,y=0,w=W,h=H){const im=IM[name],iw=im.width,ih=im.height;const ww=lerp(a[2],b[2],p)*iw,hh=ww*h/w;
  let sx=lerp(a[0],b[0],p)*iw-ww/2,sy=lerp(a[1],b[1],p)*ih-hh/2;sx=clamp(sx,0,iw-ww);sy=clamp(sy,0,Math.max(0,ih-hh));c.drawImage(im,sx,sy,ww,Math.min(hh,ih),x,y,w,h);}
function card(c,o){ // {img,crop,h,cap,x,y,rot,s,border}
  const im=IM[o.img],cr=o.crop||[0,0,1,1],ar=(cr[2]*im.width)/(cr[3]*im.height),h=o.h,w=h*ar,b=o.border??16,bb=o.cap?100:b;
  c.save();c.translate(o.x,o.y);c.rotate(o.rot||0);c.scale(o.s??1,o.s??1);
  const X=-w/2-b,Y=-(h+b+bb)/2,WW=w+2*b,HH=h+b+bb;
  shadow(c,X+8,Y+16,WW,HH,.8);c.fillStyle='#FBFBF9';c.fillRect(X,Y,WW,HH);cover(c,im,cr,-w/2,Y+b,w,h);
  if(o.cap){c.fillStyle=INK;c.font='78px PEN';c.textAlign='center';c.textBaseline='middle';c.fillText(o.cap,0,Y+b+h+50);}
  c.restore();return w;}
function txt(c,s,x,y,font,col,o={}){c.font=font;c.textAlign=o.al||'center';c.textBaseline=o.bl||'middle';
  if(o.st){c.lineJoin='round';c.lineWidth=o.lw||12;c.strokeStyle=o.st;c.strokeText(s,x,y)}if(col){c.fillStyle=col;c.fillText(s,x,y)}}
// running-track lanes (the recurring background)
function track(base,line,t,o={}){fill(base);g.save();const cx=o.cx??960,cy=o.cy??2300,r0=o.r0??1280,n=o.n??9,st=o.st??170;
  g.lineWidth=o.lw??7;g.strokeStyle=line;for(let i=0;i<n;i++){g.beginPath();g.arc(cx,cy,r0+i*st,Math.PI,2*Math.PI);g.stroke();}
  g.lineWidth=(o.lw??7)+4;const sp=o.sp??.16;for(let k=0;k<26;k++){let a=Math.PI+(((k/26)-t*sp/Math.PI)%1+1)%1*Math.PI;const i=k*5%(n-1);
    g.beginPath();g.moveTo(cx+Math.cos(a)*(r0+i*st),cy+Math.sin(a)*(r0+i*st));g.lineTo(cx+Math.cos(a)*(r0+(i+1)*st),cy+Math.sin(a)*(r0+(i+1)*st));g.stroke();}
  g.restore();}
function bulbs(t,y0=26,n=22,a=1){ // string lights, as in the photos
  g.save();g.globalAlpha=a;const seg=4;g.strokeStyle='rgba(10,10,14,.85)';g.lineWidth=4;
  const py=x=>{const f=(x/W*seg)%1;return y0+Math.sin(f*Math.PI)*62};
  g.beginPath();for(let x=-10;x<=W+10;x+=12)g.lineTo(x,py(clamp(x,0,W-1)));g.stroke();
  for(let i=0;i<n;i++){const x=(i+.5)/n*W,y=py(x)+14;const on=.45+.55*pulse(t,2,(i%2),3.2);
    const gr=g.createRadialGradient(x,y,2,x,y,46);gr.addColorStop(0,`rgba(255,214,90,${.75*on})`);gr.addColorStop(1,'rgba(255,214,90,0)');g.fillStyle=gr;g.fillRect(x-46,y-46,92,92);
    g.fillStyle=on>.6?'#FFF3C4':'#F2BE45';g.beginPath();g.arc(x,y,9,0,7);g.fill();}
  g.restore();}
function snow(t,n=70,a=.8){g.save();g.fillStyle='#fff';for(let i=0;i<n;i++){const z=.4+rnd(i)*1.1,x=((rnd(i+50)*W+Math.sin(t*.7+i)*34+t*18*z)%W+W)%W,y=(rnd(i+99)*H+t*62*z)%H;g.globalAlpha=a*(.35+.4*rnd(i+7));g.beginPath();g.arc(x,y,2.2*z+1,0,7);g.fill();}g.restore();}
function streaks(t,n,col,a=1,y0=0,y1=H,sp=2600){g.save();g.fillStyle=col;for(let i=0;i<n;i++){const L=160+rnd(i)*520,v=sp*(.6+rnd(i+3)*.9),x=W+L-((t*v+rnd(i+9)*4000)%(W+L*2+600)),y=lerp(y0,y1,rnd(i+21));g.globalAlpha=a*(.35+.65*rnd(i+5));g.fillRect(x,y,L,3+rnd(i+13)*7);}g.restore();}
function scrim(a=.62,h=330){const gr=g.createLinearGradient(0,H-h,0,H);gr.addColorStop(0,'rgba(10,9,16,0)');gr.addColorStop(1,`rgba(10,9,16,${a})`);g.fillStyle=gr;g.fillRect(0,H-h,W,h);}
function horse(x,y,s,ph,col){g.save();g.translate(x,y);g.scale(s,s);drawHorse(g,ph,col);g.restore();}
const gallop=t=>beatOf(t)*1.0;      // one stride per beat
const tagText=(s,x,y,size,p,bg=INK,fg='#fff',al='center')=>{ // solid strip label that wipes open
  g.font=`${size}px BHS`;const w=g.measureText(s).width+size*.9,h=size*1.5;const X=al=='center'?x-w/2:al=='left'?x:x-w;
  g.save();g.beginPath();g.rect(X,y-h/2,w*E.outQ(p),h);g.clip();g.fillStyle=bg;g.fillRect(X,y-h/2,w,h);g.fillStyle=fg;g.textAlign='center';g.textBaseline='middle';g.fillText(s,X+w/2,y+size*.04);g.restore();return w;};
const small=new OffscreenCanvas(480,270);const sg=small.getContext('2d');
function pixelate(draw,cells){ // draw(c) paints a full 1920x1080 picture; shown as cells-wide mosaic
  const w=Math.round(cells),h=Math.round(cells*9/16);const t=new OffscreenCanvas(w,h),c=t.getContext('2d');c.imageSmoothingQuality='medium';c.scale(w/W,h/H);draw(c);g.imageSmoothingEnabled=false;g.drawImage(t,0,0,W,H);g.imageSmoothingEnabled=true;}
// ---------- karaoke lyrics ----------
let LY=[];
function lyrics(t){for(const l of LY){const a=l.show,b=l.hide;if(t<a||t>=b)continue;
  const pin=E.back(pr(t,a,a+.22)),po=1-pr(t,b-.12,b);g.save();g.font='86px DH';g.textAlign='left';g.textBaseline='alphabetic';
  const ws=l.words.map(w=>g.measureText(w[0]).width),sp=20,tot=ws.reduce((x,y)=>x+y,0)+sp*(ws.length-1);
  g.globalAlpha=po;g.translate(W/2,l.y||986);g.scale(lerp(.86,1,pin),lerp(.86,1,pin));let x=-tot/2;g.lineJoin='round';
  l.words.forEach((w,i)=>{g.lineWidth=18;g.strokeStyle=INK;g.strokeText(w[0],x,0);g.fillStyle='#fff';g.fillText(w[0],x,0);
    const p=pr(t,w[1],w[2]);if(p>0){g.save();g.beginPath();g.rect(x-9,-96,(ws[i]+18)*p,140);g.clip();g.strokeStyle=RED2;g.lineWidth=18;g.strokeText(w[0],x,0);g.fillStyle=YEL;g.fillText(w[0],x,0);g.restore();}
    x+=ws[i]+sp;});g.restore();}}
// ---------- 진행선: 왼쪽 글자에서 오른쪽 글자까지 주인공이 달린다 ----------
function runline(t,a,b,al,from,to){if(al<=0)return;const p=pr(t,a,b),x0=150,x1=W-150,y=1052;g.save();g.globalAlpha=al;
  g.fillStyle='rgba(20,19,26,.55)';g.fillRect(x0-2,y-1,x1-x0+4,7);g.fillStyle='rgba(255,255,255,.85)';g.fillRect(x0,y,x1-x0,4);g.fillStyle=YEL;g.fillRect(x0,y,(x1-x0)*p,4);
  txt(g,from,x0-16,y+2,'24px G11B','#fff',{al:'right',st:INK,lw:7});txt(g,to,x1+16,y+2,'24px G11B','#fff',{al:'left',st:INK,lw:7});
  horse(lerp(x0,x1,p),y-21,.30,gallop(t),{body:YEL,dark:'#C99512',mane:INK,hoof:INK,eye:0});g.restore();}
