import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { ArrowDown, ArrowUpRight, Database, Layers3, Activity, Sparkles } from "lucide-react";
import "./phoenix.css";

const chapters = [
  { no:"I — STRUCTURE", title:"Understand the shape.", text:"See what is present, what is missing and how each field behaves.", icon:Database, art:"structure" },
  { no:"II — PREPARATION", title:"Prepare with confidence.", text:"Review data quality and understand the impact of every change.", icon:Layers3, art:"preparation" },
  { no:"III — DISCOVERY", title:"Find the relationships.", text:"Explore distributions, patterns and connections in the evidence.", icon:Activity, art:"discovery" },
  { no:"IV — INTERPRETATION", title:"Ask better questions.", text:"Build a grounded explanation from the data you can inspect.", icon:Sparkles, art:"interpretation" },
  { no:"V — THE WATER LILY ROOM", title:"Step into the workspace.", text:"Bring your own file, or open the sample. Your data stays in this browser.", icon:ArrowUpRight, art:"arrival" }
];

function PondCanvas() {
  const host = useRef(null);
  useEffect(() => {
    const node = host.current;
    if (!node) return;
    let renderer, frame = 0, stopped = false;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    try {
      renderer = new THREE.WebGLRenderer({ alpha:true, antialias:false, powerPreference:"low-power" });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25));
      renderer.setSize(window.innerWidth, window.innerHeight);
      node.appendChild(renderer.domElement);
      const scene = new THREE.Scene();
      const camera = new THREE.OrthographicCamera(-1,1,1,-1,0,1);
      const uniforms = { uTime:{value:0}, uScroll:{value:0}, uPointer:{value:new THREE.Vector2(.5,.5)}, uResolution:{value:new THREE.Vector2(window.innerWidth,window.innerHeight)} };
      const material = new THREE.ShaderMaterial({
        uniforms, vertexShader:`varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position,1.0);}`,
        fragmentShader:`precision highp float; varying vec2 vUv; uniform float uTime; uniform float uScroll; uniform vec2 uPointer; uniform vec2 uResolution;
        float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
        void main(){
          vec2 uv=vUv; float aspect=uResolution.x/uResolution.y; vec2 p=uv-0.5; p.x*=aspect;
          float t=uTime*0.12; float horizon=smoothstep(0.12,0.9,uv.y);
          float wave=sin(p.x*8.0+uv.y*18.0+t)*0.018+sin(p.x*17.0-uv.y*12.0-t*1.4)*0.009;
          float ripple=sin(length((uv-uPointer)*vec2(aspect,1.0))*70.0-uTime*2.0)*0.012;
          float shimmer=sin((uv.y+wave+ripple)*210.0+t*2.0)*0.5+0.5;
          vec3 deep=vec3(0.025,0.075,0.082), mid=vec3(0.075,0.19,0.17), light=vec3(0.47,0.39,0.23);
          float glint=pow(shimmer,13.0)*0.16*horizon;
          float sun=exp(-length((uv-vec2(.72,.72))*vec2(aspect,1.0))*5.0)*.32;
          vec3 col=mix(deep,mid,smoothstep(0.0,0.85,uv.y+wave));
          col=mix(col,light,glint+sun*.18);
          float grain=(hash(floor(uv*uResolution*.35)+floor(uTime*8.0))-.5)*.018;
          col+=grain;
          float vignette=1.0-smoothstep(.35,1.0,length(p));
          col*=.68+.32*vignette;
          gl_FragColor=vec4(col,1.0);
        }`
      });
      const plane = new THREE.Mesh(new THREE.PlaneGeometry(2,2),material); scene.add(plane);
      const resize=()=>{renderer.setSize(window.innerWidth,window.innerHeight);uniforms.uResolution.value.set(window.innerWidth,window.innerHeight);};
      const move=e=>uniforms.uPointer.value.set(e.clientX/window.innerWidth,1-e.clientY/window.innerHeight);
      const scroll=()=>uniforms.uScroll.value=Math.min(window.scrollY/(window.innerHeight*4),1);
      const draw=()=>{if(stopped)return;uniforms.uTime.value=performance.now()/1000;renderer.render(scene,camera);if(!reduced)frame=requestAnimationFrame(draw);};
      window.addEventListener("resize",resize);window.addEventListener("pointermove",move,{passive:true});window.addEventListener("scroll",scroll,{passive:true});scroll();draw();
      return ()=>{stopped=true;cancelAnimationFrame(frame);window.removeEventListener("resize",resize);window.removeEventListener("pointermove",move);window.removeEventListener("scroll",scroll);plane.geometry.dispose();material.dispose();renderer.dispose();renderer.domElement.remove();};
    } catch (error) {
      node.dataset.webgl="unavailable";
      return () => { stopped=true; if(renderer){renderer.dispose();renderer.domElement.remove();} };
    }
  },[]);
  return <div className="phoenix-pond" ref={host} aria-hidden="true"/>;
}

export default function PhoenixJourney() {
  const [progress,setProgress]=useState(0);
  useEffect(()=>{
    let raf=0;
    const update=()=>{cancelAnimationFrame(raf);raf=requestAnimationFrame(()=>{const el=document.getElementById("experience");if(!el)return;const rect=el.getBoundingClientRect();const span=Math.max(el.offsetHeight-window.innerHeight,1);setProgress(Math.min(1,Math.max(0,-rect.top/span)));});};
    window.addEventListener("scroll",update,{passive:true});window.addEventListener("resize",update);update();
    return()=>{cancelAnimationFrame(raf);window.removeEventListener("scroll",update);window.removeEventListener("resize",update);};
  },[]);
  const active=Math.min(chapters.length-1,Math.max(0,Math.floor(progress*chapters.length)));
  const chapter=chapters[active];
  return <>
    <PondCanvas/>
    <section className="phoenix-journey" id="experience" aria-label="The DataSense journey">
      <div className="phoenix-stage">
        <div className={`phoenix-intro ${progress>.08?"is-away":""}`}>
          <span className="phoenix-kicker"><i/> A PLACE FOR CLEARER THINKING <b>01 / 05</b></span>
          <h1>Look closer.<br/><em>Find what matters.</em></h1>
          <p>A quieter way to prepare, explore and understand your data. Start with the evidence. Follow the signal. Leave with a clearer view.</p>
          <a className="phoenix-scroll" href="#workspace"><span/> ENTER THE OBSERVATORY <ArrowDown size={14}/></a>
        </div>
        <div className="phoenix-artifact" key={active}>
          <div className={`phoenix-art ${chapter.art}`} aria-hidden="true"><span/><i/><b/><small/></div>
          <div className="phoenix-plaque">
            <span>{chapter.no}</span><h2>{chapter.title}</h2><p>{chapter.text}</p>
            {active===chapters.length-1&&<div className="phoenix-actions"><a className="capsule capsule-gold" href="#workspace">Enter the workspace <ArrowUpRight size={15}/></a></div>}
          </div>
        </div>
        <div className="phoenix-hud"><span>23° 01' N <i>·</i> 72° 34' E</span><div className="phoenix-dots">{chapters.map((item,i)=><span key={item.no} className={i===active?"active":""}/>)}</div><a href="#workspace">SKIP TO WORKSPACE <ArrowUpRight size={12}/></a></div>
      </div>
    </section>
  </>;
}
