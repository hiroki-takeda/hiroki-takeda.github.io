# scripts/generate_cv_english.py
from pathlib import Path
import re
import bibtexparser
from bibtexparser.bparser import BibTexParser
from bibtexparser.customization import convert_to_unicode
from datetime import datetime
import subprocess

# ---------- 設定 ----------
template_path = Path("templates/cv_template_eng.tex")
output_path = Path("cv/cv_english/cv.tex")

bib_books = Path("bib/books_eng.bib")
bib_papers = Path("bib/papers.bib")
bib_collab = Path("bib/collaboration.bib")
bib_presentations = Path("bib/presentations.bib")
bib_activities = Path("bib/activities_eng.bib")

# ---------- 月名 ----------
month_map = {
    "1": "January", "01": "January", "jan": "January",
    "2": "February", "02": "February", "feb": "February",
    "3": "March", "03": "March", "mar": "March",
    "4": "April", "04": "April", "apr": "April",
    "5": "May", "05": "May",
    "6": "June", "06": "June", "jun": "June",
    "7": "July", "07": "July", "jul": "July",
    "8": "August", "08": "August", "aug": "August",
    "9": "September", "09": "September", "sep": "September",
    "10": "October", "oct": "October",
    "11": "November", "nov": "November",
    "12": "December", "dec": "December",
}

# ---------- ソート ----------
def get_sort_key(entry):
    # 書籍・分担執筆：出版日を優先
    date = entry.get("date", "").strip()
    if date:
        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
            try:
                return datetime.strptime(date, fmt)
            except ValueError:
                pass

    eprint = entry.get("eprint", "")
    if len(eprint) >= 4 and eprint[:4].isdigit():
        year = "20" + eprint[:2]
        month = eprint[2:4]
    else:
        year = entry.get("year", "1900")
        month_raw = entry.get("month", "01").lower()
        month_name = month_map.get(month_raw)
        month_num_map = {
            "January": "01", "February": "02", "March": "03", "April": "04",
            "May": "05", "June": "06", "July": "07", "August": "08",
            "September": "09", "October": "10", "November": "11", "December": "12",
        }
        month = month_num_map.get(month_name, "01")
    try:
        return datetime.strptime(f"{year}-{month}", "%Y-%m")
    except Exception:
        return datetime.min

# ---------- LaTeX文字列整形 ----------
def sanitize_latex_text(text: str) -> str:
    if not text:
        return ""

    s = text.strip()

    # 改行・空白の正規化
    s = s.replace("\r\n", " ").replace("\n", " ")
    s = s.replace("\u00A0", " ")   # no-break space
    s = s.replace("\u2009", " ")   # thin space
    s = s.replace("\u202F", " ")   # narrow no-break space
    s = re.sub(r"[ \t]+", " ", s)

    # Bib/LaTeX 由来の一部コマンド整理
    s = s.replace(r"\textquoteright{}", "'")
    s = s.replace(r"\textquoteright", "'")

    # Unicode dash を LaTeX 寄りに揃える
    s = s.replace("–", "--")
    s = s.replace("—", "---")

    # 太陽質量表記の正規化
    # 例:
    #   M$_{⊙}$, M $_{⊙}$, M$_⊙$, M $_⊙$
    # を $M_{\odot}$ に統一
    s = re.sub(r"M\s*\$_\{?⊙\}?\$", r"$M_{\\odot}$", s)

    # tabular 内で壊れる & を escape（既に \& のものは保持）
    s = re.sub(r"(?<!\\)&", r"\\&", s)

    return s

def format_authors_latex(raw):
    raw = sanitize_latex_text(raw)
    authors = [a.strip() for a in raw.replace("\n", " ").split(" and ")]
    result = []
    for a in authors:
        if a in ("Takeda, Hiroki", "Hiroki Takeda"):
            result.append(r"\uline{Hiroki Takeda}")
        else:
            if "," in a:
                parts = [p.strip() for p in a.split(",")]
                if len(parts) == 2:
                    a = f"{parts[1]} {parts[0]}"
            result.append(a)
    return ", ".join(result)

def load_bib(path):
    with open(path, encoding="utf-8") as f:
        parser = BibTexParser()
        parser.customization = convert_to_unicode
        return bibtexparser.load(f, parser=parser)

def generate_section(title, entries, formatter, heading="subsection"):
    if not entries:
        return ""
    tex = f"\\{heading}*{{{title}}}\n\\begin{{enumerate}}\n"
    for entry in entries:
        tex += formatter(entry) + "\n"
    tex += "\\end{enumerate}\n"
    return tex

def format_publication(entry):
    title = sanitize_latex_text(entry.get("title", "").strip("{}"))
    year = sanitize_latex_text(entry.get("year", ""))
    doi = sanitize_latex_text(entry.get("doi", ""))
    arxiv = sanitize_latex_text(entry.get("eprint", ""))
    volume = sanitize_latex_text(entry.get("volume", ""))
    pages = sanitize_latex_text(entry.get("pages", ""))
    journal = sanitize_latex_text(entry.get("journal", ""))
    publisher = sanitize_latex_text(entry.get("publisher", ""))
    date = sanitize_latex_text(entry.get("date", ""))
    author = format_authors_latex(entry.get("author", ""))
    entry_type = entry.get("ENTRYTYPE", "")

    if "collaboration" in keyword_set(entry):
        collab = sanitize_latex_text(entry.get("collaboration", "Collaboration"))
        author = f"{collab} Collaboration (including \\uline{{Hiroki Takeda}})"

    if entry_type == "book":
        return f"\\item {author}, “{title}”, {publisher}, {date}, {pages} pages."

    if entry_type == "incollection":
        booktitle = sanitize_latex_text(entry.get("booktitle", ""))
        editor = sanitize_latex_text(entry.get("editor", ""))
        editor_text = f", edited by {editor}" if editor else ""
        pages_text = f", pp. {pages}" if pages else ""
        publication = ", ".join(part for part in (publisher, date or year) if part)
        publication_text = f", {publication}" if publication else ""
        return (
            f"\\item {author}, “{title}”, "
            f"\\textit{{{booktitle}}}{editor_text}"
            f"{publication_text}{pages_text}."
        )

    accepted_text = "Accepted for publication" if "accepted" in keyword_set(entry) else ""
    links = []
    if arxiv:
        links.append(f"arXiv:{arxiv}")
    if doi:
        links.append(f"DOI: {doi}")
    if accepted_text:
        links.append(accepted_text)
    if journal:
        parts = ", ".join(p for p in (journal, volume, pages) if p)
        if year:
            parts += f" ({year})"
    elif entry.get("booktitle", "").strip():
        parts = ", ".join(p for p in (
            sanitize_latex_text(entry.get("booktitle", "")),
            publisher, volume, f"pp. {pages}" if pages else "", date or year
        ) if p)
    elif arxiv:
        # arXiv は links に含めるため二重表示しない
        parts = ""
    else:
        parts = year
    details = "; ".join(p for p in (parts, *links) if p)
    return f"\\item {author}, “{title}”" + (f", {details}." if details else ".")


def format_presentation(entry):
    author = format_authors_latex(entry.get("author", ""))
    title = sanitize_latex_text(entry.get("title", "").strip("{}"))
    book = sanitize_latex_text(entry.get("booktitle", ""))
    address = sanitize_latex_text(entry.get("address", ""))
    year = sanitize_latex_text(entry.get("year", ""))
    month = month_map.get(entry.get("month", "").lower(), "")
    date = f"{month} {year}" if month else f"{year}"
    return f"\\item {author}, “{title}”, {book}, {address}, {date}."

def format_activity(entry):
    title = sanitize_latex_text(entry.get("title", "").strip("{}"))
    org = sanitize_latex_text(entry.get("organization", ""))
    how = sanitize_latex_text(entry.get("howpublished", ""))
    year = sanitize_latex_text(entry.get("year", ""))
    month = month_map.get(entry.get("month", "").lower(), "")
    date = f"{month} {year}" if month else f"{year}"
    return f"\\item “{title}”, {org}, {how}, {date}."

def insert_between(text, begin_marker, end_marker, content):
    start = text.find(begin_marker)
    end = text.find(end_marker)
    if start == -1 or end == -1:
        raise ValueError("マーカーが見つかりません")
    return text[: start + len(begin_marker)] + "\n" + content + "\n" + text[end:]

# ---------- 論文・発表の分類 ----------
def keyword_set(entry):
    return {kw.strip().lower() for kw in entry.get("keywords", "").split(",") if kw.strip()}


def is_takeda(name):
    # BibTeXの姓, 名 / 名 姓の両形式に対応
    name = re.sub(r"[{}]", "", name).strip().casefold()
    name = re.sub(r"[.,]", " ", name)
    name = " ".join(name.split())
    return name in {"takeda hiroki", "hiroki takeda", "takeda h", "h takeda", "武田紘樹", "武田 紘樹"}


def publication_category(entry):
    # 共同筆頭著者などは明示的なkeywordsで上書き可能
    tags = keyword_set(entry)
    if {"first_author", "coauthor"} <= tags:
        raise ValueError(f"Conflicting author categories: {entry.get('ID', '')}")
    if "first_author" in tags:
        return "first_author"
    if "coauthor" in tags:
        return "coauthor"
    authors = re.split(r"\s+and\s+", entry.get("author", "").strip(), flags=re.IGNORECASE)
    if is_takeda(authors[0]):
        return "first_author"
    if not any(is_takeda(a) for a in authors):
        print(f"Warning: Takeda not identified in author field: {entry.get('ID', '')}; check coauthor classification.")
    return "coauthor"


# 査読状況：明示タグを優先し、未指定の場合のみ書誌情報から推定する。
# journal の有無は査読の証明ではないため、提出前に要確認。
def review_category(entry):
    tags = keyword_set(entry)
    explicit = []
    if tags & {"peer_reviewed", "accepted"}:
        explicit.append("peer_reviewed")
    if tags & {"preprint", "submitted", "under_review"}:
        explicit.append("preprint")
    if tags & {"non_peer_reviewed", "proceedings", "other_publication"}:
        explicit.append("other")
    if len(explicit) > 1:
        raise ValueError(f"Conflicting review categories: {entry.get('ID', '')}")
    if explicit:
        return explicit[0]

    entry_type = entry.get("ENTRYTYPE", "").lower()
    journal = " ".join(entry.get("journal", "").lower().split())
    # 会議集録は journal フィールドを持つ場合もある。
    proceedings_markers = (
        "j. phys. conf. ser", "j. phys.: conf. ser", "journal of physics: conference series",
        "epj web conf", "e3s web conf", "aip conf. proc", "aip conference proceedings",
        "proc. spie", "proceedings of spie", "proceedings of science",
        "conference proceedings", "astron. soc. pac. conf. ser", "pos"
    )
    if entry_type in {"inproceedings", "conference", "proceedings", "incollection", "techreport"}:
        return "other"
    if journal and (journal == "pos" or any(marker in journal for marker in proceedings_markers[:-1])):
        return "other"
    if journal and not any(marker in journal for marker in ("arxiv", "preprint")):
        return "peer_reviewed"  # 暫定判定：査読誌掲載を仮定
    if entry.get("eprint", "").strip() or "arxiv" in journal or "preprint" in journal:
        return "preprint"
    print(f"Warning: review status unspecified: {entry.get('ID', '')}; classified as other.")
    return "other"


def presentation_category(entry):
    # invitedのみでは国際・国内会議の区別ができないため別枠で保持
    tags = keyword_set(entry)
    international = bool(tags & {"international", "int_invited", "int_oral", "int_poster"})
    domestic = bool(tags & {"domestic", "dom_invited", "dom_oral", "dom_poster"})
    if international and domestic:
        raise ValueError(f"Conflicting presentation regions: {entry.get('ID', '')}")
    invited = bool(tags & {"invited", "int_invited", "dom_invited"})
    if invited:
        if international:
            return "int_invited"
        if domestic:
            return "dom_invited"
        return "invited"
    matches = tags & {"int_oral", "int_poster", "dom_oral", "dom_poster"}
    if len(matches) > 1:
        raise ValueError(f"Conflicting presentation types: {entry.get('ID', '')}")
    return next(iter(matches), None)


# ---------- 読み込み ----------
books_db = load_bib(bib_books)
papers_db = load_bib(bib_papers)
collab_db = load_bib(bib_collab)
for e in collab_db.entries:
    # 査読状況のタグを消さず、コラボレーション属性を追加
    e["keywords"] = ", ".join(sorted(keyword_set(e) | {"collaboration"}))

categorized = {
    "book": [e for e in books_db.entries if e.get("ENTRYTYPE") != "incollection"],
    "book_contribution": [e for e in books_db.entries if e.get("ENTRYTYPE") == "incollection"],
}
review_titles = {
    "peer_reviewed": "Peer-reviewed Papers (including accepted papers)",
    "preprint": "Preprints (not yet accepted)",
}
author_titles = {
    "first_author": "First-author Papers",
    "coauthor": "Co-authored Papers",
    "collaboration": "Collaboration Papers",
}
review_groups = {status: {role: [] for role in author_titles} for status in review_titles}
# 会議集録等は掲載・集計対象外。誤分類に気づけるよう除外時に通知する。
for source_entries, is_collaboration in ((papers_db.entries, False), (collab_db.entries, True)):
    for e in source_entries:
        status = review_category(e)
        if status not in review_groups:
            print(f"Warning: excluded other publication: {e.get('ID', '')}; check review status if needed.")
            continue
        role = "collaboration" if is_collaboration else publication_category(e)
        review_groups[status][role].append(e)
for entries in categorized.values():
    entries.sort(key=get_sort_key, reverse=True)
for roles in review_groups.values():
    for entries in roles.values():
        entries.sort(key=get_sort_key, reverse=True)

latex_publications = ""
if categorized["book"] or categorized["book_contribution"]:
    latex_publications += "\\subsection*{Books}\n"
    latex_publications += generate_section(
        "Authored Books", categorized["book"], format_publication, heading="subsubsection"
    )
    latex_publications += generate_section(
        "Book Contributions", categorized["book_contribution"], format_publication, heading="subsubsection"
    )
for status, title in review_titles.items():
    roles = review_groups[status]
    if not any(roles.values()):
        continue
    latex_publications += f"\\subsection*{{{title}}}\n"
    for role, role_title in author_titles.items():
        latex_publications += generate_section(
            role_title, roles[role], format_publication, heading="subsubsection"
        )

# ---------- 発表 ----------
pres_db = load_bib(bib_presentations)
presentation_categories = {
    "int_invited": "International Conferences (Invited)",
    "int_oral": "International Conferences (Contributed Oral)",
    "int_poster": "International Conferences (Poster)",
    "dom_invited": "Domestic Conferences (Invited)",
    "dom_oral": "Domestic Conferences (Contributed Oral)",
    "dom_poster": "Domestic Conferences (Poster)",
    "invited": "Other Invited Talks (Seminars or Unspecified)",
}
presentation_groups = {key: [] for key in presentation_categories}
for e in pres_db.entries:
    category = presentation_category(e)
    if category is not None:
        presentation_groups[category].append(e)
    else:
        print(f"Warning: presentation category unspecified: {e.get('ID', '')}")

latex_presentations = ""
for key, title in presentation_categories.items():
    entries = presentation_groups[key]
    entries.sort(key=get_sort_key, reverse=True)
    latex_presentations += generate_section(title, entries, format_presentation)

# ---------- 活動 ----------
act_db = load_bib(bib_activities)
activity_categories = {
    "lecture": "Lectures",
    "appearance": "Media Appearances",
    "writing": "Writing",
    "interview": "Interviews",
    "others": "Others",
    "notes": "Notes",
}
latex_activities = ""
for key, title in activity_categories.items():
    entries = [e for e in act_db.entries if key in e.get("keywords", "")]
    entries.sort(key=get_sort_key, reverse=True)
    latex_activities += generate_section(title, entries, format_activity)

# ---------- 指標の集計 ----------
def count_entries(entries, keyword=None):
    if keyword:
        return sum(1 for e in entries if keyword in e.get("keywords", ""))
    return len(entries)

# 論文
count_books = len(categorized["book"])
count_book_contributions = len(categorized["book_contribution"])
review_counts = {
    status: {role: len(entries) for role, entries in roles.items()}
    for status, roles in review_groups.items()
}
review_totals = {status: sum(counts.values()) for status, counts in review_counts.items()}
total_pubs = count_books + count_book_contributions + sum(review_totals.values())

# 発表
pres_counts = {key: len(entries) for key, entries in presentation_groups.items()}
total_pres = sum(pres_counts.values())

# アウトリーチ
outreach_counts = {
    "lecture": count_entries(act_db.entries, "lecture"),
    "appearance": count_entries(act_db.entries, "appearance"),
    "writing": count_entries(act_db.entries, "writing"),
    "interview": count_entries(act_db.entries, "interview"),
    "others": count_entries(act_db.entries, "others"),
}
total_outreach = sum(outreach_counts.values())

# ---------- 指標セクションを生成 ----------
other_invited_line = (
    f"\\phantom{{\\textbf{{Presentations:}} }}Other invited talks (seminars or unspecified): {pres_counts['invited']}.\\\\\n"
    if pres_counts["invited"] else ""
)

def format_review_metrics(status, label):
    counts = review_counts[status]
    return (
        f"\\phantom{{\\textbf{{Publications:}} }}{label}: {review_totals[status]}"
        f" (first-author {counts['first_author']}, co-authored {counts['coauthor']}, "
        f"collaboration {counts['collaboration']}).\\\\\n"
    )


review_metrics = "".join(format_review_metrics(status, label) for status, label in (
    ("peer_reviewed", "Peer-reviewed papers"), ("preprint", "Preprints")
))

latex_metrics = f"""
\\noindent
\\textbf{{Publications:}} Authored books {count_books}, book contributions {count_book_contributions}.\\\\
{review_metrics}\\phantom{{\\textbf{{Publications:}} }}Total: {total_pubs} (including preprints).\\\\

\\noindent
\\textbf{{Presentations:}} International conferences: invited {pres_counts["int_invited"]}, contributed oral {pres_counts["int_oral"]}, poster {pres_counts["int_poster"]}.\\\\
\\phantom{{\\textbf{{Presentations:}} }}Domestic conferences: invited {pres_counts["dom_invited"]}, contributed oral {pres_counts["dom_oral"]}, poster {pres_counts["dom_poster"]}.\\\\
{other_invited_line}\\phantom{{\\textbf{{Presentations:}} }}Total: {total_pres}.\\\\

\\noindent
\\textbf{{Outreach:}} Lectures {outreach_counts["lecture"]}. Media appearances {outreach_counts["appearance"]}. Writing {outreach_counts["writing"]}. Interviews {outreach_counts["interview"]}. Others {outreach_counts["others"]}.\\\\
\\hspace{{2.75cm}}Total: {total_outreach}. \\\\
"""

# ---------- テンプレート反映 ----------
with open(template_path, encoding="utf-8") as tf:
    template = tf.read()

filled = template
filled = insert_between(filled, "%BEGIN_PUBLICATIONS%", "%END_PUBLICATIONS%", latex_publications)
filled = insert_between(filled, "%BEGIN_PRESENTATIONS%", "%END_PRESENTATIONS%", latex_presentations)
filled = insert_between(filled, "%BEGIN_ACTIVITIES%", "%END_ACTIVITIES%", latex_activities)
filled = insert_between(filled, "%BEGIN_METRICS%", "%END_METRICS%", latex_metrics)

# テンプレート全体に対しても最低限の正規化
filled = filled.replace(r"\textquoteright{}", "'")
filled = filled.replace(r"\textquoteright", "'")

output_path.parent.mkdir(parents=True, exist_ok=True)
with open(output_path, "w", encoding="utf-8") as f:
    f.write(filled)

print("✅ 完全なLaTeXファイルが生成されました:", output_path)

def compile_latex(tex_path: Path):
    try:
        subprocess.run(
            [
                "latexmk",
                "-gg",
                "-pdfdvi",
                "-e", "$latex = 'uplatex -interaction=nonstopmode'",
                "-e", "$dvipdf = 'dvipdfmx %O -o %D %S'",
                "-f",
                str(tex_path.name),
            ],
            cwd=tex_path.parent,
            check=True,
        )
        pdf_path = tex_path.with_suffix(".pdf")
        if pdf_path.exists():
            print("✅ PDF生成完了:", pdf_path)
        else:
            print("❌ PDFが生成されませんでした。")
    except subprocess.CalledProcessError:
        print("❌ LaTeXコンパイル中にエラーが発生しました。PDFが生成されていても内容が不完全な可能性があります。")
        pdf_path = tex_path.with_suffix(".pdf")
        if pdf_path.exists():
            print("⚠️ PDF生成済み:", pdf_path)
        else:
            print("❌ PDFも生成されていません。")

# 実行
compile_latex(output_path)