import { useState, useEffect } from "react";

export type Value = number | null;
export type Market = {
  code: string;
  name: string;
  currency: string;
  flag: string;
  dates: Record<string, string | null>;
  exports: Value;
  imports: Value;
  yoy: Value;
  growth: Value;
  inflation: Value;
  fx: Value;
  volatility: Value;
  population: Value;
  gdp: Value;
  risk: Value;
  opportunity: Value;
};
export type Trade = {
  period: string;
  imports: number;
  exports: number;
  trade: number;
  balance: number;
  hhi: Value;
};
export type Summary = { markets: Market[]; timeline: Trade[]; period?: string };
export type Source = {
  source: string;
  link: string;
  latest: string;
  ingested: string;
};
export type Quality = {
  source: string;
  metrics: string[];
  count: number;
  missing: number;
  duplicates: number;
  urls: string[];
};
export type Point = { period: string; value: number };
export type Factor = "inflation" | "growth" | "volatility";
export type Risk = {
  score: Value;
  parts: {
    key: Factor;
    score: Value;
    raw: Value;
    weight: number;
    contribution: Value;
  }[];
  sensitivity: Record<Factor, Value>;
  baseline: Value;
  disclaimer: string;
  dates: Market["dates"];
};
export type Report = {
  name: string;
  sections: Record<string, string>;
  evidence: {
    label: string;
    value: number;
    period: string;
    unit: string;
    source: string;
  }[];
};

export function useData<T>(path: string, payload?: unknown) {
  const [state, set] = useState<{ url: string; data?: T; error?: string }>({
    url: "",
  });
  const [tries, retry] = useState(0);
  const body = JSON.stringify(payload);
  const url = path + "|" + body;
  useEffect(() => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort("timeout"), 15000);
    fetch("/api/" + path, {
      signal: controller.signal,
      ...(body
        ? {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body,
          }
        : {}),
    })
      .then(async (r) => {
        if (!r.ok) {
          if (r.status === 422) {
            const { detail } = await r.json();
            throw Error(
              typeof detail === "string"
                ? detail
                : "Check amounts, percentages and selected markets.",
            );
          }
          if (r.status === 429)
            throw Error("Request limit reached. Retry in one minute.");
          throw Error(
            r.status === 503
              ? "Data unavailable. Run the ingestion pipeline."
              : "Could not load this view. Check the API connection.",
          );
        }
        return r.json();
      })
      .then((data) => {
        if (!controller.signal.aborted) set({ url, data });
      })
      .catch((e) => {
        if (controller.signal.reason === "timeout")
          set({ url, error: "The request timed out." });
        else if (!controller.signal.aborted) set({ url, error: e.message });
      })
      .finally(() => clearTimeout(timeout));
    return () => controller.abort();
  }, [url, path, body, tries]);
  return {
    ...(state.url === url ? state : {}),
    retry: () => {
      set({ url: "" });
      retry((v) => v + 1);
    },
  };
}
export const num = (v: Value, d = 1) =>
  v == null
    ? "—"
    : v.toLocaleString("en-CA", {
        minimumFractionDigits: d,
        maximumFractionDigits: d,
      });
export const pct = (v: Value, sign = false) =>
  v == null ? "—" : (sign && v > 0 ? "+" : "") + num(v) + "%";
export const money = (v: Value) =>
  v == null
    ? "—"
    : (v < 0 ? "−" : "") +
      "$" +
      (Math.abs(v) >= 1000
        ? num(Math.abs(v) / 1000, 2) + "B"
        : num(Math.abs(v)) + "M");
export const date = (s?: string | null, long = false) =>
  !s
    ? "—"
    : s.length === 4
      ? s
      : new Date(
          (s.length === 7 ? s + "-01" : s.slice(0, 10)) + "T12:00:00Z",
        ).toLocaleDateString("en-US", {
          month: long ? "long" : "short",
          day: s.length > 7 ? "numeric" : undefined,
          year: "numeric",
          timeZone: "UTC",
        });
export const tones = [
  "#0caa98",
  "#4377e4",
  "#f1ae49",
  "#8970dc",
  "#53bbd9",
  "#d9e2f0",
];
export const names = {
  growth: "GDP growth",
  inflation: "Inflation",
  volatility: "FX volatility",
  exports: "Canadian exports",
  imports: "Canadian imports",
  gdp: "Nominal GDP",
  population: "Population",
  fx: "Exchange rate",
  risk: "Risk indicator",
  opportunity: "Opportunity",
  yoy: "Export growth",
};
export function download(markets: Market[]) {
  const csv = [
    [
      "Market",
      "Trade month",
      "Exports (CAD M)",
      "Imports (CAD M)",
      "Export YoY (%)",
      "GDP growth (%)",
      "GDP growth year",
      "Inflation (%)",
      "Inflation year",
      "FX volatility (%)",
      "FX date",
      "Illustrative risk /100",
      "Opportunity /100",
    ],
    ...markets.map((m) => [
      m.name,
      m.dates.trade,
      m.exports,
      m.imports,
      m.yoy,
      m.growth,
      m.dates.growth,
      m.inflation,
      m.dates.inflation,
      m.volatility,
      m.dates.fx,
      m.risk,
      m.opportunity,
    ]),
  ];
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([csv.map((row) => row.join(",")).join("\r\n")], {
      type: "text/csv",
    }),
  );
  link.download = "exportiq-markets-" + markets[0].dates.trade + ".csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
