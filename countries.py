"""Spot which countries a piece of text is about."""

import re

# Words that identify a country in a question, a page's file name or a chunk's title.
COUNTRIES = {
    "Australia": r"australian?",
    "Austria": r"austrian?",
    "Belgium": r"belgium|belgian",
    "Brazil": r"brazil(ian)?",
    "Canada": r"canada|canadian",
    "Denmark": r"denmark|danish",
    "France": r"france|french",
    "Germany": r"germany|german",
    "Hungary": r"hungary|hungarian",
    "Ireland": r"ireland|irish",
    "Italy": r"italy|italian",
    "Japan": r"japan(ese)?",
    "Kenya": r"kenyan?",
    "Korea": r"korean?",
    "Luxembourg": r"luxembourg",
    "Mexico": r"mexico|mexican",
    "Netherlands": r"netherlands|dutch|holland",
    "New Zealand": r"new[ -]zealand",
    "Philippines": r"philippines|filipino",
    "Poland": r"poland|polish",
    "Singapore": r"singapore",
    "South Africa": r"south african?",
    "Sweden": r"sweden|swedish",
    "Switzerland": r"switzerland|swiss",
    "UAE": r"uae|united arab emirates|dubai",
    "UK": r"uk|united kingdom|britain|british|england",
    "US": r"(?-i:US|U\.S\.|USA)|united states|america|benefits-us|:us:",  # not the word "us"
}


def countries_in(text):
    return {name for name, words in COUNTRIES.items() if re.search(rf"(?<!\w)({words})(?!\w)", text, re.I)}
