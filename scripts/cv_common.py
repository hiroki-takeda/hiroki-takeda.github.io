import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


def read_application(repo_root):
    parser = argparse.ArgumentParser()
    parser.add_argument("--application-template", type=Path)
    parser.add_argument("--output", type=Path, help="公募用の出力先 .tex（公開リポジトリの外）")
    args = parser.parse_args()
    if args.application_template is None and args.output is None:
        return None, None
    if args.application_template is None or args.output is None:
        parser.error("--application-template と --output は同時に指定してください。")

    source = args.application_template.resolve()
    output = args.output.resolve()
    if output.suffix != ".tex" or output == source:
        parser.error("--output にはひな形と別の .tex ファイルを指定してください。")
    for path in (output, output.with_suffix(".pdf").resolve()):
        if repo_root in path.parents:
            parser.error("公募用の出力先は公開リポジトリの外に指定してください。")
    return source.read_text(encoding="utf-8"), output


def generate_section(title, entries, formatter, heading="subsection", *, start=1):
    if not entries:
        return ""
    tex = f"\\{heading}*{{{title}}}\n\\begin{{enumerate}}\n"
    if start > 1:
        tex += f"\\setcounter{{enumi}}{{{start - 1}}}\n"
    tex += "".join(formatter(entry) + "\n" for entry in entries)
    return tex + "\\end{enumerate}\n"


def format_presentation_metrics(title, counts, groups, total_label):
    lines = []
    for heading, categories in groups:
        entries = [f"{label} {counts[key]}" for key, label in categories if counts[key]]
        if entries:
            prefix = f"{heading}: " if heading else ""
            lines.append(prefix + ", ".join(entries) + ".")
    lines.append(f"{total_label} {sum(counts.values())}.")
    label = f"\\textbf{{{title}:}} "
    linebreak = "\\\\\n"
    indent = f"\\phantom{{{label}}}"
    return label + (linebreak + indent).join(lines) + linebreak


def major_paper_keys(application, paper_groups):
    if application is None:
        return set()
    keys = {
        key
        for line in re.findall(r"^%CV_MAJOR_PAPERS:([^\n]*)", application, flags=re.MULTILINE)
        for key in line.split()
    }
    if not keys:
        return keys
    for marker in ("%CV_PREAMBLE%", "%CV_PUBLICATIONS%"):
        if re.search(rf"^{marker}[ \t]*$", application, flags=re.MULTILINE) is None:
            raise ValueError(f"主要論文に丸印を付けるには {marker} が必要です。")
    included_keys = {
        entry["ID"] for group in paper_groups.values()
        for entries in group.values() for entry in entries
    }
    missing = keys - included_keys
    if missing:
        raise ValueError(f"論文リストにない BibTeX キー: {', '.join(sorted(missing))}")
    return keys


def render_application(application, public_template, sections):
    preamble = public_template.split(r"\begin{document}", 1)[0].rstrip()
    sections["PREAMBLE"] = preamble + "\n" + r"""
\newcommand{\cvmajoritem}{%
  \refstepcounter{enumi}%
  \item[\ctext{%
    \ifnum\value{enumi}>99\relax
      \resizebox{.95em}{!}{\theenumi}%
    \else
      \theenumi
    \fi
  }]\ignorespaces
}
""".strip()
    for name in (
        "EDUCATION", "EMPLOYMENT", "TEACHING", "COMMITTEES", "MEMBERSHIPS",
        "FELLOWSHIPS", "AWARDS", "GRANTS",
    ):
        begin = f"%BEGIN_{name}%"
        end = f"%END_{name}%"
        sections[name] = public_template.split(begin, 1)[1].split(end, 1)[0].strip()

    def replace_marker(match):
        name = match[1]
        if name not in sections:
            raise ValueError(f"未定義の公募用マーカー: {match[0]}")
        return sections[name].rstrip()

    return re.sub(r"^%CV_([A-Z_]+)%[ \t]*$", replace_marker, application, flags=re.MULTILINE)


def compile_latex(tex_path, cwd):
    outdir = tex_path.parent.relative_to(cwd)
    subprocess.run(
        [
            "latexmk",
            "-gg",
            "-pdfdvi",
            f"-outdir={outdir}",
            "-e", "$latex = 'uplatex -interaction=nonstopmode -halt-on-error %O %S'",
            "-e", "$dvipdf = 'dvipdfmx %O -o %D %S'",
            f"./{tex_path.relative_to(cwd)}",
        ],
        cwd=cwd,
        check=True,
    )
    pdf_path = tex_path.with_suffix(".pdf")
    if not pdf_path.is_file():
        raise FileNotFoundError(pdf_path)
    return pdf_path


def write_cv(tex_path, content, *, application):
    tex_path.parent.mkdir(parents=True, exist_ok=True)
    if application:
        with TemporaryDirectory(dir=tex_path.parent) as directory:
            staged_tex = Path(directory) / tex_path.name
            staged_tex.write_text(content, encoding="utf-8")
            staged_pdf = compile_latex(staged_tex, tex_path.parent)
            staged_tex.replace(tex_path)
            staged_pdf.replace(tex_path.with_suffix(".pdf"))
    else:
        tex_path.write_text(content, encoding="utf-8")
        compile_latex(tex_path, tex_path.parent)
    print("✅ LaTeX・PDF 生成完了:", tex_path, tex_path.with_suffix(".pdf"))
