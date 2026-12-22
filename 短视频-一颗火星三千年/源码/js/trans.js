// 转场：两边的画面同时画出来，中间用一个看得见的东西隔开（墙、颜料、浪、白瓷、火、火花、烟花）
import * as THREE from 'three';
import { NOISE } from './glsl.js';
export function transitions(E) {
  const mk = (frag, uni = {}) => E.fs(`${NOISE} uniform sampler2D tA,tB; uniform float p,time; vec3 A(vec2 u){return texture2D(tA,clamp(u,.001,.999)).rgb;} vec3 B(vec2 u){return texture2D(tB,clamp(u,.001,.999)).rgb;} float ss(float a,float b,float x){return smoothstep(a,b,x);} ${frag}`, { tA: null, tB: null, p: 0, time: 0, ...uni });
  const run = (m) => (E, a, b, p, t, target) => E.pass(m, target, { tA: a, tB: b, p, time: t });
  // 秦→唐：墙从右往左扫过去。墙的断口是一条碎石灰，沿线往下掉渣；左边是真的坑，右边是墙上的画
  const wall = mk(`void main(){ vec2 u=vUv, q=u*vec2(1.7778,1.); float x=mix(1.12,-.14,p); float n=fbm(q*vec2(5.,5.)+3.)*.12+fbm(q*vec2(22.,22.))*.035-.075; float d=u.x-x-n; float w=.050+.02*vnoise(vec2(u.y*14.,2.));
    vec3 c=d>0.?B(u):A(u); float band=ss(-w,-w+.004,d)*ss(.0,-.004,d); float l=fbm(q*26.); vec3 pl=mix(vec3(.30,.21,.13),vec3(.80,.72,.58),l)*(.45+.9*ss(-w,.0,d)); c=mix(c,pl,band);
    c*=1.-.45*ss(-w-.05,-w,d)*step(d,-w); float ck=voroEdge(q*7.+fbm(q*9.)*.6); float near=ss(.22,.0,d)*step(0.,d); c=mix(c,vec3(.70,.60,.44),ss(.035,.0,ck)*near*.85); c+=vec3(1.,.72,.32)*exp(-abs(d)*42.)*.55;
    gl_FragColor=vec4(c,1.); }`);
  // 唐→宋：石青、石绿颜料从下面溅上来糊住镜头，再顺着往下流干净
  const paint = mk(`float drop(vec2 q,vec2 c,float r,float sd){ vec2 d=q-c; float a=atan(d.y,d.x); float j=.72+.30*vnoise(vec2(a*2.6+sd*9.,sd*5.))+.22*pow(vnoise(vec2(a*7.+sd*3.,sd)),3.); return r*j-length(d); }
    float field(vec2 q){ float k=ss(0.,.36,p); float f=-1.; for(int i=0;i<16;i++){ float s=float(i); vec2 h=vec2(hash11(s*1.7+.3),hash11(s*3.1+.7)); vec2 c=vec2(.89+(h.x-.5)*2.2*k,-.15+(.25+1.15*h.y)*k*1.05-.35*k*k); float r=(.10+.34*hash11(s*5.3))*ss(0.,.5,k)*(1.+1.4*k); f=max(f,drop(q,c,r,s)); } f=max(f,(k*1.75-.35)-q.y+(fbm(vec2(q.x*3.,1.))-.5)*.5); f=max(f,k*k*2.6-1.2); return f; }
    float smax(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return max(a,b)+h*h*k*.25; }
    // 往下流干净：边是圆的，后面拖着一根根还没流完的，顶上圆圆一头
    float film(vec2 q){ float dr=ss(.40,1.,p); float y0=1.22-1.75*dr*dr*(1.+.25*dr)+.16*(vnoise(vec2(q.x*2.1,3.))-.5)*dr+.05*sin(q.x*9.+1.)*dr; float f=(y0-q.y)*.8; float c=floor(q.x*11.); for(int i=-1;i<=1;i++){ float id=c+float(i); float h=hash11(id*1.31+.7), h2=hash11(id*2.17+.1); if(h<.30) continue; float xc=(id+.5+(h2-.5)*.7)/11.+.006*sin(q.y*14.+id); float L=(.10+.62*h*h)*ss(.0,.55,dr)*(1.-.25*dr); float r=mix(.012,.036,h2); float yy=q.y-y0; float d=r*(1.+.55*ss(L-.09,L,yy))-length(vec2(q.x-xc,yy-clamp(yy,-.2,L))); f=smax(f,d,.055); } return f; }
    void main(){ vec2 u=vUv,q=u*vec2(1.7778,1.); vec3 c; vec2 e=vec2(.006,0.); bool up=p<.40;
      float f=up?field(q):film(q), m=ss(0.,up?.008:.004,f); float g=up?0.:ss(.0,-.018,f)*ss(-.05,-.0,f); vec3 base=up?A(u):B(u+vec2(0.,.010*g))*(1.-.30*g);
      vec2 w=q*2.3+vec2(0.,-p*1.6); float n=fbm(w+fbm(w*1.6)*1.3), n2=fbm(w*2.4+5.); float hx=fbm(w+e.xy*4.+fbm((w+e.xy*4.)*1.6)*1.3)-n, hy=fbm(w+e.yx*4.+fbm((w+e.yx*4.)*1.6)*1.3)-n; vec3 N=normalize(vec3(-hx,-hy,.035)); float fx2=(up?field(q+e.xy):film(q+e.xy))-f, fy=(up?field(q+e.yx):film(q+e.yx))-f; float ed=up?ss(.09,.0,f):ss(.035,.0,f); N=normalize(N+vec3(-fx2,-fy,0.)*(up?70.:120.)*ed);
      vec3 pig=mix(vec3(.010,.085,.34),vec3(.03,.24,.62),n); pig=mix(pig,vec3(.02,.36,.30),ss(.50,.66,n2)); pig=mix(pig,vec3(.95,.62,.18),ss(.74,.80,n2*.6+vnoise(q*90.)*.4)*.8); float df=max(dot(N,normalize(vec3(-.4,.7,.6))),0.); pig*=.45+1.05*df; pig+=vec3(1.)*pow(max(dot(N,normalize(vec3(-.3,.55,.8))),0.),42.)*.75;
      c=mix(base,pig,m); gl_FragColor=vec4(c,1.); }`);
  // 宋→明：浪头从上面拍下来盖住镜头（用的就是那张浪的画，倒过来扑）→ 白沫炸开 → 沫子的白变成瓷的白，蓝的退成花纹
  const wave = mk(`uniform sampler2D tW; vec4 W(vec2 s){ if(s.x<.002||s.x>.998||s.y<.02||s.y>.998) return vec4(0.); vec4 d=texture2D(tW,s); return vec4(toLin(d.rgb),d.a); }
    vec4 crest(vec2 q,float Y0,float cx,float rot,float Z,float sg){ vec2 d=q-vec2(.889,Y0); float c=cos(rot),s=sin(rot); d=mat2(c,-s,s,c)*d; d.x+=.030*sin(d.y*5.+time*7.)+.05*d.y*d.y*sg; d.y+=.022*sin(d.x*6.-time*9.); return W(vec2(cx+sg*d.x/(Z*2.145),1.-d.y/Z)); }
    float drops(vec2 q,float s,float dn,float sp){ vec2 g=q*s+vec2(0.,time*sp); vec2 i=floor(g); float o=0.; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec2 j=i+vec2(float(x),float(y)); float h=hash12(j+s); if(h>dn) continue; vec2 c=j+vec2(hash12(j+3.7),hash12(j+9.1)); float r=.05+.25*pow(hash12(j+5.3),3.); vec2 d=g-c; d.y*=.62; float l=length(d)/r; o=max(o,ss(1.,.75,l)*(.55+.45*ss(.35,.9,l)+.45*ss(.35,.0,length(d/r+vec2(.3,-.35))))); } return o; }
    void main(){ vec2 u=vUv,q=u*vec2(1.7778,1.); const float F=.29; float f=ss(0.,1.,p/F), g=max(0.,p-F); f=f*.55+.45*(p/F>1.?1.:pow(p/F,1.6));
      float Y=mix(1.10,-1.18,f)-g*.55, Yb=mix(1.32,-1.02,f)-g*.4; vec3 c=A(u+vec2(0.,.03*f*sin(q.x*9.+time*12.)))*mix(1.,.38,ss(.0,F,p));
      vec4 w2=crest(q,Yb,.60+g*.10,.16-.10*f,3.3,-1.), w1=crest(q,Y,mix(.50,.40,f)-g*.12,-.20+.26*f,2.7,1.);
      vec3 deep=mix(vec3(.004,.022,.12),vec3(.02,.15,.42),fbm(vec2(q.x*3.+q.y*2.,q.y*7.-time*2.))); c=mix(c,deep,ss(F*.72,F*.98,p)*ss(-.1,.25,q.y-Y));
      c=mix(c,w2.rgb*vec3(.42,.52,.70),w2.a); c=mix(c,vec3(0.,.008,.05),.55*ss(.0,.10,crest(q+vec2(-.018,.040),Y,mix(.50,.40,f)-g*.12,-.20+.26*f,2.7,1.).a)*(1.-w1.a)); c=mix(c,w1.rgb*1.06,w1.a);
      float near=exp(-pow((q.y-Y)*2.6,2.))+ss(.22,.32,p)*.9; float dr=max(drops(q,7.,.42,3.),max(drops(q+.37,15.,.50,6.),drops(q+.71,29.,.45,9.)*.9)); c=mix(c,vec3(.90,.95,1.),dr*clamp(near*1.3,0.,1.)*(1.-ss(.5,.8,p)));
      // 白沫：拍到镜头上那一下炸开
      float fk=ss(F-.04,F+.13,p); float n=fbm(q*3.2+vec2(0.,-time*1.4))*.75+vnoise(q*13.+vec2(0.,-time*4.))*.25; float r=length((u-vec2(.5,.45))*vec2(1.5,1.)); float th=mix(1.05,.40,fk)+.22*r*(1.-fk); float fo=ss(th,th+.09,n+.12*fk); float ed=ss(th-.02,th+.03,n+.12*fk)*(1.-ss(th+.03,th+.16,n+.12*fk)); vec3 fc=mix(vec3(.62,.78,.95),vec3(.93,.96,.98),ss(th+.02,th+.20,n+.12*fk)); { vec4 wf=W(vec2(.33+.25*u.x+.02*g*u.y,.70+.235*u.y+.05*g+.004*sin(q.x*7.+time*9.))); fc=mix(fc,wf.rgb*1.08,wf.a*.9); } fc=mix(fc,vec3(.10,.30,.62),ed*.45); c=mix(c,fc,fo);
      // 沫子的白化进白瓷，剩下的蓝退成花纹
      vec3 b=B(u); float lb=clamp(dot(b,vec3(.2,.5,.3)),0.,1.2); float t2=mix(1.35,-.9,ss(F+.02,.74,p)); float k=ss(t2,t2+.35,lb*.75+(fbm(q*5.)-.5)*.5-r*.35); c=mix(c,b,k); c+=vec3(.6,.8,1.)*k*(1.-k)*.35;
      gl_FragColor=vec4(c,1.); }`, { tW: E.tex.wave });
  // 明→清：那片白瓷的白，化成灯照亮的幕布
  const white = mk(`void main(){ vec2 u=vUv; float r=length((u-vec2(.5,.52))*vec2(1.5,1.)); float a=ss(.0,.28,p), k=ss(.0,.9,(p-.30)/.70*1.6-(.9-r)*.7); vec3 w=mix(vec3(.92,.94,.95),vec3(1.12,.86,.55),ss(.25,.8,p))*(1.02-.15*r); vec3 c=mix(A(u),w,a); c=mix(c,B(u),k*step(.30,p)); gl_FragColor=vec4(c,1.); }`);
  // 清→今：火星把幕布烧穿，洞里是打铁花的夜
  const burn = mk(`void main(){ vec2 u=vUv,q=(u-vec2(.5,.53))*vec2(1.7778,1.); float e=p*p*(1.6-.6*p); float n=(fbm(q*5.+3.)-.5)*.34+(fbm(q*17.)-.5)*.10+(vnoise(q*60.)-.5)*.02; float d=length(q)-1.55*e; float s2=ss(.18,1.,p); d=min(d,length(q-vec2(-.46,.16))-.62*s2); d=min(d,length(q-vec2(.52,-.10))-.70*ss(.10,1.,p)); d=min(d,length(q-vec2(.20,.36))-.5*ss(.25,1.,p)); d=min(d,length(q-vec2(-.30,-.30))-.62*ss(.3,1.,p)); d+=n*ss(0.,.12,p); if(p<.01)d=1.;
      vec3 a=A(u+normalize(q+.0001)*.010*ss(.10,.0,d)), b=B((u-.5)*mix(.90,1.,p)+.5); float ch=ss(.13,.0,d); a=mix(a,vec3(.05,.018,.006),ch*ch*.96); a+=vec3(1.5,.45,.06)*exp(-max(d,0.)*30.)*.9; vec3 c=d>0.?a:b; c+=vec3(2.4,1.15,.32)*exp(-abs(d)*95.)*1.5; c+=vec3(1.,.45,.12)*exp(-abs(d)*16.)*.35; gl_FragColor=vec4(c,1.); }`);
  // 铁花→骑鱼灯：一道火花帘子从上往下落
  const curtain = mk(`void main(){ vec2 u=vUv; float st=vnoise(vec2(u.x*46.,time*2.))*.6+vnoise(vec2(u.x*150.,7.))*.4; float y=1.45-1.95*p-(st-.5)*.42-.10*sin(u.x*5.+1.); float d=u.y-y; vec3 c=d>0.?B(u):A(u); float tail=exp(-max(d,0.)*5.)*step(0.,d); float line=pow(vnoise(vec2(u.x*210.,3.)),3.)*(.4+.6*vnoise(vec2(u.x*90.,u.y*26.+time*34.))); c+=vec3(2.3,1.2,.38)*line*tail*1.7; c+=vec3(1.8,.85,.25)*exp(-abs(d)*26.)*(.2+st*.8); gl_FragColor=vec4(c,1.); }`);
  // 骑鱼灯→夜空：往上一窜，烟花在眼前炸开
  const flash = mk(`void main(){ vec2 u=vUv, c0=vec2(.5,.62); vec3 a=vec3(0.),b=vec3(0.); for(int i=0;i<10;i++){ float k=(float(i)+hash12(u*vec2(1920.,1080.)))/10.; a+=A(c0+(u-c0)*(1.-p*.75*k-.15*p)); b+=B(c0+(u-c0)*(1.-(1.-p)*.7*k)); } a/=10.; b/=10.; vec3 c=mix(a,b,ss(.42,.62,p)); float r=length((u-c0)*vec2(1.7778,1.)); float g=exp(-pow((p-.5)*5.2,2.)); float an=atan(u.y-c0.y,(u.x-c0.x)*1.7778); float ray=pow(vnoise(vec2(an*22.,2.)),3.)*ss(.0,.5,r); c+=vec3(1.35,.72,.24)*g*(exp(-r*3.2)*.95+ray*1.0*exp(-r*.9)+.07); gl_FragColor=vec4(c,1.); }`);
  const mixer = mk(`void main(){ vec2 u=vUv; float k=ss(0.,1.,p); gl_FragColor=vec4(mix(A(u),B(u),k),1.); }`);
  return [
    { a: 'pitrun', b: 'mural', t0: 8.62, t1: 9.32, draw: run(wall) },
    { a: 'mural', b: 'scroll', t0: 13.74, t1: 14.52, draw: run(paint) },
    { a: 'scroll', b: 'vase', t0: 19.68, t1: 20.78, draw: run(wave), mb: (t) => (t < 20.12 ? 16 : 1), every: (t) => (t < 19.85 ? 1 : 4), bAt: 0.28 }, // 头几帧江里的浪自己也扑得快，每次采样都要重画；浪头盖满以后 4 次才重画一遍。0.28 以前瓶子全让浪盖着，不画
    { a: 'crash', b: 'puppet', t0: 25.40, t1: 25.95, draw: run(white) },
    { a: 'puppet', b: 'iron', t0: 29.86, t1: 30.72, draw: run(burn) },
    { a: 'iron', b: 'ride', t0: 32.30, t1: 32.80, draw: run(curtain) },
    { a: 'ride', b: 'sky', t0: 34.82, t1: 35.18, draw: run(flash) },
    { a: 'print', b: 'home', t0: 42.88, t1: 43.12, draw: run(mixer) },
  ];
}
