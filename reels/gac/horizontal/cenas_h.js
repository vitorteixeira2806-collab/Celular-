//@@ const real=
const real=(n,t,o)=>{const u=t-o.t0,k=u/o.d,z=eio(P(u,o.zi??.05,o.zo??1.1)),on=1-flick(t,o.t0+(o.on??.1),1.1),kk=kick(t)*.010;return pl(n,{zoom:mx(o.z0??1.3,1.02,z)+.035*k+kk,dolly:.03*k,cam:[(o.dr||1)*(-.010+.020*k),0],c:o.c||[.70,.55],rv:[mx(.12,1.8,eio(P(u,o.r0??.2,o.r1??1.35))),.30,.6,1],amb:.03,hl:on*(o.hl??1.4)*(1+.25*kick(t)),bd:mx(.2,1.6,P(u,o.b0??99,(o.b0??99)+1.0)),bg2:.5,gain:o.g??1.06,con:1.03});};
//@@ const cut=
const cut=(n,t,t0,o={})=>{const u=t-t0,v=o.v??1;return pl(n,{zoom:(o.z||1.02)+.12*Math.exp(-u*7)+.05*u*v,dolly:.04*u*v,cam:[(o.dr||1)*(.010-.024*u*v),0],c:o.c||[.72,.56],gain:o.g??1.04,rv:PL[n].car?[9,.3,0,1]:[0,0,0,0],amb:1,hl:PL[n].car?1.2:0,...(o.x||{})});};
//@@ const TB=
const TB=[.95,1.05,.92],VP=[.795,.44],N=t=>({bg:[.021,.021,.026]});
const sk=t=>{let m=0;for(let j=0;j<8;j++)m=Math.max(m,kick(t-j/30)*Math.exp(-j*.17));return m;};
//@@ const S=[
const S=[ // [entrada, transição, tipo, opções, plano]
[0,0,0,{},t=>{const k=eo(P(t,2.35,3.1));return pl('p505',{zoom:mx(1.26,1.05,k)+.012*t,blur:(1-k)*.012,gain:mx(.34,1.18,k)*(1-.5*win(t,2.3,2.7,.1,.3)),c:[.72,.56]});}],
[4.40,.5,4,{glow:[1,.2,.2],ct:[.45,.5]},t=>{const k=(t-4.4)/2.8;return pl('vazia',{zoom:1.04+.10*k,dolly:.05*k,cam:[-.010+.020*k,0],c:[.45,.52],gain:1.16});}],
[6.95,.45,0,{},t=>pl('vazia',{zoom:1.18,c:[.45,.52],gain:.13,blur:.01})],
[10.5,.12,0,{},N],
[16.485,.01,0,{},t=>{const k=eo(P(t,16.5,20));return pl('gz',{zoom:mx(1.55,1.04,k),dolly:.012*(1-k),cam:[.003*(1-k),0],c:[.5,.55],gain:1.25,con:1.08,sat:1.05});}],
[19.95,.45,3,{dir:-1},N],
[21.85,.85,1,{glow:[1.5,.62,.2]},t=>{const k=(t-21.9)/5;return pl('w54',{zoom:1.03+.09*k+.01*kick(t),dolly:.05*k,cam:[.012-.024*k,0],c:[.66,.55],gain:1.22});}],
[26.6,.5,3,{dir:1},t=>{const k=(t-26.6)/3.5;return pl('vazia',{zoom:1.04+.04*k,c:[.6,.5],gain:1.08});}],
[29.45,1.15,1,{diff:1,glow:[1.5,.5,.3]},t=>{const k=(t-26.6)/3.5,d=eio(P(t,30.5,31.0));return pl('viva',{zoom:1.04+.04*k,c:[.6,.5],gain:mx(1.14,.24,d),blur:.006*d});}],
[33.0,.42,4,{glow:[1,.3,.3]},t=>pl('viva',{zoom:1.35+.03*(t-33),gain:.17,blur:.014})],
[35.985,.01,0,{},N],
[38.62,.4,4,{glow:[1.2,.6,.4],ct:VP},t=>{const k=(t-38.6)/1.4;return pl('linha',{zoom:1.30+.07*k+.02*sk(t),dolly:.05*k,c:[.80,.995],gain:1.15});}],
[39.72,.3,3,{dir:2},N],
[41.45,.35,4,{glow:[.3,.9,1.1],ct:VP},t=>{const k=(t-41.4)/2.6;return pl('linha',{zoom:1.03+.50*ei(k)+.02*sk(t),dolly:.12*k,c:VP,gain:1.1});}],
[43.985,.01,0,{},t=>real('ga5',t,{t0:43.97,d:4.6,r0:.0,r1:1.35,z0:1.4,zo:1.6,b0:2.6})],
[48.25,.35,3,{dir:1},N],
[49.95,.4,4,{glow:[.3,.9,1.2]},t=>real('aiony',t,{t0:49.95,d:3.4,r0:.05,r1:1.15,z0:1.35,dr:-1,b0:1.5})],
[52.85,.4,0,{},N],
[55.45,.4,3,{dir:1},t=>{const sh=t>57.98&&t<60?.003*P(t,58.08,59.98):0;const p=real('ssr',t,{t0:55.5,d:6.4,r0:.2,r1:1.6,z0:1.6,zo:1.9,c:[.70,.56],on:.05,hl:1.7,b0:4.5});p.zoom+=.05*eo(P(t,60,60.18))*(1-P(t,60.18,61.5));p.cam=[p.cam[0]+Math.sin(t*91)*sh,Math.cos(t*77)*sh];return p;}],
[61.62,.32,3,{dir:1},t=>{const k=(t-61.6)/2;return pl('robo',{zoom:1.04+.06*k,dolly:.05*k,cam:[-.010+.020*k,Math.abs(Math.sin(t*6.283))*.003],c:[.70,.5],gain:1.14});}],
[63.5,.5,3,{dir:-2},t=>{const k=(t-63.5)/4.6;return pl('gz',{zoom:1.36-.26*k,dolly:.010*k,cam:[.004-.008*k,0],pan:[.010-.020*k,.012-.020*k],c:[.55,.56],gain:1.12,con:1.08});}],
[67.985,.01,0,{},N],
[78.98,.02,0,{},t=>cut('aionv',t,79)],[79.48,.02,0,{},t=>cut('aiony',t,79.5,{dr:-1})],[79.98,.02,0,{},t=>cut('aiones',t,80)],[80.48,.02,0,{},t=>cut('ht',t,80.5,{dr:-1})],[80.98,.02,0,{},t=>cut('gs4',t,81)],
[81.62,.35,0,{},N],
[86.85,.45,4,{glow:[.4,1,.7],ct:[.69,.45]},t=>{const k=(t-86.9)/1.6;return pl('linha',{zoom:1.03+.05*k+.012*kick(t),dolly:.05*k,cam:[.008-.016*k,0],c:VP,gain:1.12,tint:TB});}],
[88.485,.01,0,{},t=>{const k=(t-88.5)/1.5;return pl('linha',{zoom:1.40+.10*Math.exp(-(t-88.5)*7)+.07*k,dolly:.05*k,cam:[.01*k,0],c:[.62,.74],gain:1.16,tint:TB});}],
[89.985,.01,0,{},t=>{const k=(t-90)/2;return pl('linha',{zoom:1.24+.10*Math.exp(-(t-90)*7)-.07*k,dolly:.04*k,cam:[-.010+.018*k,0],c:[.95,.46],gain:1.14,tint:TB});}],
[91.985,.01,0,{},t=>pl('gz',{zoom:1.12+.03*(t-92),gain:.26,blur:.010,c:[.5,.55]})],
[94.62,.4,4,{glow:[1.2,.5,.4],ct:[.70,.4]},t=>{const k=(t-94.6)/1.4;return pl('robo',{zoom:1.60+.14*k+.02*sk(t),dolly:.05*k,c:[.70,.12],gain:1.2});}],
[95.72,.3,3,{dir:2},t=>pl('vazia',{zoom:1.08+.02*(t-95.7),gain:.50})],[96.48,.3,3,{dir:-2},t=>pl('viva',{zoom:1.16-.05*(t-96.5),gain:.55})],
[97.45,.35,4,{glow:[1.2,.3,.2],ct:[.70,.5]},t=>cut('ssr',t,97.6,{c:[.70,.56],v:.25})],
[99.985,.01,0,{},t=>cut('ht',t,100)],[100.48,.02,0,{},t=>cut('ga5',t,100.5,{dr:-1,z:1.34,c:[.46,.62]})],[100.98,.02,0,{},t=>cut('aionv',t,101)],[101.48,.02,0,{},t=>cut('aiony',t,101.5,{dr:-1})],[101.98,.02,0,{},t=>cut('gs4',t,102,{z:1.50,c:[.41,.66]})],[102.48,.02,0,{},t=>cut('aiones',t,102.5,{dr:-1})],[102.98,.02,0,{},t=>cut('aionv',t,103,{z:1.62,c:[.41,.64]})],[103.48,.02,0,{},t=>cut('ht',t,103.5,{dr:-1,z:1.62,c:[.40,.64]})],
[103.985,.01,0,{},t=>{const k=(t-104)/1.6;return pl('w54',{zoom:1.03+.12*Math.exp(-(t-104)*6)+.06*k,dolly:.05*k,c:[.68,.55],gain:1.24});}],
[105.45,.5,3,{dir:-2},t=>{const k=(t-105.4)/2.6;return pl('gz',{zoom:1.44-.32*eo(k),dolly:.010*k,cam:[-.004+.008*k,0],pan:[-.010+.020*k,.024-.030*k],c:[.55,.56],gain:1.15,con:1.08});}],
[107.985,.01,0,{},N],
];
//@@ function globo(
function globo(x,t){const a=win(t,75.6,79.0,.5,.02);if(a<=0)return;const k=eio(P(t,75.9,77.5)),cc=gc(GZ,BR,k),l0=cc[0]+6,b0=cc[1]*.8,z=ei(P(t,77.9,79)),r=425*(.86+.14*eo(P(t,75.6,76.4)))*(1+z*1.8),cx=mx(1300,1250,z),cy=505;x.save();x.globalAlpha=a;const gr=x.createRadialGradient(cx-r*.3,cy-r*.4,r*.1,cx,cy,r);gr.addColorStop(0,'rgba(44,16,24,1)');gr.addColorStop(1,'rgba(9,7,12,1)');x.fillStyle=gr;x.beginPath();x.arc(cx,cy,r,0,7);x.fill();x.globalCompositeOperation='lighter';const at=x.createRadialGradient(cx,cy,r*.94,cx,cy,r*1.12);const col=cm(RD,CY,k);at.addColorStop(0,c(col,0));at.addColorStop(.36,c(col,.30));at.addColorStop(1,c(col,0));x.fillStyle=at;x.beginPath();x.arc(cx,cy,r*1.12,0,7);x.arc(cx,cy,r*.94,7,0,true);x.fill();
 const g=G.globe;for(let i=0;i<g.length;i+=2){const p=sph(g[i],g[i+1],l0,b0,r,cx,cy);if(p[2]<.03||p[0]<-9||p[0]>W+9||p[1]<-9||p[1]>H+9)continue;x.fillStyle=c(cm(col,WH,.35),(.14+.75*p[2])*.8);const s=(1.3+1.5*p[2])*(1+z*.9);x.fillRect(p[0]-s,p[1]-s,2*s,2*s);}
 const pts=[],n=70,e=eio(P(t,76.0,77.32));let tip;for(let i=0;i<=n;i++){const u=i/n*e,q=gc(GZ,BR,u),h=1+.045*Math.sin(Math.PI*u),p=sph(q[0],q[1],l0,b0,r*h,cx,cy);if(p[2]>0)pts.push([p[0],p[1]]);tip=p;}if(pts.length>2)line(x,pts,1,CY,7,{});if(e<1&&e>0)glow(x,tip[0],tip[1],90,CY,1);if(t>77.3){const p=sph(BR[0],BR[1],l0,b0,r,cx,cy);for(let i=0;i<3;i++){const q=((t-77.3)*.9+i/3)%1;x.strokeStyle=c(CY,(1-q)*.9);x.lineWidth=5;x.beginPath();x.arc(p[0],p[1],20+q*200,0,7);x.stroke();}glow(x,p[0],p[1],120,CY,1);}x.restore();}
//@@ function brasil(
function brasil(x,t){const a=win(t,81.6,87.25,.35,.3);if(a<=0)return;const z=eio(P(t,85.0,86.7)),k=mx(20.5,46,z),l0=mx(-54,BR[0],z),b0=mx(-14.5,BR[1],z),cx=mx(1390,1400,z),cy=mx(500,500,z),L0=870,M=(lo,la)=>[cx+(lo-l0)*k*.97,cy-(la-b0)*k],fill=eio(P(t,81.75,83.0)),g=G.br;x.save();
 for(let i=0;i<g.length;i+=2){const[X0,Y0]=M(g[i],g[i+1]);if(X0<L0||X0>W+9||Y0<-9||Y0>H+9)continue;const d=Math.hypot(g[i]-BR[0],g[i+1]-BR[1]),on=rnd(i*3.1)<fill*.9+.05?1:0,wv2=Math.exp(-(((t-81.7)*26-d)**2)/9)+(t>86.9?Math.exp(-(((t-86.95)*40-d)**2)/9):0),e=cl((X0-L0)/mx(20,160,cl(z*3)))*mx(1,cl((640-Math.hypot(X0-cx,Y0-cy))/360),cl(z*1.4));x.fillStyle=c(cm(cm([90,40,50],CY,on*.92),WH,cl(wv2)),a*e*(.46+.54*on+.5*wv2));const s=mx(5.2,11.5,z)*.5*(1+.6*wv2);x.beginPath();x.arc(X0,Y0,s,0,7);x.fill();}
 if(t>84.7){const p=M(...BR),q0=eo5(P(t,84.75,85.15));x.globalCompositeOperation='lighter';for(let i=0;i<3;i++){const f=((t-84.75)*.9+i/3)%1;x.strokeStyle=c(RD,(1-f)*.9*q0*a);x.lineWidth=5;x.beginPath();x.arc(p[0],p[1],16+f*170,0,7);x.stroke();}glow(x,p[0],p[1],120*q0*(1+.25*kick(t)),RD,a*q0);}if(t>86.3){const p=M(...BR),q=eo5(P(t,86.45,86.9)),L=p[1]*q;const gr=x.createLinearGradient(0,p[1]-L,0,p[1]);gr.addColorStop(0,c(RD,0));gr.addColorStop(1,c([255,150,150],a));x.fillStyle=gr;x.fillRect(p[0]-4,p[1]-L,8,L);glow(x,p[0],p[1],150*q,RD,a);}x.restore();}
//@@ function abertura(
function abertura(x,t){if(t>11.99)return;const FY=540;
 if(t>4.4&&t<7.2)dust(x,t,.5*win(t,4.4,7.2),[190,210,230],90,20);
 if(t>.0&&t<10.62)ecg(x,t,mx(mx(818,846,P(t,6.9,7.3)),FY,eio(P(t,10.15,10.6))),mx(120,104,P(t,6.9,7.3))*(1-P(t,10.3,10.6)),{bt:BT1,w:6,a:win(t,.1,20,.4,.1),r:70+30*kick(t)});
 if(t<4.6){const u=t,go=ei(P(t,2.0,2.55)),a=u*8.2*(1-.18*u)+.35,r=mx(312,280,eo(P(t,0,.5)))*(1+go*2.6);dust(x,t,.4,WH,70,-18);if(go<1){const Y0=425-18*Math.sin(t*2.6)+go*90,X0=mx(1385,1200,go);glow(x,X0,Y0,r*1.9,RD,.22);coin(x,X0,Y0,r,a,{a:1-P(t,2.4,2.55),tilt:-.14+.05*Math.sin(t)});}}
 if(t>=6.95&&t<10.6){const a=win(t,6.95,10.6,.2,.12);x.save();x.globalAlpha=a;x.textAlign='center';for(let i=0;i<82;i++){const col=i%41,X0=22+col*46.9,v=240+420*rnd(i*3.7),Y0=((rnd(i*1.3)*1420+v*(t-6.9))%1420)-60;setF(x,40,62,700);for(let j=0;j<6;j++){x.fillStyle=c(RD,(.42-.065*j)*(i>40?.5:1));x.fillText(String(Math.floor(rnd(i*17+j*5+Math.floor(t*9))*10)),X0,Y0-j*44);}}x.restore();
  const q=eo5(P(t,7.1,7.6)),d=ei(P(t,9.78,10.6));x.save();x.globalAlpha=a*(1-.85*P(t,10.0,10.45));box(x,'3',110,235+d*40,340*q,400,{w:150,col:c(RD),a:q});box(x,'BILHÕES',500,385+d*60,1310*mx(.4,1,q),250,{w:150,col:c(WH),a:P(t,7.35,7.5),cap:1});x.restore();}
 if(t>=10.62&&t<12){const k=P(t,10.62,11.95);const g=x.createLinearGradient(0,FY-34,0,FY+34);g.addColorStop(0,c(RD,0));g.addColorStop(.32,c(RD,.07));g.addColorStop(.5,c(RD,.42));g.addColorStop(.68,c(RD,.07));g.addColorStop(1,c(RD,0));x.fillStyle=g;x.fillRect(0,FY-34,W,68);x.fillStyle=c(cm(RD,WH,.30),1-.25*k);x.fillRect(0,FY-2.5,W,5);glow(x,1560,FY,60*(1-k)+10,RD,.9*(1-k));}}
//@@ function drop(
function drop(x,t){if(t<11.98||t>16.52)return;const u=t-12,k=kick(t),e=Math.exp(-u*3);
 if(t<14.66){const rh=300,sc=(u*150+90*e);for(let i=-1;i<6;i++){const y=((i*rh-sc)%(rh*6)+rh*6)%(rh*6)-rh;if(y>H)continue;box(x,'1997',-40+22*k*(i%2?1:-1),y+20,2000,rh-40,{w:150,stroke:c(RD,.55),lw:3,sx:1+.02*k});}
  x.fillStyle='rgba(6,6,7,.62)';x.fillRect(0,215,W,650);{const g=x.createLinearGradient(0,0,760,0);g.addColorStop(0,'rgba(6,6,7,.92)');g.addColorStop(.5,'rgba(6,6,7,.8)');g.addColorStop(1,'rgba(6,6,7,0)');x.fillStyle=g;x.fillRect(0,865,760,H-865);}const s=1+1.3*Math.exp(-u*11)+.035*k;for(const[dx,col]of[[-14-40*e,c(CY,.75)],[14+40*e,c(RD,.95)]]){x.save();x.globalCompositeOperation='lighter';box(x,'1997',170+dx,285,1580,510,{w:150,col,s});x.restore();}box(x,'1997',170,285,1580,510,{w:150,col:c(WH),s});
  wave(x,t,540,430,RD,{w:7,a:.95});wave(x,t,540,430,WH,{w:3,a:.6,lag:1});}
 else{const q=P(t,15.75,16.5);for(let i=9;i>0;i--)wave(x,t,540,400+i*20,cm(RD,CY,i/10),{lag:i,w:2.5,a:.55*(1-i/11),thin:1});const L=[['NO',14.68,110,130,360,210],['MEIO',14.80,540,130,800,210],['DA',14.98,1410,130,400,210],['CRISE',15.08,110,410,1700,430]];x.save();x.translate(960,485);x.scale(1+q*.35,1+q*.35);x.translate(-960,-485);L.forEach(([s,a,X0,Y0,w1,h],i)=>{const p=eo5(P(t,a,a+.22));if(p>0){const j=(t>15.1&&i===3?Math.sin(t*63)*9:0);box(x,s,X0+j,Y0+(1-p)*60,w1*mx(.3,1,p),h,{w:150,col:i===3?c(RD):c(WH),a:p*(1-q)});}});x.restore();
  if(q>0){glow(x,960,540,1900*ei(q),RD,.9*q);line(x,[[960-1000*(1-q),540],[960+1000*(1-q),540]],1,WH,8,{});}}
 sparks(x,960,540,t,12.0,170,RD,{v:4200,life:1.5,g:300,w:5});sparks(x,960,540,t,12.0,120,CY,{v:3400,life:1.3,g:300,w:4,seed:5});}
//@@ function gac(
function gac(x,t){if(t<16.48||t>20.3)return;const z=ei(P(t,17.55,18.75)),L=[['G',16.5],['A',16.66],['C',16.82]],LX=[110,700,1290],LY=215,LW=520,LH=600,cx=LX[1]+.793*LW,cy=LY+.894*LH;
 if(z<1){const cv=IM.mask||(IM.mask=document.createElement('canvas'));if(cv.width!==W){cv.width=W;cv.height=H;}const m=cv.getContext('2d');m.setTransform(1,0,0,1,0,0);m.globalCompositeOperation='source-over';m.clearRect(0,0,W,H);const fl=.5*Math.exp(-(t-16.5)*5);m.fillStyle=`rgba(${6+60*fl|0},6,8,${1-P(t,18.45,18.75)})`;m.fillRect(0,0,W,H);m.globalCompositeOperation='destination-out';const Z=Math.exp(z*4.2);m.translate(cx,cy);m.scale(Z,Z);m.translate(-cx,-cy);L.forEach(([s,a],i)=>{const p=P(t,a-.03,a+.10);if(p>0)box(m,s,LX[i],LY,LW,LH,{w:150,col:'#000',s:mx(1.8,1,eo(p)),a:p});});x.drawImage(cv,0,0);
  x.save();x.translate(cx,cy);x.scale(Z,Z);x.translate(-cx,-cy);x.globalCompositeOperation='lighter';L.forEach(([s,a],i)=>{const p=P(t,a-.03,a+.10),h=Math.exp(-(t-a)*4);if(p>0&&z<.6)box(x,s,LX[i],LY,LW,LH,{w:150,stroke:c(i===1?CY:RD,(.35+.65*h)*(1-z/.6)),lw:3+6*h,s:mx(1.8,1,eo(p))});});x.restore();}
 L.forEach(([,a],i)=>sparks(x,LX[i]+LW/2,515,t,a,60,i===1?CY:RD,{v:2400,life:.9,g:200,w:4}));if(t>18.4)dust(x,t,.5*P(t,18.4,19),[255,210,150],60,-60);}
//@@ function rewind(
function rewind(x,t){if(t<19.9||t>22.75)return;const w=900,h=330,Y0=375,XC=510,D=1070;if(t>=22.06&&t<22.5){const m=mw(x,'1954',125),k=eio(P(t,22.1,22.46)),F=IM.d54||(IM.d54=(()=>{x.save();setF(x,200,125);x.textBaseline='alphabetic';const q=x.measureText('1954');x.restore();return[q.fontBoundingBoxAscent/200,q.fontBoundingBoxDescent/200];})()),px=218,by=136+px*(.5+(F[0]-F[1])/2);box(x,'1954',mx(XC,110-m[1]*px,k),mx(Y0,by-m[3]*px,k),mx(w,(m[1]+m[2])*px,k),mx(h,(m[3]+m[4])*px,k),{w:k<.02?150:125,col:c(WH)});}
 const pf=q=>mx(0,43,1-(1-cl(P(q,20.15,21.80)))**2.6),p=pf(t),a=1-P(t,22.02,22.2),v=Math.abs(pf(t+.03)-p);x.save();x.globalAlpha=a;for(let i=0;i<=43;i++){const dx=(p-i)*D;if(Math.abs(dx)>1500)continue;const f=Math.exp(-((dx/620)**2)),X0=XC+dx,s=String(1997-i);if(v>.2)for(let j=1;j<5;j++)box(x,s,X0-j*v*150,Y0,w,h,{w:150,col:c(WH,.06)});box(x,s,X0,Y0,w,h,{w:150,stroke:c(cm(RD,WH,f),.25+.6*f),lw:3});if(f>.3&&(i<43||t<22.06))box(x,s,X0,Y0,w,h,{w:150,col:c(WH,f*P(t,21.45,21.8)*.98)});}x.restore();line(x,[[XC,Y0+h+62],[XC+w,Y0+h+62]],1,RD,10,{a});radial(x,t,960,540,.35*(1-P(t,21.4,22)),{v:-1.6});}
//@@ function oficina(
function oficina(x,t){for(const[a,k]of[[22.5,0],[23,1],[23.5,0],[24,1],[24.5,0],[25,1],[25.5,0],[26,1],[104.05,0],[104.5,1],[105,0]])sparks(x,k?1585:1228,k?640:648,t,a,26,[255,140,45],{v:760,life:.75,g:1100,w:2.1,dir:-1.57,spread:4.2});if(t>21.9&&t<27)dust(x,t,.6*win(t,22,27),[255,170,90],80,-60);}
//@@ function honda(
function honda(x,t){if(t>26.6&&t<33.4){if(t<29.6)dust(x,t,.5*win(t,26.6,29.7),[180,210,235],90,18);sparks(x,1340,560,t,29.5,130,RD,{v:2600,life:1.2,g:400,w:4});grade(x,t,{a:30.7,b:33.3,t0:30.95,t1:32.4,C:200,L:50,x:112,y:452,d:8.5,s:6,c1:RD,c2:[255,170,150]});}
 if(t>33.0&&t<36.1){const a=win(t,33.0,36.02,.2,.05),k=kick(t),st=ei(P(t,35.5,36));x.save();x.globalAlpha=a;const w=[['HONDA',33.2,110,382,470,160,WH,-360],['GAC',33.35,650,272,620,380,RD,0],['TOYOTA',34.2,1340,382,470,160,WH,360]];w.forEach(([s,b,X0,y,w1,h,col,dx],i)=>{const p=eo5(P(t,b,b+.35));if(p>0)box(x,s,X0+(1-p)*dx+(i-1)*st*1500,y+(i===1?(1-p)*160:0),w1,h,{w:150,col:c(col),a:p,sx:1+.02*k+st*.3,sy:1+st*(i===1?.3:0)});});const p=P(t,34.3,34.9),YL=770;line(x,[[345,YL],[1575,YL]],eio(p),CY,7,{a:1-st});for(const[X0,b]of[[345,33.4],[960,33.5],[1575,34.4]]){const q=P(t,b,b+.2);glow(x,X0,YL,60*q*(1+.4*k),CY,q*(1-st));}x.restore();}}
//@@ function refrao(
function refrao(x,t){for(const o of[36,92]){const u=t-o;if(u<-.02||u>7.99)continue;const k=sk(t),f2=o===92;
 if(u<2.95){const z=eo5(P(u,0,.35)),out=ei(cl((u-2.35)/.4,0,1.3));radial(x,t,960,470,.5*(1-P(u,2.7,2.95)),{v:f2?1.8:.9,n:f2?150:100});const hu=eio(P(u,1.72,2.05));heart(x,t,960,470-52*hu,mx(140,f2?300:296,z)*(1-.07*hu)*(1+out*1.1),{k,a:1-P(u,2.66,2.94),ex:Math.max((f2?1.5:.9)*Math.exp(-u*(f2?4.5:6)),out*1.4),ry:f2?6.2832*eo(P(u,0,1.15))+.42*Math.sin(u*2.2-.8):Math.sin(u*1.5-.5)*.7});for(const[s,a,X0,Y0,w,h]of[['BATE',.10,90,374,510,186],['DE',.42,1322,300,186,124],['NOVO',.90,1322,456,508,170]]){const p=eo5(P(u,a-.04,a+.2));if(p>0)box(x,s,X0,Y0+(1-p)*50,w*mx(.45,1,p),h,{w:150,col:s==='NOVO'?c(RD):c(WH),a:p*(1-P(u,1.74,1.92)),s:1+.02*k});}}
 if(u>1.9&&u<3.95){const a=1-P(u,3.55,3.74),q=eo5(P(u,2.92,3.12));box(x,'CORAÇÃO',110,800,940*mx(.6,1,eo5(P(u,1.92,2.22))),180,{w:150,col:c(WH),a:a*P(u,1.92,2.04),cap:1});if(q>0){sparks(x,f2?1345:1300,f2?430:640,t,o+2.96,110,[255,150,60],{v:2300,life:1,g:900,w:2.8});box(x,'DE AÇO',1130,800,680,180,{w:150,col:c(RD),a:a*q,s:mx(1.5,1,q),cap:1});}}
 if(u>3.75&&u<5.65){const f=P(u,3.84,4.28),y=mx(60,640,ei(f)),im=u>4.28?Math.exp(-(u-4.28)*7):0,out=P(u,5.4,5.6),up=eo5(P(u,4.55,5.05)),cw=690,ch=300;
  if(u>3.8)box(x,'CAI',110,y,cw,ch*(1-.35*im),{w:150,col:c(RD),a:(1-.72*P(u,4.5,4.8))*(1-out),rot:.05*(1-f)});if(f<1)for(let j=1;j<6;j++)box(x,'CAI',110,y-j*60*f,cw,ch,{w:150,col:c(RD,.10),rot:.05*(1-f)});for(let i=0;i<14;i++)if(im>0.02)glow(x,110+cw*i/13,952+14*rnd(i),66*im,[200,190,185],.5*im);
  if(up>0){const y2=mx(960,235,up);x.save();x.beginPath();x.rect(0,0,W,1000);x.clip();box(x,'E',900,y2,112,190*mx(2.1,1,up),{w:150,col:c(WH),a:up*(1-out)});box(x,'LEVANTA',1072,y2,738,190*mx(2.1,1,up),{w:150,col:c(WH),a:up*(1-out)});x.restore();for(let i=0;i<40;i++){const X0=890+rnd(i)*930,q=((u-4.5)*1.8+rnd(i*3))%1;x.save();x.globalCompositeOperation='lighter';x.fillStyle=c(CY,.45*(1-q)*(1-out));x.fillRect(X0,1040-q*1000,4,150*(1-q));x.restore();}}}
 if(u>5.45&&u<7.99){const a=P(u,5.5,5.7),p=eo5(P(u,5.95,6.15)),q=eo5(P(u,6.95,7.12));if(!f2){radial(x,t,VP[0]*W,VP[1]*H,.95*a,{v:2.6,n:140});if(p>0)box(x,'APERTA',130,120+(1-p)*40,760,150,{w:150,col:c(WH),a:p,sk:-.16});if(q>0)box(x,'O PASSO',118,300,760,150,{w:150,col:c(RD),a:q,sk:-.16,s:mx(1.4,1,q)});}
  else{radial(x,t,1345,540,.95*a,{v:2.6,n:140});if(p>0)box(x,'APERTA',120,130+(1-p)*40,640,120,{w:150,col:c(WH),a:p,sk:-.16});if(q>0)box(x,'O PASSO',110,276,640,120,{w:150,col:c(WH),a:q,sk:-.16,s:mx(1.4,1,q)});}}}
 // segunda metade do refrão final
 const lado=()=>{const g=x.createLinearGradient(0,0,1000,0);g.addColorStop(0,'rgba(6,6,7,.72)');g.addColorStop(1,'rgba(6,6,7,0)');x.save();x.globalCompositeOperation='destination-over';x.fillStyle=g;x.fillRect(0,0,1000,H);x.restore();};
 const u=t-100;if(u>-.02&&u<4){const a=1-P(u,3.85,4);lado();
  for(const[s,b,X0,Y0,w,h,col,e]of[['BATE',.02,110,130,640,130,WH,1.95],['DE',.42,110,290,165,130,WH,1.95],['NOVO',.9,315,290,435,130,RD,1.95],['NÃO',1.98,110,130,295,130,WH,4],['VAI',2.24,455,130,295,130,WH,4],['PARAR',2.6,110,290,640,130,RD,4]]){if(u<b-.04||u>=e)continue;const p=eo5(P(u,b-.04,b+.16));box(x,s,X0,Y0+(1-p)*40,w,h,{w:150,col:c(col),a:p*a,s:mx(1.25,1,p),cap:s==='NÃO'});}}
 const v=t-104;if(v>-.02&&v<4.05){for(const[s,b,X0,Y0,w,h,col,e]of[['NASCEU',.08,110,180,700,150,WH,1.75],['NO',.58,110,408,195,150,WH,1.75],['CHÃO',.9,355,408,455,150,RD,1.75],['APRENDEU',1.86,110,180,660,112,WH,4],['A',2.5,110,334,145,180,WH,4],['VOAR',2.74,295,334,475,180,CY,4]]){if(v<b-.04||v>=e)continue;const p=eo5(P(v,b-.04,b+.18)),o=1-P(v,e-.15,e);box(x,s,X0,Y0+(1-p)*60*(s==='VOAR'?4:1),w,h,{w:150,col:c(col),a:p*o,s:1+.02*kick(t),cap:s==='CHÃO'});}}}
//@@ function eletrica(
function eletrica(x,t){if(t>48.3&&t<50.4){const a=win(t,48.35,50.22,.12,.30),f=Math.floor(t*15),B=[230,230,1460,520];x.save();x.globalAlpha=a;const on=t<48.75?0:1;const s=1+.03*kick(t)+(t>48.75?.5*Math.exp(-(t-48.75)*10):0);box(x,'2017',...B,{w:150,stroke:c(CY,.8),lw:4,s});if(on){const fl=rnd(f)>.25?1:.74;x.save();x.shadowColor=c(CY);x.shadowBlur=70;box(x,'2017',...B,{w:150,col:c(cm(CY,WH,.72),fl),s});x.restore();for(let i=0;i<6;i++)if(rnd(f*3.3+i)>.3)bolt(x,rnd(f+i*7)*W,i%2?-20:H+20,300+rnd(f*2+i)*1320,i%2?250:740,f*9.1+i*37,CY,5,.9);sparks(x,960,490,t,48.75,130,CY,{v:3000,life:1.1,g:300,w:4});}x.restore();}
 if(t>50&&t<50.7){const f=Math.floor(t*15);if(rnd(f*1.7)>.86)bolt(x,-20,560,W+20,600,f*3.1,CY,4,.7*(1-P(t,52.6,53)));}
 grade(x,t,{a:52.9,b:55.65,t0:52.2,t1:53.78,C:115,L:24,x:112,y:480,d:14.8,s:10.8,c1:CY,c2:[90,120,255]});if(t>53.7&&t<55.7)sparks(x,960,640,t,53.78,130,CY,{v:3000,life:1.1,g:300,w:4});}
//@@ function supercar(
function supercar(x,t){if(t<57.7||t>61.75)return;const s=cl((t-58.1)/1.9),v=100*(1-(1-s)**1.5),a=win(t,57.8,61.7,.2,.15),h=t>60?Math.exp(-(t-60)*5):0;x.save();x.globalAlpha=a;const g=x.createLinearGradient(0,0,1000,0);g.addColorStop(0,'rgba(6,6,7,.75)');g.addColorStop(1,'rgba(6,6,7,0)');x.save();x.globalCompositeOperation='destination-over';x.fillStyle=g;x.fillRect(0,0,1000,H);x.restore();
 if(s>0){const n=85;for(let i=0;i<n;i++){const q=i/n,on=q<=v/100,X1=110+q*1700;x.fillStyle=on?c(cm(CY,RD,q)):'rgba(255,255,255,.14)';x.fillRect(X1,132-44*q**1.4-10,12,22+44*q**1.4);}}
 const d=String(Math.round(v));setF(x,262,100);x.textAlign='left';x.textBaseline='alphabetic';x.fillStyle=c(WH);x.save();x.translate(110,392);x.scale(1+.06*h,1+.06*h);x.fillText(d,0,0);const wd=x.measureText(d.length<3?'00':d).width;x.restore();x.font='700 46px Archivo';x.fillStyle='rgba(246,243,238,.85)';x.fillText('km/h',110+wd*(1+.06*h)+20,392);setF(x,122,100);x.fillStyle=s>=1?c(RD):c(WH);x.fillText((s*1.9).toFixed(1).replace('.',',')+' s',114,506);
 if(s>0&&s<1){x.globalCompositeOperation='lighter';for(let i=0;i<70;i++){const y=560+rnd(i)*380,q=(rnd(i*3)+t*(1.2+2.6*s)*(.6+rnd(i*7)))%1;x.fillStyle=c(i%2?RD:CY,.5*s*Math.sin(q*3.14)*cl((2050-q*2500)/700));x.fillRect(2050-q*2500,y,160+460*s,2+3*rnd(i*9));}}x.restore();sparks(x,1345,560,t,60,150,RD,{v:3000,life:1.2,g:300,w:5});}
//@@ function robo(
function robo(x,t){const a=win(t,61.8,63.75,.15,.2);if(a<=0)return;const[L,T0,w,h]=RB;x.save();x.globalAlpha=a;const y=mx(T0+60,T0+h-10,(t*.9)%1);const g=x.createLinearGradient(0,y-110,0,y);g.addColorStop(0,c(CY,0));g.addColorStop(1,c(CY,.30));x.globalCompositeOperation='lighter';x.fillStyle=g;x.fillRect(L,y-110,w,110);x.fillStyle=c(CY,.9);x.fillRect(L,y,w,3);x.strokeStyle=c(CY,.95);x.lineWidth=6;const k=eo5(P(t,61.85,62.3)),q=30*(1-k);for(const[X0,Y0,sx,sy]of[[L-q,T0-q,1,1],[L+w+q,T0-q,-1,1],[L-q,T0+h+q,1,-1],[L+w+q,T0+h+q,-1,-1]]){x.beginPath();x.moveTo(X0+60*sx,Y0);x.lineTo(X0,Y0);x.lineTo(X0,Y0+60*sy);x.stroke();}x.restore();}
const RB=[1125,106,430,884];
//@@ function voo(
function voo(x,t){for(const[a,b,f]of[[63.75,67.98,0],[105.7,107.98,1]]){if(t<a||t>b)continue;const E=w=>f?eo(P(w,.05,.8)):eo(P(w,.02,.55)),O=w=>f?ei(P(w,.8,1)):ei(P(w,.78,1)),XX=w=>mx(f?960:1760,1375,E(w))+(f?0:O(w)*260),YY=w=>mx(1420,f?530:520,E(w))-O(w)*1050,u=(t-a)/(b-a),e=E(u),o=O(u);const X0=XX(u)+Math.sin(t*1.7)*16,Y0=YY(u)+Math.sin(t*2.4)*14,s=mx(.58,.48,e)*(1+o*.5),rot=mx(f?.20:-.20,0,e)+Math.sin(t*1.9)*.02+(f?-.16:.16)*o;const pts=[];const w0=mx(0,Math.max(0,u-.12),eio(P(u,.62,.80)));for(let i=0;i<=26;i++){const w=mx(w0,u,i/26);pts.push([XX(w),YY(w)+215]);}line(x,pts,1,f?CY:RD,7,{a:.85});const g=x.createRadialGradient(X0,Y0+220,10,X0,Y0+220,420);g.addColorStop(0,c(CY,.30));g.addColorStop(1,c(CY,0));x.save();x.globalCompositeOperation='lighter';x.fillStyle=g;x.fillRect(X0-420,Y0-200,840,840);x.restore();govy(x,t,X0,Y0,s,rot);dust(x,t,.6,CY,60,160);}}
//@@ function queda(
function queda(x,t){if(t<67.98)return;const a=win(t,67.94,76.05,.05,.35);if(a<=0)return;const y0=806;x.save();x.globalAlpha=a;x.textAlign='center';{const k=Math.max(0,...BT2.map(([b,m])=>t>b?1.5*m*Math.exp(-(t-b)*5):0)),e=ei(P(t,70.25,71.1)),dr=Math.max(0,t-70.9),mv=eio(P(t,69.7,70.5));heart(x,t,mx(960,1370,mv),450+22*dr*dr,mx(275,262,mv),{k,ry:.35*Math.sin(t*.7),ex:1.15*e+.10*dr,a:mx(.95,.20,P(t,70.35,71.2))*(1-P(t,74.9,75.8))});}if(t>71.3)for(let i=0;i<56;i++){const X0=30+rnd(i*2.1)*1860,q=((t-71.3)*(.35+.4*rnd(i))+rnd(i*7))%1;x.fillStyle=c(RD,.26*(1-q)*P(t,71.3,72));setF(x,26+30*rnd(i),62,700);x.fillText(String(Math.floor(rnd(i*5+Math.floor(t*7))*10)),X0,40+q*900);}
 const p=eo5(P(t,70.4,70.8));if(p>0)box(x,'2025',110,130,760*mx(.5,1,p),215,{w:150,col:c(cm(WH,[120,120,126],P(t,71.4,72.4))),a:p});
 x.restore();if(t<71.75)ecg(x,t,y0,170,{bt:BT2,w:6,a:a*(1-P(t,71.35,71.75)),v:640});if(t>71.4){const D=.05+.95*(1-(1-P(t,71.4,75.3))**2.2),q=[];for(let i=0;i<=80;i++){const u=i/80*D;q.push([960+u*860,300+(u<.12?0:470*eio(cl((u-.12)/.78)))+Math.sin(u*60)*6*(1-u)]);}x.save();for(let j=0;j<6;j++){x.save();x.beginPath();x.rect(j<5?930+j*26:1060,0,j<5?26:W,H);x.clip();line(x,q,1,RD,8,{a:a*P(t,71.4,71.65)*(j+1)/6,head:1,hs:11});x.restore();}x.restore();}}
//@@ function linhaBR(
function linhaBR(x,t){if(t>86.9&&t<92.05){for(const a of[87.5,88,88.5,89,89.5,90,90.5,91])sparks(x,rnd(a)>.5?1035:1490,rnd(a)>.5?705:850,t,a,30,[255,150,60],{v:950,life:.75,g:1200,w:2.4});}if(t>87.2&&t<89)sparks(x,1325,420,t,87.35,130,CY,{v:2200,life:1.3,g:500,w:4});}
//@@ function fim(
function fim(x,t){if(t<107.99)return;const a=1-P(t,116.4,116.95),CX=960,CY0=440;if(t<111.6){const u=t-108,o=ei(P(t,109.0,109.5)),r=mx(60,270,eo5(P(u,0,.5)));dust(x,t,.4,WH,70,-18);if(o<1){glow(x,CX,CY0,r*1.9,RD,.22);coin(x,CX,CY0,r*(1+o*.4),u*6.4+.2,{a:1-o});}
  if(t>109.1){const n=1600;x.save();x.globalCompositeOperation='lighter';for(let i=0;i<n;i++){const an=rnd(i*1.7)*6.283,rr=Math.sqrt(rnd(i*3.9))*250,p=eo(P(t,109.05+.35*rnd(i),110.2+.5*rnd(i*2.2))),cx=i%100,cy=Math.floor(i/100),tx=112+cx*17.1,ty=560+cy*17.1,X0=mx(CX+Math.cos(an)*rr,tx,p)+Math.sin(p*3.14)*180*(rnd(i*8)-.5),Y0=mx(CY0+Math.sin(an)*rr,ty,p)-Math.sin(p*3.14)*200*rnd(i*6);x.fillStyle=c(cm([255,235,205],i%3?RD:CY,p),(1-P(t,111.1,111.55))*(.4+.6*rnd(i)));x.fillRect(X0,Y0,9,7);}x.restore();sparks(x,700,330,t,110.42,130,RD,{v:2800,life:1.1,g:300,w:4});}}
 if(t>111.1){const k=Math.max(0,...BT3.map(([b,m])=>t>=b?m*Math.exp(-(t-b)*5):0));heart(x,t,1385,mx(560,500,eio(P(t,112.4,113.2))),mx(240,285,eio(P(t,112.4,113.2))),{k,ry:.55*Math.sin((t-111.1)*.95-.4),ex:1.0*(1-eo(P(t,111.1,112))),a:a*P(t,111.1,111.5)});}
 if(t>111.0)ecg(x,t,mx(640,622,eio(P(t,112.4,113.2))),mx(170,122,eio(P(t,112.4,113.2))),{bt:BT3,w:7,a:a*P(t,111.0,111.4),v:760,xh:mx(0,1700,eo(P(t,111,112))),r:90+60*kick(t)});}
//@@ function textos(
function textos(){const X0=110,X1=114;
 // abertura
 const f1=el('1 FRANCO',{cls:'an',x:X0,y:262,px:166,wt:900,w:112});tl.fromTo(f1,{'--w':106},{'--w':112,duration:1.1,ease:'expo.out'},0);show(f1,0,2.35);f1.style.visibility='visible';rise('Da crise ao carro voador:|a história da GAC',.12,2.35,{x:X1,y:442,px:56,wt:750,lh:1.18});
 rise('Preço simbólico|pelos 22% da Peugeot.|Contrato assinado|em 31/10/1997.',2.6,4.42,{x:X0,y:130,px:43,wt:700,lh:1.24});rise('Guangzhou, sul da China',5.0,6.9,{x:X0,y:130,px:48,wt:650});
 cred(`Foto real: Peugeot 505 na China. ${CR.p505}`,2.75,4.4);cred('Imagem gerada com IA',4.75,6.9);
 rise('quase',7.05,9.95,{x:X1,y:140,px:60,wt:700});rise('de yuans em dívida',7.6,9.85,{x:502,y:664,px:60,wt:700});
 // GAC
 rise('Guangzhou Automobile Group',17.62,19.85,{x:X0,y:864,px:54,wt:750});rise('Montadora chinesa <span class="sc" style="font-size:.95em">广汽集团</span>',17.75,19.85,{x:X0,y:938,px:42,wt:600});
 cred(`Cantão (Guangzhou) à noite. Tim Wu / ${WM}, CC BY-SA 4.0, editada`,18.7,19.9);
 // 1954
 {const d=el('1954',{cls:'an',x:X0,y:136,px:218,wt:900,w:125});show(d,22.49,26.6);}rise('A origem do grupo',22.55,26.6,{x:X1,y:374,px:50,wt:650});cred('Imagem gerada com IA',22.6,26.6);
 // Honda
 odo(1954,1998,26.95,30.6,{x:X0-12,y:136,px:226,w:112});rise('Honda 50% + GAC 50%',27.5,30.6,{x:X1,y:384,px:50,wt:650});cred('Imagem gerada com IA',27.0,33.0);
 const h1=el('0',{cls:'an',x:X0,y:92,px:210,wt:900,w:112});tl.fromTo(h1,{opacity:0},{opacity:1,duration:.15},30.75);show(h1,30.75,33.2);num(h1,t=>br(10000*eio(P(t,30.95,32.4))));rise('Accord em 1999, primeiro ano de produção.|Cada ponto é um carro.',30.95,33.2,{x:X1,y:318,px:42,wt:650});
 rise('GAC Toyota, desde 2004',34.3,35.55,{x:1343,y:566,px:39,wt:650});
 // Trumpchi
 odo(1998,2010,44.05,48.35,{x:X0-8,y:136,px:226,w:112,d:.7});rise('Primeiro carro|de marca própria',45.2,46.95,{x:X1,y:384,px:50,wt:650});wide('TRUMPCHI',46.95,48.4,{x:X0,y:390,px:88,w:125,d:.3,st:.008,col:'#ff5a66'});
 cred(`Trumpchi GA5. ${CR.ga5}`,45.2,48.3);
 // elétrica
 wide('AION',50.15,52.9,{x:X0,y:138,px:212,w:125});rise('A divisão elétrica da GAC',50.4,52.9,{x:X1,y:366,px:48,wt:650});cred(`Aion Y Plus. ${CR.aiony}`,50.7,52.85);
 const m1=el('0',{cls:'an',x:X0,y:100,px:210,wt:900,w:100});tl.fromTo(m1,{opacity:0},{opacity:1,duration:.15},52.95);show(m1,52.95,55.5);num(m1,t=>br(1e6*eio(P(t,52.2,53.78))));rise('4 anos e 8 meses de produção, até dez/2023.|Cada carrinho vale cerca de 360 carros.',53.2,55.5,{x:X1,y:326,px:42,wt:600,lh:1.25});
 // supercarro
 wide('HYPTEC',55.75,57.75,{x:X0,y:150,px:150,w:125});wide('SSR',55.95,57.75,{x:X0,y:306,px:150,w:150});rise('Versões de topo.|Dado da marca.',58.05,61.6,{x:X1,y:578,px:36,wt:650,lh:1.22});cred(`Hyptec SSR. ${CR.ssr}`,56.6,61.55);
 // robô
 wide('GoMate Mini',61.85,63.7,{x:X0,y:150,px:104,w:112,d:.4});rise('Quase 50 em uso, diz a empresa',61.95,63.72,{x:X1,y:270,px:48,wt:650});cred('Ilustração gerada com IA. Não é o modelo real.',61.95,63.6);
 // carro voador
 wide('GOVY AirCab',64.7,67.42,{x:X0,y:138,px:86,w:112,d:.5});rise('Carro voador de dois lugares,|em certificação',64.95,67.42,{x:X1,y:242,px:46,wt:600});cred(`Montagem com fotos reais editadas. AirCab: Alexander Migl / ${WM}, CC BY-SA 4.0. Cantão: Tim Wu / ${WM}, CC BY-SA 4.0`,64.6,67.8,1024);
 // queda
 const q1=el('0',{cls:'an',x:X0,y:400,px:230,wt:900,w:100,col:'#ff3a48'});tl.fromTo(q1,{opacity:0},{opacity:1,duration:.15},71.5);show(q1,71.5,75.9);num(q1,t=>'−'+(8.78*eo(P(t,71.6,73.9))).toFixed(2).replace('.',','));rise('bilhões de yuans no ano',72.0,75.9,{x:X1,y:644,px:52,wt:700});
 // Brasil
 rise('GUANGZHOU|<svg width="88" height="62" viewBox="0 0 88 62" style="vertical-align:-3px;margin-right:22px"><path d="M4 31H80M52 5L80 31L52 57" fill="none" stroke="#4ae0ff" stroke-width="13"/></svg>BRASIL',76.4,78.5,{cls:'an',x:X0,y:140,px:88,wt:900,w:112,lh:1.22});
 [['AION V',79],['AION Y',79.5],['AION ES',80],['HYPTEC HT',80.5],['GS4',81]].forEach(([s,a],i)=>{const b=i<4?a+.5:81.72;const d=el(s,{cls:'an',x:X0,y:s.length>7?222:196,px:s.length>7?118:152,wt:900,w:112});tl.fromTo(d,{'--w':60},{'--w':112,duration:.25,ease:'expo.out'},a-.01);tl.set(d,{visibility:'visible'},a-.01);tl.set(d,{visibility:'hidden'},b-.01);});
 rise('No Brasil desde maio de 2025',78.95,81.70,{x:X1,y:130,px:46,wt:700});const n5=el('',{cls:'an',x:X0,y:372,px:64,wt:800,w:125,col:'#ff5a66'});tl.set(n5,{visibility:'visible'},78.99);tl.set(n5,{visibility:'hidden'},81.71);num(n5,t=>`${cl(Math.floor((t-79+.001)/.5),0,4)+1}/5`);
 cred('Fotos reais editadas, feitas no exterior. Créditos na descrição.',79.0,81.7);
 const e1=el('0',{cls:'an',x:X0,y:130,px:200,wt:900,w:112});tl.fromTo(e1,{opacity:0},{opacity:1,duration:.15},81.7);show(e1,81.7,84.35);num(e1,t=>br(18749*eio(P(t,81.75,83.0))));rise('carros GAC emplacados no Brasil|até novembro de 2026',81.95,84.35,{x:X1,y:348,px:48,wt:650,lh:1.2});
 wide('CATALÃO',84.7,87.0,{x:X0,y:150,px:114,w:125});rise('Goiás, 4 de dezembro de 2026',85.0,87.0,{x:X1,y:292,px:48,wt:650});
 wide('AION UT',87.3,91.95,{x:X0,y:130,px:150,w:125});rise('1º GAC montado no Brasil',87.5,91.95,{x:X1,y:304,px:56,wt:750});rise('Fábrica da HPE, em Catalão (GO)',88.0,91.95,{x:X1,y:380,px:42,wt:650});cred('Ilustração gerada com IA. Não é o Aion UT nem a linha real.',87.4,91.9);
 // refrão final: números
 rise('213,5 km/h',97.7,99.97,{x:X0,y:664,px:82,wt:900,cls:'an',w:112});rise('recorde de drift com carro elétrico|(Hyptec SSR, Guinness, 2025)',97.8,99.97,{x:X1,y:766,px:35,wt:650,lh:1.22});
 rise('2.505.000',100.03,103.95,{x:X0,y:664,px:92,wt:900,cls:'an',w:112});rise('veículos vendidos em 2023, recorde|do grupo (com Honda e Toyota)',100.1,103.95,{x:X1,y:776,px:35,wt:650,lh:1.22});
 cred('Fotos reais editadas, feitas no exterior. Créditos na descrição.',97.7,103.95);
 cred('Imagem gerada com IA',38.95,39.72);cred('Imagem gerada com IA',41.6,43.95);cred('Ilustração gerada com IA. Não é o modelo real.',94.95,95.75);cred('Imagem gerada com IA',95.95,97.5);
 cred('Imagem gerada com IA',104.05,105.4);cred(`Montagem com fotos reais editadas: Alexander Migl e Tim Wu / ${WM}, CC BY-SA 4.0`,106.2,107.9);
 // fim
 const n3=el('1',{cls:'an',x:X0,y:120,px:200,wt:900,w:100});tl.fromTo(n3,{opacity:0},{opacity:1,duration:.12},109.1);show(n3,109.1,112.85);num(n3,t=>{const k=P(t,109.25,110.42);return br(Math.max(1,Math.min(3e7,10**(7.4771213*eio(k)))));});rise('veículos produzidos pelo grupo,|com Honda e Toyota, até 16/07/2026',109.6,112.85,{x:X1,y:340,px:46,wt:650,lh:1.22});
 wide('GAC',112.9,116.9,{x:X0,y:110,px:270,w:150,d:.7});rise('De um franco a 30 milhões.',113.2,116.9,{x:X1,y:398,px:60,wt:750});
 rise('Vídeo independente, sem vínculo com a GAC.|Narração, música e cenas ilustrativas feitas com IA.|Fotos reais editadas: Wikimedia Commons.|Créditos completos na descrição.',113.7,116.9,{x:X1,y:738,px:34,wt:550,lh:1.42,col:'rgba(246,243,238,.82)'});
}
//@@ const HIT=
const HIT=[[12,1.6,.5,.5],[16.5,1.1,.19,.48],[16.66,.8,.5,.48],[16.82,.9,.81,.48],[22.06,.4,.5,.5],[29.5,.8,.70,.5],[32.4,.4,.5,.6],[34.3,.4,.5,.5],[36,1.2,.5,.44],[38.96,.8,.70,.8],[40.28,.8,.24,.86],[44,1,.70,.5],[48.75,.8,.5,.45],[53.78,.8,.5,.6],[55.9,.5,.70,.5],[60,1.2,.70,.52],[65.1,.4,.72,.5],[68,.7,.5,.42],[70.4,.6,.71,.42],[72.95,.35,.72,.5],[74.98,.35,.9,.6],[77.3,.7,.67,.6],[79,.6,.70,.55],[79.5,.5,.70,.55],[80,.5,.70,.55],[80.5,.5,.70,.55],[81,.6,.70,.55],[83,.4,.72,.5],[86.95,.6,.73,.5],[88.5,.6,.66,.5],[90,.5,.66,.5],[92,1.5,.5,.44],[94.96,.8,.70,.8],[96.28,.8,.24,.86],[98,.4,.70,.5],[100,.8,.70,.5],[101,.4,.70,.5],[102,.7,.70,.5],[103,.4,.70,.5],[104,.8,.65,.5],[106.74,.6,.72,.5],[108,1.4,.5,.41],[110.42,.8,.36,.3]];
//@@ export async function frame(
export async function frame(t){let i=0;while(i<S.length-1&&t>=S[i+1][0])i++;const cur=S[i],pv=S[i-1],st={};const m=cur[1]?P(t,cur[0],cur[0]+cur[1]):1;if(m<1&&pv){st.A=pv[4](t);st.B=cur[4](t);st.mix=m;st.type=cur[2];Object.assign(st,cur[3]);}else{st.A=cur[4](t);st.mix=0;st.type=-1;}
 X.setTransform(1,0,0,1,0,0);X.globalAlpha=1;X.globalCompositeOperation='source-over';X.shadowBlur=0;X.clearRect(0,0,W,H);
 for(const f of CENAS){X.save();f(X,t);X.restore();}
 // sombra de leitura: lateral esquerda (1) e legenda (0)
 const sh=(a,b,lat)=>{const k=win(t,a,b,.3,.3);if(k<=0)return;const y0=lat===2?600:740,g=lat===1?X.createLinearGradient(0,0,1080,0):X.createLinearGradient(0,H,0,y0);g.addColorStop(0,`rgba(6,6,7,${(lat===1?.72:lat?.90:.80)*k})`);g.addColorStop(.55,`rgba(6,6,7,${(lat===2?.74:.46)*k})`);g.addColorStop(1,'rgba(6,6,7,0)');X.save();X.globalCompositeOperation='destination-over';X.fillStyle=g;lat===1?X.fillRect(0,0,1080,H):X.fillRect(0,y0,W,H-y0);X.restore();};
 for(const[a,b,s]of[[-1,7.35,0],[2.3,7.35,1],[17.4,20.1,0],[21.9,33.1,1],[21.9,33.1,0],[38.6,39.9,2],[41.5,44.3,1],[61.7,68,1],[61.7,68,0],[86.9,92,1],[86.9,92,0],[94.6,95.9,2],[104,108,1]])sh(a,b,s);
 legenda(t);let cE=[.5,.5,9,0],fl=0,sk=0;for(const[h,p,x0,y0]of HIT){const u=t-h;if(u>=0&&u<1.1){if(u<.9&&p>=.6||cE[3]===0)cE=[x0,y0,.05+u*1.7,p*(1-u/1.1)**1.5];fl=Math.max(fl,.55*p*Math.exp(-u*11));sk=Math.max(sk,.011*p*Math.exp(-u*6));}}
 st.shock=cE;st.flash=Math.min(.85,fl);st.flashC=[1,.93,.92];st.shake=sk*.7+(t>58.03&&t<60?.0025*P(t,58.08,59.98):0)+(t>12&&t<16.4?.0012*kick(t):0);
 st.ca=.0018+.0035*Math.max(0,fl)+(t>14.9&&t<16.4?.006:0);st.bloom=.5;st.streak=.22;st.grain=.05;st.vig=.5;st.vhs=0;
 if(t>68&&t<76){st.grain=.08;st.bloom=.4;}st.fade=Math.min(P(t,-.2,0),1-P(t,116.4,116.98));
 tl.seek(t,false);for(const[d,f]of dyn)d.textContent=f(t);render(t,st,X.canvas);}
