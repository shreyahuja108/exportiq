"""Descriptive summaries from recorded retrospective tasks and synthetic injections."""

import pandas as pd

from backend.forecast import MODELS

if __name__ == "__main__":
    stats = pd.read_csv("docs/statistics_v3.csv", dtype={"lead": str})
    tasks = stats[stats.lead == "all"]
    test = tasks[tasks.block == "evaluation"]
    selected = test[test.selected]
    keys = ["market", "flow", "horizon", "end"]
    choices = tasks[(tasks.block == "selection") & tasks.model.isin(MODELS[:2])]
    simple = choices.loc[choices.groupby(keys).mae.idxmin()]
    both = test.merge(simple[keys + ["model"]], on=keys + ["model"])
    print("Equal-weight task means by evaluation end")
    for name, table in [
        ("Four candidates", selected),
        ("Naive or smoothing", both),
        *((model, test[test.model == model]) for model in MODELS),
    ]:
        print(name)
        print(
            table.groupby("end")[
                ["mae", "mase", "rmsse", "coverage", "width", "mae_excluding_largest"]
            ]
            .mean()
            .round(3)
            .to_string()
        )
    print("Selection frequencies and losses to naive")
    print(pd.crosstab(selected.end, selected.model).to_string())
    print(selected.groupby("end").worse_than_naive.sum())
    print("Synthetic injections")
    data = pd.read_csv("docs/injections.csv")
    events = data[data.window != "quiet"]
    print(
        events.groupby("detector")
        .agg(
            detected=("delay", "count"),
            mean_delay=("delay", "mean"),
            flagged_months=("alerts", "sum"),
            additional_events=("incremental_event", "sum"),
        )
        .to_string()
    )
    print("Quiet months")
    print(
        data[data.window == "quiet"]
        .groupby("detector")[["eligible", "alerts", "incremental_alerts"]]
        .sum()
        .to_string()
    )
