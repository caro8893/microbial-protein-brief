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

    steps = [  # (what we tell the reader, which section, database name, the work itself)
        ("Checking public-health context notes...", "organism", "Public-health context notes",
         lambda: big_picture.collect(sheet, accession, info["gene"])),
        ("Reading InterPro (domains)...", "domains", "InterPro", lambda: interpro.collect(sheet, accession)),
        ("Reading PDB (measured structures)...", "structure", "RCSB PDB", lambda: pdb.collect(sheet, info["pdb_ids"])),
        ("Reading AlphaFold (predicted structure)...", "prediction", "AlphaFold DB",
         lambda: alphafold.collect(sheet, accession)),
        ("Reading STRING (partners)...", "partners", "STRING",
         lambda: string_db.collect(sheet, accession, info["taxon_id"], info["string_ids"])),
    ]
    for message, section, source, step in steps:
        progress(message)
        try:
            step()
        except SourceError as error:
            sheet.add_gap(section, source, f"This database could not be reached right now ({error}). "
                          "Try again later; the rest of the report is unaffected.")
        except Exception as error:  # a surprise in the data: never crash the whole report
            sheet.add_gap(section, source, "This database sent data in a form our tool does not "
                          f"understand yet ({type(error).__name__}), so this part was skipped.")
    return sheet
