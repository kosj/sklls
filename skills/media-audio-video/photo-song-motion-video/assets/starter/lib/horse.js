// Procedural galloping horse. drawHorse(ctx, phase 0..1, {body, dark, mane, line})
// Local units: withers height ~ 100, origin at barrel centre, faces right (+x), y down.
(function(){
const R=Math.PI/180;
function key(tab,t){ // periodic smooth keyframes [[t,v],...]
  t=((t%1)+1)%1; const n=tab.length;
  for(let i=0;i<n;i++){
    const a=tab[i],b=tab[(i+1)%n]; const t0=a[0],t1=b[0]+(i==n-1?1:0);
    let tt=t; if(i==n-1&&t<a[0]) tt=t+1;
    if(tt>=t0&&tt<t1){ const p0=tab[(i+n-1)%n][1],p3=tab[(i+2)%n][1]; const u=(tt-t0)/(t1-t0);
      const m0=(b[1]-p0)*.5,m1=(p3-a[1])*.5; const u2=u*u,u3=u2*u;
      return (2*u3-3*u2+1)*a[1]+(u3-2*u2+u)*m0*.8+(-2*u3+3*u2)*b[1]+(u3-u2)*m1*.8; }
  } return tab[0][1];
}
// angles from straight-down, + = forward (right). phase 0 = hoof lands
const FORE={up:[[0,30],[.14,2],[.28,-30],[.42,-22],[.58,28],[.74,58],[.88,50]],
  knee:[[0,0],[.14,0],[.28,-6],[.42,-82],[.58,-108],[.74,-52],[.88,-6]],
  past:[[0,28],[.14,40],[.28,-8],[.42,-58],[.58,-60],[.74,-30],[.88,12]]};
const HIND={up:[[0,42],[.14,16],[.28,-14],[.42,-10],[.58,30],[.74,58],[.88,56]],
  gas:[[0,-30],[.14,-34],[.28,-46],[.42,-78],[.58,-84],[.74,-52],[.88,-30]],
  can:[[0,14],[.14,2],[.28,-26],[.42,-44],[.58,-8],[.74,14],[.88,24]],
  past:[[0,40],[.14,36],[.28,-22],[.42,-80],[.58,-66],[.74,-22],[.88,20]]};
function seg(p,len,ang){return [p[0]+Math.sin(ang*R)*len,p[1]+Math.cos(ang*R)*len];}
function limb(c,pts,ws){ // tapered limb as a filled hull of quads + circles
  for(let i=0;i<pts.length-1;i++){const a=pts[i],b=pts[i+1],wa=ws[i]/2,wb=ws[i+1]/2;
    const dx=b[0]-a[0],dy=b[1]-a[1],l=Math.hypot(dx,dy)||1,nx=-dy/l,ny=dx/l;
    c.beginPath();c.moveTo(a[0]+nx*wa,a[1]+ny*wa);c.lineTo(b[0]+nx*wb,b[1]+ny*wb);c.lineTo(b[0]-nx*wb,b[1]-ny*wb);c.lineTo(a[0]-nx*wa,a[1]-ny*wa);c.closePath();c.fill();
    c.beginPath();c.arc(b[0],b[1],wb,0,7);c.fill();c.beginPath();c.arc(a[0],a[1],wa,0,7);c.fill();}
}
function hoof(c,p,ang,col){c.save();c.translate(p[0],p[1]);c.rotate(-ang*R*.9);c.fillStyle=col;c.beginPath();c.moveTo(-3,-2);c.lineTo(3.2,-2);c.lineTo(6.4,6);c.lineTo(-4.2,6);c.closePath();c.fill();c.restore();}
function fore(c,s,ph,col,hc){const u=key(FORE.up,ph),k=u+key(FORE.knee,ph),p=key(FORE.past,ph)+k*.45;
  const a=seg(s,27,u),b=seg(a,22,k),d=seg(b,8,p);c.fillStyle=col;limb(c,[s,a,b,d],[17,8.6,5.8,5.4]);hoof(c,d,p,hc);}
function hind(c,s,ph,col,hc){const u=key(HIND.up,ph),g=key(HIND.gas,ph)+u*.35,k=key(HIND.can,ph),p=key(HIND.past,ph);
  const a=seg(s,24,u),b=seg(a,25,g),d=seg(b,21,k),e=seg(d,8,p);c.fillStyle=col;limb(c,[s,a,b,d,e],[30,17,8.4,6,5.6]);hoof(c,e,p,hc);}
window.drawHorse=function(c,ph,o){
  o=Object.assign({body:'#E8391D',dark:'#A8240F',mane:'#14131A',hoof:'#14131A'},o||{});
  ph=((ph%1)+1)%1; const w=2*Math.PI;
  const bob=Math.sin(ph*w+.6)*3.2, pitch=Math.sin(ph*w-1.0)*4.5;
  c.save();c.translate(0,bob);c.rotate(pitch*R);c.lineJoin='round';c.lineCap='round';
  const sh=[30,8],hp=[-35,2];
  // far legs
  hind(c,[hp[0]+4,hp[1]],ph+.12,o.dark,o.hoof); fore(c,[sh[0]+3,sh[1]],ph+.12-.42,o.dark,o.hoof);
  // tail
  const ts=(k)=>Math.sin(ph*w-k*1.5)*5*k;
  c.fillStyle=o.mane;c.beginPath();c.moveTo(-50,-17);
  c.bezierCurveTo(-64,-30+ts(.4),-80,-26+ts(.9),-112,-12+ts(1.6));
  c.bezierCurveTo(-98,-13+ts(1.4),-96,-8+ts(1.3),-104,2+ts(1.7));
  c.bezierCurveTo(-88,-4+ts(1.1),-82,-2+ts(1),-86,8+ts(1.4));
  c.bezierCurveTo(-72,-8+ts(.6),-60,-8,-50,-5);c.closePath();c.fill();
  // neck/head swing
  const nk=Math.sin(ph*w-1.5)*5;
  c.save();c.translate(34,-8);c.rotate(nk*R);
  // mane behind neck
  c.fillStyle=o.mane;
  for(let i=0;i<7;i++){const f=i/6,x=-4+f*37,y=-12-f*35;const wv=Math.sin(ph*w-i*.55)*5;
    c.beginPath();c.moveTo(x+6,y+7);c.quadraticCurveTo(x-8,y-9+wv*.4,x-25+f*5,y-3+wv+f*2);c.quadraticCurveTo(x-11,y+5+wv*.5,x-5,y+15);c.closePath();c.fill();}
  // neck
  c.fillStyle=o.body;c.beginPath();c.moveTo(-14,-9);c.bezierCurveTo(0,-18,14,-36,28,-51);
  c.bezierCurveTo(31,-54,35,-55,38,-53);c.lineTo(45,-38);c.bezierCurveTo(34,-28,22,-10,17,6);c.bezierCurveTo(14,16,6,24,-2,26);c.lineTo(-18,18);c.closePath();c.fill();
  // head
  c.beginPath();c.moveTo(29,-52);c.bezierCurveTo(33,-56,40,-56,44,-53);c.lineTo(66,-34);c.bezierCurveTo(70,-30,70,-25,66,-23);
  c.bezierCurveTo(62,-21,58,-23,55,-26);c.bezierCurveTo(50,-30,46,-31,42,-31);c.bezierCurveTo(34,-32,28,-42,29,-52);c.closePath();c.fill();
  // ears
  c.beginPath();c.moveTo(33,-53);c.lineTo(31,-65);c.lineTo(39,-55);c.closePath();c.fill();
  c.fillStyle=o.mane;c.beginPath();c.moveTo(36,-55);c.quadraticCurveTo(46,-54,50,-45+Math.sin(ph*w)*1.5);c.quadraticCurveTo(43,-49,36,-49);c.closePath();c.fill();
  // eye + nostril
  if(o.eye!==0){c.fillStyle=o.eye||'#fff';c.beginPath();c.arc(48,-43,1.9,0,7);c.fill();c.fillStyle=o.mane;c.beginPath();c.arc(65,-29.5,1.2,0,7);c.fill();}
  c.restore();
  // barrel
  c.fillStyle=o.body;c.beginPath();c.moveTo(-52,-12);
  c.bezierCurveTo(-50,-27,-32,-28,-18,-23);c.bezierCurveTo(-4,-18,8,-20,20,-24);c.bezierCurveTo(34,-28,48,-14,47,0);
  c.bezierCurveTo(46,15,34,21,20,20);c.bezierCurveTo(4,21,-8,13,-22,12);c.bezierCurveTo(-36,16,-54,8,-52,-12);c.closePath();c.fill();
  // near legs
  hind(c,hp,ph,o.body,o.hoof); fore(c,sh,ph-.42,o.body,o.hoof);
  c.restore();
};
})();
