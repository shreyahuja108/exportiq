import { useWorkspace } from "./workspace";
import { useState, type ComponentProps } from "react";
import { Heading, Flag, MarketPicker, State } from "./common";
import { type Market, type Value, num, pct, date, useData } from "./data";

export type Exposure = {
  code: string;
  revenue: number;
  costs: number;
  exposed: number;
  hedge: number;
  appreciation: number;
};
type Impact = {
  currency: string;
  period: string;
  quote: number;
  stressed: number;
  revenue_change: number;
  cost_change: number;
  net_change: number;
};
type Weights = Record<string, number>;
export type Portfolio = {
  current: Weights;
  proposed: Weights;
  shocks: Weights;
};
type Allocation = {
  risk: Value;
  growth: Value;
  yoy: Value;
  hhi: number;
  largest: number;
  shock: number;
};
type Comparison = {
  current: Allocation;
  proposed: Allocation;
  hhi_change: number;
};
export type Scenario = Exposure | Portfolio;
type Props = ComponentProps<typeof MarketPicker> & {
  explain: (s: Scenario) => void;
};
const fields = [
  ["revenue", "Export revenue · CAD", 0, 1e12],
  ["costs", "Import costs · CAD", 0, 1e12],
  ["exposed", "Foreign exposure %", 0, 100],
  ["hedge", "Hedged share %", 0, 100],
  ["appreciation", "CAD change %", -50, 50],
] as const;
function Impacts({
  cases,
  explain,
}: {
  cases: Exposure[];
  explain: Props["explain"];
}) {
  const result = useData<Impact[]>("stress", cases);
  if (!result.data) return <State {...result} />;
  return (
    <section className="panel markets science">
      <div className="split">
        <h2>Cash flow impact · CAD</h2>
      </div>
      <div className="overflow-auto">
        <table>
          <thead>
            <tr>
              <th>Case</th>
              <th>Spot</th>
              <th>Stressed</th>
              <th>Δ revenue</th>
              <th>Δ costs</th>
              <th>Δ net</th>
              <th>Evidence</th>
            </tr>
          </thead>
          <tbody>
            {result.data.map((r, i) => (
              <tr key={i}>
                <td>
                  {i ? "B" : "A"} · {r.currency}
                  <small>{date(r.period)}</small>
                </td>
                <td>{num(r.quote, 6)}</td>
                <td>{num(r.stressed, 6)}</td>
                <td>{num(r.revenue_change, 2)}</td>
                <td>{num(r.cost_change, 2)}</td>
                <td className={r.net_change >= 0 ? "positive" : "negative"}>
                  {num(r.net_change, 2)}
                </td>
                <td>
                  <button className="link" onClick={() => explain(cases[i])}>
                    Explain {i ? "B" : "A"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Bank of Canada · CAD per foreign unit. Stressed quote = spot ÷ (1 + CAD
        change / 100). Only the unhedged exposed share moves. The same
        percentages apply to both flows. Net change equals revenue change less
        cost change. Cash flows stay fixed. The hedge is perfect and costless.
      </p>
    </section>
  );
}
export function Stress({ markets, market, explain }: Props) {
  const sample = {
    code: market.code,
    revenue: 100000,
    costs: 40000,
    exposed: 100,
    hedge: 25,
    appreciation: 10,
  };
  const { stress, saveStress } = useWorkspace();
  const set = (items: Exposure[]) =>
    saveStress({ ...stress, [market.code]: items });
  const cases = stress[market.code] ?? [
    sample,
    {
      ...sample,
      code: market.currency === "EUR" ? "USA" : "DEU",
      appreciation: -10,
    },
  ];
  const [dirty, edit] = useState(false);
  function change(i: number, key: string, value: string | number) {
    set(cases.map((c, j) => (i === j ? { ...c, [key]: value } : c)));
    edit(true);
  }
  return (
    <>
      <Heading
        title="Currency stress"
        sub="Compare two hypothetical scenarios. Edit the example amounts in Canadian dollars."
      />
      <form
        className="experiment"
        onSubmit={(e) => {
          e.preventDefault();
          edit(false);
        }}
      >
        <div className="pair">
          {cases.map((c, i) => (
            <section className="panel" key={i}>
              <div className="split flex-wrap">
                <h2>
                  Case {i ? "B" : "A"} ·{" "}
                  {markets.find((m) => m.code === c.code)?.currency}
                </h2>
                <select
                  className="input"
                  aria-label={"Case " + (i ? "B" : "A") + " currency"}
                  value={c.code}
                  onChange={(e) => change(i, "code", e.target.value)}
                >
                  {markets.map((m) => (
                    <option key={m.code} value={m.code}>
                      {m.name} · {m.currency}
                    </option>
                  ))}
                </select>
              </div>
              {fields.map(([k, label, min, max]) => (
                <label className="split field" key={k}>
                  {label}
                  <input
                    type="number"
                    className="input"
                    required
                    aria-label={label + (i ? " B" : " A")}
                    min={min}
                    max={max}
                    step="any"
                    value={Number.isNaN(c[k]) ? "" : c[k]}
                    onChange={(e) => change(i, k, e.target.valueAsNumber)}
                  />
                </label>
              ))}
              <p className="footnote">
                Positive values mean CAD appreciation. Enter a negative value
                for depreciation. Range ±50%.
              </p>
            </section>
          ))}
        </div>
        <div className="split flex-wrap">
          <button className="btn primary">Compare scenarios</button>
          <p>Hypothetical amounts only. These are not forecasts.</p>
        </div>
      </form>
      {!dirty && <Impacts cases={cases} explain={explain} />}
    </>
  );
}
const stats = ["hhi", "largest", "growth", "yoy", "risk", "shock"] as const;
function ComparisonTable({
  input,
  explain,
}: {
  input: Portfolio;
  explain: Props["explain"];
}) {
  const result = useData<Comparison>("diversification", input);
  const r = result.data;
  if (!r) return <State {...result} />;
  return (
    <section className="panel markets science">
      <div className="split flex-wrap">
        <h2>Concentration and shocks</h2>
        <button className="link" onClick={() => explain(input)}>
          Explain allocation
        </button>
      </div>
      <div className="overflow-auto">
        <table>
          <thead>
            <tr>
              <th>Allocation</th>
              <th>HHI</th>
              <th>Top share</th>
              <th>GDP growth</th>
              <th>Export YoY</th>
              <th>Risk / 100</th>
              <th>Revenue impact</th>
            </tr>
          </thead>
          <tbody>
            {[r.current, r.proposed].map((a, i) => (
              <tr key={i}>
                <td>{i ? "Proposed" : "Current"}</td>
                {stats.map((k) => (
                  <td key={k}>
                    {k === "hhi" || k === "risk" ? num(a[k]) : pct(a[k])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        HHI change <b>{num(r.hhi_change)} points</b>. HHI sums squared
        percentage shares. Higher means more concentrated. The revenue impact
        weights shocks by allocation. Latest available World Bank, Statistics
        Canada and Bank of Canada indicators use the same weights. Missing
        inputs suppress the weighted metric. Risk uses illustrative default
        weights. Lower concentration does not ensure lower losses. This example
        does not optimize allocations.
      </p>
    </section>
  );
}
function allocation(markets: Market[], example: number[]) {
  return Object.fromEntries(markets.map((m, i) => [m.code, example[i] ?? 0]));
}
export function Diversification({ markets, explain }: Props) {
  const { allocation: saved, saveAllocation: set } = useWorkspace();
  const input = saved ?? {
    current: allocation(markets, [80, 20]),
    proposed: allocation(markets, [50, 30, 20]),
    shocks: allocation(markets, [-10]),
  };
  const [dirty, edit] = useState(false);
  const sum = (key: "current" | "proposed") =>
    Object.values(input[key]).reduce((a, b) => a + b, 0);
  const valid = [sum("current"), sum("proposed")].every(
    (n) => Math.abs(n - 100) <= 1e-7,
  );
  return (
    <>
      <Heading
        title="Export diversification"
        sub="Change the example shares and market shocks to compare two hypothetical portfolios."
      />
      {!dirty && <ComparisonTable input={input} explain={explain} />}
      <form
        className="panel markets science"
        onSubmit={(e) => {
          e.preventDefault();
          if (valid) edit(false);
        }}
      >
        <div className="split flex-wrap">
          <h2>Allocation by destination</h2>
          <button disabled={!valid} className="btn primary">
            Recalculate
          </button>
        </div>
        <div className="split flex-wrap totals">
          <b>Current {pct(sum("current"))}</b>
          <b>Proposed {pct(sum("proposed"))}</b>
          {!valid ? (
            <span role="alert">Both allocations must total 100%.</span>
          ) : dirty ? (
            <span>Recalculate to update results.</span>
          ) : null}
        </div>
        <div className="overflow-auto">
          <table>
            <thead>
              <tr>
                <th>Market</th>
                <th>Current %</th>
                <th>Proposed %</th>
                <th>Shock %</th>
              </tr>
            </thead>
            <tbody>
              {markets.map((m) => (
                <tr key={m.code}>
                  <td>
                    <Flag code={m.flag} /> {m.name}
                  </td>
                  {(["current", "proposed", "shocks"] as const).map((k) => (
                    <td key={k}>
                      <input
                        className="input"
                        type="number"
                        min={k === "shocks" ? -100 : 0}
                        max={100}
                        step="0.01"
                        required
                        aria-label={m.name + " " + k}
                        value={
                          Number.isNaN(input[k][m.code]) ? "" : input[k][m.code]
                        }
                        onChange={(e) => {
                          set({
                            ...input,
                            [k]: {
                              ...input[k],
                              [m.code]: e.target.valueAsNumber,
                            },
                          });
                          edit(true);
                        }}
                      />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Enter shares from 0 to 100 and hypothetical revenue shocks from −100
          to +100 percent. These examples are illustrative and carry no
          commercial recommendation.
        </p>
      </form>
    </>
  );
}
