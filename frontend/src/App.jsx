import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import Papa from "papaparse";
import * as XLSX from "xlsx";
import { Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Check, Database, Download, FileSpreadsheet, FileUp, Layers3, Menu, Search, Sparkles, Table2, UploadCloud, X, RotateCcw } from "lucide-react";

const sampleRows = [
  { date:"2026-01-03", region:"West", product:"Studio", revenue:18400, units:42, satisfaction:4.6 },
  { date:"2026-01-04", region:"North", product:"Core", revenue:12600, units:31, satisfaction:4.2 },
  { date:"2026-01-05", region:"South", product:"Studio", revenue:22100, units:53, satisfaction:4.8 },
  { date:"2026-01-06", region:"East", product:"Field", revenue:9800, units:28, satisfaction:4.1 },
  { date:"2026-01-07", region:"West", product:"Core", revenue:15700, units:39, satisfaction:4.4 },
  { date:"2026-01-08", region:"North", product:"Field", revenue:11300, units:27, satisfaction:4.0 },
  { date:"2026-01-09", region:"South", product:"Core", revenue:19400, units:46, satisfaction:4.7 },
  { date:"2026-01-10", region:"East", product:"Studio", revenue:24800, units:58, satisfaction:4.9 },
  { date:"2026-01-11", region:"West", product:"Field", revenue:10900, units:29, satisfaction:4.3 },
  { date:"2026-01-12", region:"North", product:"Studio", revenue:21300, units:51, satisfaction:4.7 },
  { date:"2026-01-13", region:"South", product:"Field", revenue:13200, units:34, satisfaction:4.2 },
  { date:"2026-01-14", region:"East", product:"Core", revenue:17600, units:43, satisfaction:4.5 },
];

function ObservatoryScene() {
  const hostRef = useRef(null);
  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#0b1020");
    scene.fog = new THREE.Fog("#0b1020", 12, 28);
    const camera = new THREE.PerspectiveCamera(38, 1, .1, 80);
    camera.position.set(0, 4.1, 13.1);
    camera.lookAt(0, 3.05, -.4);
    const renderer = new THREE.WebGLRenderer({ antialias:true, alpha:false, powerPreference:"low-power" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.12;
    host.appendChild(renderer.domElement);

    scene.add(new THREE.HemisphereLight(0xf6e9ca, 0x10182a, 1.65));
    const sun = new THREE.DirectionalLight(0xf1d9a4, 3.2); sun.position.set(-4,10,5); scene.add(sun);
    const fill = new THREE.PointLight(0x8299c4, 20, 20, 2); fill.position.set(4,5,-3); scene.add(fill);
    const apertureLight = new THREE.PointLight(0xe9d5a4, 34, 16, 2); apertureLight.position.set(0,8.5,-.5); scene.add(apertureLight);

    const mat = (color, roughness=.8, metalness=.02) => new THREE.MeshStandardMaterial({ color, roughness, metalness });
    const stone = mat(0x222d49,.84);
    const cream = mat(0xcbbd9f,.76);
    const dark = mat(0x11192d,.9);
    const gold = mat(0xb8a16a,.42,.6);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(7.3,128),mat(0x151d32,.68,.12));
    floor.rotation.x=-Math.PI/2; scene.add(floor);
    [1.35,2.1,3.15,4.25,5.3].forEach((r,i)=>{const ring=new THREE.Mesh(new THREE.TorusGeometry(r,i===2?.02:.012,8,128),i===2?gold:cream);ring.rotation.x=Math.PI/2;ring.position.y=.025+i*.002;scene.add(ring);});
    const path = new THREE.Mesh(new THREE.BoxGeometry(3.9,.1,8.4),dark); path.position.set(0,.04,5.1); scene.add(path);
    [-1.72,1.72].forEach(x=>{const line=new THREE.Mesh(new THREE.BoxGeometry(.025,.02,7.8),gold);line.position.set(x,.1,5.1);scene.add(line);});

    const wall = new THREE.Mesh(new THREE.CylinderGeometry(5.15,5.15,3.8,96,1,true),stone); wall.position.y=2.25; scene.add(wall);
    [[.42,.11,cream],[4.12,.15,gold]].forEach(([y,r,m])=>{const band=new THREE.Mesh(new THREE.TorusGeometry(5.13,r,12,128),m);band.rotation.x=Math.PI/2;band.position.y=y;scene.add(band);});
    for(let i=0;i<16;i++){const a=i/16*Math.PI*2,x=Math.cos(a)*4.72,z=Math.sin(a)*4.72-.5;const col=new THREE.Mesh(new THREE.CylinderGeometry(.105,.14,3.5,16),cream);col.position.set(x,2.05,z);scene.add(col);const cap=new THREE.Mesh(new THREE.CylinderGeometry(.22,.16,.16,20),gold);cap.position.set(x,3.78,z);scene.add(cap);const base=new THREE.Mesh(new THREE.CylinderGeometry(.2,.22,.16,20),cream);base.position.set(x,.36,z);scene.add(base);}
    const dome = new THREE.Mesh(new THREE.SphereGeometry(5.15,96,48,0,Math.PI*2,.19,Math.PI/2-.19),new THREE.MeshStandardMaterial({color:0x1b2540,roughness:.9,side:THREE.BackSide}));dome.position.set(0,3.95,-.5);scene.add(dome);
    const oculus = new THREE.Mesh(new THREE.TorusGeometry(.98,.16,20,128),gold);oculus.position.set(0,8.42,-.5);oculus.rotation.x=Math.PI/2;scene.add(oculus);
    const lens = new THREE.Mesh(new THREE.CircleGeometry(.8,96),new THREE.MeshBasicMaterial({color:0xe8d4a4,transparent:true,opacity:.12,side:THREE.DoubleSide}));lens.position.set(0,8.39,-.5);lens.rotation.x=-Math.PI/2;scene.add(lens);
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(.2,1.2,4.2,64,1,true),new THREE.MeshBasicMaterial({color:0xd9c28e,transparent:true,opacity:.055,side:THREE.DoubleSide,depthWrite:false}));shaft.position.set(0,6.25,-.5);scene.add(shaft);
    for(let i=0;i<5;i++){const a=Math.PI+(i-2)*.39,x=Math.sin(a)*4.93,z=Math.cos(a)*4.93-.5;const bay=new THREE.Mesh(new THREE.BoxGeometry(.04,1.45,.88),cream);bay.position.set(x,2.15,z);bay.rotation.y=a;scene.add(bay);const inset=new THREE.Mesh(new THREE.BoxGeometry(.045,1.08,.58),dark);inset.position.set(x*.995,2.15,z*.995);inset.rotation.y=a;scene.add(inset);}
    [-2.35,2.35].forEach(x=>{const pier=new THREE.Mesh(new THREE.BoxGeometry(.34,3.8,.46),cream);pier.position.set(x,1.9,4.55);scene.add(pier);});
    const lintel=new THREE.Mesh(new THREE.BoxGeometry(5.05,.38,.55),gold);lintel.position.set(0,3.82,4.55);scene.add(lintel);
    for(let i=0;i<8;i++){const a=i/8*Math.PI*2,lamp=new THREE.Mesh(new THREE.BoxGeometry(.12,.28,.12),gold);lamp.position.set(Math.cos(a)*4.92,3.35,Math.sin(a)*4.92-.5);scene.add(lamp);}

    let frame=0, pointer=0, target=0;
    const reduced=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const resize=()=>{const w=Math.max(host.clientWidth,1),h=Math.max(host.clientHeight,1);camera.aspect=w/h;camera.fov=w<620?44:38;camera.position.z=w<620?15:13.1;camera.updateProjectionMatrix();renderer.setSize(w,h);};
    const onPointer=e=>{const rect=host.getBoundingClientRect();pointer=((e.clientX-rect.left)/Math.max(rect.width,1)-.5)*.16;};
    host.addEventListener("pointermove",onPointer);window.addEventListener("resize",resize);
    const observer=new ResizeObserver(resize);observer.observe(host);
    const animate=()=>{frame=requestAnimationFrame(animate);if(!reduced){target+=(pointer-target)*.025;scene.rotation.y=target+Math.sin(performance.now()*.00012)*.012;apertureLight.intensity=34+Math.sin(performance.now()*.0005)*2;}renderer.render(scene,camera);};
    resize();animate();
    return ()=>{cancelAnimationFrame(frame);observer.disconnect();host.removeEventListener("pointermove",onPointer);window.removeEventListener("resize",resize);scene.traverse(o=>{o.geometry?.dispose();if(o.material)(Array.isArray(o.material)?o.material:[o.material]).forEach(m=>m.dispose());});renderer.dispose();renderer.domElement.remove();};
  },[]);
  return <div className="observatory-canvas" ref={hostRef} role="img" aria-label="Original procedural 3D observatory interior with circular rotunda, columns, oculus and entrance axis" />;
}

function parseFile(file) {
  const ext=file.name.split(".").pop().toLowerCase();
  if(ext==="csv") return new Promise((resolve,reject)=>Papa.parse(file,{header:true,dynamicTyping:true,skipEmptyLines:true,complete:r=>r.errors.length?reject(new Error(r.errors[0].message)):resolve(r.data),error:reject}));
  if(ext==="xlsx"||ext==="xls") return file.arrayBuffer().then(buffer=>{const wb=XLSX.read(buffer,{type:"array",cellDates:true});const sheet=wb.Sheets[wb.SheetNames[0]];return sheet?XLSX.utils.sheet_to_json(sheet,{defval:null,raw:false}):[];});
  return Promise.reject(new Error("Choose a CSV, XLSX or XLS file."));
}
const fmt=n=>new Intl.NumberFormat("en-IN",{maximumFractionDigits:2}).format(n);

export default function App(){
  const [dataset,setDataset]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(""),[query,setQuery]=useState(""),[view,setView]=useState("overview");
  const inputRef=useRef(null);
  const loadSample=useCallback(()=>{setDataset({name:"retail-performance-sample.csv",rows:sampleRows});setError("");setQuery("");setView("overview");requestAnimationFrame(()=>document.getElementById("workspace")?.scrollIntoView({behavior:"smooth"}));},[]);
  const handleFile=useCallback(async file=>{if(!file)return;setBusy(true);setError("");try{const rows=await parseFile(file);if(!rows.length)throw new Error("This file contains no data rows.");setDataset({name:file.name,rows});setQuery("");setView("overview");requestAnimationFrame(()=>document.getElementById("workspace")?.scrollIntoView({behavior:"smooth"}));}catch(e){setError(e.message||"We couldn't read this file.");}finally{setBusy(false);}},[]);
  const columns=useMemo(()=>dataset?.rows?.length?Object.keys(dataset.rows[0]):[],[dataset]);
  const metrics=useMemo(()=>{if(!dataset)return null;const rows=dataset.rows;const missing=rows.reduce((t,r)=>t+columns.filter(c=>r[c]===null||r[c]===undefined||r[c]==="").length,0);const numeric=columns.filter(c=>rows.some(r=>typeof r[c]==="number"&&Number.isFinite(r[c]))).length;const categorical=columns.filter(c=>rows.some(r=>typeof r[c]==="string")).length;const duplicates=rows.length-new Set(rows.map(r=>JSON.stringify(r))).size;return{missing,numeric,categorical,duplicates,completeness:rows.length&&columns.length?Math.round((1-missing/(rows.length*columns.length))*100):0};},[dataset,columns]);
  const filtered=useMemo(()=>{if(!dataset)return[];const q=query.trim().toLowerCase();return q?dataset.rows.filter(r=>columns.some(c=>String(r[c]??"").toLowerCase().includes(q))):dataset.rows;},[dataset,columns,query]);
  const profile=useMemo(()=>!dataset?[]:columns.slice(0,12).map(c=>{const vals=dataset.rows.map(r=>r[c]).filter(v=>v!==null&&v!==undefined&&v!=="");const nums=vals.filter(v=>typeof v==="number"&&Number.isFinite(v));const unique=new Set(vals.map(String)).size;return{column:c,type:nums.length===vals.length?"Numeric":vals.some(v=>typeof v==="string"&&!Number.isNaN(Date.parse(v)))?"Date / text":"Category / text",filled:vals.length,unique,min:nums.length?Math.min(...nums):null,max:nums.length?Math.max(...nums):null};}),[dataset,columns]);
  const trend=useMemo(()=>{if(!dataset)return null;const col=columns.find(c=>dataset.rows.some(r=>typeof r[c]==="number"&&Number.isFinite(r[c])));if(!col)return null;const vals=dataset.rows.slice(0,16).map(r=>Number(r[col])||0),max=Math.max(...vals,1);return{col,vals,max,points:vals.map((v,i)=>(i*240/Math.max(vals.length-1,1))+","+(74-v/max*60)).join(" ")};},[dataset,columns]);
  const exportCsv=()=>{const csv=Papa.unparse(filtered);const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download=dataset.name.replace(/\.[^.]+$/,"")+"-filtered.csv";a.click();URL.revokeObjectURL(url);};
  const reset=()=>{setDataset(null);setError("");setQuery("");if(inputRef.current)inputRef.current.value="";};
  const drop=e=>{e.preventDefault();handleFile(e.dataTransfer.files?.[0]);};

  return <div className="site-shell">
    <header className="topbar">
      <a className="wordmark" href="#top" aria-label="DataSense home"><span className="brand-mark"><i/><b/></span><span className="wordmark-type">data<span>sense</span><small>THE DATA OBSERVATORY</small></span></a>
      <nav className="desktop-nav"><a href="#experience">Experience</a><a href="#workspace">Workspace</a><a href="#chapters">The method</a></nav>
      <div className="topbar-actions"><span className="privacy-note"><i/> LOCAL-FIRST PREVIEW</span><a className="capsule capsule-ink capsule-small" href="#workspace">Open workspace <ArrowUpRight size={14}/></a></div>
      <button className="mobile-menu" aria-label="Jump to workspace" onClick={()=>document.getElementById("workspace")?.scrollIntoView({behavior:"smooth"})}><Menu size={19}/></button>
    </header>
    <main id="top">
      <section className="hero-section" id="experience">
        <div className="hero-grid">
          <div className="hero-copy">
            <div className="eyebrow"><span className="eyebrow-rule"/> A PLACE FOR CLEARER THINKING <span className="eyebrow-number">01 / 04</span></div>
            <h1>Look closer.<br/><em>Find what matters.</em></h1>
            <p className="hero-lede">A considered space to prepare, explore and understand your data. Start with the evidence. Follow the signal. Leave with a clearer view.</p>
            <div className="hero-actions"><a className="capsule capsule-gold" href="#workspace">Enter the observatory <ArrowUpRight size={16}/></a><button className="capsule capsule-glass" onClick={loadSample}>Explore a sample <ArrowDownRight size={15}/></button></div>
            <div className="hero-assurance"><span><Check size={12}/></span> YOUR FILE STAYS IN THIS BROWSER <i/> NO CLOUD UPLOAD IN THIS PREVIEW</div>
          </div>
          <div className="hero-visual">
            <div className="visual-topline"><span>FIG. 01 — THE GRAND OBSERVATORY</span><span>DATA / IN PERSPECTIVE</span></div>
            <ObservatoryScene/>
            <div className="scene-coordinate">23° 01' N <b>·</b> 72° 34' E</div>
            <div className="scene-caption"><span>THE ROTUNDA</span><span>01 — 04</span></div>
            <div className="scene-index"><strong>DS</strong><small>OBSERVE<br/>WITH INTENT</small></div>
          </div>
        </div>
        <div className="hero-bottomline"><span>AN EXHIBITION OF EVIDENCE, PATTERN & PERSPECTIVE</span><a href="#workspace">SCROLL TO EXPLORE <ArrowDownRight size={13}/></a><span>EST. MMXXVI</span></div>
      </section>
      <section className="method-strip">
        <div className="strip-heading"><span>THE OBSERVATORY METHOD</span><span>01 — 03</span></div>
        <div className="method-steps">
          <article><span>01</span><div><h2>Observe</h2><p>Begin with the shape of the evidence.</p></div><Search size={19}/></article>
          <article><span>02</span><div><h2>Interpret</h2><p>Look for relationships, gaps and context.</p></div><Activity size={19}/></article>
          <article><span>03</span><div><h2>Understand</h2><p>Turn what you find into a clearer next step.</p></div><Sparkles size={19}/></article>
        </div>
      </section>
      <section className="workspace-section" id="workspace">
        <div className="workspace-heading"><div><div className="eyebrow light-eyebrow"><span className="eyebrow-rule"/> THE WORKING OBSERVATORY / 01</div><h2>Bring the evidence<br/><em>into focus.</em></h2></div><p>Open a CSV or Excel file, or use the sample to explore the current browser-based preview. Your original file remains untouched.</p></div>
        {!dataset?<div className="upload-layout">
          <div className="upload-intro"><span className="upload-index">01 / BEGIN WITH A DATASET</span><h3>Every good discovery<br/>starts with a closer look.</h3><p>Choose a local file. DataSense will read its rows in this browser and surface an initial profile.</p><div className="supported-formats"><span>CSV</span><span>XLSX</span><span>XLS</span><span>LOCAL PROCESSING</span></div></div>
          <div className="upload-card" onDragOver={e=>e.preventDefault()} onDrop={drop}>
            <div className="upload-card-top"><span>DATA INTAKE / 001</span><span><i/> READY</span></div><div className="upload-emblem"><UploadCloud size={26} strokeWidth={1.35}/></div><h3>{busy?"Reading your file…":"Place your dataset here."}</h3><p>Drag and drop, or choose a file from your device.</p><button className="capsule capsule-ink" onClick={()=>inputRef.current?.click()} disabled={busy}>{busy?"Reading file…":"Choose a file"} <FileUp size={15}/></button><div className="upload-or"><span/> OR <span/></div><button className="sample-link" onClick={loadSample}>Explore the sample dataset <ArrowUpRight size={14}/></button><input ref={inputRef} type="file" accept=".csv,.xlsx,.xls" hidden onChange={e=>handleFile(e.target.files?.[0])}/>{error&&<div className="error-message" role="alert">{error}</div>}<div className="upload-card-foot"><span>PRIVATE BY DESIGN</span><span>NO CLOUD UPLOAD</span></div>
          </div>
        </div>:<div className="dataset-workspace">
          <div className="dataset-topbar"><div className="dataset-file"><span className="file-symbol"><FileSpreadsheet size={17}/></span><div><strong>{dataset.name}</strong><small>Loaded in this browser · source file unchanged</small></div></div><div className="dataset-actions"><button className="capsule capsule-quiet capsule-small" onClick={exportCsv}><Download size={14}/> Export filtered CSV</button><button className="icon-button" aria-label="Close dataset" onClick={reset}><X size={17}/></button></div></div>
          <div className="dataset-tabs" role="tablist"><button className={view==="overview"?"active":""} onClick={()=>setView("overview")}><Activity size={14}/> Overview</button><button className={view==="fields"?"active":""} onClick={()=>setView("fields")}><Layers3 size={14}/> Field profile</button><button className={view==="records"?"active":""} onClick={()=>setView("records")}><Table2 size={14}/> Records</button></div>
          <div className="metric-grid"><article className="metric-card"><span>RECORDS</span><strong>{fmt(dataset.rows.length)}</strong><small>Rows detected</small></article><article className="metric-card"><span>FIELDS</span><strong>{fmt(columns.length)}</strong><small>{metrics.numeric} numeric fields</small></article><article className="metric-card"><span>COMPLETENESS</span><strong>{metrics.completeness}%</strong><small>{fmt(metrics.missing)} empty cells</small></article><article className="metric-card"><span>DUPLICATES</span><strong>{fmt(metrics.duplicates)}</strong><small>Exact duplicate rows</small></article></div>
          {view==="overview"&&<div className="analysis-grid"><article className="analysis-card"><div className="analysis-card-head"><div><span>QUICK LOOK / NUMERIC SIGNAL</span><h3>{trend?trend.col:"No numeric field detected"}</h3></div><span className="chart-label">FIRST {trend?trend.vals.length:0} ROWS</span></div>{trend?<div className="sparkline-wrap"><svg viewBox="0 0 240 88" role="img" aria-label={"Preview trend for "+trend.col}><defs><linearGradient id="signalFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#b8a16a" stopOpacity=".35"/><stop offset="100%" stopColor="#b8a16a" stopOpacity="0"/></linearGradient></defs><polygon points={"0,88 "+trend.points+" 240,88"} fill="url(#signalFill)"/><polyline points={trend.points} fill="none" stroke="#b8a16a" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/></svg><div className="chart-axis"><span>ROW 01</span><span>ROW {String(trend.vals.length).padStart(2,"0")}</span></div></div>:<p className="empty-note">Add a numeric column to see a quick visual profile.</p>}<div className="analysis-card-foot"><span>DESCRIPTIVE PREVIEW</span><span>{trend?"MAX "+fmt(trend.max):"—"}</span></div></article><article className="analysis-card profile-card"><div className="analysis-card-head"><div><span>DATASET COMPOSITION</span><h3>Field overview</h3></div><Database size={18}/></div><div className="composition-list"><div><span>Numeric fields</span><strong>{metrics.numeric}</strong></div><div><span>Text / category fields</span><strong>{metrics.categorical}</strong></div><div><span>Empty cells</span><strong>{fmt(metrics.missing)}</strong></div><div><span>Completeness</span><strong>{metrics.completeness}%</strong></div></div><div className="analysis-card-foot"><span>BASED ON ALL ROWS</span><span>{columns.length} FIELDS</span></div></article></div>}
          {view==="fields"&&<div className="profile-table-wrap"><table className="data-table"><thead><tr><th>FIELD</th><th>DETECTED TYPE</th><th>FILLED</th><th>UNIQUE</th><th>MINIMUM</th><th>MAXIMUM</th></tr></thead><tbody>{profile.map(p=><tr key={p.column}><td className="field-name">{p.column}</td><td><span className="type-chip">{p.type}</span></td><td>{fmt(p.filled)}</td><td>{fmt(p.unique)}</td><td>{p.min===null?"—":fmt(p.min)}</td><td>{p.max===null?"—":fmt(p.max)}</td></tr>)}</tbody></table><p className="table-note">Showing up to 12 fields. Numeric ranges use finite numeric values.</p></div>}
          {view==="records"&&<div className="records-card"><div className="records-toolbar"><div><span className="section-kicker">RECORD EXPLORER</span><h3>Search your rows.</h3></div><label className="search-field"><Search size={15}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search every field…"/><span>{filtered.length}</span></label></div><div className="profile-table-wrap"><table className="data-table"><thead><tr>{columns.map(c=><th key={c}>{c}</th>)}</tr></thead><tbody>{filtered.slice(0,100).map((r,i)=><tr key={i}>{columns.map(c=><td key={c}>{r[c]===null||r[c]===undefined||r[c]===""?<span className="null-value">—</span>:String(r[c])}</td>)}</tr>)}</tbody></table></div><div className="records-foot"><span>SHOWING {Math.min(filtered.length,100)} OF {filtered.length} MATCHING ROWS</span><button className="sample-link" onClick={()=>setQuery("")}><RotateCcw size={13}/> Clear search</button></div></div>}
        </div>}
      </section>
      <section className="chapters-section" id="chapters"><div className="chapters-heading"><div><span className="eyebrow"><span className="eyebrow-rule"/> THE EXHIBITION / 04 CHAPTERS</span><h2>From observation<br/>to <em>understanding.</em></h2></div><p>Every stage has a purpose. The next useful action should feel obvious — and the evidence should stay close at hand.</p></div><div className="chapter-grid"><article><span>01 / STRUCTURE</span><Database size={20}/><h3>Understand the shape.</h3><p>See what is present, what is missing and how each field behaves.</p><b>PROFILE</b></article><article><span>02 / PREPARATION</span><Layers3 size={20}/><h3>Prepare with confidence.</h3><p>Review data quality and understand the impact of each change.</p><b>REFINE</b></article><article><span>03 / DISCOVERY</span><Activity size={20}/><h3>Find the relationships.</h3><p>Explore distributions, patterns and connections in the evidence.</p><b>EXPLORE</b></article><article><span>04 / INTERPRETATION</span><Sparkles size={20}/><h3>Ask better questions.</h3><p>Build a grounded explanation from the data you can inspect.</p><b>INTERPRET</b></article></div></section>
    </main>
    <footer className="footer"><a className="wordmark" href="#top"><span className="brand-mark"><i/><b/></span><span className="wordmark-type">data<span>sense</span><small>THE DATA OBSERVATORY</small></span></a><span>LOOK CLOSER. FIND WHAT MATTERS.</span><span>BUILT FOR CLARITY · 2026</span></footer>
  </div>;
}
