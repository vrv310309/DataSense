import React from "react";

const stars=Array.from({length:95},(_,i)=>({x:(i*193.7+71)%1600,y:(i*83.3+19)%520,r:.65+(i%4)*.3,o:.18+(i%5)*.1}));

function Willow({side="left"}) {
  const flip=side==="right";
  return <g transform={flip?"translate(1600 0) scale(-1 1)":undefined} opacity=".92">
    <path d="M-30 0 C65 70 92 120 112 235 C126 315 92 420 52 590" fill="none" stroke="#172a28" strokeWidth="27"/>
    <path d="M20 20 C145 85 170 165 166 270 M45 50 C205 120 220 225 202 340 M78 85 C245 160 268 268 250 405 M98 120 C290 205 315 325 292 465" fill="none" stroke="#243b32" strokeWidth="9"/>
    {Array.from({length:100},(_,i)=>{const x=(i*47)%360-25,y=(i*71)%490+25;return <ellipse key={i} cx={x} cy={y} rx={9+(i%4)*2} ry="3.1" transform={`rotate(${(i%2?1:-1)*(38+(i%6)*9)} ${x} ${y})`} fill={i%3?"#526b50":"#81916a"} opacity={.35+(i%5)*.09}/>;})}
  </g>;
}

export default function ObservatoryBackdrop(){
 return <div className="observatory-backdrop" aria-hidden="true">
  <svg className="observatory-landscape" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">
   <defs>
    <linearGradient id="night-sky" x2="0" y2="1"><stop stopColor="#111d2b"/><stop offset=".55" stopColor="#263b43"/><stop offset="1" stopColor="#64715f"/></linearGradient>
    <radialGradient id="moon-halo"><stop stopColor="#e2d2a8" stopOpacity=".42"/><stop offset=".38" stopColor="#d6c49a" stopOpacity=".13"/><stop offset="1" stopColor="#d6c49a" stopOpacity="0"/></radialGradient>
    <linearGradient id="lake" x2="0" y2="1"><stop stopColor="#4d6559"/><stop offset=".25" stopColor="#294943"/><stop offset="1" stopColor="#0c2229"/></linearGradient>
    <linearGradient id="stone" x2=".85" y2="1"><stop stopColor="#d0c39d"/><stop offset=".38" stopColor="#9d9c7d"/><stop offset="1" stopColor="#485b50"/></linearGradient>
    <linearGradient id="dome" x2="0" y2="1"><stop stopColor="#d7c9a4"/><stop offset=".45" stopColor="#8d987e"/><stop offset="1" stopColor="#4c6659"/></linearGradient>
    <linearGradient id="reflection" x2="0" y2="1"><stop stopColor="#d8c69b" stopOpacity=".6"/><stop offset="1" stopColor="#d8c69b" stopOpacity="0"/></linearGradient>
    <filter id="soft"><feGaussianBlur stdDeviation="20"/></filter>
    <filter id="water-distort"><feTurbulence baseFrequency=".008 .08" numOctaves="2" seed="8"/><feDisplacementMap in="SourceGraphic" scale="8"/></filter>
    <clipPath id="lake-clip"><rect y="632" width="1600" height="268"/></clipPath>
   </defs>
   <rect width="1600" height="640" fill="url(#night-sky)"/>
   <ellipse cx="930" cy="410" rx="620" ry="370" fill="url(#moon-halo)"/>
   {stars.map((s,i)=><circle key={i} cx={s.x} cy={s.y} r={s.r} fill="#f1e8cf" opacity={s.o}/>)}
   <circle cx="1120" cy="165" r="32" fill="#e4d9b9" opacity=".76"/>
   <circle cx="1120" cy="165" r="58" fill="#e4d9b9" opacity=".16" filter="url(#soft)"/>
   <path d="M0 590 Q180 540 340 575 T680 560 Q930 540 1110 575 T1600 555 V660 H0Z" fill="#172c2c"/>
   <g opacity=".55" fill="#243c32"><path d="M0 590 Q140 510 260 565 Q340 525 420 575 L420 650H0Z"/><path d="M1160 575 Q1290 500 1410 560 Q1500 520 1600 565V650H1160Z"/></g>
   <g transform="translate(930 0)">
    <ellipse cx="0" cy="650" rx="430" ry="28" fill="#091a20" opacity=".5"/>
    <g fill="#283d37" opacity=".72"><rect x="-375" y="480" width="750" height="155"/><path d="M-400 495L-370 458H370L400 495Z"/></g>
    <g fill="url(#stone)" stroke="#394c42" strokeWidth="3">
     <rect x="-350" y="472" width="700" height="28"/><rect x="-378" y="495" width="756" height="22"/>
     <rect x="-335" y="520" width="670" height="112"/>
     {Array.from({length:15},(_,i)=><g key={i}><rect x={-310+i*44} y="522" width="24" height="110" rx="10" fill="#c4b995"/><path d={`M${-314+i*44} 522 Q${-298+i*44} 480 ${-286+i*44} 522Z`} fill="#d4c7a4"/><rect x={-313+i*44} y="625" width="30" height="9" fill="#777e67"/></g>)}
     <rect x="-145" y="398" width="290" height="104"/><rect x="-170" y="385" width="340" height="20"/>
     <path d="M-180 385 Q-160 342 -115 330 H115 Q160 342 180 385Z" fill="#b8b18e"/>
     <rect x="-125" y="355" width="250" height="35" fill="#d0c39d"/>
     <path d="M-142 355 C-145 250 -85 170 0 145 C85 170 145 250 142 355Z" fill="url(#dome)" stroke="#45594c" strokeWidth="4"/>
     <path d="M-142 355 C-145 250 -85 170 0 145 C85 170 145 250 142 355" fill="none" stroke="#e0d4b3" strokeWidth="7" opacity=".65"/>
     <path d="M-90 355 Q-84 250 0 195 Q84 250 90 355" fill="none" stroke="#5d725e" strokeWidth="3" opacity=".8"/>
     <path d="M-48 355 Q-42 235 0 212 Q42 235 48 355" fill="none" stroke="#e2d5b2" strokeWidth="3" opacity=".55"/>
     <rect x="-17" y="116" width="34" height="31" fill="#b6ad8b"/><path d="M-22 116L0 90L22 116Z" fill="#d4c69e"/><path d="M0 90V56" stroke="#d4c69e" strokeWidth="4"/><circle cy="52" r="5" fill="#e5d5a8"/>
     <rect x="-70" y="430" width="140" height="72" fill="#30483f"/><path d="M-62 502V464A62 62 0 0 1 62 464V502Z" fill="#d8c9a5"/><path d="M-52 502V466A52 52 0 0 1 52 466V502Z" fill="#233c38"/>
    </g>
    <g fill="none" stroke="#e0d2ad" strokeWidth="4" opacity=".6"><path d="M-390 468H390M-365 510H365M-340 635H340"/><path d="M-178 381H178"/></g>
   </g>
   <rect y="640" width="1600" height="260" fill="url(#lake)"/>
   <g clipPath="url(#lake-clip)" filter="url(#water-distort)" opacity=".55">
    <g transform="translate(0 1280) scale(1 -1)">
     <g transform="translate(930 0)" fill="#8c9476" opacity=".72"><path d="M-400 495H400V520H-400Z"/><rect x="-350" y="520" width="700" height="112"/><path d="M-142 355C-145 250 -85 170 0 145C85 170 145 250 142 355Z"/></g>
    </g>
    <path d="M760 642H1100L1220 900H630Z" fill="url(#reflection)" opacity=".5"/>
    {Array.from({length:38},(_,i)=><path key={i} d={`M${580+(i*79)%500} ${660+i*7}h${22+(i%7)*19}`} stroke="#d8c69b" strokeWidth={1+i%3} opacity={.12+(i%4)*.045}/>)}
   </g>
   <path d="M0 640H1600" stroke="#d6c69e" opacity=".25"/>
   <Willow side="left"/><Willow side="right"/>
   <g fill="#172c29" opacity=".72"><path d="M0 900V690Q75 645 165 685Q245 650 330 700V900Z"/><path d="M1600 900V690Q1510 642 1430 685Q1340 650 1260 700V900Z"/></g>
   <g stroke="#8b9870" strokeWidth="2" opacity=".3" fill="none"><path d="M0 680Q220 650 390 705M1600 680Q1380 650 1210 705"/></g>
  </svg>
  <div className="observatory-grain"/>
 </div>;
}
