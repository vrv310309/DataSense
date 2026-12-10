import { useEffect, useState } from "react";
import { ArrowDown, ArrowUpRight, Database, Layers3, Activity, Sparkles } from "lucide-react";
import ObservatoryBackdrop from "./ObservatoryBackdrop.jsx";
import "./phoenix.css";

const chapters = [
  { no:"01 / STRUCTURE", title:"Understand the shape.", text:"See what is present, what is missing and how each field behaves.", icon:Database, art:"structure" },
  { no:"02 / PREPARATION", title:"Prepare with confidence.", text:"Review data quality and understand the impact of every change.", icon:Layers3, art:"preparation" },
  { no:"03 / DISCOVERY", title:"Find the relationships.", text:"Explore distributions, patterns and connections in the evidence.", icon:Activity, art:"discovery" },
  { no:"04 / INTERPRETATION", title:"Ask better questions.", text:"Build a grounded explanation from the data you can inspect.", icon:Sparkles, art:"interpretation" },
  { no:"05 / THE WATER LILY ROOM", title:"Step into the workspace.", text:"Bring your own file, or open the sample. Your data stays in this browser.", icon:ArrowUpRight, art:"arrival" }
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
  const active=Math.min(chapters.length-1,Math.max(0,Math.floor(progress*chapters.length)));
  const chapter=chapters[active];
  const Icon=chapter.icon;
  return <section className="phoenix-journey" id="experience" aria-label="The DataSense journey">
    <ObservatoryBackdrop/>
    <div className="phoenix-stage">
      <div className={`phoenix-intro ${progress>.08?"is-away":""}`}>
        <span className="phoenix-kicker"><i/> LOCAL-FIRST DATA OBSERVATORY <b>AHMEDABAD · INDIA</b></span>
        <h1>Look closer.<br/><em>Find what matters.</em></h1>
        <p>A quieter way to prepare, explore and understand your data. Start with the evidence. Follow the signal. Leave with a clearer view.</p>
        <a className="phoenix-scroll" href="#workspace"><span/> ENTER THE OBSERVATORY <ArrowDown size={14}/></a>
      </div>
      <div className="phoenix-artifact" key={active}>
        <div className={`phoenix-art ${chapter.art}`} aria-hidden="true"><span/><i/><b/><small/></div>
        <div className="phoenix-plaque">
          <span>{chapter.no}</span><h2>{chapter.title}</h2><p>{chapter.text}</p>
          <div className="phoenix-actions">
            {active===chapters.length-1&&<a className="capsule capsule-gold" href="#workspace">Enter the workspace <ArrowUpRight size={15}/></a>}
          </div>
        </div>
      </div>
      <div className="phoenix-hud"><span>DATA / IN FOCUS <i>·</i> {String(active+1).padStart(2,"0")} — 05</span><div className="phoenix-dots">{chapters.map((item,i)=><span key={item.no} className={i===active?"active":""}/>)}</div><a href="#workspace">SKIP TO WORKSPACE <ArrowUpRight size={12}/></a></div>
    </div>
  </section>;
}
