import { useState, useMemo } from "react";

export function ContentTable({ data = [] }) {
  const [sortKey, setSortKey] = useState("watch_hours");
  const [sortAsc, setSortAsc] = useState(false);

  const sorted = useMemo(() => {
    return [...data].sort((a, b) => {
      const av = a[sortKey] ?? 0;
      const bv = b[sortKey] ?? 0;
      return sortAsc ? av - bv : bv - av;
    });
  }, [data, sortKey, sortAsc]);

  const handleSort = (key) => {
    if (sortKey === key) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(false);
    }
  };

  const arrow = (key) =>
    sortKey === key ? (sortAsc ? " \u25B2" : " \u25BC") : "";

  return (
    <div className="content-table-wrap">
      <h2>Top Content</h2>
      <table className="content-table">
        <thead>
          <tr>
            <th onClick={() => handleSort("title")}>Title{arrow("title")}</th>
            <th onClick={() => handleSort("genre")}>Genre{arrow("genre")}</th>
            <th onClick={() => handleSort("language")}>Language{arrow("language")}</th>
            <th onClick={() => handleSort("watch_hours")}>Watch Hrs{arrow("watch_hours")}</th>
            <th onClick={() => handleSort("completion_rate")}>Completion{arrow("completion_rate")}</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((item, i) => (
            <tr key={i}>
              <td>{item.title}</td>
              <td>{item.genre}</td>
              <td>{item.language}</td>
              <td>{item.watch_hours?.toFixed(1)}h</td>
              <td>
                <span className="completion-bar-bg">
                  <span
                    className="completion-bar"
                    style={{
                      width: `${Math.min(100, item.completion_rate || 0)}%`,
                      position: "absolute",
                      top: 0,
                      left: 0,
                      height: "100%",
                    }}
                  />
                </span>
                {item.completion_rate?.toFixed(0)}%
              </td>
            </tr>
          ))}
          {sorted.length === 0 && (
            <tr>
              <td colSpan={5} style={{ textAlign: "center", color: "#8b95a8" }}>
                No data yet
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
