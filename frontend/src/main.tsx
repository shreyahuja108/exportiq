import {
  ExpectedVintage,
  Settings,
  VintageContext,
  useSettings,
} from "./workspace";
import { Picker } from "./common";
import { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ChartSpline,
  ScanLine,
  Coins,
  PieChart,
  MessagesSquare,
  Activity,
  LayoutDashboard,
  Globe2,
  Columns3,
  ShieldCheck,
  FileText,
  Database,
  PanelLeft,
  Search,
  CalendarCheck,
  ChevronRight,
  X,
  Menu,
  BookOpen,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./style.css";
import { useData, date, type Summary, type Market, type Source } from "./data";
import { Overview } from "./Overview";
import { Explorer, Compare, Risks, Reports, Sources } from "./Pages";
import { Flag, State } from "./common";

import { Forecasts, Anomalies } from "./Models";
import { Stress, Diversification, type Scenario } from "./Simulators";
import { Analyst, Pipeline } from "./Intelligence";

const nav = [
  ["overview", "Overview", LayoutDashboard],
  ["explorer", "Country explorer", Globe2],
  ["compare", "Market comparison", Columns3],
  ["risk", "Risk analysis", ShieldCheck],
  ["forecast", "Trade forecasting", ChartSpline],
  ["anomalies", "Anomaly detection", ScanLine],
  ["stress", "Currency stress", Coins],
  ["diversify", "Diversification", PieChart],
  ["analyst", "Market analyst", MessagesSquare],
  ["reports", "Intelligence reports", FileText],
  ["pipeline", "Pipeline monitor", Activity],
  ["sources", "Data & methodology", Database],
] as const;
function SearchBox({ markets }: { markets: Market[] }) {
  const [query, change] = useState("");
  const [open, show] = useState(false);
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => {
    function focus(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        ref.current?.focus();
      }
    }
    window.addEventListener("keydown", focus);
    return () => window.removeEventListener("keydown", focus);
  }, []);
  const found = markets.filter((m) =>
    (m.name + " " + m.code + " " + m.currency)
      .toLowerCase()
      .includes(query.toLowerCase().trim()),
  );
  function finish() {
    show(false);
    change("");
    ref.current?.blur();
  }
  return (
    <div
      className="search"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) show(false);
      }}
      onKeyDown={(e) => {
        if (e.key === "Escape") finish();
      }}
    >
      <Search size={18} />
      <input
        ref={ref}
        type="search"
        placeholder="Search markets..."
        aria-label="Search markets"
        value={query}
        onChange={(e) => {
          change(e.target.value);
          show(true);
        }}
        onFocus={() => show(true)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && found.length) {
            location.hash = "explorer/" + found[0].code;
            finish();
          }
        }}
      />
      <kbd>⌘ K</kbd>
      {open && (
        <div className="matches">
          {found.length === 0 ? (
            <p>No matching markets</p>
          ) : (
            found.map((m) => (
              <a href={"#explorer/" + m.code} key={m.code} onClick={finish}>
                <Flag code={m.flag} />
                {m.name}
                <small>{m.currency}</small>
              </a>
            ))
          )}
        </div>
      )}
    </div>
  );
}
function Root() {
  const [vintage, select] = useState("");
  return (
    <VintageContext.Provider value={vintage}>
      <App key={vintage} vintage={vintage} select={select} />
    </VintageContext.Provider>
  );
}
function App({
  vintage,
  select,
}: {
  vintage: string;
  select: (value: string) => void;
}) {
  const versions = useData<{
    active: string;
    items: { digest: string; first_run: string }[];
  }>("vintages");
  const settings = useSettings();
  const [hash, go] = useState(location.hash);
  const [mobile, toggle] = useState(false);
  const [collapsed, collapse] = useState(false);
  const [scenario, saveScenario] = useState<Scenario>();
  function explain(input: Scenario) {
    saveScenario(input);
    location.hash = "analyst/" + ("code" in input ? input.code : current.code);
  }
  const { period, setPeriod } = settings;
  const [route, code] = hash.slice(1).split("/");
  const page = nav.find((n) => n[0] === route)?.[0] ?? "overview";
  const overview = useData<Summary>(
    "overview" + (period ? "?period=" + period : ""),
  );
  const sources = useData<Source[]>("freshness");
  const markets = overview.data?.markets ?? [];
  const current = markets.find((m) => m.code === code) ?? markets[0];
  const stale = sources.data?.filter((s) => s.stale) ?? [];
  const updated = sources.data
    ?.map((s) => s.ingested)
    .sort()
    .at(0);
  useEffect(() => {
    function navigate() {
      const next = location.hash;
      go((prev) =>
        next.includes("/") ? next : next + "/" + (prev.split("/")[1] ?? "USA"),
      );
      toggle(false);
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
  const props = {
    market: current,
    markets,
    onChange: (value: string) => {
      location.hash = page + "/" + value;
    },
  };
  return (
    <ExpectedVintage.Provider value={overview.data?.vintage ?? ""}>
      <Settings.Provider value={settings}>
        <div
          className={
            "shell " + (mobile ? "open " : "") + (collapsed ? "compact" : "")
          }
        >
          {mobile && (
            <button
              className="backdrop"
              aria-label="Dismiss menu"
              onClick={() => toggle(false)}
            />
          )}
          <aside>
            <a href="#overview" className="brand" onClick={() => toggle(false)}>
              <img src="/mark.svg" alt="" />
              <span>
                Export<b>IQ</b>
              </span>
            </a>
            <button
              className="mobile close"
              onClick={() => toggle(false)}
              aria-label="Close navigation"
            >
              <X />
            </button>
            <nav>
              {nav.map(([id, label, Icon], i) => (
                <div key={id}>
                  {[0, 4, 8].includes(i) && (
                    <h3>
                      {i === 0
                        ? "Workspace"
                        : i === 4
                          ? "Analytics"
                          : "Resources"}
                    </h3>
                  )}
                  <a
                    href={"#" + id + (current ? "/" + current.code : "")}
                    onClick={() => toggle(false)}
                    title={label}
                    aria-current={page === id ? "page" : undefined}
                  >
                    <Icon size={19} />
                    <span>{label}</span>
                  </a>
                </div>
              ))}
            </nav>
            <div className="side-bottom">
              <a href="#sources" className="source-box">
                <div className="flex items-center gap-2">
                  <span className="dot" />
                  Data coverage
                  <ChevronRight className="ml-auto" size={14} />
                </div>
                <p>
                  {markets.length} markets · {sources.data?.length ?? 0} sources
                </p>
              </a>
              <a
                href="#sources/method"
                className="guide"
                title="Methodology guide"
              >
                <BookOpen size={17} />
                <span>Methodology guide</span>
              </a>
            </div>
          </aside>
          <div className="workspace">
            <header>
              <button
                aria-label="Open navigation"
                className="mobile icon"
                onClick={() => toggle(true)}
              >
                <Menu size={21} />
              </button>
              <button
                className="desktop icon"
                aria-label="Toggle sidebar"
                onClick={() => collapse(!collapsed)}
              >
                <PanelLeft size={19} />
              </button>
              <span className="divider" />
              <SearchBox markets={markets} />
              <a className="updated" href="#sources">
                <CalendarCheck size={16} />
                {stale.length
                  ? "Review " + stale.length + " sources"
                  : updated
                    ? "Oldest collection " + date(updated)
                    : "Check data sources"}
              </a>
              <span className="divider" />
              <span className="currency">
                <Flag code="ca" />
                CAD
              </span>
            </header>
            <main>
              <div className="context-row">
                <Picker
                  label="Data vintage"
                  value={vintage}
                  onChange={select}
                  options={[
                    [
                      "",
                      "Active · " +
                        ((
                          overview.data?.vintage ?? versions.data?.active
                        )?.slice(0, 10) ?? "current"),
                    ],
                    ...(versions.data?.items ?? []).map((v) => [
                      v.digest,
                      "Archive · " +
                        v.first_run.slice(0, 10) +
                        " · " +
                        v.digest.slice(0, 10),
                    ]),
                  ]}
                />
                {versions.error && (
                  <span role="alert">Vintage list unavailable</span>
                )}
                {vintage && (
                  <span>Collected archive · release dates unknown</span>
                )}
                {period && (
                  <button className="link" onClick={() => setPeriod("")}>
                    Trade {period} · Clear
                  </button>
                )}
                {[
                  "forecast",
                  "anomalies",
                  "analyst",
                  "stress",
                  "diversify",
                ].includes(page) && (
                  <span>Uses latest series in this vintage</span>
                )}
                {page === "pipeline" && <span>Live pipeline status only</span>}
                {stale.length > 0 && (
                  <a className="link" href="#sources">
                    Review dates · {stale.map((s) => s.source).join(", ")}
                  </a>
                )}
              </div>
              {page === "sources" ? (
                <Sources sources={sources} method={code === "method"} />
              ) : page === "pipeline" ? (
                <Pipeline />
              ) : !overview.data ? (
                <State {...overview} />
              ) : !markets.length ? (
                <State
                  error="No data loaded. Run the pipeline and retry."
                  retry={overview.retry}
                />
              ) : page === "overview" ? (
                <Overview data={overview.data} setPeriod={setPeriod} />
              ) : page === "explorer" ? (
                <Explorer {...props} />
              ) : page === "compare" ? (
                <Compare markets={markets} current={current.code} />
              ) : page === "risk" ? (
                <Risks {...props} />
              ) : page === "forecast" ? (
                <Forecasts {...props} />
              ) : page === "anomalies" ? (
                <Anomalies {...props} />
              ) : page === "stress" ? (
                <Stress {...props} explain={explain} />
              ) : page === "diversify" ? (
                <Diversification {...props} explain={explain} />
              ) : page === "analyst" ? (
                <Analyst
                  key={current.code}
                  {...props}
                  scenario={scenario}
                  clear={() => saveScenario(undefined)}
                />
              ) : (
                <Reports {...props} />
              )}
            </main>
          </div>
        </div>
      </Settings.Provider>
    </ExpectedVintage.Provider>
  );
}
createRoot(document.getElementById("root")!).render(<Root />);
