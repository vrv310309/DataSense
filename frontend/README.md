# DataSense web frontend

The React + Vite frontend is being developed alongside the existing Streamlit application. It is not yet a replacement for the Python analytics workspace.

## Run on Linux

From the repository root:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Current prototype scope

- Responsive warm-neutral and muted-teal design system.
- Procedural Three.js architectural monument with subtle pointer and idle motion.
- Capsule-shaped primary and secondary actions.
- Local CSV, XLSX and XLS parsing in the browser.
- Sample dataset, record/field/missing/duplicate summaries and a compact data preview.
- Drag-and-drop file input and clear loading/error states.
- Respects the operating system's reduced-motion preference.

## Not connected yet

This is the first frontend milestone, not full feature parity. The upload preview is browser-local. The existing Python engine still powers the Streamlit app; API integration, cleaning, advanced profiling, charts, AI analyst and report exports are planned follow-on work.

## Production build

```bash
npm run build
npm run preview
```
