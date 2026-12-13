from pathlib import Path
from bibliography import group_activities, group_starts

# --- ファイルパスの設定 ---
bib_dir = Path("bib")
template_file = Path("templates/template.html")
output_file = Path("activities.html")

# --- 月のマッピング（日本語） ---
month_map = {
    "1": "1月", "01": "1月", "jan": "1月", "january": "1月",
    "2": "2月", "02": "2月", "feb": "2月", "february": "2月",
    "3": "3月", "03": "3月", "mar": "3月", "march": "3月",
    "4": "4月", "04": "4月", "apr": "4月", "april": "4月",
    "5": "5月", "05": "5月", "may": "5月",
    "6": "6月", "06": "6月", "jun": "6月", "june": "6月",
    "7": "7月", "07": "7月", "jul": "7月", "july": "7月",
    "8": "8月", "08": "8月", "aug": "8月", "august": "8月",
    "9": "9月", "09": "9月", "sep": "9月", "september": "9月",
    "10": "10月", "oct": "10月", "october": "10月",
    "11": "11月", "nov": "11月", "november": "11月",
    "12": "12月", "dec": "12月", "december": "12月"
}

# --- 日付整形 ---
def format_date(entry):
    month = entry.get("month", "").lower()
    year = entry.get("year", "")
    m = month_map.get(month, "")
    return f"{year}年{m}" if m else f"{year}年"

# --- エントリ整形 ---
def format_entry_html(entry):
    title = f"<i>{entry.get('title', '').strip()}</i>"
    org = entry.get("organization", "").strip()
    how = entry.get("howpublished", "").strip()
    date = format_date(entry)
    return f"<li>{title},<br>{org}, {how}, {date}.</li>"

# --- セクション生成 ---
def generate_section_html(title, entries, start):
    if not entries:
        return ""
    items = "\n".join(format_entry_html(entry) for entry in entries)
    return f"<h2>{title}</h2>\n<ol start=\"{start}\">\n{items}\n</ol>\n"


# --- HTML構築 ---
section_titles = {
    "lecture": "講演",
    "appearance": "出演",
    "writing": "記事",
    "interview": "取材",
    "others": "その他",
    "notes": "Notes",
}
groups = group_activities(bib_dir)
numbers = group_starts(groups.items())

body_html = '<h1 id="activities">Activities</h1>\n'
body_html += '<p>ご依頼・お問い合わせは<a href="index.html#contact">Contact</a>よりご連絡ください。</p>\n'
for key, entries in groups.items():
    body_html += generate_section_html(section_titles[key], entries, numbers[key])

# --- テンプレート読み込みと結合 ---
with open(template_file, encoding="utf-8") as tf:
    template = tf.read()

html = template.replace("$title$", "Activities").replace("$body$", body_html)

# --- HTML出力 ---
with open(output_file, "w", encoding="utf-8") as out:
    out.write(html)

print("✅ activities.html を生成しました。")
