import { NavLink } from "react-router-dom";
import { useBandwidth } from "../contexts/BandwidthContext";

export function TopNav({ lastUpdated, onSignOut, userRole }) {
  const { liteMode, toggleLiteMode } = useBandwidth();
  return (
    <nav className="top-nav">
      <span className="top-nav-brand">StreamView</span>
      <ul className="top-nav-links">
        <li><NavLink to="/" end>Overview</NavLink></li>
        <li><NavLink to="/content">Content</NavLink></li>
        <li><NavLink to="/audience">Audience</NavLink></li>
        <li><NavLink to="/revenue">Revenue</NavLink></li>
        <li><NavLink to="/live">Live Ops</NavLink></li>
        {userRole === "admin" && <li><NavLink to="/pipeline">Pipeline</NavLink></li>}
      </ul>
      <div className="top-nav-right">
        <button className="lite-toggle" onClick={toggleLiteMode} title={liteMode ? "Switch to full mode" : "Switch to lite mode"}>
          {liteMode ? "\uD83C\uDF3F Lite" : "\u26A1 Full"}
        </button>
        {userRole === "admin" && <span className="admin-badge">Admin</span>}
        {lastUpdated && (
          <span className="top-nav-timestamp">
            Updated {lastUpdated.toLocaleTimeString()}
          </span>
        )}
        <button className="top-nav-signout" onClick={onSignOut}>
          Sign out
        </button>
      </div>
    </nav>
  );
}
