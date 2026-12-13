# scripts/generate_cv_japanese.py
from pathlib import Path
import re
from bibliography import (
    get_sort_key, group_presentations, group_publications, group_starts, keyword_set,
    load_bib, publication_starts,
)
from cv_common import generate_section, major_paper_keys, read_application, render_application, write_cv

# ---------- 設定 ----------
repo_root = Path(__file__).resolve().parents[1]
application, application_output = read_application(repo_root)
template_path = repo_root / "templates/cv_template_jap.tex"
output_path = repo_root / "cv/cv_japanese/cv.tex"

bib_presentations = repo_root / "bib/presentations.bib"
bib_activities = repo_root / "bib/activities_jap.bib"

# ---------- 月名 ----------
month_map = {
    "1": "1月", "01": "1月", "jan": "1月",
    "2": "2月", "02": "2月", "feb": "2月",
    "3": "3月", "03": "3月", "mar": "3月",
    "4": "4月", "04": "4月", "apr": "4月",
    "5": "5月", "05": "5月", "may": "5月",
    "6": "6月", "06": "6月", "jun": "6月",
    "7": "7月", "07": "7月", "jul": "7月",
    "8": "8月", "08": "8月", "aug": "8月",
    "9": "9月", "09": "9月", "sep": "9月",
    "10": "10月", "oct": "10月",
    "11": "11月", "nov": "11月",
    "12": "12月", "dec": "12月"
}

# ---------- LaTeX文字列整形 ----------
def sanitize_latex_text(text: str) -> str:
    if not text:
        return ""

    s = text.strip()

    # 改行・空白の正規化
    s = s.replace("\r\n", " ").replace("\n", " ")
    s = s.replace("\u00A0", " ")
    s = s.replace("\u2009", " ")
    s = s.replace("\u202F", " ")
    s = re.sub(r"[ \t]+", " ", s)

    # Bib/LaTeX由来の一部表記整理
    s = s.replace(r"\textquoteright{}", "'")
    s = s.replace(r"\textquoteright", "'")

    # Unicode dash を LaTeX 寄りに揃える
    s = s.replace("–", "--")
    s = s.replace("—", "---")

    # 太陽質量表記の正規化
    # M$_{⊙}$, M $_{⊙}$, M$_⊙$, M $_⊙$ -> $M_{\odot}$
    s = re.sub(r"M\s*\$_\{?⊙\}?\$", r"$M_{\\odot}$", s)

    # tabular / alignment 内で壊れる & を escape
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
        return f"\\item {author}, “{title}”, {publisher}, {date}, {pages}頁."

    if entry_type == "incollection":
        booktitle = sanitize_latex_text(entry.get("booktitle", ""))
        editor = sanitize_latex_text(entry.get("editor", ""))
        editor_text = f", {editor} 編" if editor else ""
        pages_text = f", {pages}頁" if pages else ""
        publication = ", ".join(part for part in (publisher, date or year) if part)
        publication_text = f", {publication}" if publication else ""
        return (
            f"\\item {author}, 「{title}」, "
            f"『{booktitle}』{editor_text}"
            f"{publication_text}{pages_text}."
        )

    accepted_text = "掲載受理済み" if "accepted" in keyword_set(entry) else ""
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
    date = f"{year}年{month}" if month else f"{year}年"
    return f"\\item {author}, “{title}”, {book}, {address}, {date}."

def format_activity(entry):
    title = sanitize_latex_text(entry.get("title", "").strip("{}"))
    org = sanitize_latex_text(entry.get("organization", ""))
    how = sanitize_latex_text(entry.get("howpublished", ""))
    year = sanitize_latex_text(entry.get("year", ""))
    month = month_map.get(entry.get("month", "").lower(), "")
    date = f"{year}年{month}" if month else f"{year}年"
    return f"\\item “{title}”, {org}, {how}, {date}."

def insert_between(text, begin_marker, end_marker, content):
    start = text.find(begin_marker)
    end = text.find(end_marker)
    if start == -1 or end == -1:
        raise ValueError("マーカーが見つかりません")
    return text[:start + len(begin_marker)] + "\n" + content + "\n" + text[end:]

# ---------- 出版物 ----------
categorized, paper_groups = group_publications(repo_root / "bib", language="jap")
publication_start_numbers = publication_starts(categorized, paper_groups)
review_titles = {
    "peer_reviewed": "査読論文（掲載受理済みを含む）",
    "preprint": "プレプリント",
}
author_titles = {
    "first_author": "主著論文",
    "coauthor": "共著論文",
    "collaboration": "コラボレーション論文",
}
latex_publications = ""
if categorized["book"] or categorized["book_contribution"]:
    latex_publications += "\\subsection*{著書}\n"
    latex_publications += generate_section(
        "単著・共著書", categorized["book"], format_publication, heading="subsubsection",
        start=publication_start_numbers["book"],
    )
    latex_publications += generate_section(
        "分担執筆", categorized["book_contribution"], format_publication, heading="subsubsection",
        start=publication_start_numbers["book_contribution"],
    )
marked_keys = major_paper_keys(application, paper_groups)


def format_paper(entry):
    item = format_publication(entry)
    if entry["ID"] in marked_keys:
        return item.replace(r"\item ", r"\cvmajoritem ", 1)
    return item


for role, statuses in paper_groups.items():
    title = author_titles[role]
    if not any(statuses.values()):
        continue
    latex_publications += f"\\subsection*{{{title}}}\n"
    for status, entries in statuses.items():
        latex_publications += generate_section(
            review_titles[status], entries, format_paper, heading="subsubsection",
            start=publication_start_numbers[role, status],
        )

# ---------- 発表 ----------
presentation_categories = {
    "int_invited": "国際会議・招待講演",
    "int_oral": "国際会議・一般口頭発表",
    "int_poster": "国際会議・ポスター発表",
    "dom_invited": "国内会議・招待講演",
    "dom_oral": "国内会議・一般口頭発表",
    "dom_poster": "国内会議・ポスター発表",
    "invited": "その他の招待講演（セミナー等・区分未指定）",
}
presentation_groups = group_presentations(bib_presentations)
presentation_start_numbers = group_starts(presentation_groups.items())

latex_presentations = ""
for key, entries in presentation_groups.items():
    latex_presentations += generate_section(
        presentation_categories[key], entries, format_presentation, start=presentation_start_numbers[key],
    )

# ---------- 活動 ----------
act_db = load_bib(bib_activities)
activity_categories = {
    "lecture": "講演",
    "appearance": "出演",
    "writing": "執筆",
    "interview": "取材",
    "others": "その他",
    "notes": "ノート"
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
paper_counts = {
    role: {status: len(entries) for status, entries in statuses.items()}
    for role, statuses in paper_groups.items()
}
total_pubs = count_books + count_book_contributions + sum(
    sum(counts.values()) for counts in paper_counts.values()
)

# 発表
pres_counts = {key: len(entries) for key, entries in presentation_groups.items()}
total_pres = sum(pres_counts.values())

# アウトリーチ
outreach_counts = {
    "lecture": count_entries(act_db.entries, "lecture"),
    "appearance": count_entries(act_db.entries, "appearance"),
    "writing": count_entries(act_db.entries, "writing"),
    "interview": count_entries(act_db.entries, "interview"),
    "others": count_entries(act_db.entries, "others")
}
total_outreach = sum(outreach_counts.values())

# ---------- 指標セクションを生成 ----------
other_invited_line = (
    f"\\phantom{{\\textbf{{講演:}} }}その他の招待講演（セミナー等・区分未指定） {pres_counts['invited']}.\\\\\n"
    if pres_counts["invited"] else ""
)

paper_metrics = "".join(
    f"\\phantom{{\\textbf{{出版物:}} }}{author_titles[role]} {sum(counts.values())}報"
    f"（査読{counts['peer_reviewed']}, プレプリント{counts['preprint']}）.\\\\\n"
    for role, counts in paper_counts.items()
)

latex_metrics = f"""
\\noindent
\\textbf{{出版物:}} 著書{count_books}件, 分担執筆{count_book_contributions}件.\\\\
{paper_metrics}\\phantom{{\\textbf{{出版物:}} }}合計{total_pubs}件（プレプリントを含む）.\\\\

\\noindent
\\textbf{{講演:}} 国際会議: 招待 {pres_counts["int_invited"]}, 口頭一般 {pres_counts["int_oral"]}, ポスター発表 {pres_counts["int_poster"]}.\\\\
\\phantom{{\\textbf{{講演:}} }}国内会議: 招待 {pres_counts["dom_invited"]}, 口頭一般 {pres_counts["dom_oral"]}, ポスター発表 {pres_counts["dom_poster"]}.\\\\
{other_invited_line}\\phantom{{\\textbf{{講演:}} }}合計 {total_pres}.\\\\

\\noindent
\\textbf{{アウトリーチ活動:}} 講演{outreach_counts["lecture"]}. メディア出演{outreach_counts["appearance"]}. 執筆{outreach_counts["writing"]}. 取材{outreach_counts["interview"]}. その他{outreach_counts["others"]}.\\\\
\\phantom{{\\textbf{{アウトリーチ活動:}} }}合計{total_outreach}.\\\\
"""

# ---------- テンプレート反映 ----------
with open(template_path, encoding="utf-8") as tf:
    template = tf.read()

sections = {
    "PUBLICATIONS": latex_publications,
    "PRESENTATIONS": latex_presentations,
    "ACTIVITIES": latex_activities,
    "METRICS": latex_metrics,
}
if application is None:
    filled = template
    for name, content in sections.items():
        filled = insert_between(filled, f"%BEGIN_{name}%", f"%END_{name}%", content)
    filled = filled.replace(r"\textquoteright{}", "'")
    filled = filled.replace(r"\textquoteright", "'")
else:
    filled = render_application(application, template, sections)
    output_path = application_output

write_cv(output_path, filled, application=application is not None)
