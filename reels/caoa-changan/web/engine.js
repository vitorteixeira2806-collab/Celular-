// Motor WebGL2 determinístico: cada quadro é função pura do tempo.
export const W=1920,H=1080;
const VS=`#version 300 es
in vec2 p;out vec2 v;uniform float uFlip;void main(){v=vec2(p.x*.5+.5,uFlip>.5?.5-p.y*.5:p.y*.5+.5);gl_Position=vec4(p,0,1);}`;
const PLATE=`#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform sampler2D uT,uD;uniform float uHasD,uZoom,uDolly,uGain,uSat,uCon,uRip,uTime,uBlur;uniform vec2 uC,uPan,uCam;uniform vec3 uTint,uHlC;uniform vec4 uRv;uniform float uAmb,uHl,uBd,uBg;
void main(){vec2 uv=uC+(v-uC)/uZoom+uPan;vec2 p=uv;float d=.5;
if(uHasD>.5){for(int i=0;i<5;i++){d=texture(uD,p).r;p=uv-uCam*(d-.45)-(uv-uC)*uDolly*d;}}
if(uRip>0.){float m=smoothstep(uRip,uRip+.22,p.y);p.x+=(sin(p.y*190.-uTime*2.6)+sin(p.y*83.+p.x*30.+uTime*1.9))*.0011*m;p.y+=sin(p.x*70.+uTime*1.6+p.y*40.)*.0009*m;}
vec3 c;if(uBlur>0.){c=vec3(0);float s=0.;for(int i=0;i<16;i++){float a=float(i)*2.399;float r=sqrt(float(i)+.5)/4.;vec2 q=vec2(cos(a),sin(a)*1.78)*r*uBlur;c+=texture(uT,p+q).rgb;s+=1.;}c/=s;}else c=texture(uT,p).rgb;
c=(c-.5)*uCon+.5;float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,uSat)*uTint;if(uRv.w>.5){vec3 m=texture(uD,p).rgb;float q=p.x+(.5-p.y)*.30;float li=1.-smoothstep(uRv.x-uRv.y,uRv.x,q);float b=exp(-pow((q-uRv.x+uRv.y*.5)/.055,2.))*uRv.z+exp(-pow((q-uBd)/.032,2.))*uBg;vec3 k=c;c*=uAmb+(1.-uAmb)*li;c+=k*b*m.g*1.5;c+=uHlC*m.b*uHl;}c*=uGain;o=vec4(max(c,0.),1.);}`;
const COMP=`#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform sampler2D uA,uB,uN,uF;uniform float uMix,uDiff,uTime,uCover,uFxOn;uniform int uType;uniform vec3 uGlow;uniform vec2 uCt;uniform float uDir;
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
vec2 mr(vec2 p){return abs(mod(p+1.,2.)-1.);}
void main(){vec3 c;
if(uType<0||uMix<=0.){c=texture(uA,v).rgb;}
else if(uMix>=1.){c=texture(uB,v).rgb;}
else if(uType==0){c=mix(texture(uA,v).rgb,texture(uB,v).rgb,smoothstep(0.,1.,uMix));}
else if(uType==1){vec3 a=texture(uA,v).rgb,b=texture(uB,v).rgb;float n=texture(uN,v).r,e=uMix*1.15-.075;float m=smoothstep(n-.012,n+.012,e);float g=exp(-abs(e-n)*34.)+.4*exp(-max(e-n,0.)*19.)*step(n,e);float w=uDiff>.5?clamp(length(a-b)*5.,0.,1.):1.;c=mix(a,b,m)+uGlow*g*w*.8;}
else if(uType==2){vec3 a=texture(uA,v).rgb,b=texture(uB,v).rgb;float n=texture(uN,v).g*.62+length((v-uCt)*vec2(1.78,1.))*.42;float e=uMix*1.35-.1;float m=smoothstep(n-.02,n+.03,e);c=mix(a,b,m);c*=1.-.92*exp(-pow((e-n)*16.,2.));c+=uGlow*exp(-abs(e-n-.05)*30.)*.7;}
else if(uType==3){float k=uMix;float s=k<.5?4.*k*k*k:1.-pow(-2.*k+2.,3.)/2.;float bl=.34*exp(-pow((k-.5)*4.2,2.));c=vec3(0);for(int i=0;i<18;i++){float j=(float(i)+h(gl_FragCoord.xy))/18.-.5;float x=v.x*1.+uDir*(s+j*bl);vec2 q=vec2(x,v.y);if(uDir>0.){c+=q.x>1.?texture(uB,vec2(q.x-1.,q.y)).rgb:texture(uA,mr(q)).rgb;}else{c+=q.x<0.?texture(uB,vec2(q.x+1.,q.y)).rgb:texture(uA,mr(q)).rgb;}}c/=18.;c*=1.+.35*bl;}
else if(uType==4){float k=uMix;float am=exp(-pow((k-.5)*4.6,2.));c=vec3(0);float z=k<.5?1.+k*k*2.4:1.-(1.-k)*(1.-k)*.7;for(int i=0;i<18;i++){float j=(float(i)+h(gl_FragCoord.xy))/18.;float s=1./(z*(1.+j*am*.55));vec2 q=mr(uCt+(v-uCt)*s);c+=k<.5?texture(uA,q).rgb:texture(uB,q).rgb;}c/=18.;c+=uGlow*am*.5*smoothstep(1.05,.0,length((v-uCt)*vec2(1.78,1.)));}
else{float f=floor(uTime*24.);float r=floor(v.y*(14.+20.*h(vec2(f,3.))));float q=h(vec2(r,f));float am=sin(uMix*3.1416);vec2 d=vec2((q-.5)*.22*am*step(.45,q),0.);bool bb=h(vec2(r*1.7,f+9.))<uMix;vec2 z=mr(v+d),z1=mr(v+d+vec2(.012*am,0.)),z2=mr(v+d-vec2(.012*am,0.));c=bb?vec3(texture(uB,z1).r,texture(uB,z).g,texture(uB,z2).b):vec3(texture(uA,z1).r,texture(uA,z).g,texture(uA,z2).b);c+=am*.12*h(gl_FragCoord.xy+f);}
if(uFxOn>.5){vec4 f=texture(uF,v);c=c*(1.-f.a*uCover)+f.rgb;}o=vec4(c,1.);}`;
const BRIGHT=`#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform sampler2D uA;uniform vec2 uPx;void main(){vec3 c=vec3(0);for(int y=0;y<2;y++)for(int x=0;x<2;x++)c+=min(texture(uA,v+(vec2(x,y)-.5)*uPx*2.).rgb,vec3(3.));c*=.25;float l=max(c.r,max(c.g,c.b));o=vec4(c*smoothstep(.52,1.05,l),1.);}`;
const BLUR=`#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform sampler2D uA;uniform vec2 uD;void main(){vec3 c=texture(uA,v).rgb*.16;float w=.16;for(int i=1;i<9;i++){float g=.16*exp(-float(i*i)/26.);c+=(texture(uA,v+uD*float(i)).rgb+texture(uA,v-uD*float(i)).rgb)*g;w+=2.*g;}o=vec4(c/w,1.);}`;
const FINAL=`#version 300 es
precision highp float;in vec2 v;out vec4 o;uniform sampler2D uS,uBl,uSt;uniform vec4 uShock;uniform float uCA,uBloom,uStreak,uVig,uGrain,uFlash,uFade,uSeed,uVhs,uShake;uniform vec3 uFlashC;
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){vec2 q=v+vec2(h(vec2(uSeed,1.))-.5,h(vec2(uSeed,2.))-.5)*uShake;vec2 dl=(q-uShock.xy)*vec2(1.78,1.);float r=length(dl);float w=exp(-pow((r-uShock.z)/.07,2.))*uShock.w;q-=dl/max(r,1e-3)*w*.028;
if(uVhs>0.){float ln=floor(q.y*270.);q.x+=(h(vec2(ln,uSeed))-.5)*.0022*uVhs;float bd=fract(q.y*1.-uSeed*.013);q.x+=.004*uVhs*exp(-pow((bd-.5)*26.,2.))*(h(vec2(ln,uSeed+3.))-.5)*2.;}
vec2 k=q-.5;float ca=(uCA+w*.02+uVhs*.004)*(.12+dot(k,k)*2.2);vec3 c;c.r=texture(uS,q+k*ca).r;c.g=texture(uS,q).g;c.b=texture(uS,q-k*ca).b;
if(uVhs>0.){vec3 s=vec3(0);for(int i=0;i<5;i++)s+=texture(uS,q+vec2(float(i-2)*.0016+.002,0)).rgb;s/=5.;float y=dot(c,vec3(.3,.59,.11));vec3 ch=s-dot(s,vec3(.3,.59,.11));c=mix(c,(y+ch*.85)*vec3(1.02,1.,.96)+.015,uVhs);c*=1.-.10*uVhs*step(.5,fract(v.y*270.));c+=uVhs*.05*(h(vec2(floor(v.x*640.),floor(v.y*270.)+uSeed*7.))-.4);}
c+=texture(uBl,q).rgb*uBloom+texture(uSt,q).rgb*uStreak*vec3(.75,.9,1.15);c+=w*uFlashC*.25;
float mx=max(c.r,max(c.g,c.b));float cm=mx/(1.+max(mx-.82,0.)*.62);vec3 hp=c*(cm/max(mx,1e-4));vec3 pc=c/(1.+max(c-vec3(.82),0.)*.75);c=mix(pc,hp,.78);c*=1.-uVig*smoothstep(.25,1.15,length(k*vec2(1.25,1.15)));
c+=(h(gl_FragCoord.xy+uSeed*17.13)-.5)*uGrain*(.45+.55*(1.-dot(c,vec3(.33))));c=c*(1.+uFlash*.7)+uFlashC*uFlash*.3*(1.-smoothstep(.0,1.1,length(k*vec2(1.4,1.))));c=min(c,vec3(1.));c*=uFade;o=vec4(c,1.);}`;
const PVS=`#version 300 es
precision highp float;in vec2 aA;in vec3 aC;in float aThr;in vec3 aS;in vec2 aB;out vec4 c;uniform float uT,uT0,uDur,uTA,uOut,uZoom,uSize;uniform vec2 uCt;uniform vec4 uBox;uniform int uMode;uniform vec3 uC1,uC2;
void main(){vec2 pos;float al=1.;vec3 col;float sz;
if(uMode==0){float tr=uT0+uDur*((aThr+.075)/1.15);float r=uT-tr;if(r<0.){gl_Position=vec4(9.);gl_PointSize=0.;c=vec4(0);return;}
vec2 p0=uCt+(aA-uCt)*uZoom;pos=p0+vec2(.05*r+.075*r*r*(.25+aS.x),-.028*r-.05*r*aS.y-.02*r*r*aS.z)+.022*vec2(sin(r*2.1+aS.x*41.),cos(r*1.7+aS.y*37.))*min(r,1.2);
float a=clamp((uT-uTA-aS.z*.8)/1.45,0.,1.);a=a*a*a*(a*(a*6.-15.)+10.);vec2 sw=vec2(-(aB.y-pos.y),aB.x-pos.x)*sin(a*3.1416)*.35*(aS.x-.3);pos=mix(pos,aB,a)+sw;
col=mix(aC*1.25+vec3(.10,.055,.015),aB.x<uBox.x?uC1:uC2,a);al=smoothstep(0.,.12,r)*(.55+.45*sin(uT*9.+aS.x*90.))*mix(.95,.8,a);sz=mix(1.2+aS.y*2.6,1.3+aS.y*1.1,a);al*=1.-uOut;}
else{float a=clamp((uT-uTA-aS.z*1.3)/1.9,0.,1.);a=1.-pow(1.-a,3.);vec2 tg=uBox.xy+vec2((aA.x-.19)/.61,(aA.y-.385)/.36)*uBox.zw;float ph=uT*.5+aS.x*6.28;vec2 s0=vec2(aS.x*1.5-.25,aS.y*1.25-.3)+.03*vec2(sin(ph*2.),cos(ph*1.6));pos=mix(s0,tg,a)+vec2(0.,-.12*sin(a*3.1416)*(aS.y-.2));col=mix(uC1*.8,uC1*(.45+dot(aC,vec3(.5))),a);al=min(1.,(uT-uTA)*1.2)*(.5+.5*sin(uT*7.+aS.x*80.)*(1.-a)+.35*a)*(1.-uOut);sz=mix(1.6+aS.y*2.4,1.25,a);}
gl_Position=vec4(pos.x*2.-1.,pos.y*2.-1.,0.,1.);gl_PointSize=sz*uSize;c=vec4(col,al);}`;
const PFS=`#version 300 es
precision highp float;in vec4 c;out vec4 o;void main(){vec2 d=gl_PointCoord-.5;float a=smoothstep(.5,.12,length(d))*c.a;o=vec4(c.rgb*a,a);}`;
let gl,Q,P={},F={},T={};
function prog(vs,fs,attr){const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));gl.attachShader(p,x);}gl.bindAttribLocation(p,0,'p');gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));const u={},n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);for(let i=0;i<n;i++){const a=gl.getActiveUniform(p,i);u[a.name]=[gl.getUniformLocation(p,a.name),a.type];}return{p,u};}
function fbo(w,h,f){const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,f?gl.RGBA16F:gl.RGBA8,w,h,0,gl.RGBA,f?gl.HALF_FLOAT:gl.UNSIGNED_BYTE,null);par();const b=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,b);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return{t,b,w,h};}
function par(){gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.MIRRORED_REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.MIRRORED_REPEAT);}
export function texOf(img,old){const t=old||gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);if(!old)par();return t;}
export const loadImg=u=>new Promise((r,j)=>{const i=new Image();i.onload=()=>i.decode().then(()=>r(i),()=>r(i));i.onerror=()=>j(Error('img '+u));i.src=u;});
function use(p,out,u,flip){gl.useProgram(p.p);gl.bindFramebuffer(gl.FRAMEBUFFER,out?out.b:null);gl.viewport(0,0,out?out.w:W,out?out.h:H);let k=0;const all={uFlip:flip?1:0,...u};for(const n in p.u){let x=all[n];const[l,t]=p.u[n];if(x===undefined)x=t===gl.FLOAT_VEC2?[0,0]:t===gl.FLOAT_VEC3?[0,0,0]:t===gl.FLOAT_VEC4?[0,0,0,0]:t===gl.SAMPLER_2D?T.black:0;
if(t===gl.SAMPLER_2D){gl.activeTexture(gl.TEXTURE0+k);gl.bindTexture(gl.TEXTURE_2D,x);gl.uniform1i(l,k++);}else if(t===gl.INT)gl.uniform1i(l,x);else if(t===gl.FLOAT)gl.uniform1f(l,x);else if(t===gl.FLOAT_VEC2)gl.uniform2fv(l,x);else if(t===gl.FLOAT_VEC3)gl.uniform3fv(l,x);else gl.uniform4fv(l,x);}}
function quad(p,o,u,flip){use(p,o,u,flip);gl.bindVertexArray(Q);gl.drawArrays(gl.TRIANGLES,0,3);}
let nPart=0,PV;
export async function init(cv,titlePts,split){gl=cv.getContext('webgl2',{preserveDrawingBuffer:true,antialias:false,alpha:false});gl.getExtension('EXT_color_buffer_float');gl.getExtension('EXT_color_buffer_half_float');gl.getExtension('OES_texture_float_linear');
Q=gl.createVertexArray();gl.bindVertexArray(Q);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
P={plate:prog(VS,PLATE),comp:prog(VS,COMP),bright:prog(VS,BRIGHT),blur:prog(VS,BLUR),final:prog(VS,FINAL),part:prog(PVS,PFS)};
F={a:fbo(W,H),b:fbo(W,H),c:fbo(W,H,1),q1:fbo(480,270,1),q2:fbo(480,270,1),s1:fbo(240,135,1),s2:fbo(240,135,1),w1:fbo(480,270,1)};
const bk=document.createElement('canvas');bk.width=bk.height=2;const x=bk.getContext('2d');x.fillRect(0,0,2,2);T.black=texOf(bk);T.noise=texOf(await loadImg('a/noise.png'));
const D=new Float32Array(await(await fetch('a/car.bin')).arrayBuffer());nPart=D.length/9;const A=new Float32Array(nPart*11);for(let i=0;i<nPart;i++){for(let j=0;j<9;j++)A[i*11+j]=D[i*9+j];const q=titlePts[(i*7919)%titlePts.length];A[i*11+9]=q[0];A[i*11+10]=q[1];}
PV=gl.createVertexArray();gl.bindVertexArray(PV);const pb=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,pb);gl.bufferData(gl.ARRAY_BUFFER,A,gl.STATIC_DRAW);const at=(n,s,o)=>{const l=gl.getAttribLocation(P.part.p,n);if(l>=0){gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,s,gl.FLOAT,false,44,o*4);}};at('aA',2,0);at('aC',3,2);at('aThr',1,5);at('aS',3,6);at('aB',2,9);gl.bindVertexArray(null);T.split=split;}
function plate(s,out,t){if(!s||!s.tex){gl.bindFramebuffer(gl.FRAMEBUFFER,out.b);const c=(s&&s.bg)||[.012,.016,.024];gl.clearColor(...c,1);gl.clear(gl.COLOR_BUFFER_BIT);return;}
quad(P.plate,out,{uT:s.tex,uD:s.depth||T.black,uHasD:s.depth?1:0,uZoom:s.zoom??1.04,uDolly:s.dolly??0,uCam:s.cam||[0,0],uPan:s.pan||[0,0],uC:s.c||[.5,.5],uGain:s.gain??1,uSat:s.sat??1,uCon:s.con??1,uTint:s.tint||[1,1,1],uRv:s.rv||[0,0,0,0],uAmb:s.amb??1,uHl:s.hl||0,uHlC:s.hlc||[1,1.06,1.2],uBd:s.bd??-9,uBg:s.bg2||0,uRip:s.rip||0,uTime:t,uBlur:s.blur||0});}
export function render(t,S,fxCanvas){
plate(S.A,F.a,t);if(S.B&&S.mix>0)plate(S.B,F.b,t);
if(fxCanvas){gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);T.fx=texOf(fxCanvas,T.fx);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);}
quad(P.comp,F.c,{uA:F.a.t,uB:F.b.t,uN:T.noise,uF:T.fx||T.black,uFxOn:fxCanvas?1:0,uMix:S.B?S.mix:0,uType:S.B?S.type:-1,uDiff:S.diff?1:0,uGlow:S.glow||[1,.55,.18],uCt:S.ct||[.5,.5],uDir:S.dir||1,uTime:t,uCover:S.cover??1});
if(S.part){const s=S.part;gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);use(P.part,F.c,{uT:t,uT0:s.t0||0,uDur:s.dur||1,uTA:s.ta,uOut:s.out||0,uZoom:s.zoom||1,uCt:s.ct||[.5,.5],uBox:s.box||[T.split,0,0,0],uMode:s.mode||0,uC1:s.c1||[1,.66,.2],uC2:s.c2||[.35,.6,1],uSize:s.size||1});gl.bindVertexArray(PV);gl.drawArrays(gl.POINTS,0,Math.floor(nPart*(s.frac||1)));gl.disable(gl.BLEND);}
quad(P.bright,F.q1,{uA:F.c.t,uPx:[1/960,1/540]});quad(P.blur,F.q2,{uA:F.q1.t,uD:[1/480,0]});quad(P.blur,F.w1,{uA:F.q2.t,uD:[0,1/270]});
quad(P.blur,F.s1,{uA:F.w1.t,uD:[1.6/240,0]});quad(P.blur,F.s2,{uA:F.s1.t,uD:[0,1.6/135]});
quad(P.blur,F.q1,{uA:F.s2.t,uD:[1/480,1/270]}); // bloom largo
quad(P.blur,F.s1,{uA:F.w1.t,uD:[6/240,0]});
// soma: usa q2 como bloom fino + q1 como largo -> compõe em w1
gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);quad(P.blur,F.w1,{uA:F.q1.t,uD:[0,0]});gl.disable(gl.BLEND);
quad(P.final,null,{uS:F.c.t,uBl:F.w1.t,uSt:F.s1.t,uShock:S.shock||[.5,.5,9,0],uCA:S.ca??.004,uBloom:S.bloom??.55,uStreak:S.streak??.25,uVig:S.vig??.55,uGrain:S.grain??.055,uFlash:S.flash||0,uFlashC:S.flashC||[1,.97,.9],uFade:S.fade??1,uSeed:Math.floor(t*24)%997,uVhs:S.vhs||0,uShake:S.shake||0},true);}
