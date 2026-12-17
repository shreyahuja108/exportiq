import { useState } from "react";
import {
  ArrowDownRight,
  ArrowUpRight,
  ArrowRight,
  ArrowUpDown,
  CalendarDays,
  ChevronRight,
  Download,
  Ship,
  PackageOpen,
  Scale,
  ChartPie,
} from "lucide-react";
import { Area, AreaChart, ResponsiveContainer, YAxis } from "recharts";
import {
  type Market,
  type Trade,
  type Summary,
  download,
  money,
  num,
  pct,
  date,
} from "./data";
import { Flag, Picker, Heading, Score } from "./common";
import { Flows, Destinations } from "./charts";

const cards = [
  ["exports", "Total exports", Ship, "#009f8e"],
  ["imports", "Total imports", PackageOpen, "#4378e6"],
  ["balance", "Trade balance", Scale, "#8262d5"],
  ["hhi", "Concentration", ChartPie, "#d98928"],
] as const;
function KPIs({ rows }: { rows: Trade[] }) {
  const now = rows.at(-1)!;
  const last = rows.find(
    (r) =>
      r.period ===
      String(Number(now.period.slice(0, 4)) - 1) + now.period.slice(4),
  );
  return (
    <div className="kpis">
      {cards.map(([key, title, Icon, color]) => {
        const v = now[key],
          old = last?.[key];
        const diff = v != null && old != null ? v - old : null;
        const change =
          diff == null
            ? "—"
            : key === "balance"
              ? money(Math.abs(diff))
              : key === "hhi"
                ? num(Math.abs(diff), 0) + " pts"
                : old
                  ? pct(Math.abs((diff / old) * 100))
                  : "—";
        return (
          <section key={key} className="panel kpi">
            <div className="flex items-center gap-2.5">
              <span style={{ background: color + "15", color }}>
                <Icon size={18} />
              </span>
              {title}
            </div>
            <strong>
              {key === "hhi" ? num(v, 0) : money(v)}
              {key === "hhi" && <small> HHI</small>}
            </strong>
            <div className="delta">
              {diff != null && (
                <b className={diff >= 0 ? "positive" : "negative"}>
                  {diff >= 0 ? <ArrowUpRight /> : <ArrowDownRight />}
                  {change}
                </b>
              )}{" "}
              YoY
            </div>
            <div className="spark" aria-hidden>
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <AreaChart
                  data={rows.slice(-18)}
                  margin={{ top: 3, bottom: 2, left: 2, right: 2 }}
                  accessibilityLayer={false}
                >
                  <YAxis hide domain={["dataMin", "dataMax"]} />
                  <defs>
                    <linearGradient id={key} x1="0" x2="0" y1="0" y2="1">
                      <stop offset="0%" stopColor={color} stopOpacity=".22" />
                      <stop offset="100%" stopColor={color} stopOpacity=".01" />
                    </linearGradient>
                  </defs>
                  <Area
                    dataKey={key}
                    strokeWidth={1.8}
                    type="monotone"
                    baseValue="dataMin"
                    stroke={color}
                    fill={"url(#" + key + ")"}
                    isAnimationActive={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </section>
        );
      })}
    </div>
  );
}

const columns = [
  ["name", "Market"],
  ["exports", "Exports"],
  ["yoy", "YoY change"],
  ["growth", "GDP growth"],
  ["inflation", "Inflation"],
  ["volatility", "FX volatility"],
  ["risk", "Risk score"],
] as const;
type SortKey = (typeof columns)[number][0];
function Markets({ markets }: { markets: Market[] }) {
  const [key, sort] = useState<SortKey>("exports");
  const [direction, order] = useState(-1);
  const [all, expand] = useState(false);
  const sorted = [...markets].sort((a, b) => {
    const av = a[key],
      bv = b[key];
    if (av == null) return 1;
    if (bv == null) return -1;
    return (
      direction *
      (typeof av === "string" ? av.localeCompare(String(bv)) : av - Number(bv))
    );
  });
  return (
    <section className="panel markets">
      <div className="split">
        <h2>Market snapshot</h2>
        <button className="link" onClick={() => expand(!all)}>
          {all ? "Show fewer" : "View all markets"} <ArrowRight size={16} />
        </button>
      </div>
      <div className="overflow-auto">
        <table>
          <thead>
            <tr>
              {columns.map(([k, name]) => (
                <th
                  key={k}
                  aria-sort={
                    key === k
                      ? direction > 0
                        ? "ascending"
                        : "descending"
                      : "none"
                  }
                >
                  <button
                    onClick={() => {
                      sort(k);
                      order(key === k ? -direction : k === "name" ? 1 : -1);
                    }}
                  >
                    {name}
                    <ArrowUpDown size={12} />
                  </button>
                </th>
              ))}
              <th aria-label="Profile" />
            </tr>
          </thead>
          <tbody>
            {sorted.slice(0, all ? markets.length : 5).map((m) => (
              <tr
                key={m.code}
                onClick={() => (location.hash = "explorer/" + m.code)}
              >
                <td>
                  <a href={"#explorer/" + m.code}>
                    <Flag code={m.flag} />
                    {m.name}
                  </a>
                </td>
                <td>{money(m.exports)}</td>
                <td
                  className={
                    m.yoy == null ? "" : m.yoy >= 0 ? "positive" : "negative"
                  }
                >
                  {pct(m.yoy, true)}
                </td>
                <td title={date(m.dates.growth)}>{pct(m.growth)}</td>
                <td title={date(m.dates.inflation)}>{pct(m.inflation)}</td>
                <td title={date(m.dates.fx)}>{pct(m.volatility)}</td>
                <td>
                  <Score value={m.risk} />
                </td>
                <td>
                  <ChevronRight size={16} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Trade uses the selected month. GDP, inflation and FX use the latest
        available data. Risk scores are illustrative.{" "}
        <a href="#sources">Methodology</a>
      </p>
    </section>
  );
}
export function Overview({
  data,
  setPeriod,
}: {
  data: Summary;
  setPeriod: (s: string) => void;
}) {
  const rows = data.timeline.filter((r) => r.period <= data.period!);
  const sorted = [...data.markets].sort(
    (a, b) => (b.exports ?? -1) - (a.exports ?? -1),
  );
  return (
    <>
      <Heading
        title="Executive overview"
        sub="Canadian merchandise trade and market risk at a glance."
      >
        <Picker
          icon={<CalendarDays size={16} />}
          label="Trade month"
          value={data.period!}
          options={data.timeline
            .slice()
            .reverse()
            .map((r) => [r.period, date(r.period, true)])}
          onChange={setPeriod}
        />
        <button
          className="btn primary"
          onClick={() => download(sorted, data.vintage)}
        >
          <Download size={16} />
          Export CSV
        </button>
      </Heading>
      <KPIs rows={rows} />
      <div className="visuals">
        <Flows rows={rows} />
        <Destinations markets={sorted} total={rows.at(-1)!.exports} />
      </div>
      <Markets markets={sorted} />
      <p className="footnote">
        Statistics Canada · Table 12-10-0011-01 · Seasonally adjusted · CAD ·
        HHI covers the {sorted.length} tracked markets.
      </p>
    </>
  );
}
