import { Component } from "react";

// Last line of defence: a render crash must show a recoverable message
// instead of a blank page. API payloads are validated in api.js, so this
// should rarely trigger; when it does, be honest that in-session edits
// may not survive a reload.
export default class ErrorBoundary extends Component {
  state = { error: null };

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error) {
    console.error("DataSense render error:", error);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <main style={{ maxWidth: 560, margin: "12vh auto", padding: 24, fontFamily: "system-ui, sans-serif" }}>
        <h1 style={{ fontSize: 20 }}>DataSense hit an unexpected error</h1>
        <p>
          The interface crashed while rendering. Your original file on disk is
          untouched, but unsaved in-session edits may be lost on reload.
        </p>
        <p style={{ opacity: 0.75 }}>{String(this.state.error?.message || this.state.error)}</p>
        <button type="button" onClick={() => window.location.reload()}>
          Reload DataSense
        </button>
      </main>
    );
  }
}
