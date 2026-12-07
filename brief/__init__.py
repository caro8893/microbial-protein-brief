"""Microbial protein brief: plain-language, fact-checked summaries of microbial proteins.

How the pieces fit together (read this first):

    sources/   -> one file per database. Each one fetches data and turns it into Facts.
    facts.py   -> what a Fact is: one statement + where it came from + how much to trust it.
    collect.py -> runs every source for one protein and gathers all the Facts in one place.
    big_picture/ -> hand-checked "organism / why society cares / what we detect" notes.
"""
