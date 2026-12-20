import React from "react";
import { NavLink, Outlet } from "react-router-dom";

export default function App() {
  return <><header className="topbar"><a className="brand" href="/">SideEffect Radar</a><nav><NavLink to="/" end>Report</NavLink><NavLink to="/dashboard">Dashboard</NavLink></nav></header><main className="shell"><Outlet /></main><footer className="site-footer">SideEffect Radar . Student research project . Not medical advice</footer></>;
}