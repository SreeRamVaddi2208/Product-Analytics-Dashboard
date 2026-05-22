import { NavLink } from "react-router-dom";

const tabs = [
  { to: "/", label: "Overview", icon: "\u25A6" },
  { to: "/content", label: "Content", icon: "\u25B6" },
  { to: "/audience", label: "Audience", icon: "\u2691" },
  { to: "/revenue", label: "Revenue", icon: "\u20B9" },
  { to: "/live", label: "Live", icon: "\u25CF" },
];

export function MobileTabBar() {
  return (
    <nav className="mobile-tab-bar">
      {tabs.map((t) => (
        <NavLink key={t.to} to={t.to} end={t.to === "/"}>
          <span className="tab-icon">{t.icon}</span>
          {t.label}
        </NavLink>
      ))}
    </nav>
  );
}
