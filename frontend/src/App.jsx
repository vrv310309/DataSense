import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import Papa from "papaparse";
import * as XLSX from "xlsx";
import {
  ArrowDown, ArrowRight, ArrowUpRight, Check, ChevronDown, CircleHelp,
  Database, FileSpreadsheet, FileUp, Layers3, Menu, Sparkles, Table2,
  UploadCloud, X,
} from "lucide-react";

const sampleRows = [
  { date: "2026-01-03", region: "West", product: "Studio", revenue: 18400, units: 42, satisfaction: 4.6 },
  { date: "2026-01-04", region: "North", product: "Core", revenue: 12600, units: 31, satisfaction: 4.2 },
  { date: "2026-01-05", region: "South", product: "Studio", revenue: 22100, units: 53, satisfaction: 4.8 },
  { date: "2026-01-06", region: "East", product: "Field", revenue: 9800, units: 28, satisfaction: 4.1 },
  { date: "2026-01-07", region: "West", product: "Core", revenue: 15700, units: 39, satisfaction: 4.4 },
  { date: "2026-01-08", region: "North", product: "Field", revenue: 11300, units: 27, satisfaction: 4.0 },
  { date: "2026-01-09", region: "South", product: "Core", revenue: 19400, units: 46, satisfaction: 4.7 },
  { date: "2026-01-10", region: "East", product: "Studio", revenue: 24800, units: 58, satisfaction: 4.9 },
  { date: "2026-01-11", region: "West", product: "Field", revenue: 10900, units: 29, satisfaction: 4.3 },
  { date: "2026-01-12", region: "North", product: "Studio", revenue: 21300, units: 51, satisfaction: 4.7 },
  { date: "2026-01-13", region: "South", product: "Field", revenue: 13200, units: 34, satisfaction: 4.2 },
  { date: "2026-01-14", region: "East", product: "Core", revenue: 17600, units: 43, satisfaction: 4.5 },
];

function Monument() {
  const mountRef = useRef(null);

  useEffect(() => {
    const host = mountRef.current;
    if (!host) return undefined;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100);
    camera.position.set(0, 0.15, 8.8);
    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.7));
    renderer.setSize(host.clientWidth, host.clientHeight);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.12;
    host.appendChild(renderer.domElement);

    scene.add(new THREE.HemisphereLight(0xfaf5e9, 0x8a9c91, 2.1));
    const key = new THREE.DirectionalLight(0xfff4dc, 3.2);
    key.position.set(-4, 6, 6);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0x789d9a, 2.2);
    rim.position.set(5, 1, -4);
    scene.add(rim);

    const stone = new THREE.MeshPhysicalMaterial({
      color: 0xc5b69d, roughness: 0.34, metalness: 0.12,
      clearcoat: 0.32, clearcoatRoughness: 0.4,
    });
    const inner = new THREE.MeshStandardMaterial({ color: 0x58746f, roughness: 0.28, metalness: 0.22 });
    const monument = new THREE.Group();
    const archShape = new THREE.Shape();
    archShape.moveTo(-1.55, -1.85);
    archShape.lineTo(-1.55, 0.25);
    archShape.bezierCurveTo(-1.55, 1.42, -0.78, 2.05, 0, 2.05);
    archShape.bezierCurveTo(0.78, 2.05, 1.55, 1.42, 1.55, 0.25);
    archShape.lineTo(1.55, -1.85);
    archShape.lineTo(-1.55, -1.85);
    const opening = new THREE.Path();
    opening.moveTo(-0.88, -1.85);
    opening.lineTo(-0.88, 0.22);
    opening.bezierCurveTo(-0.88, 0.95, -0.42, 1.32, 0, 1.32);
    opening.bezierCurveTo(0.42, 1.32, 0.88, 0.95, 0.88, 0.22);
    opening.lineTo(0.88, -1.85);
    opening.lineTo(-0.88, -1.85);
    archShape.holes.push(opening);
    const arch = new THREE.Mesh(new THREE.ExtrudeGeometry(archShape, { depth: 0.5, bevelEnabled: true, bevelSegments: 4, steps: 1, bevelSize: 0.09, bevelThickness: 0.09, curveSegments: 32 }), stone);
    arch.position.z = -0.25;
    monument.add(arch);

    const plinth = new THREE.Mesh(new THREE.CylinderGeometry(2.15, 2.32, 0.18, 96), inner);
    plinth.position.y = -1.98;
    monument.add(plinth);
    const trim = new THREE.Mesh(new THREE.TorusGeometry(1.93, 0.035, 12, 100), new THREE.MeshStandardMaterial({ color: 0xe3d5bb, metalness: 0.38, roughness: 0.28 }));
    trim.rotation.x = Math.PI / 2;
    trim.position.y = -1.86;
    monument.add(trim);
    const orbit = new THREE.Mesh(new THREE.TorusGeometry(2.48, 0.012, 8, 120), new THREE.MeshBasicMaterial({ color: 0x6d8d83, transparent: true, opacity: 0.7 }));
    orbit.rotation.x = Math.PI / 2.35;
    orbit.rotation.z = -0.24;
    orbit.position.y = -0.15;
    monument.add(orbit);
    scene.add(monument);

    const dotGeometry = new THREE.BufferGeometry();
    const positions = [];
    for (let i = 0; i < 72; i += 1) {
      const angle = (i / 72) * Math.PI * 2;
      const radius = 2.6 + Math.sin(i * 2.4) * 0.34;
      positions.push(Math.cos(angle) * radius, (Math.sin(i * 1.7) * 0.95), Math.sin(angle) * radius * 0.42);
    }
    dotGeometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    const dots = new THREE.Points(dotGeometry, new THREE.PointsMaterial({ color: 0x78978b, size: 0.035, transparent: true, opacity: 0.8 }));
    scene.add(dots);

    const floor = new THREE.Mesh(new THREE.CircleGeometry(3.2, 96), new THREE.MeshBasicMaterial({ color: 0xc9d0c3, transparent: true, opacity: 0.16 }));
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -2.1;
    scene.add(floor);

    let frame = 0;
    let pointerX = 0;
    let pointerY = 0;
    let targetX = 0;
    let targetY = 0;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const onPointer = (event) => {
      const rect = host.getBoundingClientRect();
      pointerX = ((event.clientX - rect.left) / rect.width - 0.5) * 0.5;
      pointerY = ((event.clientY - rect.top) / rect.height - 0.5) * 0.25;
    };
    const resize = () => {
      const width = Math.max(host.clientWidth, 1);
      const height = Math.max(host.clientHeight, 1);
      camera.aspect = width / height;
      camera.position.z = width < 560 ? 10.2 : 8.8;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };
    host.addEventListener("pointermove", onPointer);
    window.addEventListener("resize", resize);
    const observer = new ResizeObserver(resize);
    observer.observe(host);
    const animate = () => {
      frame = requestAnimationFrame(animate);
      targetX += (pointerX - targetX) * 0.025;
      targetY += (pointerY - targetY) * 0.025;
      if (!reduced) {
        monument.rotation.y = Math.sin(performance.now() * 0.00022) * 0.09 + targetX;
        monument.rotation.x = targetY * 0.35;
        orbit.rotation.z += 0.0007;
        dots.rotation.y -= 0.00035;
      }
      renderer.render(scene, camera);
    };
    resize();
    animate();
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      host.removeEventListener("pointermove", onPointer);
      window.removeEventListener("resize", resize);
      scene.traverse((object) => {
        if (object.geometry) object.geometry.dispose();
        if (object.material) {
          const materials = Array.isArray(object.material) ? object.material : [object.material];
          materials.forEach((material) => material.dispose());
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);

  return <div className="monument-canvas" ref={mountRef} aria-label="Animated sculptural DataSense monument" role="img" />;
}

function parseFile(file) {
  const extension = file.name.split(".").pop().toLowerCase();
  if (extension === "csv") {
    return new Promise((resolve, reject) => Papa.parse(file, {
      header: true, dynamicTyping: true, skipEmptyLines: true,
      complete: (result) => result.errors.length ? reject(new Error(result.errors[0].message)) : resolve(result.data),
      error: reject,
    }));
  }
  if (["xlsx", "xls"].includes(extension)) {
    return file.arrayBuffer().then((buffer) => {
      const workbook = XLSX.read(buffer, { type: "array", cellDates: true });
      const firstSheet = workbook.Sheets[workbook.SheetNames[0]];
      return XLSX.utils.sheet_to_json(firstSheet, { defval: null, raw: false });
    });
  }
  return Promise.reject(new Error("Choose a CSV, XLSX or XLS file."));
}

function App() {
  const [dataset, setDataset] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef(null);

  const loadSample = useCallback(() => {
    setDataset({ name: "retail-performance-sample.csv", rows: sampleRows });
    setError("");
    document.getElementById("workspace")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, []);

  const handleFile = useCallback(async (file) => {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const rows = await parseFile(file);
      if (!rows.length) throw new Error("This file contains no data rows.");
      setDataset({ name: file.name, rows });
      setTimeout(() => document.getElementById("workspace")?.scrollIntoView({ behavior: "smooth", block: "start" }), 80);
    } catch (exception) {
      setError(exception.message || "We couldn't read this file.");
    } finally {
      setBusy(false);
    }
  }, []);

  const columns = useMemo(() => dataset?.rows?.length ? Object.keys(dataset.rows[0]) : [], [dataset]);
  const metrics = useMemo(() => {
    if (!dataset) return null;
    const rows = dataset.rows;
    const numericColumns = columns.filter((column) => rows.some((row) => typeof row[column] === "number" && Number.isFinite(row[column])));
    const missing = rows.reduce((total, row) => total + columns.filter((column) => row[column] === null || row[column] === undefined || row[column] === "").length, 0);
    const duplicates = rows.length - new Set(rows.map((row) => JSON.stringify(row))).size;
    return { numeric: numericColumns.length, missing, duplicates };
  }, [dataset, columns]);

  const onDrop = (event) => {
    event.preventDefault();
    handleFile(event.dataTransfer.files?.[0]);
  };

  return (
    <div className="site-shell">
      <header className="topbar">
        <a className="wordmark" href="#top" aria-label="DataSense home"><span className="brand-symbol">d<span>·</span></span><span>datasense</span></a>
        <nav className="desktop-nav" aria-label="Main navigation">
          <a href="#approach">Approach</a><a href="#workspace">Workspace</a><a href="#capabilities">Capabilities</a>
        </nav>
        <div className="topbar-actions"><span className="local-status"><i /> Local-first workspace</span><a className="pill pill-dark pill-small" href="#workspace">Open workspace <ArrowUpRight size={15} /></a></div>
      </header>

      <main id="top">
        <section className="hero-section">
          <div className="hero-copy">
            <div className="eyebrow"><span className="eyebrow-line" /> A clearer way to work with data <span className="eyebrow-index">01 — 03</span></div>
            <h1>Find the signal<br />inside <em>your data.</em></h1>
            <p className="hero-lede">A thoughtful workspace to prepare, explore and understand your data — with the clarity of a good analyst and the speed of a good tool.</p>
            <div className="hero-actions">
              <a className="pill pill-dark" href="#workspace">Explore your data <ArrowRight size={16} /></a>
              <button className="pill pill-outline" onClick={loadSample}>Try a sample <span className="pill-arrow">↗</span></button>
            </div>
            <div className="hero-footnote"><span className="tiny-mark">✳</span> Your files stay in this browser in this preview. No account required.</div>
          </div>
          <div className="hero-art">
            <div className="art-caption art-caption-top"><span>FIG. 01</span><span>STRUCTURE / SIGNAL</span></div>
            <Monument />
            <div className="art-stamp"><span>DS</span><small>DATA<br />IN FORM</small></div>
            <div className="art-caption art-caption-bottom"><span>AN EXPLORATION IN CLARITY</span><span>2026</span></div>
          </div>
          <div className="hero-scroll"><span>SCROLL TO EXPLORE</span><ArrowDown size={14} /></div>
        </section>

        <section className="principle-strip" id="approach">
          <div className="strip-label">THE DATASENSE APPROACH</div>
          <p>Less time wrestling with spreadsheets.<br /><em>More time understanding what matters.</em></p>
          <div className="strip-note">OBSERVE <span>·</span> INTERPRET <span>·</span> REFINE <span>·</span> SHARE</div>
        </section>

        <section className="workspace-section" id="workspace">
          <div className="section-heading">
            <div><div className="eyebrow"><span className="eyebrow-line" /> YOUR WORKSPACE / 01</div><h2>Bring your data<br /><em>into focus.</em></h2></div>
            <p>Start with a file or explore the sample dataset. This first workspace preview reads CSV and Excel files locally, then gives you an immediate look at the shape and quality of your data.</p>
          </div>

          {!dataset ? (
            <div className="upload-panel" onDragOver={(event) => event.preventDefault()} onDrop={onDrop}>
              <div className="upload-icon"><UploadCloud size={24} strokeWidth={1.4} /></div>
              <div className="upload-title">Drop a dataset here</div>
              <p>CSV, XLSX or XLS · up to your browser's available memory</p>
              <div className="upload-actions">
                <button className="pill pill-dark" onClick={() => inputRef.current?.click()} disabled={busy}>{busy ? "Reading file…" : "Choose a file"} <FileUp size={16} /></button>
                <span>or</span>
                <button className="text-action" onClick={loadSample}>Explore sample dataset <ArrowUpRight size={14} /></button>
              </div>
              <input ref={inputRef} type="file" accept=".csv,.xlsx,.xls" hidden onChange={(event) => handleFile(event.target.files?.[0])} />
              {error && <div className="error-message" role="alert">{error}</div>}
            </div>
          ) : (
            <div className="dataset-panel">
              <div className="dataset-toolbar">
                <div className="dataset-name"><span className="file-icon"><FileSpreadsheet size={17} /></span><div><strong>{dataset.name}</strong><small>Loaded locally · first worksheet for Excel files</small></div></div>
                <button className="pill pill-outline pill-small" onClick={() => { setDataset(null); setError(""); if (inputRef.current) inputRef.current.value = ""; }}><X size={14} /> Close dataset</button>
              </div>
              <div className="metric-grid">
                <div className="metric-card"><span>RECORDS</span><strong>{dataset.rows.length.toLocaleString()}</strong><small>Rows in this dataset</small></div>
                <div className="metric-card"><span>FIELDS</span><strong>{columns.length.toLocaleString()}</strong><small>{metrics.numeric} numeric fields detected</small></div>
                <div className="metric-card"><span>MISSING VALUES</span><strong>{metrics.missing.toLocaleString()}</strong><small>Empty cells across all fields</small></div>
                <div className="metric-card"><span>DUPLICATE ROWS</span><strong>{metrics.duplicates.toLocaleString()}</strong><small>Exact duplicate records</small></div>
              </div>
              <div className="preview-heading"><div><span className="eyebrow"><span className="eyebrow-line" /> DATA PREVIEW</span><h3>A first look at the records.</h3></div><span className="preview-count">SHOWING {Math.min(8, dataset.rows.length)} OF {dataset.rows.length}</span></div>
              <div className="table-wrap"><table><thead><tr>{columns.map((column) => <th key={column}>{column}</th>)}</tr></thead><tbody>{dataset.rows.slice(0, 8).map((row, index) => <tr key={index}>{columns.map((column) => <td key={column}>{row[column] === null || row[column] === undefined ? <span className="null-value">—</span> : String(row[column])}</td>)}</tr>)}</tbody></table></div>
              <div className="preview-foot"><span><Check size={14} /> File parsed successfully in your browser</span><button className="text-action" onClick={() => inputRef.current?.click()}>Load another file <ArrowUpRight size={14} /></button></div>
              <input ref={inputRef} type="file" accept=".csv,.xlsx,.xls" hidden onChange={(event) => handleFile(event.target.files?.[0])} />
              {error && <div className="error-message" role="alert">{error}</div>}
            </div>
          )}
        </section>

        <section className="capabilities-section" id="capabilities">
          <div className="capabilities-intro"><div className="eyebrow"><span className="eyebrow-line" /> WHAT COMES NEXT</div><h2>From raw rows<br />to <em>real insight.</em></h2><p>The workspace is being built around a simple promise: every step should help you ask a better question of your data.</p></div>
          <div className="capability-list">
            <article><span className="cap-number">01</span><div><h3>Understand the shape</h3><p>Column profiles, data types, missingness and automatic quality signals.</p></div><Database size={21} /></article>
            <article><span className="cap-number">02</span><div><h3>Prepare with confidence</h3><p>Preview cleaning steps, engineer useful features and keep the source untouched.</p></div><Layers3 size={21} /></article>
            <article><span className="cap-number">03</span><div><h3>Explore the relationships</h3><p>Find patterns, compare segments and build visual explanations.</p></div><Table2 size={21} /></article>
            <article><span className="cap-number">04</span><div><h3>Ask better questions</h3><p>Use a local AI analyst to explain findings and suggest what to investigate next.</p></div><Sparkles size={21} /></article>
          </div>
        </section>
      </main>

      <footer className="footer"><a className="wordmark" href="#top"><span className="brand-symbol">d<span>·</span></span><span>datasense</span></a><span>DATA, DECODED.</span><span>BUILT FOR CLARITY · 2026</span></footer>
    </div>
  );
}

export default App;
