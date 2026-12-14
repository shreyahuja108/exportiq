import { type ReactNode } from "react";
import { ChevronDown, AlertCircle, LoaderCircle } from "lucide-react";
import { type Market, type Value, num } from "./data";

const flags = import.meta.glob(
  "../node_modules/flag-icons/flags/4x3/{us,gb,cn,jp,de,fr,br,in,mx,au,nl,kr,ca}.svg",
  { query: "?url", import: "default", eager: true },
) as Record<string, string>;
export function Flag({ code }: { code: string }) {
  return (
    <img
      className="flag"
      alt=""
      src={flags["../node_modules/flag-icons/flags/4x3/" + code + ".svg"]}
    />
  );
}
export function State({
  error,
  retry,
}: {
  error?: string;
  retry?: () => void;
}) {
  return (
    <div className="panel status" role="status">
      {error ? (
        <>
          <AlertCircle />
          {error}
          {retry && (
            <button className="btn" onClick={retry}>
              Retry
            </button>
          )}
        </>
      ) : (
        <>
          <LoaderCircle className="animate-spin" />
          Loading indicators…
        </>
      )}
    </div>
  );
}
export function Score({ value }: { value: Value }) {
  if (value == null) return "—";
  return (
    <span
      className={
        "score " + (value >= 50 ? "high" : value >= 30 ? "mid" : "low")
      }
    >
      <i />
      {num(value)}
    </span>
  );
}
export function Picker({
  label,
  value,
  options,
  onChange,
  icon,
}: {
  label: string;
  value: string;
  options: string[][];
  onChange: (s: string) => void;
  icon?: ReactNode;
}) {
  return (
    <label className="picker">
      {icon}
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {options.map(([key, text]) => (
          <option key={key} value={key}>
            {text}
          </option>
        ))}
      </select>
      <ChevronDown size={15} />
    </label>
  );
}
export function MarketPicker({
  market,
  markets,
  onChange,
}: {
  market: Market;
  markets: Market[];
  onChange: (s: string) => void;
}) {
  return (
    <Picker
      label="Select market"
      icon={<Flag code={market.flag} />}
      value={market.code}
      options={markets.map((m) => [m.code, m.name])}
      onChange={onChange}
    />
  );
}
export function Heading({
  title,
  sub,
  children,
}: {
  title: string;
  sub: string;
  children?: ReactNode;
}) {
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
      <div className="actions">{children}</div>
    </div>
  );
}
