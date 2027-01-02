"""Market-specific public job-search links that never fetch job-board pages."""
from urllib.parse import quote_plus


MARKETS = {
    "global": ("Global", [
        ("LinkedIn Jobs", "linkedin.com/jobs"),
        ("Indeed", "indeed.com"),
    ]),
    "north_america": ("United States and Canada", [
        ("LinkedIn Jobs", "linkedin.com/jobs"),
        ("Indeed", "indeed.com"),
        ("Wellfound", "wellfound.com/jobs"),
        ("Dice", "dice.com"),
    ]),
    "uk_ireland": ("United Kingdom and Ireland", [
        ("LinkedIn Jobs", "linkedin.com/jobs"),
        ("Indeed UK", "uk.indeed.com"),
        ("Reed", "reed.co.uk/jobs"),
    ]),
    "europe": ("Europe", [
        ("LinkedIn Jobs", "linkedin.com/jobs"),
        ("StepStone", "stepstone.com"),
        ("Welcome to the Jungle", "welcometothejungle.com"),
    ]),
    "india": ("India", [
        ("LinkedIn Jobs", "linkedin.com/jobs"),
        ("Naukri", "naukri.com"),
        ("Foundit", "foundit.in"),
        ("Instahyre", "instahyre.com"),
    ]),
    "australia_nz": ("Australia and New Zealand", [
        ("LinkedIn Jobs", "linkedin.com/jobs"),
        ("SEEK", "seek.com.au"),
        ("Indeed Australia", "au.indeed.com"),
        ("Jora", "jora.com"),
    ]),
    "singapore": ("Singapore", [
        ("LinkedIn Jobs", "linkedin.com/jobs"),
        ("JobStreet", "sg.jobstreet.com"),
        ("MyCareersFuture", "mycareersfuture.gov.sg"),
    ]),
    "other": ("Other market", [
        ("LinkedIn Jobs", "linkedin.com/jobs"),
        ("Indeed", "indeed.com"),
    ]),
}


def market_options():
    return [{"id": key, "label": value[0]} for key, value in MARKETS.items()]


def search_links(market: str, title: str = "", location: str = "", company: str = ""):
    if market not in MARKETS:
        raise ValueError("Choose a supported market.")
    label, boards = MARKETS[market]
    role_query = " ".join(part.strip() for part in (title, location) if part.strip())
    company_query = " ".join(part.strip() for part in (company, title, location) if part.strip())
    sources = []
    market_query = " ".join(part for part in (label, role_query) if part)
    if company_query:
        query = " ".join(part for part in (f'\"{company}\"', "careers jobs", title, location, label) if part.strip())
    else:
        query = f"company career sites jobs {market_query}".strip()
    sources.append({
        "name": "Company career sites",
        "url": f"https://www.google.com/search?q={quote_plus(query)}",
        "method": "Search link",
        "automatic_import": False,
    })
    for name, domain in boards:
        query = " ".join(part for part in (f"site:{domain}", role_query) if part)
        sources.append({
            "name": name,
            "url": f"https://www.google.com/search?q={quote_plus(query)}",
            "method": "Search link",
            "automatic_import": False,
        })
    return {"market": market, "market_label": label, "sources": sources}
