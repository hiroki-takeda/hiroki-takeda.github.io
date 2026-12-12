- ディレクトリ構成

├── bib/
│   ├── books_jap.bib          # 著書（日本語）
│   ├── books_eng.bib          # 著書（英語）
│   ├── papers.bib             # 論文（short）
│   ├── collaboration.bib      # 論文（コラボ）
│   ├── presentations.bib      # 発表
│   ├── activities_jap.bib     # 活動（日本語）
│   └── activities_eng.bib     # 活動（英語）
├── scripts/
│   ├── update_all.py          # すべての生成スクリプトをまとめて実行
│   ├── generate_*.py          # 各種生成スクリプト
├── update_all.sh              # update_all.py を実行し git push まで行う
├── cv/
│   └── cv_japanese/, cv_english/  # LaTeX から生成されたCV
├── *.html                     # 公開用 HTML ファイル群



- 更新の基本的な流れ
1. `bib/` フォルダの BibTeXファイルを編集して論文・講演・活動情報を更新
    - 論文: `papers.bib`(keywords = {short}を追加), `books_jap.bib` / `books_eng.bib`, `collaboration.bib`
    - 発表: `presentations.bib`
    - 活動: `activities_jap.bib` / `activities_eng.bib`

2. BibTeX では管理していない「静的な情報（自己紹介や所属など）」を変更する場合は、以下を直接編集
    - index.html, cv.htmlなどの HTML ファイル (publications.html, presentations.html, activities.htmlを除く)
    - templates/cv_template_jap.tex（日本語CV）/ templates/cv_template_eng.tex（英語CV）

3. 以下のコマンドで自動更新＋Git Push を行う：
    chmod +x update_all.sh
    ./update_all.sh

    * このスクリプトは次の手順を自動で実行します：
        scripts/update_all.py を使って以下の5つのPythonスクリプトを順に実行
            generate_publications_html.py
            generate_presentations_html.py
            generate_activities_html.py
            generate_cv_japanese.py
            generate_cv_english.py
    
        その後、自動的に git add . && git commit && git push も実行

    * 個別更新
        python scripts/generate_cv_japanese.py        # 日本語CV（cv/cv_japanese/cv.pdf）を更新
        python scripts/generate_cv_english.py         # 英語CV（cv/cv_english/cv.pdf）を更新
        python scripts/generate_publications_html.py  # publications.html を更新
        python scripts/generate_presentations_html.py # presentations.html を更新
        python scripts/generate_activities_html.py    # activities.html を更新


## 公開 CV の論文区分

日本語・英語ともに、主著論文、共著論文、コラボレーション論文の順に掲載し、各区分を「査読論文（掲載受理済みを含む）」と「プレプリント（未受理）」に分けます。論文の分類には従来どおり BibTeX の書誌情報と `keywords` を使います。掲載受理済みの論文や共同筆頭著者は、必要に応じて `accepted` や `first_author` を明示できます。

## 公募用の履歴書・業績リスト

初回だけ `templates/application_cv_jap.tex` と `templates/application_publications_jap.tex` を、公開リポジトリの外にある各公募の「履歴書」「業績リスト」フォルダへコピーして `template.tex` などの名前で保存します。住所や電話番号、応募先の指定文言、ページ区切りは手元のひな形に記入します。

例えば日本語の履歴書は、次のコマンドで手元のひな形から生成します。業績リストもテンプレートと出力先を変更して同じコマンドで生成できます。

```bash
cd "$HOME/Desktop/hiroki-takeda.github.io"
python3 scripts/generate_cv_japanese.py \
  --application-template "$HOME/Desktop/Application/応募先/履歴書/template.tex" \
  --output "$HOME/Desktop/Application/応募先/履歴書/cv.tex"
```

- 出力は `cv.tex` と同じ場所の `cv.pdf` です。ひな形を編集して再実行すると、最新の公開用データを読み込みます。
- `%CV_PREAMBLE%` で公開 CV の LaTeX 設定を共有します。本文のマーカーは独立した行に置き、必要な項目だけを指定した順に配置します。
- 見出しごと取り込む項目は `%CV_EDUCATION%`（学歴）、`%CV_EMPLOYMENT%`（職歴）、`%CV_AWARDS%`（受賞歴）、`%CV_GRANTS%`（助成金）、`%CV_TEACHING%`（教育歴）、`%CV_COMMITTEES%`（委員等）、`%CV_MEMBERSHIPS%`（所属団体）です。
- 見出しを自由に書ける項目は `%CV_METRICS%`（指標）、`%CV_PUBLICATIONS%`（出版物）、`%CV_PRESENTATIONS%`（発表）、`%CV_ACTIVITIES%`（アウトリーチ活動）です。
- 丸印を付ける主要論文は業績リストのひな形に `%CV_MAJOR_PAPERS: Takeda:2024ghe Takeda:2020tjj` のように BibTeX キーで指定します。表示順が変わっても論文に印が付きます。この指定を使う場合は `%CV_PREAMBLE%` と `%CV_PUBLICATIONS%` が必要です。
- 英語書類では `generate_cv_english.py` と英語のひな形本文を使えます。共通項目は英語版のデータから生成されます。
