import { useState, useEffect, lazy, Suspense } from "react";
import { Routes, Route } from "react-router-dom";
import { BandwidthProvider } from "./contexts/BandwidthContext";
import { TopNav } from "./components/TopNav";
import { MobileTabBar } from "./components/MobileTabBar";
import { kpiApi } from "./api/kpiClient";
import Login from "./pages/Login";

const Overview = lazy(() => import("./pages/Overview"));
const Content = lazy(() => import("./pages/Content"));
const Audience = lazy(() => import("./pages/Audience"));
const Revenue = lazy(() => import("./pages/Revenue"));
const LiveOps = lazy(() => import("./pages/LiveOps"));
const Pipeline = lazy(() => import("./pages/Pipeline"));

function App() {
  const [authed, setAuthed] = useState(!!localStorage.getItem("access_token"));
  const [lastUpdated, setLastUpdated] = useState(null);
  const [userRole, setUserRole] = useState("viewer");

  useEffect(() => {
    if (authed) {
      kpiApi.getMe().then((res) => {
        setUserRole(res.data?.role || "viewer");
      }).catch(() => {});
    }
  }, [authed]);

  if (!authed) {
    return <Login onLogin={() => setAuthed(true)} />;
  }

  const handleSignOut = () => {
    localStorage.removeItem("access_token");
    setAuthed(false);
    setUserRole("viewer");
  };

  return (
    <BandwidthProvider>
      <div className="app-layout">
        <TopNav lastUpdated={lastUpdated} onSignOut={handleSignOut} userRole={userRole} />
        <main className="main-content">
          <Suspense fallback={<div className="loading-fallback">Loading...</div>}>
            <Routes>
              <Route path="/" element={<Overview onUpdate={setLastUpdated} />} />
              <Route path="/content" element={<Content />} />
              <Route path="/audience" element={<Audience />} />
              <Route path="/revenue" element={<Revenue />} />
              <Route path="/live" element={<LiveOps />} />
              <Route path="/pipeline" element={<Pipeline />} />
            </Routes>
          </Suspense>
        </main>
        <MobileTabBar />
      </div>
    </BandwidthProvider>
  );
}

export default App;
