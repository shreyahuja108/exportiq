import { useId, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { Table2, X } from "lucide-react";
import {
  calendar,
  date,
  num,
  money,
  tones,
  type Market,
  type Trade,
} from "./data";

type Row = { period: string; [key: string]: number | string | null };
type Line = { key: string; label: string; color: string };

export function Trend({
  rows,
  lines,
  format,
  short = format,
}: {
  rows: Row[];
  lines: Line[];
  format: (v: number) => string;
  short?: (v: number) => string;
}) {
  const id = useId();
  const [table, show] = useState(false);
  if (!rows.length) return <p className="empty">No history available.</p>;
  const gaps = calendar(rows);
  const gapCount = gaps.length - rows.length;
  const monthly = rows[0].period.length === 7;
  return (
    <>
      {gapCount > 0 && (
        <p className="coverage-warning">
          {gapCount} missing periods · gaps shown without interpolation
        </p>
      )}
      <div className="legend">
        {lines.map((l) => (
          <span key={l.key}>
            <i style={{ background: l.color }} />
            {l.label}
          </span>
        ))}
        <button
          className="icon ml-auto"
          title={table ? "Show chart" : "Show values"}
          aria-label={table ? "Show chart" : "Show values"}
          onClick={() => show(!table)}
        >
          {table ? <X size={16} /> : <Table2 size={16} />}
        </button>
      </div>
      {table ? (
        <div className="plot overflow-auto">
          <table>
            <thead>
              <tr>
                <th>Period</th>
                {lines.map((l) => (
                  <th key={l.key}>{l.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {gaps.map((row) => (
                <tr key={row.period}>
                  <td>{date(row.period)}</td>
                  {lines.map((l) => (
                    <td key={l.key}>
                      {"gap" in row || row[l.key] == null
                        ? "—"
                        : format(Number(row[l.key]))}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="plot">
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <AreaChart
              data={gaps}
              margin={{ top: 10, right: 12, bottom: 0, left: -7 }}
              accessibilityLayer
            >
              <defs>
                {lines.map((l) => (
                  <linearGradient
                    key={l.key}
                    id={id + l.key}
                    x1="0"
                    x2="0"
                    y1="0"
                    y2="1"
                  >
                    <stop offset="0%" stopColor={l.color} stopOpacity=".19" />
                    <stop
                      offset="100%"
                      stopColor={l.color}
                      stopOpacity=".008"
                    />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid
                vertical={false}
                stroke="#e3e9f0"
                strokeDasharray="4 4"
              />
              <XAxis
                dataKey="period"
                tickLine={false}
                axisLine={false}
                tickMargin={12}
                height={32}
                minTickGap={14}
                interval="preserveStartEnd"
                tickFormatter={(s) =>
                  monthly && rows.length <= 12
                    ? date(s).slice(0, 3)
                    : date(s).replace(", 20", ", ’").replace(" 20", " ’")
                }
              />
              <YAxis
                domain={["auto", "auto"]}
                width={lines.length === 1 ? 98 : 65}
                tickLine={false}
                axisLine={false}
                tickMargin={10}
                tickCount={6}
                tickFormatter={short}
              />
              <Tooltip
                labelFormatter={(v) => date(String(v), true)}
                formatter={(v) => format(Number(v))}
                contentStyle={{
                  borderRadius: 9,
                  borderColor: "#dfe5ed",
                  fontSize: 12,
                }}
                cursor={{ stroke: "#a2afbf", strokeDasharray: "4 4" }}
              />
              {lines.map((l) => (
                <Area
                  key={l.key}
                  dataKey={l.key}
                  name={l.label}
                  type="monotone"
                  isAnimationActive={false}
                  stroke={l.color}
                  strokeWidth={2.5}
                  fill={"url(#" + id + l.key + ")"}
                  activeDot={{ r: 5 }}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </>
  );
}
export function Flows({ rows }: { rows: Trade[] }) {
  const [months, setMonths] = useState(12);
  return (
    <section className="panel flows">
      <div className="split">
        <h2>Trade flows</h2>
        <div className="segments">
          {[12, 36, 60].map((n) => (
            <button
              key={n}
              aria-pressed={months === n}
              onClick={() => setMonths(n)}
            >
              {n === 12 ? "1Y" : n / 12 + "Y"}
            </button>
          ))}
        </div>
      </div>
      <Trend
        rows={rows.slice(-months)}
        lines={[
          { key: "exports", label: "Exports", color: tones[0] },
          { key: "imports", label: "Imports", color: tones[1] },
        ]}
        format={money}
        short={(v) => "$" + num(v / 1000, 0) + "B"}
      />
    </section>
  );
}
export function Destinations({
  markets,
  total,
}: {
  markets: Market[];
  total: number;
}) {
  const [hover, set] = useState<number | null>(null);
  const slices = markets
    .filter((m) => m.exports != null)
    .slice(0, 5)
    .map((m) => ({ name: m.name, value: m.exports! }));
  const rest = total - slices.reduce((sum, s) => sum + s.value, 0);
  if (total <= 0 || rest < 0)
    return (
      <section className="panel">
        <h2>Export destinations</h2>
        <p>No comparable shares available.</p>
      </section>
    );
  slices.push({ name: "Other", value: rest });
  const active = hover === null ? null : slices[hover];
  return (
    <section className="panel destinations">
      <h2>Export destinations</h2>
      <p>Share of Canadian exports</p>
      <div className="donut-layout">
        <div className="donut">
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <PieChart>
              <Pie
                data={slices}
                dataKey="value"
                innerRadius="72%"
                outerRadius="99%"
                paddingAngle={1.25}
                startAngle={90}
                endAngle={-270}
                stroke="none"
                isAnimationActive={false}
                onMouseEnter={(_, i) => set(i)}
                onMouseLeave={() => set(null)}
              >
                {slices.map((s, i) => (
                  <Cell
                    key={s.name}
                    fill={tones[i]}
                    opacity={!active || hover === i ? 1 : 0.45}
                  />
                ))}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
          <div>
            <strong>{money(active?.value ?? total)}</strong>
            <span>{active?.name ?? "Total exports"}</span>
          </div>
        </div>
        <ul>
          {slices.map((s, i) => (
            <li
              key={s.name}
              tabIndex={0}
              onFocus={() => set(i)}
              onBlur={() => set(null)}
              onMouseEnter={() => set(i)}
              onMouseLeave={() => set(null)}
            >
              <i style={{ background: tones[i] }} />
              {s.name}
              <b>{num((s.value / total) * 100)}%</b>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
