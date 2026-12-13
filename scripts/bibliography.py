from datetime import datetime
import re

import bibtexparser
from bibtexparser.bparser import BibTexParser
from bibtexparser.customization import convert_to_unicode


AUTHOR_ROLES = ("first_author", "coauthor", "collaboration")
REVIEW_STATUSES = ("peer_reviewed", "preprint")
PRESENTATION_CATEGORIES = (
    "int_invited", "int_oral", "int_poster",
    "dom_invited", "dom_oral", "dom_poster", "invited",
)
ACTIVITY_CATEGORIES = ("lecture", "appearance", "writing", "interview", "others", "notes")
MONTH_NUMBERS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def get_sort_key(entry):
    date = entry.get("date", "").strip()
    for pattern in ("%Y-%m-%d", "%Y-%m", "%Y"):
        if not date:
            break
        try:
            return datetime.strptime(date, pattern)
        except ValueError:
            pass

    eprint = entry.get("eprint", "").strip()
    if len(eprint) >= 4 and eprint[:4].isdigit():
        year, month = "20" + eprint[:2], eprint[2:4]
    else:
        year = entry.get("year", "1900")
        month_raw = entry.get("month", "01").strip().lower()
        month = month_raw if month_raw.isascii() and month_raw.isdigit() else MONTH_NUMBERS.get(month_raw[:3], 1)
    try:
        return datetime.strptime(f"{year}-{month}", "%Y-%m")
    except ValueError:
        return datetime.min


def load_bib(path):
    with open(path, encoding="utf-8") as f:
        parser = BibTexParser()
        parser.customization = convert_to_unicode
        return bibtexparser.load(f, parser=parser)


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


def localized_entries(bib_dir, stem, language):
    japanese = {entry["ID"]: entry for entry in load_bib(bib_dir / f"{stem}_jap.bib").entries}
    english = {entry["ID"]: entry for entry in load_bib(bib_dir / f"{stem}_eng.bib").entries}
    localized = english if language == "eng" else japanese
    # Use the same source dates and entry order for translations of a record.
    canonical = {**japanese, **{key: entry for key, entry in english.items() if key not in japanese}}
    for entry in sorted(canonical.values(), key=get_sort_key, reverse=True):
        yield entry, localized.get(entry["ID"], entry)


def group_publications(bib_dir, language="jap"):
    books = {"book": [], "book_contribution": []}
    for entry, translated in localized_entries(bib_dir, "books", language):
        kind = "book_contribution" if entry["ENTRYTYPE"] == "incollection" else "book"
        books[kind].append(translated)

    papers = {role: {status: [] for status in REVIEW_STATUSES} for role in AUTHOR_ROLES}
    for filename, collaboration in (("papers.bib", False), ("collaboration.bib", True)):
        for entry in load_bib(bib_dir / filename).entries:
            status = review_category(entry)
            if status not in REVIEW_STATUSES:
                print(f"Warning: excluded other publication: {entry['ID']}; check review status if needed.")
                continue
            role = "collaboration" if collaboration else publication_category(entry)
            if collaboration:
                entry["keywords"] = ", ".join(sorted(keyword_set(entry) | {"collaboration"}))
            papers[role][status].append(entry)
    for statuses in papers.values():
        for entries in statuses.values():
            entries.sort(key=get_sort_key, reverse=True)
    return books, papers


def group_presentations(path):
    groups = {kind: [] for kind in PRESENTATION_CATEGORIES}
    for entry in load_bib(path).entries:
        kind = presentation_category(entry)
        if kind is None:
            print(f"Warning: presentation category unspecified: {entry['ID']}")
            continue
        groups[kind].append(entry)
    for entries in groups.values():
        entries.sort(key=get_sort_key, reverse=True)
    return groups


def group_activities(bib_dir, language="jap"):
    groups = {kind: [] for kind in ACTIVITY_CATEGORIES}
    for entry, translated in localized_entries(bib_dir, "activities", language):
        tags = keyword_set(entry)
        kind = next((key for key in groups if key in tags), None)
        if kind is None:
            print(f"Warning: activity category unspecified: {entry['ID']}")
            continue
        groups[kind].append(translated)
    return groups


def group_starts(groups):
    starts = {}
    start = 1
    for key, entries in groups:
        starts[key] = start
        start += len(entries)
    return starts


def publication_starts(books, papers):
    groups = list(books.items())
    groups.extend(
        ((role, status), entries)
        for role, statuses in papers.items()
        for status, entries in statuses.items()
    )
    return group_starts(groups)
