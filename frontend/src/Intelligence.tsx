import { VintageContext, useWorkspace } from "./workspace";
import { useContext, useState, type ComponentProps } from "react";
import { Heading, State, MarketPicker, Picker } from "./common";
import { date, num, useData, type Source } from "./data";
import type { Scenario } from "./Simulators";

type Query = { codes: string[]; question: string; scenario?: Scenario };
type Answer = {
  mode: string;
  limitations: string[];
  evidence: {
    market: string;
    text: string;
    source: string;
    period: string;
    id: string;
    claim: {
      method: string;
      reference: string | null;
      vintage: string;
      evidence: string[];
    };
  }[];
};
function Evidence({ query }: { query: Query }) {
  const result = useData<Answer>("analyst", query);
  const r = result.data;
  if (!r) return <State {...result} />;
  return (
    <article className="panel prose" aria-live="polite">
      <h2>{r.mode}</h2>
      <p>{query.question}</p>
      {r.evidence.length ? (
        r.evidence.map((f) => (
          <section key={f.id} className="evidence">
            <b>
              [{f.id}] {f.market}
            </b>
            <div>
              {f.text}
              <p>
                {f.source} · {f.period} · {f.claim.method}{" "}
                {f.claim.reference && "vs " + f.claim.reference} · vintage{" "}
                {f.claim.vintage.slice(0, 12)}
                <small className="block">
                  {f.claim.evidence[0]}{" "}
                  {f.claim.evidence.length > 1 &&
                    " … " + f.claim.evidence.at(-1)}
                </small>
              </p>
            </div>
          </section>
        ))
      ) : (
        <h3>No supporting evidence</h3>
      )}
      {r.limitations.map((n) => (
        <p className="footnote" key={n}>
          {n}
        </p>
      ))}
    </article>
  );
}
export function Analyst({
  scenario,
  clear,
  ...props
}: ComponentProps<typeof MarketPicker> & {
  scenario?: Scenario;
  clear: () => void;
}) {
  const { metric, horizon } = useWorkspace();
  const [question, write] = useState(
    scenario
      ? "Explain this scenario"
      : "Compare export growth and FX volatility",
  );
  const [other, choose] = useState(
    scenario
      ? ""
      : props.markets.find((m) => m.code !== props.market.code)!.code,
  );
  const [query, ask] = useState<Query>();
  return (
    <>
      <Heading
        title="Market analyst"
        sub="Ask about the latest evidence for the selected markets. Answers use local rules by default."
      />
      <form
        className="panel experiment"
        onSubmit={(e) => {
          e.preventDefault();
          ask({
            codes: [props.market.code, ...(other ? [other] : [])],
            question,
            scenario,
          });
        }}
      >
        <div className="actions flex-wrap">
          <MarketPicker {...props} />
          <Picker
            label="Second market"
            value={other}
            options={[
              ["", "Single market"],
              ...props.markets
                .filter((m) => m.code !== props.market.code)
                .map((m) => [m.code, "Compare with " + m.name]),
            ]}
            onChange={(v) => {
              choose(v);
              ask(undefined);
            }}
          />
        </div>
        {scenario && (
          <div className="split flex-wrap">
            <b>
              Attached example ·{" "}
              {"code" in scenario
                ? scenario.code + " currency stress"
                : "Export portfolio"}
            </b>
            <button
              type="button"
              className="link"
              onClick={() => {
                clear();
                ask(undefined);
              }}
            >
              Remove scenario
            </button>
          </div>
        )}
        <div className="choices">
          {[
            "Compare GDP and inflation",
            "Export growth and FX volatility",
            horizon + " month " + metric + " forecast",
            "Recent trade anomalies",
          ].map((s) => (
            <button
              type="button"
              className="btn"
              key={s}
              onClick={() => {
                write(s);
                ask(undefined);
              }}
            >
              {s}
            </button>
          ))}
        </div>
        <div className="question">
          <input
            className="input"
            aria-label="Market question"
            minLength={2}
            maxLength={300}
            required
            value={question}
            onChange={(e) => {
              write(e.target.value);
              ask(undefined);
            }}
          />
          <button className="btn primary">Ask analyst</button>
        </div>
        <p className="footnote">
          Use the selectors to set markets. Ask for a 3, 6 or 12 month forecast.
          For scenario evidence, use Explain in{" "}
          <a className="link" href="#stress">
            Currency stress
          </a>{" "}
          or{" "}
          <a className="link" href="#diversify">
            Diversification
          </a>
          . Keep confidential information out of questions.
        </p>
      </form>
      {query && <Evidence query={query} />}
    </>
  );
}

type Detail = {
  status: string;
  count?: number;
  duplicates?: number;
  missing?: number;
  issues?: string[];
  retries?: number;
  duration_ms?: number;
};
type PipelineData = {
  freshness: (Source & { age: number; limit: number; stale: boolean })[];
  runs: {
    id: string;
    started: string;
    mode: string;
    status: string;
    vintage: string | null;
    duration_ms: number | null;
    error: string | null;
    details: Record<string, Detail>;
  }[];
};
function Revisions({ before, after }: { before: string; after: string }) {
  const result = useData<{
    metadata_only: boolean;
    counts: Record<string, number>;
    changes: {
      market: string;
      indicator: string;
      period: string;
      kind: string;
      before: number | null;
      after: number | null;
    }[];
  }>("revisions?before=" + before + "&after=" + after);
  const d = result.data;
  if (!d) return <State {...result} />;
  return (
    <section className="panel details">
      <h2>Archive changes through active vintage</h2>
      <p>
        {before.slice(0, 10)} → {after.slice(0, 10)} ·{" "}
        {d.metadata_only ? "Metadata only" : "Observed values"}{" "}
      </p>
      <p>
        {Object.entries(d.counts)
          .map(([k, v]) => k + " " + v)
          .join(" · ")}
      </p>
      {d.changes.length > 0 && (
        <details>
          <summary>
            First {Math.min(20, d.changes.length)} changes in source units
          </summary>
          {d.changes.slice(0, 20).map((c) => (
            <p key={c.market + c.indicator + c.period}>
              {c.market} · {c.indicator} · {c.period} · {c.kind} ·{" "}
              {c.before ?? "—"} → {c.after ?? "—"}
            </p>
          ))}
        </details>
      )}
    </section>
  );
}
export function Pipeline() {
  const vintage = useContext(VintageContext);
  const versions = useData<{ active: string }>("vintages");
  const result = useData<PipelineData>("pipeline");
  const r = result.data;
  return (
    <>
      <Heading
        title="Pipeline monitor"
        sub="Source collection dates and the latest 20 runs. All times are UTC."
      >
        <button
          className="btn"
          onClick={() => {
            result.retry();
            versions.retry();
          }}
        >
          Refresh status
        </button>
      </Heading>
      {!r ? (
        <State {...result} />
      ) : (
        <>
          {vintage && versions.data?.active ? (
            <Revisions before={vintage} after={versions.data.active} />
          ) : (
            <p className="footnote">
              Select an archive to compare its observations with the active
              vintage.
            </p>
          )}
          <div className="source-grid">
            {r.freshness.map((s) => (
              <section className="panel details" key={s.source}>
                <h2>{s.source}</h2>
                <p className="split">
                  Latest observation <b>{date(s.latest)}</b>
                </p>
                <p className="split">
                  Collected <b>{date(s.ingested)}</b>
                </p>
                <span className={"score " + (s.stale ? "high" : "low")}>
                  {s.stale ? "Review" : "Current"} · {s.age} days old
                </span>
                <p>
                  Review collection after {s.limit} days · Observation age{" "}
                  {s.observation_age} days
                </p>
              </section>
            ))}
          </div>
          {!r.runs.length && <State error="No executions recorded yet." />}
          {r.runs.map((run, i) => (
            <details
              className="panel markets science execution"
              open={i === 0}
              key={run.id}
            >
              <summary>
                {run.started.slice(0, 19).replace("T", " ")} · {run.mode} ·{" "}
                {run.status} · {num(run.duration_ms, 0)} ms
              </summary>
              <div className="overflow-auto">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Source",
                        "Status",
                        "Rows",
                        "Missing",
                        "Duplicates",
                        "Retries",
                        "Time (ms)",
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(run.details).map(([source, d]) => (
                      <tr key={source}>
                        <td>{source}</td>
                        <td>
                          {d.status}
                          {d.issues?.map((x) => (
                            <small key={x}>{x}</small>
                          ))}
                        </td>
                        {[
                          d.count,
                          d.missing,
                          d.duplicates,
                          d.retries,
                          d.duration_ms,
                        ].map((v, j) => (
                          <td key={j}>{num(v ?? null, 0)}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p>
                {run.error && "Issue · " + run.error + " · "}Run {run.id}{" "}
                {run.vintage && " · Vintage " + run.vintage}
              </p>
            </details>
          ))}
          <p className="footnote">
            Collection age uses the original ingestion time. Restoring a vintage
            retains that date. A dash indicates unavailable or inapplicable
            measurements.
          </p>
        </>
      )}
    </>
  );
}
