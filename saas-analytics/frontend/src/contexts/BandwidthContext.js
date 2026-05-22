import { createContext, useContext, useState, useEffect } from "react";

const BandwidthContext = createContext({ liteMode: false, toggleLiteMode: () => {} });

export function BandwidthProvider({ children }) {
  const [liteMode, setLiteMode] = useState(() => localStorage.getItem("lite_mode") === "true");

  useEffect(() => {
    localStorage.setItem("lite_mode", liteMode);
  }, [liteMode]);

  const toggleLiteMode = () => setLiteMode((prev) => !prev);

  return (
    <BandwidthContext.Provider value={{ liteMode, toggleLiteMode }}>
      {children}
    </BandwidthContext.Provider>
  );
}

export function useBandwidth() {
  return useContext(BandwidthContext);
}
