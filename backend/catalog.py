from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKETS = {
    "USA": ("United States", "USD", "us"),
    "CHN": ("China", "CNY", "cn"),
    "GBR": ("United Kingdom", "GBP", "gb"),
    "JPN": ("Japan", "JPY", "jp"),
    "MEX": ("Mexico", "MXN", "mx"),
    "DEU": ("Germany", "EUR", "de"),
    "KOR": ("South Korea", "KRW", "kr"),
    "IND": ("India", "INR", "in"),
    "FRA": ("France", "EUR", "fr"),
    "BRA": ("Brazil", "BRL", "br"),
    "AUS": ("Australia", "AUD", "au"),
    "NLD": ("Netherlands", "EUR", "nl"),
}
WORLD_BANK = {
    "growth": "NY.GDP.MKTP.KD.ZG",
    "inflation": "FP.CPI.TOTL.ZG",
    "gdp": "NY.GDP.MKTP.CD",
    "population": "SP.POP.TOTL",
}
SOURCES = {
    "Statistics Canada": "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1210001101",
    "World Bank": "https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG",
    "Bank of Canada": "https://www.bankofcanada.ca/rates/exchange/daily-exchange-rates/",
}
TRADE = ("exports", "imports")
METRICS = (*TRADE, *WORLD_BANK, "fx")


def source_for(metric):
    if metric in TRADE:
        return "Statistics Canada"
    return "Bank of Canada" if metric == "fx" else "World Bank"
