from pathlib import Path
from bibliography import group_presentations, group_starts

# --- ファイルパスの設定 ---
bib_file = Path("bib/presentations.bib")
template_file = Path("templates/template.html")
output_file = Path("presentations.html")

# --- 月の数値 → 月名への変換辞書 ---
month_map = {
    "1": "January", "01": "January",
    "2": "February", "02": "February",
    "3": "March", "03": "March",
    "4": "April", "04": "April",
    "5": "May", "05": "May",
    "6": "June", "06": "June",
    "7": "July", "07": "July",
    "8": "August", "08": "August",
    "9": "September", "09": "September",
    "10": "October",
    "11": "November",
    "12": "December"
}

# --- 著者整形 ---
def format_authors(authors_raw):
    authors = [a.strip() for a in authors_raw.replace("\n", " ").split(" and ")]
    formatted = []
    for a in authors:
        if "Takeda, Hiroki" in a:
            formatted.append("<u>Hiroki Takeda</u>")
        else:
            if "," in a:
                parts = [p.strip() for p in a.split(",")]
                if len(parts) == 2:
                    a = f"{parts[1]} {parts[0]}"
            formatted.append(a)
    return ", ".join(formatted)

# --- エントリをHTML化 ---
def format_entry_html(entry):
    authors = format_authors(entry.get("author", ""))
    title = entry.get("title", "").strip("{}")
    booktitle = entry.get("booktitle", "")
    address = entry.get("address", "")
    year = entry.get("year", "")
    month_raw = entry.get("month", "")
    month_str = month_map.get(month_raw.strip(), month_raw)
    date_str = f"{month_str} {year}" if month_str else year
    return f"<li>{authors},<br><i>{title}</i>,<br>{booktitle}, {address}, {date_str}.</li>"

# --- セクション構築 ---
def generate_section_html(title, entries, start):
    if not entries:
        return ""
    items = "\n".join(format_entry_html(entry) for entry in entries)
    return f"<h2>{title}</h2>\n<ol start=\"{start}\">\n{items}\n</ol>\n"


section_titles = {
    "int_invited": "International Conferences (Invited)",
    "int_oral": "International Conferences (Contributed Oral)",
    "int_poster": "International Conferences (Poster)",
    "dom_invited": "Domestic Conferences (Invited)",
    "dom_oral": "Domestic Conferences (Contributed Oral)",
    "dom_poster": "Domestic Conferences (Poster)",
    "invited": "Other Invited Talks (Seminars or Unspecified)",
}
groups = group_presentations(bib_file)
numbers = group_starts(groups.items())

body_html = '<h1 id="presentations">Presentations</h1>\n'
for kind, entries in groups.items():
    body_html += generate_section_html(section_titles[kind], entries, numbers[kind])

# --- テンプレートに埋め込み ---
with open(template_file, encoding="utf-8") as tf:
    template = tf.read()

# タイトル1回のみ表示するよう $title$ プレースホルダーだけ使用
html = template.replace("$title$", "Presentations").replace("$body$", body_html)

# --- 出力 ---
with open(output_file, "w", encoding="utf-8") as out:
    out.write(html)

print("✅ presentations.html を生成しました。")