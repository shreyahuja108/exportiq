import { createContext, useContext, useState } from "react";
import type { Exposure, Portfolio } from "./Simulators";

export const defaults = { growth: 30, inflation: 35, volatility: 35 };
export const ExpectedVintage = createContext("");
export const VintageContext = createContext("");
export function useSettings() {
  const [weights, adjust] = useState(defaults);
  const [metric, flow] = useState("exports");
  const [horizon, setHorizon] = useState("6");
  const [mode, setMode] = useState("latest");
  const [period, setPeriod] = useState("");
  const [stress, saveStress] = useState<Record<string, Exposure[]>>({});
  const [allocation, saveAllocation] = useState<Portfolio>();
  return {
    weights,
    adjust,
    metric,
    flow,
    horizon,
    setHorizon,
    mode,
    setMode,
    period,
    setPeriod,
    stress,
    saveStress,
    allocation,
    saveAllocation,
  };
}
export const Settings = createContext<ReturnType<typeof useSettings> | null>(
  null,
);
export const useWorkspace = () => useContext(Settings)!;
