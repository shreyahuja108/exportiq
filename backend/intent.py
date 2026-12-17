"""Conservative English grammar. Unconsumed words fail closed, including unknown geographies."""

import re
from dataclasses import dataclass

from backend.catalog import MARKETS


@dataclass(frozen=True)
class Intent:
    targets: tuple[str, ...]
    horizon: int = 6
    flows: tuple[str, ...] = ()


def resolve(question, codes):
    text = question.lower().replace("’", "'").replace("'s", "")
    for alias, name in {"u.s.": "usa", "u.k.": "gbr"}.items():
        text = text.replace(alias, name)
    named = set()
    aliases = {
        "USA": ["us", "america", "american"],
        "GBR": ["uk", "britain", "british"],
        "JPN": ["japanese"],
        "CHN": ["chinese"],
        "KOR": ["korea"],
        "DEU": ["german"],
        "FRA": ["french"],
        "IND": ["indian"],
    }
    for code, (name, _, _) in MARKETS.items():
        for word in [name.lower(), code.lower(), *aliases.get(code, [])]:
            text, n = re.subn(r"\b" + word + r"\b", " ", text)
            if n:
                named.add(code)
    if named and named != set(codes):
        raise ValueError(
            "Market references conflict with the selection. Select exactly the requested markets."
        )
    text = re.sub(r"[-,?.!/&]", " ", text)
    text = " ".join(text.split())
    is_forecast = bool(re.search(r"\b(forecast\w*|predict\w*|projection\w*|projected)\b", text))
    periods = re.findall(r"\b(\d+|three|six|twelve|one|a) ?(months?|years?)\b", text)
    h = 6
    if periods:
        number, unit = periods[0]
        h = int(
            {"a": "1", "one": "1", "three": "3", "six": "6", "twelve": "12"}.get(number, number)
        )
        if unit.startswith("year"):
            h *= 12
        if not is_forecast or len(periods) != 1 or h not in (3, 6, 12):
            raise ValueError("Only forecast horizons of 3, 6 or 12 months are supported.")
        text = re.sub(r"\b(\d+|three|six|twelve|one|a) ?(months?|years?)\b", "", text)
    words = set(text.split())
    allowed = """both what what's is are was were the a an for and of to from in with versus vs on by me show give tell please compare comparison between how much many has have did changed change latest current recent available levels level values value market markets selected canadian canada merchandise monthly annual real nominal rates rate year over yoy growth growing trend trends percentage percent population inflation cpi prices consumer price gross domestic product gdp economy economic indicators indicator fx foreign exchange currency quote quotes volatility volatile exports exported export imports imported import shipments shipment trade forecast forecasts forecasting predict predictions prediction projection projections projected anomaly anomalies outlier outliers spike spikes unusual flags flagged explain this scenario scenarios stress hedge hedged portfolio allocation shock overview next outlook""".split()
    if (
        words - set(allowed)
        or words & {"trend", "trends", "was", "were", "did"}
        or ("next" in words and not periods)
        or ("year" in words and "over" not in words)
        or ("outlook" in words and not is_forecast)
    ):
        raise ValueError(
            "Unsupported request or period. Ask for latest observations or a 3, 6 or 12 month trade forecast."
        )

    def has(options):
        return bool(words.intersection(options.split()))

    flows = []
    if has("exports export exported shipment shipments"):
        flows.append("exports")
    if has("imports import imported"):
        flows.append("imports")
    if has("population") and re.search(r"population (growth|change)", text):
        raise ValueError("Population levels only. Population growth is unavailable.")
    if not flows and "trade" in words:
        flows = ["exports", "imports"]
    targets = []
    if has("gdp") or "gross domestic product" in text:
        if "nominal" in words and has("growth change"):
            raise ValueError("Only real GDP growth and nominal GDP levels are available.")
        if "real" in words and "growth" not in words:
            raise ValueError("Only nominal GDP levels and real GDP growth are available.")
        targets += ["growth", "gdp"] if "nominal" not in words else ["gdp"]
    if has("inflation cpi prices price"):
        targets.append("inflation")
    if has("population"):
        targets.append("population")
    if has("volatility volatile currency fx exchange"):
        targets += ["volatility", "fx"]
    if has("economy economic indicator indicators overview"):
        targets += ["growth", "gdp", "inflation", "population"]
    if has("canada canadian") and (targets or not flows):
        raise ValueError(
            "Only Canadian merchandise flows to or from selected partners are supported for Canada."
        )
    if has("annual") and flows:
        raise ValueError("Only monthly trade levels and year-over-year changes are supported.")
    if has("monthly") and targets:
        raise ValueError("Annual economic indicators and daily FX cannot be queried monthly.")
    if has("scenario scenarios stress hedge hedged portfolio allocation shock"):
        if targets or flows or is_forecast:
            raise ValueError("Ask for the scenario separately.")
        return Intent(("scenario",))
    anomaly = has("anomaly anomalies outlier outliers spike spikes unusual flagged flags")
    if is_forecast or anomaly:
        if targets or not flows or has("growth yoy change changed"):
            raise ValueError(
                "Forecasts and anomaly checks support merchandise import or export levels only. Specify a flow."
            )
        return Intent(
            tuple(k for k, yes in [("forecast", is_forecast), ("anomaly", anomaly)] if yes),
            h,
            tuple(flows),
        )
    if has("growth change changed growing yoy") and not flows and "growth" not in targets:
        raise ValueError("Specify GDP growth or year-over-year trade growth.")
    for flow in flows:
        targets.extend([flow, "yoy" if flow == "exports" else "import_yoy"])
    if not targets:
        raise ValueError("Unsupported question. Specify a supported indicator.")
    return Intent(tuple(dict.fromkeys(targets)))
