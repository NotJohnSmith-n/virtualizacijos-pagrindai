"""Sugeneruoja ER diagramą tiesiai iš SQLAlchemy modelių (Scraper/Database_creation.py),
kad diagrama visada atitiktų kodą.

    python Database/tools/generate_er_diagram.py

Sukuria Database/Database_Logical_diagram.dot, o jei įdiegtas Graphviz (dot),
ir Database/Database_Logical_diagram.png.
"""
import os
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects import postgresql

DATABASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DATABASE_DIR / "Scraper"))
# Prisijungimas nereikalingas: tik nuskaitoma schema
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://user:pass@localhost/db")
from Database_creation import Base  # noqa: E402

BG, FG, BORDER = "#141414", "#e8e8e8", "#e8e8e8"
PK_COLOR, FK_COLOR, UQ_COLOR, NOTE_COLOR = "#f5d90a", "#7fb2ff", "#a89cff", "#9a9a9a"
FONT = "Helvetica"

TYPE_NAMES = {"TIMESTAMP WITH TIME ZONE": "TIMESTAMPTZ", "BOOLEAN": "BOOL", "INTEGER": "INT"}


def type_name(column):
    name = column.type.compile(dialect=postgresql.dialect())
    return TYPE_NAMES.get(name, name)


def unique_groups(table):
    """Vieno stulpelio UNIQUE ir sudėtiniai UNIQUE (UQ1, UQ2 ...)."""
    single, composite = set(), []
    for column in table.columns:
        if column.unique:
            single.add(column.name)
    for constraint in table.constraints:
        if isinstance(constraint, UniqueConstraint):
            names = [c.name for c in constraint.columns]
            if len(names) == 1:
                single.add(names[0])
            else:
                composite.append((constraint.name, names))
    return single, composite


def table_label(table):
    single, composite = unique_groups(table)
    pk_columns = [c.name for c in table.primary_key.columns]
    rows = [
        f'<TR><TD COLSPAN="2" BGCOLOR="#2a2a2a" BORDER="1" SIDES="B"><B>{escape(table.name)}</B></TD></TR>'
    ]
    for column in table.columns:
        badges = []
        if column.primary_key:
            badges.append(f'<FONT COLOR="{PK_COLOR}">PK</FONT>')
        if column.foreign_keys:
            badges.append(f'<FONT COLOR="{FK_COLOR}">FK</FONT>')
        if column.name in single:
            badges.append(f'<FONT COLOR="{UQ_COLOR}">UQ</FONT>')
        for index, (_, names) in enumerate(composite, start=1):
            if column.name in names:
                badges.append(f'<FONT COLOR="{UQ_COLOR}">UQ{index}</FONT>')
        null = "" if column.nullable else f' <FONT COLOR="{NOTE_COLOR}">NOT NULL</FONT>'
        rows.append(
            f'<TR><TD ALIGN="LEFT" PORT="{column.name}_w">{escape(column.name)} '
            f'<FONT COLOR="{NOTE_COLOR}">{escape(type_name(column))}</FONT>{null}</TD>'
            f'<TD ALIGN="RIGHT" PORT="{column.name}_e">{" ".join(badges)}</TD></TR>'
        )
    notes = []
    if len(pk_columns) > 1:
        notes.append(f'<FONT COLOR="{PK_COLOR}">PK</FONT> ({", ".join(pk_columns)})')
    for index, (name, names) in enumerate(composite, start=1):
        notes.append(f'<FONT COLOR="{UQ_COLOR}">UQ{index}</FONT> ({", ".join(names)})')
    if notes:
        rows.append(
            '<TR><TD COLSPAN="2" ALIGN="LEFT" BORDER="1" SIDES="T">'
            + '<BR ALIGN="LEFT"/>'.join(notes) + '<BR ALIGN="LEFT"/></TD></TR>'
        )
    return (
        f'<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="5" COLOR="{BORDER}">'
        + "".join(rows) + "</TABLE>>"
    )


def build_dot():
    lines = [
        "digraph ER {",
        f'  graph [rankdir=LR, bgcolor="{BG}", pad=0.4, nodesep=0.5, ranksep=1.6, splines=spline, '
        f'fontname="{FONT}", fontcolor="{FG}", labelloc=t, fontsize=20, '
        f'label="Manga DB – loginė schema (sugeneruota iš Database_creation.py)\\n\\n"];',
        f'  node [shape=plaintext, fontname="{FONT}", fontsize=11, fontcolor="{FG}"];',
        f'  edge [color="{FG}", penwidth=1.1, dir=both, arrowtail=crowodot, arrowhead=teetee, arrowsize=0.9];',
    ]
    for table in Base.metadata.sorted_tables:
        lines.append(f'  "{table.name}" [label={table_label(table)}];')
    for table in Base.metadata.sorted_tables:
        for fk in table.foreign_keys:
            parent = fk.column
            lines.append(
                f'  "{table.name}":"{fk.parent.name}_e":e -> "{parent.table.name}":"{parent.name}_w":w;'
            )
    legend = (
        f'<<TABLE BORDER="0" CELLPADDING="3"><TR><TD ALIGN="LEFT"><B>Žymėjimai</B></TD></TR>'
        f'<TR><TD ALIGN="LEFT"><FONT COLOR="{PK_COLOR}">PK</FONT> pirminis raktas, '
        f'<FONT COLOR="{FK_COLOR}">FK</FONT> išorinis raktas</TD></TR>'
        f'<TR><TD ALIGN="LEFT"><FONT COLOR="{UQ_COLOR}">UQ</FONT> unikalus stulpelis, '
        f'<FONT COLOR="{UQ_COLOR}">UQ1</FONT> sudėtinis UNIQUE (stulpeliai nurodyti lentelės apačioje)</TD></TR>'
        f'<TR><TD ALIGN="LEFT">ryšys: daug (0..N) ──┤ vienas</TD></TR></TABLE>>'
    )
    lines.append(f'  legend [label={legend}];')
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    dot_path = DATABASE_DIR / "Database_Logical_diagram.dot"
    png_path = DATABASE_DIR / "Database_Logical_diagram.png"
    dot_path.write_text(build_dot(), encoding="utf-8")
    print(f"Saved {dot_path}")
    if shutil.which("dot"):
        subprocess.run(["dot", "-Tpng", "-Gdpi=110", str(dot_path), "-o", str(png_path)], check=True)
        print(f"Saved {png_path}")
    else:
        print("Graphviz (dot) not found: PNG not rendered.")


if __name__ == "__main__":
    main()
