"""Run every database for one protein and gather all the Facts in one FactSheet.

The order matters a little: UniProt goes first because it gives us the IDs the other
databases need, and InterPro goes before AlphaFold so AlphaFold can say which domain an
uncertain stretch sits in.

If one database is down, we record a gap and carry on: a brief with one honest gap is
more useful than no brief at all.
"""

from brief import big_picture
from brief.facts import FactSheet
from brief.http import SourceError
from brief.sources import alphafold, interpro, pdb, string_db, uniprot


def build_factsheet(accession: str, progress=lambda message: None) -> FactSheet:
    sheet = FactSheet(accession=accession)

    progress("Reading UniProt...")
    entry = uniprot.fetch_entry(accession)
    if not entry:
        raise ValueError(f"UniProt has no entry called {accession}.")
    uniprot.collect(sheet, entry)
    info = sheet.extras["uniprot"]

    steps = [
        ("Checking hand-checked big-picture notes...", "big_picture",
         lambda: big_picture.collect(sheet, accession, info["gene"])),
        ("Reading InterPro (domains)...", "domains", lambda: interpro.collect(sheet, accession)),
        ("Reading PDB (measured structures)...", "structure", lambda: pdb.collect(sheet, info["pdb_ids"])),
        ("Reading AlphaFold (predicted structure)...", "prediction", lambda: alphafold.collect(sheet, accession)),
        ("Reading STRING (partners)...", "partners",
         lambda: string_db.collect(sheet, accession, info["taxon_id"], info["string_ids"])),
    ]
    for message, section, step in steps:
        progress(message)
        try:
            step()
        except SourceError as error:
            sheet.add_gap(section, message.split()[1], f"The database could not be reached right now ({error}).")
    return sheet
