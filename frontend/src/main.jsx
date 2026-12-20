import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import App from "./App.jsx";
import Report from "./pages/Report.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import "./styles.css";

class ErrorBoundary extends React.Component {
  constructor(props) { super(props); this.state = { error: null }; }
  static getDerivedStateFromError(error) { return { error }; }
  componentDidCatch(error, info) { console.error("SideEffect Radar render error:", error, info); }
  render() {
    if (this.state.error) return <main style={{padding:"40px",fontFamily:"sans-serif",color:"#173A30"}}><h1>SideEffect Radar couldn't load this page</h1><pre style={{whiteSpace:"pre-wrap",color:"#A8620A"}}>{this.state.error.stack || this.state.error.message}</pre><button onClick={()=>location.reload()}>Reload</button></main>;
    return this.props.children;
  }
}

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <ErrorBoundary>
      <BrowserRouter>
        <Routes><Route element={<App />}><Route path="/" element={<Report />} /><Route path="/dashboard" element={<Dashboard />} /></Route></Routes>
      </BrowserRouter>
    </ErrorBoundary>
  </React.StrictMode>
);
