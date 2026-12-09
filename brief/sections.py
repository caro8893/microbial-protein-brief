"""The parts of a brief, in the order a reader sees them.

Big picture comes first on purpose: before the details of one protein, a reader
should know what organism this is, why society cares, and what labs look for.
"""

SECTIONS = [
    # (key used in the code, heading shown to readers, what the section answers)
    ("organism", "The organism", "What is this microbe, and where does it live and cause trouble?"),
    ("society", "Why it matters to society", "Who is affected, and how serious is it?"),
    ("detect", "What labs look for", "Which gene or protein do tests detect, and why?"),
    ("identity", "Which protein this is", "Name, gene, organism, and how trustworthy the entry is."),
    ("function", "What it does", "The protein's job, in plain words."),
    ("location", "Where it sits in the cell", "Membrane, cytoplasm, outside the cell..."),
    ("domains", "Its working parts (domains)", "The building blocks and what each one does."),
    ("structure", "Experimentally determined 3D structures", "Shapes solved in a lab, and what was bound to them."),
    ("prediction", "AI-predicted shape (AlphaFold)", "How confident the AI is, and where it is unsure."),
    ("partners", "Proteins it works with (STRING)", "Known or predicted partner proteins."),
]

SECTION_KEYS = [key for key, _, _ in SECTIONS]
HEADINGS = {key: heading for key, heading, _ in SECTIONS}
