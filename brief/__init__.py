"""Microbial Protein Brief: plain-language, sourced reports on microbial proteins.

How the pieces fit together (read this first):

    sources/     -> one file per database. Each one fetches data and turns it into Facts.
    facts.py     -> what a Fact is: one statement + where it came from + how much to trust it + date.
    collect.py   -> runs every source for one protein and gathers all the Facts in one place.
    big_picture/ -> curator-checked "organism / why society cares / what we detect" notes.
    report.py    -> lays the Facts out as a report with fixed templates (no AI).
    education.py -> plain-language teaching text about each database and section.
    library.py   -> the Featured Microbial Protein Library and its saved reports.

The data engine (sources/ + collect.py) does not depend on the web page, so it can be
reused later, for example as an MCP server for people's own AI assistants.
"""
