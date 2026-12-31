export const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),P=(t,a,b)=>cl((t-a)/(b-a)),mx=(a,b,k)=>a+(b-a)*k;
export const eo=x=>1-(1-x)**3,eo5=x=>1-(1-x)**5,ei=x=>x*x*x,eio=x=>x<.5?4*x*x*x:1-(-2*x+2)**3/2,ex=x=>x>=1?1:1-2**(-10*x),bk=x=>1+2.4*(x-1)**3+1.4*(x-1)**2;
export const win=(t,a,b,i=.5,o=.5)=>Math.min(P(t,a,a+i),1-P(t,b-o,b));
export const rnd=n=>{const x=Math.sin(n*127.1+11.7)*43758.5453;return x-Math.floor(x);};
export const AM=[247,183,33],BL=[70,125,255],WH=[244,241,234];
export const c=(k,a=1)=>`rgba(${k[0]|0},${k[1]|0},${k[2]|0},${a})`,cm=(a,b,k)=>a.map((v,i)=>mx(v,b[i],k));
export function line(x,pts,p,col,w=3,o={}){ // traço de luz com cabeça brilhante
 if(p<=0||pts.length<2)return null;let L=0;const d=[0];for(let i=1;i<pts.length;i++){L+=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);d.push(L);}
 const e=L*cl(p),s=L*cl(o.from||0);const at=q=>{let i=1;while(i<d.length-1&&d[i]<q)i++;const k=(q-d[i-1])/((d[i]-d[i-1])||1);return[mx(pts[i-1][0],pts[i][0],k),mx(pts[i-1][1],pts[i][1],k)];};
 const a=at(s),b=at(e);x.save();x.globalCompositeOperation='lighter';x.lineCap='round';x.lineJoin='round';x.beginPath();x.moveTo(...a);for(let i=1;i<pts.length;i++)if(d[i]>s&&d[i]<e)x.lineTo(...pts[i]);x.lineTo(...b);
 const al=o.a??1;for(const[m,k]of w>9?[[2.6,.05],[1.7,.09],[1,.86]]:[[9.5,.012],[8,.016],[6.6,.022],[5.3,.030],[4.1,.042],[3,.06],[2,.10],[1,.80]]){x.strokeStyle=c(col,k*al);x.lineWidth=w*m;x.stroke();}
 if(p<1||o.head){glow(x,b[0],b[1],w*(o.hs||12),col,al);}x.restore();return b;}
export function glow(x,X,Y,r,col,a=1){if(r<=0||a<=0)return;x.save();x.globalCompositeOperation='lighter';const g=x.createRadialGradient(X,Y,0,X,Y,r);g.addColorStop(0,`rgba(255,250,240,${a})`);g.addColorStop(.12,c(col,.85*a));g.addColorStop(.4,c(col,.22*a));g.addColorStop(1,c(col,0));x.fillStyle=g;x.fillRect(X-r,Y-r,r*2,r*2);x.restore();}
export function sparks(x,X,Y,t,t0,n,col,o={}){const a=t-t0;if(a<0||a>(o.life||1.6))return;x.save();x.globalCompositeOperation='lighter';x.lineCap='round';for(let i=0;i<n;i++){const s=o.seed||t0,an=(o.dir??0)+(rnd(i+s*3.1)-.5)*(o.spread??6.283),v=(o.v||700)*(.25+rnd(i*1.7+s)),lf=(o.life||1.6)*(.35+.65*rnd(i*2.3+s));if(a>lf)continue;const f=q=>[X+Math.cos(an)*v*(1-Math.exp(-2.2*q))/2.2,Y+Math.sin(an)*v*(1-Math.exp(-2.2*q))/2.2+(o.g??420)*q*q*.5];const p1=f(a),p0=f(Math.max(0,a-.035-.02*rnd(i)));const k=1-a/lf;x.strokeStyle=c(cm(col,[255,250,235],k*.7),k);x.lineWidth=(o.w||3)*(.4+rnd(i*5.1));x.beginPath();x.moveTo(...p0);x.lineTo(...p1);x.stroke();}x.restore();}
export const circ=(x,X,Y,r,a0=0,a1=6.28319,n=90)=>Array.from({length:n+1},(_,i)=>{const a=mx(a0,a1,i/n);return[X+Math.cos(a)*r,Y+Math.sin(a)*r];});
export function txt(x,s,X,Y,px,o={}){x.save();x.font=`${o.wt||600} ${px}px Archivo`;if('fontStretch'in x&&o.st)x.fontStretch=o.st;x.textAlign=o.al||'left';x.textBaseline=o.bl||'middle';x.globalAlpha=o.a??1;if(o.sh){x.shadowColor='rgba(4,6,10,.8)';x.shadowBlur=18;}x.fillStyle=o.col||c(WH);x.fillText(s,X,Y);x.restore();}
