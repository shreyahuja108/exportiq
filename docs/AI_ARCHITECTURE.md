# Evidence-grounded market analyst

The original GET reports remain deterministic and printable. POST /api/analyst is a separate topic-based evidence service. It works offline without a key, embeddings, chat history or model training.

```json
{"codes":["JPN","USA"],"question":"Compare export growth and FX volatility"}
```

Provide one to four distinct supported codes. Explicit country references must agree with the selectors. The English question identifies topics using an allowlist of patterns. Supported subjects include trade levels and growth, GDP, prices, population, currency quotes and volatility, trade forecasts and historical flags. Forecasts require a flow or the word trade for both flows. Without a requested duration the horizon is six months. One year maps to twelve months. Use explicit 3, 6 or 12 month horizons. The engine does not infer arbitrary dates, parse complex comparisons, identify causes or execute code. A comparison lists each market's facts with its own periods.

The optional scenario field uses a validated currency case or portfolio from [the simulators](SYSTEM_DESIGN.md). The server recomputes the result. Unknown topics, absent series and missing scenarios generate limitations. Unsupported fields are rejected. The UI passes example inputs through React state and a JSON request body. No scenario is written to disk by the application.

## Optional provider boundary

1. A trusted adapter converts selected observations and derived metrics to facts with an ID such as E1, market, source, period and controlled text. The default response explicitly identifies deterministic wording.
2. A private client may request ranking with the X-Analyst-Token header. Supply a separate random ANALYST_ACCESS_TOKEN of at least 32 characters, ANALYST_URL pointing at a trusted HTTPS chat-completions-compatible endpoint, ANALYST_MODEL and ANALYST_KEY. They must all be present. Use private runtime secrets. No browser token is embedded. The Compose proxy removes the header and the API defaults to local execution. PUBLIC_DEMO blocks the entire route.
3. The Provider protocol accepts topic identifiers and public facts. No raw question, confidential scenario or database access reaches the provider. Scenario requests and fewer than two facts bypass ranking. The HTTP adapter uses a five-second per-operation timeout with no redirects. Credentials or service charges require separate arrangements. A ChatGPT subscription supplies no assumed credits.
4. Only JSON with one ids array is accepted. Require a permutation of the known IDs with no extras, duplicates or generated text. The server renders the original facts. The LLM can affect ordering only. This greatly restricts unsupported claims but offers less flexibility than narrative generation. It cannot repair erroneous underlying data.
5. Transport errors and invalid responses revert to local order with a visible note. The keyword filter is a convenience. The meaningful injection boundary is the fixed topic vocabulary, lack of tools and strict output contract. Human review remains necessary for interpretation.

Mock tests cover accepted ranking, timeout, malformed JSON, unknown or duplicate IDs, extra claims, absent credentials, prompt manipulation, unsupported horizons and missing evidence. No live provider was exercised. AI coding assistance was used in implementation and test design. It is independent of runtime provider availability.

## V3 claim boundary

[Intent resolution](../backend/intent.py) checks named markets, unconsumed words, explicit periods, targets and flows before retrieval. Historical date questions abstain. Use dated reports or the explorer instead. The grammar is deliberately narrow and can reject reasonable paraphrases. An apparently supported sentence can still be misunderstood. Test new examples before widening the vocabulary.

[Claims](../backend/claims.py) are rebuilt from the requested target and resolved dataset. The verifier compares the full result, including units, direction, reference period, vintage, method, evidence IDs and model context. Missing denominators withhold growth. A rejected item logs a bounded reason and leaves other validated facts available. [Report validation](../backend/schemas.py) repeats calculation from serialized inputs and regenerates exact template text to catch false prose with genuine citation numbers. Trust requires the original dataset and request context. A self-consistent document by itself is not authenticated. Shared calculation bugs can affect both derivations.

The provider receives copies of public facts only when ranking is authorized. Its response must be an exact permutation. It cannot change original facts by mutating the copies. Experimental trade claims include the last forecast lead, origin, model, error band, test MAE, realized coverage and sample size. Quarterly and semiannual paths overlap. A 12-month path has one test origin. V2 selection reuses calibration observations. Historical coverage can fall well below the 90% target.

Run `python -m pytest -q tests/test_semantics.py tests/test_analyst.py` for the synthetic corpus and mocked ranking boundary. The [handover](../HANDOVER_V3.md) gives the denominators. Passing fixtures measure only those cases.
