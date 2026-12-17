import { useWorkspace } from "./workspace";
import { useState, type ComponentProps } from "react";
import {
  Area,
  Line,
  CartesianGrid,
  ComposedChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Scatter,
} from "recharts";
import { Heading, MarketPicker, Picker, State } from "./common";
import {
  calendar,
  date,
  money,
  num,
  pct,
  useData,
  type Point,
  type Value,
} from "./data";

type Props = ComponentProps<typeof MarketPicker>;
type Score = { mae: number; rmse: number; mape: Value };
type Forecast = {
  as_of: string;
  test_start: string;
  test_origins: number;
  test_coverage: number;
  validation_origins: number;
  model: string;
  history: Point[];
  predictions: (Point & { lower: number; upper: number })[];
  scores: { model: string; validation: Score; test: Score }[];
  disclaimer: string;
};
type Detection = {
  history: (Point & {
    reasons: string[];
    change: Value;
    center: Value;
    z: Value;
    isolation: Value;
  })[];
  flagged: number;
  evaluated: number;
  gaps: number;
};
type PlotRow = {
  period: string;
  actual?: number;
  projection?: number;
  band?: number[];
  flag?: number;
};
function TradeChart({
  rows,
  predict = false,
}: {
  rows: PlotRow[];
  predict?: boolean;
}) {
  const [values, set] = useState(false);
  return (
    <>
      <div className="legend flex-wrap">
        <span>
          <i style={{ background: "#009886" }} />
          Observed
        </span>
        {predict ? (
          <>
            <span>
              <i style={{ background: "#4377e4" }} />
              Forecast
            </span>
            <span>
              <i style={{ background: "#bcd3ff" }} />
              90% target
            </span>
          </>
        ) : (
          <span>
            <i style={{ background: "#ce4060" }} />
            Flagged
          </span>
        )}
        <button className="link ml-auto" onClick={() => set(!values)}>
          {values ? "Show chart" : "Show values"}
        </button>
      </div>
      <div className="plot overflow-auto">
        {values ? (
          <table>
            <thead>
              <tr>
                <th>Month</th>
                <th>Observed</th>
                {predict ? (
                  <>
                    <th>Forecast</th>
                    <th>Lower</th>
                    <th>Upper</th>
                  </>
                ) : (
                  <th>Flagged</th>
                )}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.period}>
                  <td>{date(r.period)}</td>
                  <td>{money(r.actual ?? null)}</td>
                  {predict ? (
                    <>
                      <td>{money(r.band ? r.projection! : null)}</td>
                      <td>{money(r.band?.[0] ?? null)}</td>
                      <td>{money(r.band?.[1] ?? null)}</td>
                    </>
                  ) : (
                    <td>{r.flag != null ? "Yes" : "—"}</td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <ComposedChart
              accessibilityLayer
              data={rows}
              margin={{ left: 4, right: 16, top: 8 }}
            >
              <CartesianGrid
                vertical={false}
                stroke="#e3e9f0"
                strokeDasharray="4 4"
              />
              <XAxis
                dataKey="period"
                tickFormatter={(t) => date(t)}
                tickLine={false}
                interval="preserveStartEnd"
                minTickGap={18}
              />
              <YAxis
                tickFormatter={money}
                domain={["auto", "auto"]}
                width={78}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                labelFormatter={(t) => date(String(t))}
                formatter={(v) =>
                  Array.isArray(v)
                    ? v.map(Number).map(money).join(" – ")
                    : money(Number(v))
                }
              />
              {predict && (
                <Area
                  dataKey="band"
                  name="90% target"
                  fill="#bcd3ff"
                  stroke="none"
                  fillOpacity={0.65}
                  isAnimationActive={false}
                />
              )}
              <Line
                dataKey="actual"
                name="Observed"
                stroke="#009886"
                strokeWidth={2.4}
                dot={false}
                isAnimationActive={false}
              />
              {predict ? (
                <Line
                  dataKey="projection"
                  name="Forecast"
                  stroke="#4377e4"
                  strokeWidth={2.5}
                  strokeDasharray="5 4"
                  dot={{ r: 3 }}
                  isAnimationActive={false}
                />
              ) : (
                <Scatter
                  name="Flagged"
                  dataKey="flag"
                  fill="#ce4060"
                  isAnimationActive={false}
                />
              )}
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>
    </>
  );
}
function Flow({
  metric,
  set,
}: {
  metric: string;
  set: (value: string) => void;
}) {
  return (
    <Picker
      label="Trade flow"
      value={metric}
      options={[
        ["exports", "Exports"],
        ["imports", "Imports"],
      ]}
      onChange={set}
    />
  );
}
export function Forecasts(props: Props) {
  const { metric, flow, horizon, setHorizon: set } = useWorkspace();
  const result = useData<Forecast>(
    "forecast/" +
      props.market.code +
      "?metric=" +
      metric +
      "&horizon=" +
      horizon,
  );
  const f = result.data;
  const end = f?.predictions.at(-1);
  return (
    <>
      <Heading
        title="Trade forecasting"
        sub="Experimental monthly projections for Canadian merchandise trade."
      >
        <MarketPicker {...props} />
        <Flow metric={metric} set={flow} />
      </Heading>
      {!f || !end ? (
        <State {...result} />
      ) : (
        <>
          <section className="panel">
            <div className="split flex-wrap">
              <h2>
                {props.market.name} · {metric}
              </h2>
              <div className="segments">
                {["3", "6", "12"].map((h) => (
                  <button
                    key={h}
                    aria-pressed={h === horizon}
                    onClick={() => set(h)}
                  >
                    {h} months
                  </button>
                ))}
              </div>
            </div>
            <div className="model-summary">
              <div>
                <p>{date(end.period)} projection</p>
                <strong>{money(end.value)}</strong>
              </div>
              <div>
                <p>Historical error band · 90% target</p>
                <b>
                  {money(end.lower)} – {money(end.upper)}
                </b>
              </div>
              <div>
                <p>Selected by validation MAE</p>
                <b>{f.model}</b>
              </div>
            </div>
            <p role="note" className="coverage-warning">
              Experimental · {horizon} months · 90% target vs{" "}
              {pct(f.test_coverage)} historical coverage across {f.test_origins}{" "}
              test {f.test_origins === 1 ? "origin" : "origins"}. Selection
              reuses calibration data. No future coverage guarantee.
            </p>
            <TradeChart
              predict
              rows={[
                ...f.history.map((p) => ({
                  period: p.period,
                  actual: p.value,
                  projection: p.period === f.as_of ? p.value : undefined,
                })),
                ...f.predictions.map((p) => ({
                  period: p.period,
                  projection: p.value,
                  band: [p.lower, p.upper],
                })),
              ]}
            />
            <p className="footnote mt-4">
              Statistics Canada · Seasonally adjusted · CAD through{" "}
              {date(f.as_of)}. Bounds use the 90th percentile of absolute
              validation errors at each lead. Observed test coverage was{" "}
              {pct(f.test_coverage)}.
            </p>
          </section>
          <section className="panel markets science">
            <div className="split flex-wrap">
              <h2>Model evaluation</h2>
              <span>
                Test period · {date(f.test_start)} – {date(f.as_of)}
              </span>
            </div>
            <div className="overflow-auto">
              <table>
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Validation MAE</th>
                    <th>Test MAE</th>
                    <th>Test RMSE</th>
                    <th>Test MAPE</th>
                    <th>MAE vs baseline</th>
                  </tr>
                </thead>
                <tbody>
                  {f.scores.map((s, i) => (
                    <tr
                      key={s.model}
                      className={s.model === f.model ? "selected" : ""}
                    >
                      <td>
                        {s.model}
                        <small>
                          {i === 0 ? "Baseline " : ""}
                          {s.model === f.model ? "Selected" : ""}
                        </small>
                      </td>
                      <td>{num(s.validation.mae, 2)}</td>
                      <td>{num(s.test.mae, 2)}</td>
                      <td>{num(s.test.rmse, 2)}</td>
                      <td>{pct(s.test.mape)}</td>
                      <td>
                        {i === 0
                          ? "—"
                          : num(s.test.mae - f.scores[0].test.mae, 2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>
              Lower errors are better. Values in CAD millions except MAPE.
              Negative differences indicate lower test MAE. Selection uses{" "}
              {f.validation_origins} expanding training windows before the test
              year. Test results average all leads across {f.test_origins}{" "}
              forecast {f.test_origins === 1 ? "origin" : "origins"}.{" "}
              {f.disclaimer}
            </p>
          </section>
        </>
      )}
    </>
  );
}
export function Anomalies(props: Props) {
  const { metric, flow } = useWorkspace();
  const [threshold, set] = useState("3.5"),
    [cutoff, choose] = useState("0.65");
  const result = useData<Detection>(
    "anomalies/" +
      props.market.code +
      "?metric=" +
      metric +
      "&threshold=" +
      threshold +
      "&cutoff=" +
      cutoff,
  );
  const d = result.data;
  return (
    <>
      <Heading
        title="Anomaly detection"
        sub="Review unusual changes in monthly trade against earlier observations."
      >
        <MarketPicker {...props} />
        <Flow metric={metric} set={flow} />
      </Heading>
      <section className="panel">
        <div className="split flex-wrap">
          <h2>
            {props.market.name} · {metric}
          </h2>
          <div className="actions flex-wrap">
            <Picker
              label="MAD threshold"
              value={threshold}
              options={["2", "2.5", "3", "3.5", "4", "5"].map((v) => [
                v,
                "MAD ≥ " + v,
              ])}
              onChange={set}
            />
            <Picker
              label="Isolation threshold"
              value={cutoff}
              options={["0.55", "0.6", "0.65", "0.7", "0.8"].map((v) => [
                v,
                "Isolation ≥ " + v,
              ])}
              onChange={choose}
            />
          </div>
        </div>
        {!d ? (
          <State {...result} />
        ) : !d.evaluated ? (
          <p>Insufficient history to evaluate.</p>
        ) : (
          <>
            <TradeChart
              rows={calendar(d.history).map((p) =>
                "gap" in p
                  ? { period: p.period }
                  : {
                      period: p.period,
                      actual: p.value,
                      flag: p.reasons.length ? p.value : undefined,
                    },
              )}
            />
            <p className="footnote mt-4">
              Statistics Canada · CAD · {d.flagged} flags across {d.evaluated}{" "}
              evaluated months · {d.gaps} missing months. The first observations
              establish the rolling reference. MAD flagged{" "}
              {
                d.history.filter((p) =>
                  p.reasons.some((s) => s.includes("MAD")),
                ).length
              }{" "}
              months. Exploratory Isolation Forest flagged{" "}
              {
                d.history.filter((p) =>
                  p.reasons.some((s) => s.includes("isolation")),
                ).length
              }
              , including{" "}
              {d.history.filter((p) => p.reasons.length === 2).length} also
              flagged by MAD.
            </p>
          </>
        )}
      </section>
      {d && (
        <section className="panel markets science">
          <div className="split">
            <h2>Flag explanations</h2>
          </div>
          {!d.flagged ? (
            <p>No flags at these thresholds.</p>
          ) : (
            <div className="overflow-auto">
              <table>
                <thead>
                  <tr>
                    <th>Month</th>
                    <th>YoY change</th>
                    <th>Prior median</th>
                    <th>Robust z</th>
                    <th>Isolation</th>
                    <th>Reason</th>
                  </tr>
                </thead>
                <tbody>
                  {d.history
                    .filter((p) => p.reasons.length)
                    .reverse()
                    .map((p) => (
                      <tr key={p.period}>
                        <td>{date(p.period)}</td>
                        <td>{money(p.change)}</td>
                        <td>{money(p.center)}</td>
                        <td>{num(p.z, 2)}</td>
                        <td>{num(p.isolation, 3)}</td>
                        <td className="reason">{p.reasons.join(" ")}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          )}
          <p>
            Each year-over-year difference is compared with the previous 36
            months using the median and scaled median absolute deviation (MAD).
            Isolation Forest examines that difference and its monthly shift.
            Either test can flag a month. Structural changes can produce
            repeated flags. No labelled accuracy is available.
          </p>
        </section>
      )}
    </>
  );
}
