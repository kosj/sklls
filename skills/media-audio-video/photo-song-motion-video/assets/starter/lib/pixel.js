// ---------- 2000년대 초 도트 화면: 480x270에 그려 4배로 키운다 ----------
// 글자는 정수 좌표·왼쪽 정렬로만 찍는다(PT). 가운데 정렬을 캔버스에 맡기면 반 픽셀에 걸려 회색으로 번진다.
const P={sky:'#8FC7FF',grass:'#57B94B',grass2:'#3F9A3C',wall:'#D9B48A',wall2:'#B98F66',glass:'#3B5FA8',skin:'#F2C79B',wood:'#8A5A36'};
const R=(x,y,w,h,c)=>{sg.fillStyle=c;sg.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h))};
const PT=(s,x,y,c,o={})=>{sg.font=o.f||'12px G11';sg.textAlign='left';sg.textBaseline='alphabetic';x=Math.round(o.al=='center'?x-sg.measureText(s).width/2:x);y=Math.round(y);
  if(o.sh){sg.fillStyle=o.sh;sg.fillText(s,x+1,y+1)}sg.fillStyle=c;sg.fillText(s,x,y)};
const hc=new OffscreenCanvas(150,104),hg=hc.getContext('2d',{willReadFrequently:true});
function pxHorse(x,y,ph,col,s=.5){ph=Math.floor(ph*8)/8;hg.clearRect(0,0,150,104);hg.save();hg.translate(78,42);hg.scale(s,s);drawHorse(hg,ph,col);hg.restore();
  const d=hg.getImageData(0,0,150,104),a=d.data;for(let i=3;i<a.length;i+=4)a[i]=a[i]>120?255:0;hg.putImageData(d,0,0);sg.drawImage(hc,Math.round(x-78),Math.round(y-42));}
const SHIRT=['#F5F5F0','#22232B','#8C8F98','#2B2D3A','#B9BDC6','#2448C9','#E7DDCB'];
const HAIR='#1B1718';
function head(x,y,o={}){ // 9x9 head, top-left
  R(x,y+2,9,7,P.skin);R(x,y,9,4,HAIR);R(x-1,y+1,1,o.long?12:5,HAIR);R(x+9,y+1,1,o.long?12:5,HAIR);if(o.long){R(x-1,y+4,1,9,HAIR)}
  R(x+2,y+5,1,1+(o.blink?0:1),INK);R(x+6,y+5,1,1+(o.blink?0:1),INK);
  if(o.glass){sg.strokeStyle='#5b4a3a';R(x+1,y+4,3,1,'#5b4a3a');R(x+5,y+4,3,1,'#5b4a3a');R(x+4,y+5,1,1,'#5b4a3a')}
  if(o.laugh)R(x+3,y+7,3,2,'#A8323A');else R(x+3,y+8,3,1,'#B9674F');}
function sitter(x,y,i,t,o={}){const b=o.bounce?Math.round(Math.abs(Math.sin(t*9+i*1.7))*2):0;y-=b;
  R(x-2,y+10,13,10,SHIRT[i%7]);R(x-4,y+19+b,17,4,'#33415E');head(x,y,{long:i==1||i==2,glass:i==3||i==5||i==6,laugh:o.laugh,blink:((t*1.3+i*.37)%3)<.12});
  if(o.arm){R(x+11,y+6-((t*6+i)%2<1?2:0),3,7,SHIRT[i%7]);R(x+11,y+4-((t*6+i)%2<1?2:0),3,3,P.skin)}}
const blit=(s=1,cx=240,cy=135)=>{g.imageSmoothingEnabled=false;const w=480/s,h=270/s;g.drawImage(small,clamp(cx-w/2,0,480-w),clamp(cy-h/2,0,270-h),w,h,0,0,W,H);g.imageSmoothingEnabled=true;};
function bevel(x,y,w,h,f='#C9CCD6'){R(x,y,w,h,'#14131A');R(x+1,y+1,w-2,h-2,'#fff');R(x+2,y+2,w-3,h-3,'#7C8090');R(x+2,y+2,w-4,h-4,f);}
function win(x,y,w,h,title){bevel(x,y,w,h);const gr=sg.createLinearGradient(x,0,x+w,0);gr.addColorStop(0,'#14227A');gr.addColorStop(1,'#4F7BE8');sg.fillStyle=gr;sg.fillRect(x+4,y+4,w-8,15);
  PT(title,x+8,y+16,'#fff',{f:'12px G11B'});['_','□','×'].forEach((c,i)=>{bevel(x+w-48+i*14,y+5,13,13);PT(c,x+w-45+i*14,y+15,INK)});}
function cloud(x,y,s,c='#fff'){R(x+6*s,y,14*s,6*s,c);R(x,y+5*s,30*s,8*s,c);R(x+16*s,y-3*s,9*s,6*s,c)}
// 로딩 화면. 4.42초 길이에 맞춰져 있고 k로 늘이거나 줄인다. 연도가 from에서 to까지 넘어간다.
const pxLoader=(o={})=>(u,d)=>{const t=u*4.42/d,ST=o.status||[[0,'인연을 불러오는 중'],[.42,'바쁜 날들 건너뛰는 중'],[1,'완료! 전원 접속']],Y0=o.from||2000,Y1=o.to||2026,APP=o.app||'인연.exe';
  R(0,0,480,270,BLUE);for(let y=0;y<250;y+=6)for(let x=(y/6%2)*6;x<480;x+=12)R(x,y,1,1,'#4B67F2');
  [['사진첩',18,'#FFD23F'],['과제_최종',62,'#FFD23F'],['과제_진짜최종',106,'#FFD23F'],['mp3',150,'#FFD23F']].forEach(([s,y,c])=>{R(34,y,11,4,c);R(34,y+3,28,17,c);R(34,y+6,28,1,'#C99512');PT(s,48,y+33,'#fff',{al:'center',sh:'#111B66'})});
  const p0=pr(t,.45,.7),p=pr(t,.95,3.45),q=p<.28?p*.6:lerp(.168,1,E.io((p-.28)/.72)*.35+((p-.28)/.72)*.65);const yr=Math.round(Y0+(Y1-Y0)*q),done=p>=1;
  bevel(0,250,480,20);bevel(3,252,44,16);PT('메뉴',14,264,INK,{f:'12px G11B'});bevel(400,252,77,16,'#B9BDC9');PT(yr+'년',438,264,INK,{al:'center'});bevel(52,252,96,16,'#B9BDC9');if(p0>0)PT(APP,60,264,INK);
  if(p0>0){const w=318*E.outQ(p0),h=196*E.outQ(p0),sh=done?Math.round(Math.sin(t*60)*2*(1-pr(t,3.45,3.8))):0,x=262-w/2+sh,y=126-h/2;
    if(p0<1){bevel(x,y,w,h)}else{win(x,y,w,h,APP);
      // viewport
      R(x+10,y+26,298,92,INK);R(x+11,y+27,296,90,P.sky);const sc=t*70*(.3+q);
      sg.save();sg.beginPath();sg.rect(x+11,y+27,296,90);sg.clip();for(let i=0;i<5;i++)cloud(x+11+((i*79-sc*.12)%330+330)%330-26,y+36+(i%2)*13,.8);
      for(let i=0;i<7;i++){const bx=x+((i*62-sc*.5)%434+434)%434-60,bh=24+rnd(i)*26;R(bx,y+96-bh,34,bh,i%2?'#C98E6B':'#D9B48A');for(let a=0;a<3;a++)for(let b=0;b<3;b++)R(bx+5+a*9,y+101-bh+b*9,5,5,'#3B5FA8');}
      R(x+11,y+96,296,21,P.grass);for(let i=0;i<26;i++)R(x+11+((i*13-sc*1.6)%338+338)%338-10,y+100+(i%3)*5,6,1,P.grass2);
      pxHorse(x+158,y+76,gallop(t),{body:RED,dark:'#9E2410',mane:INK,hoof:INK,eye:'#fff'},.42);sg.restore();
      // year + bar
      PT(String(yr),x+159,y+146,done?RED2:INK,{f:'28px G14',al:'center'});
      bevel(x+18,y+152,282,16,'#fff');const nb=Math.floor(26*q);for(let i=0;i<nb;i++)R(x+22+i*10.6,y+155,8,10,done?RED:'#2A45DB');
      let s=ST[0][1];for(const[a,b]of ST)if(p>=a)s=b;const dots=done?'':'.'.repeat(1+Math.floor(t*3)%3);PT(s+dots,x+159,y+184,INK,{al:'center',f:'12px G11'});}}
  // cursor
  const mx=lerp(330,236,E.io(pr(t,.1,.45))),my=lerp(232,150,E.io(pr(t,.1,.45)));if(t<.8)for(let i=0;i<11;i++){const w=i<8?i+1:3;R(mx-1,my+i-1,w+2,3,INK)}if(t<.8)for(let i=0;i<11;i++)R(mx,my+i,i<8?i+1:3,1,'#fff');
  const z=1+E.in(pr(t,3.75,4.42))*6;blit(z,262,104);
  g.fillStyle='rgba(8,10,40,.10)';for(let y=0;y<H;y+=8)g.fillRect(0,y,W,3);
  const on=pr(t,0,.3);if(on<1){g.fillStyle='#05060F';const hh=H/2*(1-E.outQ(on));g.fillRect(0,0,W,hh);g.fillRect(0,H-hh,W,hh);}
  const fl=pr(t,4.15,4.42);if(fl>0){g.fillStyle=`rgba(255,255,255,${fl*fl})`;g.fillRect(0,0,W,H)}
};
// 잔디밭에 둘러앉은 7명, 떠오르는 말풍선
const RING=[[178,176],[206,164],[238,160],[270,164],[298,176],[214,196],[262,196]];
const pxLawn=(o={})=>(u,d)=>{const DREAM=o.bubbles||['세계 일주!','밴드 하자','창업 어때?','유럽 배낭!','일단 한 잔','내일부터!'];
  R(0,0,480,270,P.sky);R(0,90,480,60,'#B6DCFF');for(let i=0;i<5;i++)cloud(((i*127+u*6)%560)-50,18+(i%3)*17,1.1);
  // lecture hall
  R(70,46,250,92,P.wall);R(70,42,250,6,P.wall2);R(176,26,40,22,P.wall);R(172,22,48,5,P.wall2);R(189,30,14,14,'#fff');R(195,33,2,5,INK);R(196,37,4,1,INK);
  for(let r=0;r<3;r++)for(let c=0;c<11;c++){const x=79+c*22,y=55+r*25;if(c==5&&r==2)continue;R(x,y,13,15,P.glass);R(x,y,13,3,'#7FA6E8');R(x+6,y,1,15,P.wall)}
  R(186,108,22,30,'#5A3A22');R(196,108,1,30,INK);R(172,92,50,15,'#F4F4F0');R(172,92,50,1,'#B98F66');PT('강 의 동',197,104,INK,{al:'center',f:'12px G11B'});
  R(0,138,480,132,P.grass);for(let i=0;i<90;i++)R(rnd(i)*480,142+rnd(i+200)*126,4,1,P.grass2);
  [[26,60],[360,52],[420,70]].forEach(([x,y],i)=>{const s=Math.round(Math.sin(u*1.4+i));R(x+14,y+40,8,42,P.wood);R(x+s,y+6,36,36,'#F39DB6');R(x+6+s,y-4,24,12,'#F7B7C9');R(x-5+s,y+16,46,16,'#EE87A6')});
  for(let i=0;i<24;i++)R((rnd(i)*520+u*(10+rnd(i+4)*14))%490,(rnd(i+60)*270+u*(14+rnd(i)*12))%270,2,2,'#F7B7C9');
  // mat + snacks
  R(166,180,146,34,'#E8EEF4');R(166,180,146,2,'#9FB4CC');[[206,196],[230,200],[254,194],[276,200]].forEach(([x,y],i)=>{R(x,y,5,10,i%2?'#2E7D46':'#E8B23A');R(x+1,y-3,3,3,i%2?'#2E7D46':'#E8B23A')});R(238,206,14,6,'#D8532F');
  RING.forEach(([x,y],i)=>{const p=E.back(pr(u,.15+i*.12,.45+i*.12));if(p>0)sitter(x-5,y-8+Math.round((1-p)*30),i,u,{laugh:u>2.2,bounce:u>4.3})});
  // pipe dreams float up as clouds
  DREAM.forEach((s,i)=>{const a=4.1+i*.62,p=pr(u,a,a+3.1);if(p<=0||p>=1)return;const x=[136,306,212,356,300,146][i]+Math.sin(u*1.6+i)*5,y=lerp(156,88+(i%2)*17,E.out(p)),w=sg.font='12px G11',ww=sg.measureText(s).width+14;
    R(x-ww/2+3,y-12,ww-6,18,'#fff');R(x-ww/2,y-9,ww,12,'#fff');R(x-ww/2+8,y-15,ww*.45,5,'#fff');R(x-2,y+9,4,3,'#fff');R(x-4,y+15,2,2,'#fff');PT(s,x,y+1,INK,{al:'center'})});
  const z=lerp(1.08,1.5,E.io(pr(u,0,d)))+E.in(pr(u,d-.45,d))*2;blit(z,238,158);
};
// 시험 기간 도서관
const pxLibrary=(o={})=>(u,d)=>{
  R(0,0,480,270,'#2C2A3E');R(0,0,480,186,'#3A3652');
  for(let r=0;r<3;r++){const y=14+r*52;R(16,y+38,448,5,P.wood);for(let i=0;i<54;i++){const h=20+rnd(i+r*70)*16;R(20+i*8.2,y+38-h,6,h,['#B8463A','#3E6FB8','#D6B24A','#4C8C63','#CFCBD8','#7A4E9A'][Math.floor(rnd(i*3+r)*6)])}}
  // moon window
  R(336,24,104,96,'#1B1A2A');R(340,28,96,88,'#1E2F66');R(386,28,3,88,'#1B1A2A');R(340,70,96,3,'#1B1A2A');R(404,38,15,15,'#FFF2B8');R(400,36,9,11,'#1E2F66');
  R(0,186,480,84,'#6B4630');R(0,186,480,5,'#8A5A36');
  [[92,1],[196,3],[306,0]].forEach(([x,i],k)=>{const nod=k==1?Math.round((Math.sin(u*2.2)+1)*4):0;sg.save();sg.translate(x,140+nod);sg.scale(2,2);R(-7,10,24,15,SHIRT[[2,5,0][k]]);head(0,0,{long:i==1,glass:k!=2,blink:k==1||((u+k)%1.6)<.25});R(1,7,2,1,'#8E86B5');R(6,7,2,1,'#8E86B5');sg.restore();
    R(x-26,196,64,9,'#EDEFF3');R(x+5,196,2,9,'#9AA3B5');for(let j=0;j<4+k;j++)R(x+46-(j%2)*3,200-j*7,30,6,['#B8463A','#3E6FB8','#D6B24A','#4C8C63','#CFCBD8','#7A4E9A'][(j+k)%6]);R(x-42,192,9,12,'#F4F4F0');R(x-42,192,9,2,'#5A3A22');
    for(let j=0;j<3;j++){const q=((u*.7+j*.33+k*.2)%1);R(x-38+Math.sin(q*9)*2,188-q*16,2,3,'rgba(255,255,255,.5)')}});
  for(let j=0;j<3;j++){const q=((u*.55+j*.34)%1);PT('Z',222+j*9+q*10,132-q*38,'#fff',{f:(12)+'px G11B'})}
  R(196,10,96,24,'#F7F4E8');R(196,10,96,2,'#D8D0B4');R(241,7,6,6,RED);PT(o.sign||'중간고사 D-1',244,27,RED,{al:'center',f:'12px G11B'});blit(lerp(1.16,1,E.io(pr(u,0,d))),240,110);
};
// 축제 무대
const pxFestival=(o={})=>(u,d,t)=>{
  const k=pulse(t,1,0,5);R(0,0,480,270,'#1A1236');for(let i=0;i<40;i++)R(rnd(i)*480,rnd(i+9)*110,1,1,'#fff');
  ['#E03A1E','#FFD23F','#3BC3FF','#FF6FB0'].forEach((c,i)=>{const x=90+i*100,a=Math.sin(u*2.4+i*1.3)*60;sg.globalAlpha=.20+.16*k;sg.fillStyle=c;sg.beginPath();sg.moveTo(x,22);sg.lineTo(x+a-34,190);sg.lineTo(x+a+34,190);sg.fill();sg.globalAlpha=1;R(x-5,16,10,9,'#555');});
  R(56,14,368,4,'#777');R(56,14,5,176,'#777');R(419,14,5,176,'#777');R(108,28,264,24,RED);PT(o.banner||'제○회 대동제 노래자랑',240,44,'#fff',{al:'center',f:'12px G11B'});
  R(56,178,368,20,'#5A3A22');R(56,178,368,3,'#8A5A36');
  [[150,4],[226,0],[302,6]].forEach(([x,i],q)=>{const b=Math.round(k*4*(q==1?1.5:1));sg.save();sg.translate(x,116-b);sg.scale(2,2);R(-3,10,15,14,SHIRT[[2,0,6][q]]);R(-1,24,5,8+b/2,'#33415E');R(6,24,5,8+b/2,'#33415E');head(0,0,{laugh:1,glass:q==2});
    if(q==1){R(11,12,6,2,P.skin);R(12,8,3,3,'#888');R(13,11,1,4,'#333')}else{R(-6,16,20,4,q?'#C9542B':'#E8B23A');R(-9,14,7,9,q?'#C9542B':'#E8B23A');R(14,16,10,2,'#5A3A22')}sg.restore();});
  ['♪','♬','♩','♪','♬'].forEach((s,i)=>{const q=(u*.6+i*.2)%1;PT(s,262+i*26+Math.sin(u*5+i)*8,122-q*52,['#FFD23F','#3BC3FF','#FF6FB0'][i%3],{f:'24px G11B'})});
  for(let i=0;i<26;i++){const x=i*19+(i%2)*4,b=Math.round(Math.abs(Math.sin(u*6.4+i*1.1))*6),y=224+(i%3)*9-b;R(x,y,13,60,'#0E0A20');R(x+2,y-9,9,10,'#0E0A20');if(i%3==0){R(x-2,y-20,3,16,'#0E0A20');R(x-3,y-25,5,6,i%2?'#FFD23F':'#3BC3FF')}}
  blit(1.02+.025*k,240,135);
};
// 단체 사진 자세의 7명. 실제 단체 사진의 사람 수·자리·옷 색에 맞춰 L과 SHIRT를 고치면
// 흰 섬광 뒤 depix()로 진짜 사진이 나타날 때 두 그림이 이어진다.
function pxGroup(u){
  R(0,0,480,270,'#CDBFA8');for(let y=0;y<200;y+=14)R(0,y,480,1,'#C4B59C');R(220,40,56,96,INK);R(222,42,52,92,'#EDE6D8');R(226,52,44,18,'#8FB0B5');R(226,74,44,14,'#4E7FA0');R(226,90,44,12,'#E0A95A');R(228,108,38,18,'#D8472F');
  R(10,138,150,3,'#888');for(let i=0;i<7;i++)R(14+i*20,141,18,60,['#D8D2CB','#22232B','#2B2D3A','#22232B','#6B5A4A','#22232B','#22232B'][i]);
  const L=[[214,158,3],[300,150,4],[160,178,2],[108,184,1],[346,180,5],[34,174,0],[398,180,6]];
  L.forEach(([x,y,i],k)=>{const b=Math.round(Math.abs(Math.sin(u*5+k))*1.5);sg.save();sg.translate(x,y-b);sg.scale(3.4,3.4);R(-4,10,18,30,SHIRT[[0,1,2,3,4,5,6][i]]);head(0,0,{long:i==1||i==2,glass:i==3||i==5||i==6,laugh:i==1||i==3});
    if(i<4){R(12,8,2,6,P.skin);R(12,4,1,4,P.skin);R(14,4,1,4,P.skin)}sg.restore();});
  R(90,236,330,34,'#4A2A1C');R(90,236,330,3,'#6B4630');[[150,238],[210,232],[262,240],[318,236]].forEach(([x,y],i)=>{R(x,y,34,8,'#EDEFF3');R(x+6,y-2,22,4,['#C9542B','#4C8C63','#D6B24A','#B8463A'][i])});R(242,220,7,26,'#E8B23A');R(243,214,5,7,'#2B57C9');
}
