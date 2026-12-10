from pathlib import Path
import bibtexparser
from bibtexparser.bparser import BibTexParser
from bibtexparser.customization import convert_to_unicode
from datetime import datetime

# --- ファイルパスの設定 ---
bib_papers = Path("bib/papers.bib")
bib_books = Path("bib/books_jap.bib")
collab_file = Path("bib/collaboration.bib")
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


# --- ソート用の日付取得 ---
def get_sort_key(entry):
    # 書籍・分担執筆：出版日
    date = entry.get("date", "")
    if date:
        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
            try:
                return datetime.strptime(date, fmt)
            except ValueError:
                pass

    # 論文：arXiv公開年月
    eprint = entry.get("eprint", "")
    if len(eprint) >= 4 and eprint[:4].isdigit():
        year = "20" + eprint[:2]
        month = eprint[2:4]
    else:
        year = entry.get("year", "1900")
        month = entry.get("month", "01")

    try:
        return datetime.strptime(f"{year}-{month}", "%Y-%m")
    except ValueError:
        return datetime.min


# --- BibTeXファイルの読み込み ---
def load_bib(path):
    parser = BibTexParser()
    parser.customization = convert_to_unicode

    with open(path, encoding="utf-8") as f:
        return bibtexparser.load(f, parser=parser)


papers_db = load_bib(bib_papers)
books_db = load_bib(bib_books)
collab_db = load_bib(collab_file)

for entry in collab_db.entries:
    entry["keywords"] = "collaboration"


# --- 業績をカテゴリ別に分類 ---
entries = papers_db.entries + books_db.entries + collab_db.entries

categorized = {
    "book": [],
    "book_contribution": [],
    "short": [],
    "collaboration": []
}

for entry in entries:
    keywords = entry.get("keywords", "")

    for kw in keywords.split(","):
        kw = kw.strip()

        if kw == "book" and entry.get("ENTRYTYPE") == "incollection":
            kw = "book_contribution"

        if kw in categorized:
            categorized[kw].append(entry)

# 各カテゴリ内で新しい順にソート
for kw in categorized:
    categorized[kw].sort(key=get_sort_key, reverse=True)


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
    if entry.get("keywords", "").strip() == "collaboration":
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
def generate_section_html(title, entries, heading_level=2):
    if not entries:
        return ""

    html = f"<h{heading_level}>{title}</h{heading_level}>\n"

    # Papersセクションの直後にだけリンクを挿入
    if title == "Papers":
        html += """
        See also:
        <a href="https://arxiv.org/search/?query=%22Hiroki+Takeda%22&searchtype=author&abstracts=show&order=-announced_date_first&size=50">arXiv</a>,
        <a href="https://scholar.google.com/citations?user=Cq6rALgAAAAJ&hl=ja&oi=ao">Google Scholar</a>, and
        <a href="https://inspirehep.net/authors/1684306">INSPIRE</a>.
        """

    html += "<ul>\n"

    for entry in entries:
        html += format_entry_html(entry) + "\n"

    html += "</ul>\n"

    return html


# --- HTMLボディ構築 ---
body_html = '<h1 id="publications">Publications</h1>\n'

# Books
if categorized["book"] or categorized["book_contribution"]:
    body_html += "<h2>Books</h2>\n"

    body_html += generate_section_html(
        "Authored Books",
        categorized["book"],
        heading_level=3
    )

    body_html += generate_section_html(
        "Book Contributions",
        categorized["book_contribution"],
        heading_level=3
    )

# Papers
body_html += generate_section_html(
    "Papers",
    categorized["short"]
)

# Collaboration Papers
body_html += generate_section_html(
    "Collaboration Papers",
    categorized["collaboration"]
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