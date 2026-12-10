import React from "react";

const stars = Array.from({ length: 72 }, (_, i) => ({
  x: (i * 193.7 + 71) % 1600,
  y: (i * 83.3 + 19) % 410,
  r: 0.7 + (i % 4) * 0.32,
  opacity: 0.18 + (i % 5) * 0.1,
}));
const trees = [430,458,487,1110,1138,1168,1200];

function Willow({ side = "left" }) {
  return <svg className={`observatory-willow observatory-willow--${side}`} viewBox="0 0 420 620" aria-hidden="true">
    <g fill="none" stroke="#738b75" strokeWidth="1.2" opacity=".65">
      {Array.from({length:12},(_,i)=><path key={i} d={`M${12+i*32} -12 C${25+i*33} 140 ${-8+i*39} 290 ${42+i*28} 600`}/>)}
    </g>
    <g fill="#839779" opacity=".56">
      {Array.from({length:118},(_,i)=>{
        const x=10+(i*47)%405, y=(i*71)%590;
        return <ellipse key={i} cx={x} cy={y} rx="8" ry="2.1" transform={`rotate(${(i%2?1:-1)*(55+(i%6)*8)} ${x} ${y})`}/>;
      })}
    </g>
  </svg>;
}

export default function ObservatoryBackdrop() {
  return <div className="observatory-backdrop" aria-hidden="true">
    <svg className="observatory-landscape" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">
      <defs>
        <linearGradient id="obs-sky" x2="0" y2="1"><stop stopColor="#111c2a"/><stop offset=".62" stopColor="#283c46"/><stop offset="1" stopColor="#52665e"/></linearGradient>
        <radialGradient id="obs-glow"><stop stopColor="#c9b88a" stopOpacity=".3"/><stop offset="1" stopColor="#c9b88a" stopOpacity="0"/></radialGradient>
        <linearGradient id="obs-water" x2="0" y2="1"><stop stopColor="#405e59"/><stop offset=".42" stopColor="#203c3c"/><stop offset="1" stopColor="#0d2229"/></linearGradient>
        <linearGradient id="obs-streak" x2="0" y2="1"><stop stopColor="#e3d1a6" stopOpacity=".42"/><stop offset="1" stopColor="#e3d1a6" stopOpacity="0"/></linearGradient>
        <filter id="obs-ripple"><feTurbulence baseFrequency=".004 .11" numOctaves="2" seed="5"/><feDisplacementMap in="SourceGraphic" scale="13"/></filter>
        <mask id="obs-reflection"><linearGradient id="obs-fade" x2="0" y2="1"><stop stopColor="white" stopOpacity=".8"/><stop offset="1" stopColor="white" stopOpacity="0"/></linearGradient><rect y="540" width="1600" height="360" fill="url(#obs-fade)"/></mask>
      </defs>
      <rect width="1600" height="540" fill="url(#obs-sky)"/>
      <ellipse cx="800" cy="505" rx="560" ry="300" fill="url(#obs-glow)"/>
      {stars.map((s,i)=><circle key={i} cx={s.x} cy={s.y} r={s.r} fill="#f2e8ce" opacity={s.opacity}/>)}
      <g fill="#101e25">
        <path d="M0 510 Q180 455 330 490 T600 478 H1000 Q1170 450 1330 487 T1600 470 V540 H0Z"/>
        {trees.map((x,i)=><ellipse key={x} cx={x} cy={470-i%2*8} rx={10+i%3*3} ry={32+i%4*7}/>)}
      </g>
      <g transform="translate(800 0)">
        <g fill="#1a2b31">
          <rect x="-258" y="452" width="516" height="48"/><rect x="-274" y="435" width="34" height="65"/><rect x="240" y="435" width="34" height="65"/>
          <rect x="-86" y="414" width="172" height="86"/><rect x="-62" y="390" width="124" height="24"/>
          <path d="M-68 390 A68 60 0 0 1 68 390Z"/>
        </g>
        <g stroke="#b9a77c" strokeWidth="2" opacity=".55" fill="none">
          {Array.from({length:25},(_,i)=><path key={i} d={`M${-252+i*21} 458V498`}/>)}
          <path d="M-274 446H274M-86 414H86M-62 390H62M-68 390A68 60 0 0 1 68 390"/>
          <path d="M-29 500V449A29 29 0 0 1 29 449V500" strokeWidth="3"/>
        </g>
        <path d="M-24 500V449A24 24 0 0 1 24 449V500Z" fill="#d6c39a" opacity=".82"/>
      </g>
      <rect y="540" width="1600" height="360" fill="url(#obs-water)"/>
      <g mask="url(#obs-reflection)" filter="url(#obs-ripple)" opacity=".62">
        <g transform="translate(0 1080) scale(1 -1)">
          <path d="M0 510 Q180 455 330 490 T600 478 H1000 Q1170 450 1330 487 T1600 470 V540 H0Z" fill="#172a30"/>
          <g transform="translate(800 0)" fill="#22373b"><rect x="-258" y="452" width="516" height="48"/><rect x="-86" y="414" width="172" height="86"/><path d="M-68 390A68 60 0 0 1 68 390Z"/></g>
        </g>
        <path d="M770 540H830L900 900H700Z" fill="url(#obs-streak)"/>
        {Array.from({length:22},(_,i)=><path key={i} d={`M${660+(i*61)%300} ${570+i*14}h${28+(i%5)*15}`} stroke="#d8c69d" opacity={.1+(i%4)*.04} strokeWidth="2"/>)}
      </g>
      <path d="M0 540H1600" stroke="#d6c69e" opacity=".18"/>
    </svg>
    <Willow side="left"/><Willow side="right"/>
    <div className="observatory-grain"/>
  </div>;
}
