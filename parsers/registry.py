from parsers.base import BaseSiteParser
from parsers.djinni import DjinniParser
from parsers.dou import DouParser
from parsers.hhru import HhUaParser
from parsers.linkedin import LinkedInParser
from parsers.robota import RobotaUaParser
from parsers.workua import WorkUaParser

SITE_ALIASES = {
    "djinni": "djinni",
    "dou": "dou",
    "work.ua": "workua",
    "workua": "workua",
    "hh.ua": "hh",
    "hh": "hh",
    "robota.ua": "robota",
    "robota": "robota",
    "linkedin": "linkedin",
    "indeed": "indeed",
    "glassdoor": "glassdoor",
}

SITE_LABELS = {
    "djinni": "Djinni",
    "dou": "DOU",
    "workua": "Work.ua",
    "hh": "HH.ua",
    "robota": "Robota.ua",
    "linkedin": "LinkedIn",
    "indeed": "Indeed",
    "glassdoor": "Glassdoor",
}

ALL_SITES = ["djinni", "dou", "workua", "hh", "robota", "linkedin", "indeed", "glassdoor"]


def build_parser(site: str, *, query: str = "python") -> BaseSiteParser | None:
    key = SITE_ALIASES.get(site.lower(), site.lower())
    if key == "djinni":
        return DjinniParser(keywords=query)
    if key == "dou":
        return DouParser(search=query)
    if key == "workua":
        return WorkUaParser(query=query)
    if key == "hh":
        return HhUaParser(query=f"{query} developer")
    if key == "robota":
        return RobotaUaParser()
    if key == "linkedin":
        return LinkedInParser()
    return None
