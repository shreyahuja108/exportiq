import { defaults, useWorkspace } from "./workspace";
import { useState, useEffect } from "react";
import { ArrowRight, ExternalLink, Printer, RotateCcw } from "lucide-react";
import {
  type Market,
  type Source,
  type Quality,
  type Point,
  type Risk,
  type Factor,
  type Report,
  type Value,
  date,
  num,
  pct,
  money,
  useData,
  tones,
  names,
} from "./data";
import { Flag, Score, Heading, State, MarketPicker, Picker } from "./common";
import { Trend } from "./charts";

type Props = {
  market: Market;
  markets: Market[];
  onChange: (code: string) => void;
};
const metrics = [
  "exports",
  "imports",
  "growth",
  "inflation",
  "fx",
  "gdp",
  "population",
] as const;
type Metric = (typeof metrics)[number];
function format(key: Metric, v: Value) {
  if (v == null) return "—";
  if (key === "exports" || key === "imports") return money(v);
  if (key === "fx") return num(v, 5);
  if (key === "population") return num(v / 1e6, 1) + "M";
  if (key === "gdp")
    return v >= 1e12 ? "US$" + num(v / 1e12, 2) + "T" : "US" + money(v / 1e6);
  return pct(v);
}
function Stat({
  label,
  value,
  period,
}: {
  label: string;
  value: string;
  period: string;
}) {
  return (
    <div className="panel stat">
      <span>{label}</span>
      <strong>{value}</strong>
      <p>{period}</p>
    </div>
  );
}
export function Explorer(props: Props) {
  const { market: m } = props;
  const history = useData<Record<Metric, Point[]>>(
    "countries/" + m.code + "/history",
  );
  const [metric, setMetric] = useState<Metric>("exports");
  const source =
    metric === "fx"
      ? "Bank of Canada · CAD per " + m.currency
      : ["exports", "imports"].includes(metric)
        ? "Statistics Canada · CAD · Seasonally adjusted"
        : "World Bank · Annual";
  return (
    <>
      <Heading
        title="Country explorer"
        sub="Trade cards use the overview month. Charts show full available histories."
      >
        <MarketPicker {...props} />
      </Heading>
      <div className="split">
        <h2 className="flex items-center gap-3">
          <Flag code={m.flag} />
          {m.name} · {m.currency}
        </h2>
        <a className="link" href={"#reports/" + m.code}>
          Read report <ArrowRight size={16} />
        </a>
      </div>
      <div className="kpis">
        {(["exports", "imports", "gdp", "population"] as const).map((k) => (
          <Stat
            key={k}
            label={names[k]}
            value={format(k, m[k])}
            period={date(m.dates[k])}
          />
        ))}
      </div>
      <section className="panel">
        <div className="split flex-wrap">
          <h2>Indicator history</h2>
          <Picker
            label="Indicator"
            value={metric}
            options={metrics.map((k) => [k, names[k]])}
            onChange={(v) => setMetric(v as Metric)}
          />
        </div>
        {history.data ? (
          <Trend
            key={metric}
            rows={history.data[metric]}
            lines={[{ key: "value", label: names[metric], color: tones[0] }]}
            format={(v) => format(metric, v)}
          />
        ) : (
          <State {...history} />
        )}
        <p className="footnote mt-4">{source}</p>
      </section>
      <div className="pair">
        <section className="panel details">
          <h2>Market indicators</h2>
          {(["growth", "inflation", "fx", "volatility"] as const).map((k) => (
            <p className="split" key={k}>
              <span>
                {names[k]} · {date(m.dates[k === "volatility" ? "fx" : k])}
              </span>
              <b>
                {k === "fx" ? num(m.fx, 5) + " CAD/" + m.currency : pct(m[k])}
              </b>
            </p>
          ))}
        </section>
        <section className="panel details">
          <h2>Market assessment</h2>
          <p className="split">
            Export growth · YoY <b>{pct(m.yoy, true)}</b>
          </p>
          <p className="split">
            Opportunity indicator <b>{num(m.opportunity)} / 100</b>
          </p>
          <p className="split">
            Illustrative risk <Score value={m.risk} />
          </p>
          <a className="link" href={"#risk/" + m.code}>
            Adjust risk weights <ArrowRight size={15} />
          </a>
        </section>
      </div>
    </>
  );
}
const comparisons = [
  "exports",
  "imports",
  "yoy",
  "growth",
  "inflation",
  "volatility",
  "risk",
  "opportunity",
] as const;
function Mode() {
  const { mode, setMode } = useWorkspace();
  return (
    <Picker
      label="Comparison periods"
      value={mode}
      onChange={setMode}
      options={[
        ["latest", "Latest per series"],
        ["common", "Common periods"],
      ]}
    />
  );
}
export function Compare({
  markets,
  current,
}: {
  markets: Market[];
  current: string;
}) {
  const { mode, period } = useWorkspace();
  const [selected, set] = useState(
    [...new Set([current, "USA", "GBR", "CHN"])].slice(0, 3),
  );
  const [metric, select] = useState<(typeof comparisons)[number]>("exports");
  const signed = ["growth", "inflation", "yoy"].includes(metric);
  const result = useData<Market[]>(
    "compare?codes=" +
      selected.join(",") +
      "&mode=" +
      mode +
      (period ? "&period=" + period : ""),
  );
  const max = Math.max(
    ...(result.data ?? []).map((m) => Math.abs(m[metric] ?? 0)),
    0.01,
  );
  function display(m: Market, k: (typeof comparisons)[number]) {
    if (k === "opportunity" || k === "risk") return num(m[k]);
    if (k === "exports" || k === "imports") return money(m[k]);
    return pct(m[k], k === "yoy");
  }
  return (
    <>
      <Heading
        title="Market comparison"
        sub="Choose two to six markets. An explicit trade month overrides the date mode."
      >
        <Mode />
      </Heading>
      <p className="footnote">
        {mode === "common"
          ? "Shared annual risk year and matching FX dates across selected markets."
          : "Observation periods can differ across markets."}{" "}
        Composites combine frequencies with default weights.
      </p>
      <div className="choices">
        {markets.map((m) => {
          const active = selected.includes(m.code);
          return (
            <button
              className="btn"
              aria-pressed={active}
              key={m.code}
              disabled={active ? selected.length === 2 : selected.length === 6}
              onClick={() =>
                set(
                  active
                    ? selected.filter((c) => c !== m.code)
                    : [...selected, m.code],
                )
              }
            >
              <Flag code={m.flag} />
              {m.name}
            </button>
          );
        })}
      </div>
      {!result.data ? (
        <State {...result} />
      ) : (
        <>
          <section className="panel">
            <div className="split flex-wrap">
              <h2>Relative magnitude</h2>
              <Picker
                label="Compare indicator"
                value={metric}
                options={comparisons.map((k) => [k, names[k]])}
                onChange={(v) => select(v as typeof metric)}
              />
            </div>
            {result.data.map((m, i) => (
              <div className={signed ? "bar signed" : "bar"} key={m.code}>
                <span>{m.name}</span>
                <div>
                  <div
                    style={{
                      width:
                        (Math.abs(m[metric] ?? 0) / max) * (signed ? 50 : 100) +
                        "%",
                      marginLeft: signed
                        ? 50 + Math.min(0, ((m[metric] ?? 0) / max) * 50) + "%"
                        : 0,
                      background: (m[metric] ?? 0) < 0 ? "#d7475a" : tones[i],
                    }}
                  />
                </div>
                <strong>{display(m, metric)}</strong>
              </div>
            ))}
            <p className="footnote mt-5">
              {signed
                ? "Zero is centered. Negative values extend left, positive values right."
                : "Bars start at zero and scale to the largest selection."}
            </p>
          </section>
          <section className="panel markets">
            <div className="split">
              <h2>Side by side</h2>
              <a className="link" href="#sources/method">
                Methodology
              </a>
            </div>
            <div className="overflow-auto">
              <table>
                <thead>
                  <tr>
                    <th>Indicator</th>
                    {result.data.map((m) => (
                      <th key={m.code}>
                        <a href={"#explorer/" + m.code}>
                          <Flag code={m.flag} />
                          {m.name}
                        </a>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {comparisons.map((k) => (
                    <tr key={k}>
                      <td>{names[k]}</td>
                      {result.data!.map((m) => (
                        <td key={m.code}>
                          {display(m, k)}
                          <small>
                            {k === "risk" || k === "opportunity"
                              ? "Composite"
                              : date(
                                  m.dates[
                                    k === "volatility"
                                      ? "fx"
                                      : k === "growth" || k === "inflation"
                                        ? k
                                        : k === "imports"
                                          ? "imports"
                                          : "trade"
                                  ],
                                )}
                          </small>
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>
              Risk and opportunity use multiple periods and range from 0 to 100.
              Both are illustrative.
            </p>
          </section>
        </>
      )}
    </>
  );
}

export function Risks(props: Props) {
  const { weights, adjust, mode } = useWorkspace();
  const [query, commit] = useState(weights);
  useEffect(() => {
    const timer = setTimeout(() => commit(weights), 150);
    return () => clearTimeout(timer);
  }, [weights]);
  const result = useData<Risk>(
    "risk/" +
      props.market.code +
      "?" +
      "mode=" +
      mode +
      "&" +
      Object.entries(query)
        .map(([k, w]) => k + "=" + w)
        .join("&"),
  );
  const r = result.data;
  return (
    <>
      <Heading
        title="Risk analysis"
        sub="Test how your assumptions affect the illustrative risk indicator."
      >
        <Mode />
        <MarketPicker {...props} />
      </Heading>
      <div className="pair">
        <section className="panel">
          <div className="split">
            <h2>Indicator weights</h2>
            <button className="link" onClick={() => adjust(defaults)}>
              <RotateCcw size={14} />
              Reset
            </button>
          </div>
          {(Object.keys(weights) as Factor[]).map((k) => (
            <label className="slider" key={k}>
              <span className="split">
                {names[k]} <b>{weights[k]}</b>
              </span>
              <input
                aria-label={names[k] + " weight"}
                type="range"
                min={0}
                max={100}
                value={weights[k]}
                onChange={(e) =>
                  adjust({ ...weights, [k]: Number(e.target.value) })
                }
              />
            </label>
          ))}
          <p className="footnote">
            Weights are relative. Missing indicators are excluded.
          </p>
        </section>
        <section className="panel assessment">
          <h2>{props.market.name}</h2>
          {Object.values(weights).every((v) => v === 0) ? (
            <p role="alert">Set at least one positive weight.</p>
          ) : r ? (
            <>
              <p>Weighted risk indicator</p>
              <strong>
                {num(r.score)} <small>/ 100</small>
              </strong>
              <p>Default score {num(r.baseline)}</p>
              <p>{r.disclaimer}</p>
            </>
          ) : (
            <State {...result} />
          )}
        </section>
      </div>
      {r && (
        <>
          <p className="coverage-warning">
            {r.warnings.join(" ")}{" "}
            {mode === "common" && "Aligned across the entire catalogue."}
          </p>
          <section className="panel markets">
            <div className="split">
              <h2>Contribution and sensitivity</h2>
              <a className="link" href="#sources/method">
                Formulas
              </a>
            </div>
            <div className="overflow-auto">
              <table>
                <thead>
                  <tr>
                    {[
                      "Factor",
                      "Observed",
                      "Score",
                      "Weight",
                      "Contribution",
                      "Δ at +10 weight",
                    ].map((t) => (
                      <th key={t}>{t}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {r.parts.map((p) => (
                    <tr key={p.key}>
                      <td>
                        {names[p.key]}
                        <small>
                          {date(r.dates[p.key === "volatility" ? "fx" : p.key])}
                        </small>
                      </td>
                      <td>{pct(p.raw)}</td>
                      <td>
                        {num(p.score)}
                        <small>{p.formula} · cap 0–100</small>
                      </td>
                      <td>
                        {pct(p.weight * 100)}
                        <small>
                          Input {p.original_weight}
                          {p.raw == null ? " · missing" : ""}
                        </small>
                      </td>
                      <td>{num(p.contribution)}</td>
                      <td>{num(r.sensitivity[p.key])}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>
              Each sensitivity scenario adds ten units to one weight, then
              normalizes all weights again. Positive changes increase the risk
              indicator.
            </p>
          </section>
          <section className="panel">
            <h2>Rank sensitivity · {props.market.name}</h2>
            <p className="footnote">
              Highest risk ranks first. Ties share a rank. Positive rank change
              moves toward higher risk. Deltas use default weights as reference.
            </p>
            <div className="rank-list">
              {r.scenarios.map((s) => {
                const row = s.rows.find((x) => x.code === props.market.code)!;
                return (
                  <div key={s.name}>
                    <b>
                      {s.name}
                      <small>
                        Growth / prices / FX · {s.weights.growth} /{" "}
                        {s.weights.inflation} / {s.weights.volatility}
                      </small>
                    </b>
                    <span>
                      Rank {row.rank ?? "—"}
                      {row.tie ? " (tie)" : ""} · Δ {num(row.rank_change, 0)}
                    </span>
                    <span>
                      Score {num(row.score)} · Δ {num(row.score_change)}
                    </span>
                    <span>
                      {row.dominant.map((k) => names[k]).join(" + ") ||
                        "No dominant factor"}
                    </span>
                  </div>
                );
              })}
            </div>
            <p className="footnote">
              Rank range{" "}
              {r.scenarios[0].rows
                .find((x) => x.code === props.market.code)
                ?.rank_range?.join("–") ?? "unavailable"}{" "}
              across these assumptions. A wider range indicates sensitivity to
              the weights. {r.method}
            </p>
          </section>
        </>
      )}
    </>
  );
}
export function Reports(props: Props) {
  const { period, weights, mode } = useWorkspace();
  const result = useData<Report>(
    "reports/" + props.market.code + (period ? "?period=" + period : ""),
  );
  const r = result.data;
  return (
    <>
      <Heading
        title="Intelligence reports"
        sub="Selected trade month and latest macro and currency evidence."
      >
        <MarketPicker {...props} />
        <button
          className="btn primary"
          onClick={() => window.print()}
          disabled={!r}
        >
          <Printer size={16} />
          Print report
        </button>
      </Heading>
      {!r ? (
        <State {...result} />
      ) : (
        <article className="panel prose">
          <h2>
            <Flag code={props.market.flag} /> {r.name} · Market brief
          </h2>
          <p className="footnote">
            {r.method} · {props.market.code} · Trade {r.parameters.trade_period}{" "}
            · Vintage {r.vintage}
          </p>
          <p className="footnote">
            Separate risk workspace · {mode} · Growth / prices / FX{" "}
            {weights.growth} / {weights.inflation} / {weights.volatility}. These
            settings do not change the observed brief.
          </p>
          {Object.entries(r.sections).map(([k, v]) => (
            <section key={k}>
              <h3>{k}</h3>
              <p>{v}</p>
            </section>
          ))}
          <h3>Evidence</h3>
          {r.evidence.length ? (
            r.evidence.map((e, i) => (
              <p key={i}>
                [{i + 1}] {e.label} · {num(e.value, 2)} {e.unit} · {e.source} ·{" "}
                {date(e.period)} · {r.claims[i].method}{" "}
                {r.claims[i].reference && "vs " + r.claims[i].reference}
                <small className="block">
                  {r.claims[i].evidence[0]}{" "}
                  {r.claims[i].evidence.length > 1 &&
                    " … " + r.claims[i].evidence.at(-1)}
                </small>
              </p>
            ))
          ) : (
            <p>No evidence available.</p>
          )}
          <a className="link mt-6" href="#sources">
            Data sources and assumptions <ArrowRight size={16} />
          </a>
        </article>
      )}
    </>
  );
}
export function Sources({
  sources,
  method,
}: {
  sources: ReturnType<typeof useData<Source[]>>;
  method: boolean;
}) {
  const quality = useData<Quality[]>("quality");
  const loaded = Boolean(sources.data && quality.data);
  useEffect(() => {
    if (method && loaded) document.getElementById("method")?.scrollIntoView();
  }, [method, loaded]);
  return (
    <>
      <Heading
        title="Data & methodology"
        sub="Source dates, import checks and analytical assumptions."
      />
      {!sources.data ? (
        <State {...sources} />
      ) : !quality.data ? (
        <State {...quality} />
      ) : !sources.data.length ? (
        <State error="No sources have been loaded." />
      ) : (
        <div className="source-grid">
          {sources.data.map((s) => {
            const q = quality.data!.find((x) => x.source === s.source);
            return (
              <section className="panel details" key={s.source}>
                <h2>
                  <a
                    className="flex items-center gap-2"
                    href={s.link}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {s.source} <ExternalLink size={15} />
                  </a>
                </h2>
                <p>
                  {s.stale ? "Review dates" : "Within review windows"} ·
                  Collected {s.age} days ago · Latest period ended{" "}
                  {s.observation_age} days ago
                </p>
                <p>Coverage from {date(s.earliest)}</p>
                <p>{q?.metrics.map((m) => names[m as Metric]).join(" · ")}</p>
                <p className="split">
                  Latest period <b>{date(s.latest)}</b>
                </p>
                <p className="split">
                  Ingested (UTC) <b>{date(s.ingested)}</b>
                </p>
                <p className="split">
                  Observations <b>{num(q?.count ?? null, 0)}</b>
                </p>
                <p className="split">
                  Missing values <b>{q?.missing}</b>
                </p>
                <p className="split">
                  Duplicates <b>{q?.duplicates}</b>
                </p>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(s.links).map(([id, url]) => (
                    <a
                      key={id}
                      className="link"
                      href={url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {id}
                    </a>
                  ))}
                </div>
              </section>
            );
          })}
        </div>
      )}
      <article className="panel prose" id="method">
        <h2>Methodology guide</h2>
        <h3>Trade and concentration</h3>
        <p>
          Statistics Canada table 12-10-0011-01 reports seasonally adjusted
          merchandise trade on a balance of payments basis. Balance equals
          exports less imports. Year-over-year changes compare the same month,
          using absolute differences for balance and HHI. Destination shares use
          national exports. Other includes every destination outside the five
          shown.
        </p>
        <p>
          The Herfindahl–Hirschman Index (HHI) sums squared export percentage
          shares within the tracked markets only. Higher values indicate greater
          concentration. A single destination would score 10,000.
        </p>
        <h3>Growth, prices and currencies</h3>
        <p>
          The World Bank supplies annual real GDP growth, consumer price
          inflation, GDP in current US dollars and population. Bank of Canada
          rates express CAD per foreign unit. Volatility is the sample standard
          deviation of the last 60 log returns multiplied by √252 and expressed
          as a percentage.
        </p>
        <h3>Illustrative risk indicator</h3>
        <p>
          Each component is capped between 0 and 100. The growth component is 50
          minus 10 times GDP growth. The price component is 10 times absolute
          inflation. The currency component is four times volatility. Inputs use
          percentage points. Their weighted average uses default weights of 30%,
          35% and 35%. Green indicates below 30, amber 30 to below 50 and red 50
          or above. These are illustrative indicators, not validated financial
          risk ratings.
        </p>
        <h3>Opportunity indicator</h3>
        <p>
          Average two scores, each capped between 0 and 100. The first is 50
          plus 10 times real GDP growth. The second is 50 plus twice export
          growth. Higher values reflect stronger growth. Both inputs are
          required.
        </p>
        <h3>Freshness and limitations</h3>
        <p>
          Updates occur on ingestion. Source dates show the most recent
          observation across markets. Individual dates can differ. No gaps are
          filled. Counts reflect explicit missing observations and duplicate
          records processed during ingestion. Risk weights are redistributed
          across available inputs. Indicators use the latest evidence and do not
          simulate historical forecasts.
        </p>
        <p>
          ExportIQ is an independent educational project with no affiliation to
          EDC.
        </p>
      </article>
    </>
  );
}
