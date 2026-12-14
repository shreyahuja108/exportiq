"""Template-based synthesis using only explicitly supplied evidence."""


def report(p):
    dates = p["dates"]
    evidence = []
    missing = []

    def cite(metric, label, unit, source, period):
        value = p.get(metric)
        if value is None or not period:
            missing.append(label)
            return None
        evidence.append(dict(label=label, value=value, unit=unit, source=source, period=period))
        return f"{value:,.2f}{unit} [{len(evidence)}]"

    amount = cite("exports", "Canadian exports", "M CAD", "Statistics Canada", dates.get("trade"))
    change = cite("yoy", "Export growth", "% YoY", "Statistics Canada", dates.get("trade"))
    growth = cite("growth", "GDP growth", "%", "World Bank", dates.get("growth"))
    prices = cite("inflation", "Inflation", "%", "World Bank", dates.get("inflation"))
    fx = cite("volatility", "Annualized FX volatility", "%", "Bank of Canada", dates.get("fx"))
    overview = (
        f"Canada shipped {amount} in merchandise to {p['name']}."
        if amount
        else "Monthly export value is unavailable."
    )
    if change:
        overview += f" The change from the same month a year earlier was {change}."
    opportunity = (
        f"Real GDP growth was {growth}. " if growth else "No GDP growth observation is available. "
    )
    if growth and change:
        opportunity += (
            "Both output and Canadian shipments grew. Check whether demand in your product category followed the same pattern."
            if min(p["growth"], p["yoy"]) > 0
            else "The indicators do not both show expansion. Check sector demand before extrapolating from national figures."
        )
    else:
        opportunity += "There is insufficient evidence to compare output and export momentum."
    risks = []
    if prices:
        risks.append(
            f"Consumer price inflation was {prices}. Review input costs and pricing assumptions."
        )
    if fx:
        risks.append(
            f"Annualized volatility for {p['currency']} in CAD was {fx} over 60 returns. Invoice currency can affect CAD receipts."
        )
    limitations = "Periods differ by source. Monthly merchandise flows exclude services. These indicators cannot establish buyer creditworthiness or predict losses."
    if missing:
        limitations += " Missing evidence includes " + ", ".join(missing) + "."
    return dict(
        name=p["name"],
        sections={
            "Market overview": overview,
            "Opportunity signals": opportunity,
            "Risk factors": " ".join(risks) or "Insufficient inflation and currency evidence.",
            "Limitations": limitations,
        },
        evidence=evidence,
    )
