import { useEffect, useState } from "react";
import { ArrowDown, ArrowUpRight } from "lucide-react";
import ObservatoryBackdrop from "./ObservatoryBackdrop.jsx";
import "./phoenix.css";

const chapters = [
  { no:"01", label:"STRUCTURE", title:"Understand the shape.", text:"See what is present, what is missing and how each field behaves." },
  { no:"02", label:"PREPARATION", title:"Prepare with confidence.", text:"Review data quality, resolve inconsistencies and understand every change." },
  { no:"03", label:"DISCOVERY", title:"Find the relationships.", text:"Explore distributions, patterns and connections hidden in the evidence." },
  { no:"04", label:"INTERPRETATION", title:"Ask better questions.", text:"Build a grounded explanation from the data you can inspect." },
  { no:"05", label:"THE WATER LILY ROOM", title:"Your work begins here.", text:"Bring a CSV or Excel file into the observatory. Your data stays in this browser." }
];

export default function PhoenixJourney() {
  const [progress,setProgress]=useState(0);
  useEffect(()=>{
    let raf=0;
    const update=()=>{
      cancelAnimationFrame(raf);
      raf=requestAnimationFrame(()=>{
        const el=document.getElementById("experience");
        if(!el)return;
        const span=Math.max(el.offsetHeight-window.innerHeight,1);
        setProgress(Math.min(1,Math.max(0,-el.getBoundingClientRect().top/span)));
      });
    };
    window.addEventListener("scroll",update,{passive:true});
    window.addEventListener("resize",update);
    update();
    return()=>{cancelAnimationFrame(raf);window.removeEventListener("scroll",update);window.removeEventListener("resize",update);};
  },[]);
  const active=Math.min(chapters.length-1,Math.floor(progress*chapters.length));
  const chapter=chapters[active];
  const isOpening=progress<.12;
  return <section className="phoenix-journey" id="experience" aria-label="The DataSense journey">
    <ObservatoryBackdrop/>
    <div className="phoenix-stage">
      <div className="observatory-vignette"/>
      <div className="phoenix-copy" key={isOpening?"opening":chapter.no}>
        <span className="phoenix-kicker"><i/> {isOpening?"A LOCAL-FIRST DATA OBSERVATORY":chapter.no+" / "+chapter.label}<b>AHMEDABAD · INDIA</b></span>
        <h1>{isOpening?<>Look closer.<br/><em>Find what matters.</em></>:<>{chapter.title.split(" ").slice(0,-1).join(" ")}<br/><em>{chapter.title.split(" ").slice(-1)}</em></>}</h1>
        <p>{isOpening?"A quieter way to prepare, explore and understand your data. Start with the evidence. Follow the signal. Leave with a clearer view.":chapter.text}</p>
        <a className="phoenix-enter" href="#workspace">{isOpening?"ENTER THE OBSERVATORY":"OPEN THE WORKSPACE"} <ArrowUpRight size={15}/></a>
      </div>
      <div className="phoenix-scene-caption"><span>THE GRAND OBSERVATORY</span><i/> <span>AN INSTRUMENT FOR CLEARER THINKING</span></div>
      <div className="phoenix-hud"><span>THE DATA JOURNEY <i>·</i> {String(active+1).padStart(2,"0")} — 05</span><div className="phoenix-dots">{chapters.map((item,i)=><span key={item.no} className={i===active?"active":""}/>)}</div><a href="#workspace">SKIP TO WORKSPACE <ArrowUpRight size={12}/></a></div>
      <a className="phoenix-down" href="#workspace" aria-label="Scroll to workspace"><ArrowDown size={15}/></a>
    </div>
  </section>;
}
