from pathlib import Path
from bibliography import group_publications, keyword_set, publication_starts

bib_dir = Path("bib")
template_file = Path("templates/template.html")
output_file = Path("publications.html")

# --- ジャーナル名の正式名称マッピング ---
journal_name_map = {
    "Phys. Rev. D": "Physical Review D",
    "Class. Quant. Grav.": "Classical and Quantum Gravity",
    "Astrophys. J.": "The Astrophysical Journal",
    "Rev. Sci. Instrum.": "Review of Scientific Instruments",
    "PTEP": "Progress of Theoretical and Experimental Physics",
    "Astropart. Phys.": "Astroparticle Physics",
    "Phys. Rev. Lett.": "Physical Review Letters",
    "Gen. Rel. Grav.": "General Relativity and Gravitation",
    "Astron. Astrophys.": "Astronomy & Astrophysics",
    "Phys. Rev. X": "Physical Review X",
    "Living Rev. Rel.": "Living Reviews in Relativity",
    "Nature Astron.": "Nature Astronomy",
    "Astrophys. J. Lett.": "The Astrophysical Journal Letters",
    "Astrophys. J. Suppl.": "The Astrophysical Journal Supplement Series",
    "Mon. Not. Roy. Astron. Soc.": "Monthly Notices of the Royal Astronomical Society"
}


# --- 著者表記を整形 ---
def format_authors(authors_raw):
    authors = [
        a.strip()
        for a in authors_raw.replace("\n", " ").split(" and ")
        if a.strip()
    ]

    formatted = []

    for a in authors:
        if a in ("Takeda, Hiroki", "Hiroki Takeda"):
            formatted.append("<u>Hiroki Takeda</u>")
        else:
            # "Last, First" → "First Last"
            if "," in a:
                parts = [p.strip() for p in a.split(",")]
                if len(parts) == 2:
                    a = f"{parts[1]} {parts[0]}"

            formatted.append(a)

    return ", ".join(formatted)


# --- エントリのフォーマット ---
def format_entry_html(entry):

    # --- 著者名の処理 ---
    if "collaboration" in keyword_set(entry):
        collab = entry.get("collaboration", "Collaboration")
        authors = f"{collab} Collaboration (including <u>Hiroki Takeda</u>)"
    else:
        authors = format_authors(entry.get("author", ""))

    # --- その他の共通項目 ---
    entry_type = entry.get("ENTRYTYPE", "")
    title = entry.get("title", "").strip("{}")
    year = entry.get("year", "")

    doi = entry.get("doi", "")
    doi_link = (
        f'<a href="https://doi.org/{doi}">[{doi}]</a>'
        if doi else ""
    )

    arxiv = entry.get("eprint", "")
    arxiv_link = (
        f'<a href="https://arxiv.org/abs/{arxiv}">[arXiv:{arxiv}]</a>'
        if arxiv else ""
    )

    # --- Book ---
    if entry_type == "book":
        publisher = entry.get("publisher", "")
        date = entry.get("date", year)
        pages = entry.get("pages", "")
        url = entry.get("url", "")

        pages_text = f", {pages} pages" if pages else ""
        link = f'<br><a href="{url}">[Link]</a>' if url else ""

        return (
            f"<li>{authors},<br>"
            f"<i>{title}</i>,<br>"
            f"{publisher}, {date}{pages_text}.{link}</li>"
        )

    # --- Book contribution ---
    if entry_type == "incollection":
        booktitle = entry.get("booktitle", "")
        editor = entry.get("editor", "")
        publisher = entry.get("publisher", "")
        date = entry.get("date", year)
        pages = entry.get("pages", "").replace("--", "–")
        url = entry.get("url", "")

        editor_text = f", edited by {editor}" if editor else ""
        pages_text = f", pp. {pages}" if pages else ""
        link = f'<br><a href="{url}">[Link]</a>' if url else ""

        return (
            f"<li>{authors},<br>"
            f"“{title}”,<br>"
            f"<i>{booktitle}</i>{editor_text},<br>"
            f"{publisher}, {date}{pages_text}.{link}</li>"
        )

    # --- Published article ---
    if "journal" in entry:
        journal = journal_name_map.get(
            entry.get("journal", ""),
            entry.get("journal", "")
        )
        volume = entry.get("volume", "")
        pages = entry.get("pages", "")

        return (
            f"<li>{authors},<br>"
            f"<i>{title}</i>,<br>"
            f"{journal}, {volume}, {pages} ({year}).<br>"
            f"{arxiv_link} {doi_link}</li>"
        )

    # --- arXiv only ---
    return (
        f"<li>{authors},<br>"
        f"<i>{title}</i>,<br>"
        f"arXiv:{arxiv}.<br>"
        f"{arxiv_link}</li>"
    )


# --- セクション生成 ---
def generate_section_html(title, entries, start, heading=2):
    if not entries:
        return ""
    items = "\n".join(format_entry_html(entry) for entry in entries)
    return f"<h{heading}>{title}</h{heading}>\n<ol start=\"{start}\">\n{items}\n</ol>\n"


books, papers = group_publications(bib_dir)
numbers = publication_starts(books, papers)
book_titles = {"book": "Authored Books", "book_contribution": "Book Contributions"}
author_titles = {
    "first_author": "First-author Papers",
    "coauthor": "Co-authored Papers",
    "collaboration": "Collaboration Papers",
}
review_titles = {
    "peer_reviewed": "Peer-reviewed Papers (including accepted papers)",
    "preprint": "Preprints",
}

body_html = '<h1 id="publications">Publications</h1>\n'
if any(books.values()):
    body_html += "<h2>Books</h2>\n"
    for kind, entries in books.items():
        body_html += generate_section_html(book_titles[kind], entries, numbers[kind], heading=3)

if any(entries for statuses in papers.values() for entries in statuses.values()):
    body_html += """<h2>Papers</h2>
    See also:
        <a href="https://arxiv.org/search/?query=%22Hiroki+Takeda%22&searchtype=author&abstracts=show&order=-announced_date_first&size=50">arXiv</a>,
        <a href="https://scholar.google.com/citations?user=Cq6rALgAAAAJ&hl=ja&oi=ao">Google Scholar</a>, and
        <a href="https://inspirehep.net/authors/1684306">INSPIRE</a>.
"""
    for role, statuses in papers.items():
        if not any(statuses.values()):
            continue
        body_html += f"<h3>{author_titles[role]}</h3>\n"
        for status, entries in statuses.items():
            body_html += generate_section_html(
                review_titles[status], entries, numbers[role, status], heading=4,
            )

# --- テンプレート読み込みと結合 ---
with open(template_file, encoding="utf-8") as tf:
    template = tf.read()

html = (
    template
    .replace("$title$", "Publications")
    .replace("$body$", body_html)
)


# --- 出力ファイル書き込み ---
with open(output_file, "w", encoding="utf-8") as out:
    out.write(html)

print("HTMLファイルが生成されました。")