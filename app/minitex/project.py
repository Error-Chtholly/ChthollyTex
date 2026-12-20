"""Project model, main-file discovery, starter templates and text helpers."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QFile

from . import journal_templates
from .templates_extra import EXTRA_TEMPLATES

TEXT_EXTS = {".tex", ".bib", ".sty", ".cls", ".bst", ".cfg", ".def", ".clo", ".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".toml", ".xml", ".latexmkrc", ".ltx"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".pdf", ".eps", ".svg", ".gif", ".webp", ".bmp", ".tif", ".tiff"}
HIDDEN_NAMES = {".chtholly", ".git", ".svn", ".hg", "node_modules", "__pycache__", ".idea", ".vscode", "userdata"}
ARTIFACT_EXTS = {".aux", ".log", ".out", ".toc", ".lof", ".lot", ".fls", ".fdb_latexmk", ".synctex", ".blg", ".bbl", ".bcf", ".run", ".nav", ".snm", ".vrb", ".idx", ".ilg", ".ind", ".xdv", ".dvi", ".gz", ".tfm", ".pk"}


def read_text_auto(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    for enc in ("utf-8", "gb18030", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def write_text_utf8(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def human_size(num: float) -> str:
    if num < 1024:
        return f"{int(num)} B"
    if num < 1024 * 1024:
        return f"{num / 1024:.1f} KB"
    return f"{num / 1024 / 1024:.2f} MB"


def valid_project_name(name: str) -> bool:
    if not name or name.strip() != name or name in (".", ".."):
        return False
    if re.search(r'[<>:"/\\|?*\x00-\x1f]', name):
        return False
    if name.endswith((".", " ")):
        return False
    reserved = {"CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"}
    return name.split(".")[0].upper() not in reserved


def file_kind(path: Path) -> str:
    ext = path.suffix.lower()
    if path.is_dir():
        return "folder"
    if ext == ".tex" or ext == ".ltx":
        return "tex"
    if ext == ".bib":
        return "bib"
    if ext in IMAGE_EXTS and ext != ".pdf":
        return "image"
    if ext == ".pdf":
        return "pdf"
    if ext in TEXT_EXTS:
        return "text"
    return "generic"


def should_hide(name: str, is_dir: bool = False) -> bool:
    if name in HIDDEN_NAMES or name == ".chtholly.json":
        return True
    if name.startswith(".") and is_dir:
        return True
    if not is_dir and name.startswith("._"):
        return True
    return False


@dataclass
class Project:
    root: Path
    main_file: Path
    engine: str = "pdflatex"
    config: dict = field(default_factory=dict)
    has_config: bool = False

    @property
    def config_path(self) -> Path:
        return self.root / ".chtholly.json"

    @property
    def build_dir(self) -> Path:
        return self.root / ".chtholly" / "build"

    @property
    def pdf_path(self) -> Path:
        return self.build_dir / f"{self.main_file.stem}.pdf"

    @property
    def journal_template(self) -> str:
        value = self.config.get("journal_template") if isinstance(self.config, dict) else None
        return str(value) if value and journal_templates.get_template(str(value)) else ""

    def save_config(self, extra: dict | None = None):
        # Preserve existing metadata (publisher/journal template declarations,
        # schema fields) instead of silently dropping keys on every save.
        data = dict(self.config) if isinstance(self.config, dict) else {}
        data.update({"app": "ChthollyTeX", "version": 1, "main": self.main_file.relative_to(self.root).as_posix(), "engine": self.engine})
        if extra:
            data.update({k: v for k, v in extra.items() if v is not None})
        write_text_utf8(self.config_path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        self.config = data
        self.has_config = True

    def list_text_files(self) -> list[str]:
        files = []
        for p in sorted(self.root.rglob("*")):
            if not p.is_file():
                continue
            try:
                rel = p.relative_to(self.root)
            except ValueError:
                continue
            if any(part in HIDDEN_NAMES or part.startswith(".") for part in rel.parts[:-1]):
                continue
            ext = p.suffix.lower()
            if ext in TEXT_EXTS or ext in {".ltx", ".latexmkrc"}:
                files.append(rel.as_posix())
        return files


def _engine_guess(main_text: str) -> str:
    head = main_text[:20000]
    if re.search(r"\\documentclass(?:\[[^\]]*\])?\{ctex|\\usepackage(?:\[[^\]]*\])?\{xeCJK\}|\\usepackage\{fontspec\}|\\setCJKmainfont|\\usepackage\{polyglossia\}", head):
        return "xelatex"
    if re.search(r"\\directlua|\\usepackage(?:\[[^\]]*\])?\{luacode\}", head):
        return "lualatex"
    return "pdflatex"


def _is_root_tex(path: Path) -> bool:
    try:
        text = read_text_auto(path)
    except Exception:
        return False
    return bool(re.search(r"\\documentclass", text) and re.search(r"\\begin\s*\{document\}", text))


def discover_main(root: Path) -> tuple[Path, str, dict, bool]:
    root = root.resolve()
    cfg = {}
    has_cfg = False
    config_path = root / ".chtholly.json"
    if config_path.exists():
        try:
            cfg = json.loads(read_text_auto(config_path))
            has_cfg = True
        except Exception:
            cfg = {}
    candidates: list[Path] = []
    cfg_main = cfg.get("main") if isinstance(cfg, dict) else None
    if cfg_main:
        p = (root / cfg_main).resolve()
        if p.exists() and p.is_file():
            candidates.append(p)
    root_tex = sorted([p for p in root.iterdir() if p.is_file() and p.suffix.lower() in (".tex", ".ltx")], key=lambda p: (p.name.lower() != "main.tex", len(p.name), p.name.lower()))
    # prefer main.tex, then other root-level root documents
    rooted = [p for p in root_tex if _is_root_tex(p) and p not in candidates]
    rooted.sort(key=lambda p: (p.name.lower() != "main.tex", len(p.name), p.name.lower()))
    candidates += rooted
    candidates += [p for p in root_tex if p not in candidates]
    if not candidates:
        # one level of subdirectories
        for sub in sorted([d for d in root.iterdir() if d.is_dir() and not should_hide(d.name, True)], key=lambda d: d.name.lower()):
            subs = sorted([p for p in sub.glob("*.tex") if p.is_file()], key=lambda p: (p.name.lower() != "main.tex", p.name.lower()))
            rooted_subs = [p for p in subs if _is_root_tex(p)]
            candidates += rooted_subs + [p for p in subs if p not in rooted_subs]
            if candidates:
                break
    if not candidates:
        raise FileNotFoundError("该文件夹中未找到 .tex 文件。")
    main_file = candidates[0].resolve()
    engine = cfg.get("engine") if isinstance(cfg, dict) else None
    if engine not in ("pdflatex", "xelatex", "lualatex"):
        try:
            engine = _engine_guess(read_text_auto(main_file))
        except Exception:
            engine = "pdflatex"
    return main_file, engine, cfg if isinstance(cfg, dict) else {}, has_cfg


def open_project(root: str | Path) -> Project:
    root = Path(root).resolve()
    if not root.is_dir():
        raise FileNotFoundError("工程文件夹不存在。")
    main_file, engine, cfg, has_cfg = discover_main(root)
    return Project(root=root, main_file=main_file, engine=engine, config=cfg, has_config=has_cfg)


# ---------------------------------------------------------------------------
# Starter templates
# ---------------------------------------------------------------------------
ARTICLE_EN = r"""\documentclass[11pt,a4paper]{article}

\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[margin=25mm]{geometry}
\usepackage{amsmath,amssymb,booktabs,graphicx,xcolor,microtype}
\usepackage[colorlinks=true,linkcolor=blue!55!black,citecolor=blue!55!black,urlcolor=blue!55!black]{hyperref}

\title{\textbf{A Quiet Geometry of Light}\\[4pt]
\large Notes on Observation, Models, and Careful Inference}
\author{Your Name\\[2pt]{\small Your Institution}}
\date{\today}

\begin{document}
\maketitle

\begin{abstract}
This starter manuscript demonstrates a clean, reproducible structure for a short academic paper. Replace the text with your own argument, keep equations and references close to the claims they support, and compile at any time with Ctrl + Enter.
\end{abstract}

\noindent\textbf{Keywords:} scientific writing, reproducibility, typesetting

\section{Introduction}
A good paper begins with a precise question. State what is known, identify the gap, and explain why closing it matters. Citations such as \cite{knuth1984tex} and \cite{lamport1994latex} connect each claim to its source without interrupting the argument.

\section{Method}
Let $x \in \mathbb{R}^{d}$ denote an observation and $f_\theta$ a model indexed by parameters $\theta$. A simple regularised objective is
\begin{equation}
    \mathcal{L}(\theta) = \frac{1}{n}\sum_{i=1}^{n}\left\| f_\theta(x_i) - y_i \right\|_2^2 + \lambda \|\theta\|_2^2,
    \label{eq:objective}
\end{equation}
where $\lambda \ge 0$ controls the strength of the penalty. Every symbol in Eq.~\eqref{eq:objective} should be defined before it is used.

\section{Results}
Table~\ref{tab:example} shows the expected layout of a compact comparison. Use booktabs rules, align numbers by their decimal point, and keep captions self-contained.
\begin{table}[htbp]
    \centering
    \caption{A compact table with clear typographic hierarchy.}
    \label{tab:example}
    \begin{tabular}{lccc}
        \toprule
        Method & Accuracy (\%) & Time (s) & Memory (MB) \\
        \midrule
        Baseline & 81.2 & 12.4 & 420 \\
        Refined  & 86.7 & 14.1 & 455 \\
        Proposed & \textbf{89.3} & 13.8 & 438 \\
        \bottomrule
    \end{tabular}
\end{table}

\section{Discussion}
Interpret the result rather than repeating it. Distinguish what the evidence shows from what it merely suggests, and note the conditions under which the conclusion may fail.

\section{Conclusion}
A strong conclusion returns to the opening question and states one defensible contribution. The source of this template lives in \texttt{main.tex} and can be extended with additional files, figures, and bibliography entries.

\bibliographystyle{plain}
\bibliography{references}

\end{document}
"""

ARTICLE_ZH = r"""\documentclass[11pt,a4paper,fontset=fandol]{ctexart}

\usepackage[margin=25mm]{geometry}
\usepackage{amsmath,amssymb,booktabs,graphicx,xcolor}
\usepackage[colorlinks=true,linkcolor=blue!55!black,citecolor=blue!55!black,urlcolor=blue!55!black]{hyperref}

\title{\textbf{面向时空观测的轻量建模方法}}
\author{作者姓名\\[2pt]{\small 单位名称}}
\date{\today}

\begin{document}
\maketitle

\begin{abstract}
本文给出一个简洁、可复现的中文学术论文起点。摘要应依次说明研究问题、方法、主要结果与结论，避免使用未定义的缩写，并保持每一句都可被正文支撑。
\end{abstract}

\noindent\textbf{关键词：}时空建模；可复现研究；学术写作

\section{引言}
清晰的引言从具体问题出发：已有研究解决了什么，仍缺少什么，以及本文为何值得推进。引用应紧邻所支撑的判断，不宜堆砌。

\section{方法}
设观测为 $x \in \mathbb{R}^{d}$，模型为 $f_\theta$。带正则项的优化目标可写为
\begin{equation}
    \mathcal{L}(\theta) = \frac{1}{n}\sum_{i=1}^{n}\left\| f_\theta(x_i) - y_i \right\|_2^2 + \lambda \|\theta\|_2^2,
    \label{eq:objective}
\end{equation}
其中 $\lambda \ge 0$ 控制正则强度。式~\eqref{eq:objective} 中的每个符号都应在首次出现时给出含义。

\section{结果与分析}
表~\ref{tab:result} 展示了一个紧凑的对比结果。表格采用三线表，图题与表题应能够独立于正文被理解。
\begin{table}[htbp]
    \centering
    \caption{不同方法的性能对比示例。}
    \label{tab:result}
    \begin{tabular}{lccc}
        \toprule
        方法 & 精度（\%） & 耗时（s） & 内存（MB） \\
        \midrule
        基线方法 & 81.2 & 12.4 & 420 \\
        改进方法 & \textbf{89.3} & 13.8 & 438 \\
        \bottomrule
    \end{tabular}
\end{table}

\section{结语}
结语应回到引言提出的问题，概括一项有证据支持的贡献，并说明适用边界与后续工作。编译本模板时请选择 XeLaTeX 引擎。

\begin{thebibliography}{9}
\bibitem{example1} 作者. 示例参考文献[J]. 期刊名称, 2026, 1(1): 1--10.
\bibitem{example2} Author A, Author B. A Reproducible Study[J]. Journal Name, 2025, 12(3): 45--60.
\end{thebibliography}

\end{document}
"""

REPORT_EN = r"""\documentclass[11pt,a4paper]{report}

\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[margin=25mm]{geometry}
\usepackage{amsmath,amssymb,booktabs,graphicx,xcolor}
\usepackage[colorlinks=true,linkcolor=blue!55!black,citecolor=blue!55!black,urlcolor=blue!55!black]{hyperref}

\title{\textbf{Research Report}\\[6pt]\large A Structured Template for Extended Studies}
\author{Your Name\\[2pt]\small Department / Institution}
\date{\today}

\begin{document}
\maketitle

\begin{abstract}
This report template provides a title page, chapters, mathematical notation, cross-references, and a bibliography. Use it for project reports, technical memoranda, or thesis chapters that grow beyond a single article.
\end{abstract}

\tableofcontents

\chapter{Introduction}
\section{Background}
Extended documents benefit from a clear hierarchy. Each chapter should open with a short orientation paragraph before the first section heading.

\section{Objectives}
The report investigates a focused question and documents the evidence needed to evaluate the answer.

\chapter{Methods}
\section{Model formulation}
The central relationship is summarised by
\begin{equation}
    y = f(x; \theta) + \varepsilon, \qquad \mathbb{E}[\varepsilon]=0.
\end{equation}

\section{Evaluation}
Report both the metric and the conditions under which it was measured. A result without context is difficult to interpret.

\chapter{Results and Discussion}
\section{Findings}
Present the primary findings in a logical order, then explain what they imply and where uncertainty remains.

\chapter{Conclusion}
State the contribution in two or three sentences and identify one concrete next step.

\include{chapter2}

\bibliographystyle{plain}
\bibliography{references}

\end{document}
"""

REPORT_EN_CHAPTER = r"""\chapter{Extended Analysis}
\section{Additional details}
This chapter is included from \texttt{chapter2.tex}. Project files can be linked with \verb|\include{chapter2}| so that large documents remain modular and easy to navigate.

\section{Checklist}
\begin{itemize}
    \item Keep each file focused on one chapter or section.
    \item Place figures in a dedicated folder.
    \item Record the main file in the project configuration.
\end{itemize}
"""

SLIDES_EN = r"""\documentclass[aspectratio=169,11pt]{beamer}

\usetheme{Madrid}
\usecolortheme{default}
\setbeamertemplate{navigation symbols}{}
\setbeamertemplate{caption}[numbered]

\title{A Concise Research Story}
\subtitle{From Question to Evidence}
\author{Your Name}
\institute{Your Institution}
\date{\today}

\begin{document}

\begin{frame}
    \titlepage
\end{frame}

\begin{frame}{The question}
    \begin{itemize}
        \item What is known?
        \item What remains uncertain?
        \item What does this study add?
    \end{itemize}
\end{frame}

\begin{frame}{Method at a glance}
    A clear slide usually carries one idea and one equation:
    \begin{equation}
        \mathcal{L}(\theta) = \frac{1}{n}\sum_{i=1}^{n} \ell\bigl(f_\theta(x_i), y_i\bigr).
    \end{equation}
\end{frame}

\begin{frame}{Take-home message}
    \begin{block}{Contribution}
        State the result precisely, then explain why it matters.
    \end{block}
\end{frame}

\end{document}
"""

BLANK_TEX = r"""\documentclass[11pt]{article}

\begin{document}

Hello, ChthollyTeX.

\end{document}
"""

THESIS_ZH = r"""\documentclass[12pt,a4paper,UTF8]{ctexbook}

\usepackage[margin=2.6cm]{geometry}
\usepackage{amsmath,amssymb,booktabs,graphicx,xcolor,microtype}
\usepackage[colorlinks=true,linkcolor=blue!50!black,citecolor=blue!50!black,urlcolor=blue!50!black]{hyperref}

\title{\textbf{论文题目}\\[6pt]\large 副标题：以简洁清晰的方式呈现研究主题}
\author{姓名\\[2pt]\small 学院 · 专业 · 学号}
\date{\today}

\begin{document}

\frontmatter
\maketitle
\tableofcontents

\chapter*{摘要}
\addcontentsline{toc}{chapter}{摘要}
这里写摘要：用一段话交代研究问题、方法、主要结果与结论。摘要应当独立成篇，不引用文献，不出现未定义的缩写。
\\[4pt]
\noindent\textbf{关键词：}关键词一；关键词二；关键词三

\mainmatter
\include{chapter1}
\include{chapter2}

\backmatter
\chapter*{参考文献}
\addcontentsline{toc}{chapter}{参考文献}
\begin{enumerate}
  \item 作者. 文献题名. 期刊或出版社, 年份.
  \item 作者. 另一篇文献题名. 期刊, 年份.
\end{enumerate}

\end{document}
"""

THESIS_ZH_CH1 = r"""% 第一章：独立文件，可单独编辑。修改章标题后会自动更新目录。
\chapter{绪论}

\section{研究背景与意义}
在第一章中交代研究背景、问题来源与核心概念。每个章节都放在单独的 \texttt{.tex} 文件中，结构更清楚，也便于多人协作。

\section{研究内容与方法}
论文的主体通常围绕“问题—方法—结果—讨论”展开。建议先用一段话概括本章安排，再逐节展开。

\begin{itemize}
  \item 研究问题：用一句话写清楚要解决什么。
  \item 研究方法：说明数据来源、模型或实验设计。
  \item 预期贡献：点明与前人工作相比的增量。
\end{itemize}
"""

THESIS_ZH_CH2 = r"""% 第二章：公式、表格与结论。可直接编译查看效果。
\chapter{方法与结果}

\section{数学表达}
行内公式写作 \(f(x)\)，行间公式使用编号环境：
\begin{equation}
  \mathcal{L}(\theta) = \frac{1}{N}\sum_{i=1}^{N} \ell\bigl(f_\theta(x_i), y_i\bigr) + \lambda \lVert \theta \rVert_2^2.
  \label{eq:loss}
\end{equation}

公式 \eqref{eq:loss} 中的第一项是经验风险，第二项是正则化项。

\section{结果汇总}
\begin{table}[htbp]
  \centering
  \caption{主要实验结果对比}
  \label{tab:thesis-results}
  \begin{tabular}{lcc}
    \toprule
    方法 & 指标 A & 指标 B \\
    \midrule
    Baseline & 0.812 & 0.764 \\
    Proposed & 0.879 & 0.831 \\
    \bottomrule
  \end{tabular}
\end{table}

表 \ref{tab:thesis-results} 表明所提方法在两项指标上均取得提升。

\section{本章小结}
回到研究问题，概括本章的关键发现，并在结尾自然过渡到下一章。
"""

MATH_NOTES = r"""\documentclass[11pt,a4paper]{article}

\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[margin=25mm]{geometry}
\usepackage{amsmath,amssymb,amsthm,booktabs,microtype,xcolor}
\usepackage[colorlinks=true,linkcolor=blue!55!black,citecolor=blue!55!black,urlcolor=blue!55!black]{hyperref}

\newtheorem{theorem}{Theorem}[section]
\newtheorem{lemma}[theorem]{Lemma}
\newtheorem{corollary}[theorem]{Corollary}
\theoremstyle{definition}
\newtheorem{definition}[theorem]{Definition}
\newtheorem{example}[theorem]{Example}
\theoremstyle{remark}
\newtheorem{remark}[theorem]{Remark}
\numberwithin{equation}{section}

\title{\textbf{Working Notes on a Mathematical Problem}\\[4pt]
\large Definitions, Theorems, Proofs and Worked Examples}
\author{Your Name\\[2pt]{\small Your Institution}}
\date{\today}

\begin{document}
\maketitle

\begin{abstract}
A short, self-contained note. State the problem, the key idea and the main conclusion in three to five sentences.
\end{abstract}

\section{Setting and definitions}

\begin{definition}[Tight frame]
Let \(\mathcal{H}\) be a finite-dimensional Hilbert space. A family \(\{f_k\}_{k=1}^{m}\) is a tight frame with bound \(A>0\) if
\begin{equation}
  \sum_{k=1}^{m} \left|\langle f, f_k \rangle\right|^2 = A\lVert f\rVert^2
  \qquad \text{for every } f\in\mathcal{H}.
  \label{eq:frame}
\end{equation}
\end{definition}

Equation \eqref{eq:frame} is the central object of these notes.

\section{Main result}

\begin{theorem}[Energy identity]
Suppose \(T\colon \mathcal{H}\to \mathbb{C}^{m}\) is the analysis operator
\(Tf = (\langle f, f_k\rangle)_{k=1}^{m}\). Then \(T\) is a tight frame operator
with bound \(A\) if and only if \(T^{*}T = A\,I_{\mathcal{H}}\).
\end{theorem}

\begin{proof}
For every \(f\in\mathcal{H}\),
\[
  \lVert Tf\rVert_2^2
  = \sum_{k=1}^{m}\left|\langle f,f_k\rangle\right|^2
  = \langle T^{*}Tf, f\rangle .
\]
Comparing this with \eqref{eq:frame} for all \(f\) yields
\(\langle (T^{*}T-AI)f,f\rangle=0\), hence \(T^{*}T=AI_{\mathcal{H}}\).
The converse direction is immediate.
\end{proof}

\begin{example}[A two-point frame]
Take \(f_1 = (1,0)^{\top}\) and \(f_2 = (0,1)^{\top}\). Then
\(\sum_{k=1}^{2}|\langle f,f_k\rangle|^2 = \lVert f\rVert^2\), so \(A=1\).
\end{example}

\begin{remark}
Replace this material with your own definitions, lemmas and calculations.
\end{remark}

\section{Checklist for the next session}
\begin{enumerate}
  \item State every assumption before it is used.
  \item Give each equation a label only when it is referenced later.
  \item Close with a short summary of what remains open.
\end{enumerate}

\end{document}
"""

READING_ZH = r"""\documentclass[11pt,a4paper,UTF8]{ctexart}

\usepackage[margin=2.5cm]{geometry}
\usepackage{amsmath,amssymb,booktabs,xcolor,microtype}
\usepackage[colorlinks=true,linkcolor=blue!50!black,citecolor=blue!50!black,urlcolor=blue!50!black]{hyperref}
\usepackage{tcolorbox}

\newtcolorbox{keybox}[1]{colback=blue!4!white, colframe=blue!45!black,
  boxrule=0.6pt, arc=3mm, left=4mm, right=4mm, top=3mm, bottom=3mm,
  fonttitle=\bfseries, title={#1}}

\title{\textbf{《书名》读书笔记}\\[4pt]\large 章节主题与个人思考}
\author{姓名 · 日期}
\date{\today}

\begin{document}
\maketitle
\tableofcontents

\section{阅读信息}
\begin{itemize}
  \item \textbf{书籍或论文：}作者、题名、版本或期刊。
  \item \textbf{阅读范围：}第几章至第几章。
  \item \textbf{一句话概括：}用一句话写下本次阅读最重要的收获。
\end{itemize}

\section{核心观点}
\begin{keybox}{值得反复回看的三句话}
\begin{enumerate}
  \item 核心观点一：用自己的语言转述，而不是直接摘抄。
  \item 核心观点二：说明它在全书中承担的作用。
  \item 核心观点三：指出你赞同或存疑的地方。
\end{enumerate}
\end{keybox}

\section{概念与推导}
重要概念往往有严格定义。若书中出现定量关系，可以整理为公式：
\begin{equation}
  y = f(x;\theta) + \varepsilon,
  \qquad \mathbb{E}[\varepsilon]=0.
  \label{eq:notes-model}
\end{equation}
式 \eqref{eq:notes-model} 说明观测值由模型部分与随机扰动共同组成。

\section{批判性思考}
\begin{quote}
“阅读不是记住作者说了什么，而是弄清他为什么这样说，以及在什么条件下这句话才成立。”
\end{quote}

围绕上面的判断，可以从三个角度继续追问：
\begin{enumerate}
  \item 论证依赖哪些前提假设？这些假设是否合理？
  \item 证据是否足以支持结论？是否存在其他解释？
  \item 如果把结论迁移到自己的研究问题，需要怎样修改？
\end{enumerate}

\section{行动清单}
\begin{itemize}
  \item[$\square$] 整理三条可复用的方法或观点。
  \item[$\square$] 记录两个尚未理解的问题。
  \item[$\square$] 安排下一次阅读范围与时间。
\end{itemize}

\end{document}
"""

COVER_LETTER = r"""\documentclass[11pt,a4paper]{article}

\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[margin=24mm]{geometry}
\usepackage{xcolor,microtype}
\usepackage[colorlinks=true,urlcolor=blue!50!black]{hyperref}

\definecolor{inkaccent}{HTML}{7A3E5C}
\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\parskip}{9pt}

\begin{document}

{\fontsize{25}{29}\selectfont\bfseries Your Name}\\[3pt]
{\color{inkaccent}\rule{0.18\linewidth}{1.2pt}}\\[5pt]
{\small Your Position · Department · Institution}\\
{\small Email: \href{mailto:you@example.com}{you@example.com} · Web: \href{https://example.com}{example.com}}

\vspace{14pt}
\hfill\today

\vspace{6pt}
Dear Editor,

I am writing to submit our manuscript entitled \textbf{``Manuscript Title''} for consideration as an Article in \textit{Journal Name}.

In this work, we address a problem that matters to the field and present three contributions. First, we formulate a clear and reproducible framework. Second, we provide theoretical guarantees together with empirical validation. Third, we release code and data to support further research. We believe the results will be of interest to the journal's broad readership.

This manuscript is original, has not been published previously, and is not under consideration elsewhere. All authors have approved the submission and declare no competing interests.

Thank you for your time and consideration. I look forward to hearing from you.

\vspace{10pt}
Sincerely,\\[8pt]
\textbf{Your Name}\\
Your Institution

\end{document}
"""

BIB = r"""@book{knuth1984tex,
  author    = {Donald E. Knuth},
  title     = {The {\TeX}book},
  publisher = {Addison-Wesley},
  year      = {1984}
}

@book{lamport1994latex,
  author    = {Leslie Lamport},
  title     = {LaTeX: A Document Preparation System},
  publisher = {Addison-Wesley},
  edition   = {2nd},
  year      = {1994}
}
"""

REPORT_BIB = BIB.replace("@book{knuth1984tex", "@book{knuth1984report").replace("@book{lamport1994latex", "@book{lamport1994report")


# ---------------------------------------------------------------------------
# Additional domain templates (all verified against the bundled TinyTeX)
# ---------------------------------------------------------------------------
LAB_NOTEBOOK_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.3cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{siunitx}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 电子实验记录本}
\fancyhead[R]{\small \today}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\newtcolorbox{note}[1][]{colback=black!3,colframe=black!35,boxrule=0.5pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\newcommand{\blank}[1]{\underline{\hspace{#1}}}
\title{\vspace{-1.1cm}实验记录：\textnormal{实验名称}}
\author{记录人：\blank{3cm}\quad 日期：\blank{2.6cm}\quad 机位/批次：\blank{2.2cm}}
\date{}
\begin{document}
\maketitle

\begin{note}[一、实验目的]
用一两句话说明本次实验要回答的问题，以及预期可验证的判据。
\end{note}

\section*{二、原理与假设}
给出关键公式与适用条件，例如
\begin{equation}
  \bar{x}=\frac{1}{n}\sum_{i=1}^{n}x_i,\qquad
  s=\sqrt{\frac{1}{n-1}\sum_{i=1}^{n}(x_i-\bar{x})^2}.
\end{equation}
写明本次实验依赖的假设（近似条件、环境温湿度、仪器量程等）。

\section*{三、仪器、样品与试剂}
\begin{itemize}
  \item 主要仪器：型号、量程、分辨率、校准日期。
  \item 样品/试剂：编号、纯度、配制日期与浓度。
  \item 环境条件：温度 \SI{23}{\celsius}，相对湿度 \SI{45}{\percent}（按实际填写）。
\end{itemize}

\section*{四、操作步骤}
\begin{enumerate}[label=\arabic*.]
  \item 预处理：……（写明参数与时长）。
  \item 测量：每 \SI{30}{\second} 记录一次，共 10 组。
  \item 复测：更换位置重复 3 次，取平均以降低偶然误差。
\end{enumerate}

\section*{五、原始数据}
\begin{table}[htbp]
  \centering
  \caption{原始测量记录}
  \begin{tabular}{S[table-format=2.0] S[table-format=2.2] S[table-format=1.3] S[table-format=1.3]}
    \toprule
    {序号} & {设定值} & {读数一} & {读数二} \\
    \midrule
    1 & 10.00 & 9.980 & 9.995 \\
    2 & 20.00 & 20.05 & 19.98 \\
    3 & 30.00 & 30.11 & 29.97 \\
    \bottomrule
  \end{tabular}
\end{table}

\section*{六、数据处理}
列出计算过程与中间量；有效数字与不确定度按仪器精度确定：
\[
  u_c=\sqrt{u_A^2+u_B^2},\qquad u_A=\frac{s}{\sqrt{n}}.
\]

\section*{七、误差与讨论}
\begin{itemize}
  \item 系统误差来源：仪器零点、读数视角、环境漂移。
  \item 偶然误差来源：取样位置差异、操作节律。
  \item 改进方案：增加重复次数、交替测量顺序、缩短单次循环时间。
\end{itemize}

\section*{八、结论}
用一句话回答实验目的，并给出支持该结论的关键数值。

\section*{九、下次计划}
待验证的假设、需要补充的数据与预计耗时。

\end{document}
"""

CHEM_REPORT_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.3cm]{geometry}
\usepackage{amsmath}
\usepackage[version=4]{mhchem}
\usepackage{booktabs}
\usepackage{siunitx}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 化学与生物实验报告}
\fancyhead[R]{\small \today}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\newtcolorbox{safety}[1][]{colback=red!3,colframe=red!45,boxrule=0.6pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries\color{red!55!black},title=#1}
\title{实验报告：\textnormal{反应名称}}
\author{姓名：\underline{\hspace{2.6cm}}\quad 学号：\underline{\hspace{2.6cm}}\quad 同组：\underline{\hspace{2.4cm}}}
\date{\today}
\begin{document}
\maketitle

\begin{safety}[安全提示]
佩戴护目镜与手套；强酸强碱在通风橱内操作；废液按类别回收，不得直接倒入水槽。
\end{safety}

\section*{一、实验目的}
制备目标产物并测定产率，验证反应方程式的化学计量关系。

\section*{二、反应原理}
主反应与副反应分别写作
\begin{align}
  \ce{2H2 + O2 &-> 2H2O}, \\
  \ce{NaOH + HCl &-> NaCl + H2O}.
\end{align}
说明反应条件（温度、催化剂、pH）与平衡移动方向。

\section*{三、试剂与仪器}
\begin{table}[htbp]
  \centering
  \caption{主要试剂}
  \begin{tabular}{llS[table-format=1.2]l}
    \toprule
    试剂 & 分子式 & {用量} & 纯度 \\
    \midrule
    氢氧化钠 & \ce{NaOH} & 4.00 & 分析纯 \\
    盐酸 & \ce{HCl} & 10.00 & 分析纯 \\
    硫酸铜 & \ce{CuSO4.5H2O} & 2.50 & 分析纯 \\
    \bottomrule
  \end{tabular}
\end{table}

\section*{四、实验步骤}
\begin{enumerate}[label=\arabic*.]
  \item 称量 \SI{4.00}{\gram} \ce{NaOH}，溶于 \SI{100}{\milli\litre} 去离子水。
  \item 缓慢滴加 \SI{1.0}{\mol\per\litre} \ce{HCl}，控制温度低于 \SI{40}{\celsius}。
  \item 抽滤、洗涤、干燥后称重，记录产物质量。
\end{enumerate}

\section*{五、数据与计算}
理论产量按限量试剂计算：
\[
  m_{\text{理论}}=\frac{n_{\text{限量}}\cdot M_{\text{产物}}}{\nu},\qquad
  \text{产率}=\frac{m_{\text{实测}}}{m_{\text{理论}}}\times 100\%.
\]

\section*{六、结果与讨论}
描述现象（颜色、沉淀、放热），比较实测产率与文献值，分析损失途径（洗涤、转移、结晶不完全）。

\section*{七、结论}
给出产率、纯度与关键观察，说明是否达到实验目的。

\end{document}
"""

ALGO_CS_EN = r"""\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{algorithm}
\usepackage{algpseudocode}
\usepackage{listings}
\usepackage{xcolor}
\usepackage{booktabs}
\usepackage{hyperref}
\lstset{basicstyle=\ttfamily\small,keywordstyle=\color{blue!60!black},
  commentstyle=\color{green!35!black},stringstyle=\color{red!55!black},
  frame=single,breaklines=true,columns=fullflexible}
\newcommand{\bigO}[1]{\mathcal{O}\left(#1\right)}
\title{Algorithm Note: Merge Sort and Its Variants}
\author{Your Name\\ \small Your Institution}
\date{\today}
\begin{document}
\maketitle

\begin{abstract}
A compact note template for computer-science coursework: pseudocode, complexity
analysis, experimental comparison and reproducible code.
\end{abstract}

\section{Problem and Model}
Given a sequence $A[1..n]$, return a permutation sorted in non-decreasing order.
We assume comparisons cost $\Theta(1)$ and the array fits in memory.

\section{Algorithm}
\begin{algorithm}[htbp]
  \caption{Merge sort}
  \begin{algorithmic}[1]
    \Procedure{MergeSort}{$A, l, r$}
      \If{$l \ge r$} \State \Return \EndIf
      \State $m \gets \lfloor (l+r)/2 \rfloor$
      \State \Call{MergeSort}{$A, l, m$}
      \State \Call{MergeSort}{$A, m+1, r$}
      \State \Call{Merge}{$A, l, m, r$}
    \EndProcedure
  \end{algorithmic}
\end{algorithm}

\section{Complexity}
The recurrence $T(n)=2T(n/2)+\Theta(n)$ solves to $T(n)=\Theta(n\log n)$ by the
master theorem. Space usage is $\Theta(n)$ for the auxiliary buffer.

\begin{table}[htbp]
  \centering
  \caption{Comparison of sorting strategies}
  \begin{tabular}{lccc}
    \toprule
    Algorithm & Best & Average & Worst \\
    \midrule
    Insertion & $\bigO{n}$ & $\bigO{n^2}$ & $\bigO{n^2}$ \\
    Merge & $\bigO{n\log n}$ & $\bigO{n\log n}$ & $\bigO{n\log n}$ \\
    Quick & $\bigO{n\log n}$ & $\bigO{n\log n}$ & $\bigO{n^2}$ \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Implementation}
\begin{lstlisting}[language=Python]
def merge_sort(items):
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    left, right = merge_sort(items[:mid]), merge_sort(items[mid:])
    return merge(left, right)
\end{lstlisting}

\section{Correctness}
Induction on $n$: the two halves are sorted by the inductive hypothesis, and the
merge step preserves order, hence the whole array is sorted.

\section{Conclusion}
State the achieved complexity, the empirical speed-up and any limitation.

\end{document}
"""

DATA_REPORT_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.4cm]{geometry}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{siunitx}
\usepackage{enumitem}
\usepackage{listings}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{hyperref}
\setlist{nosep,leftmargin=2em}
\lstset{basicstyle=\ttfamily\small,frame=single,breaklines=true,
  keywordstyle=\color{blue!60!black},commentstyle=\color{green!35!black}}
\newtcolorbox{repro}[1][]{colback=blue!3,colframe=blue!35,boxrule=0.5pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\title{数据分析报告：\textnormal{主题}}
\author{分析人：\underline{\hspace{3cm}}\quad 版本：v0.1\quad 日期：\today}
\date{}
\begin{document}
\maketitle

\begin{repro}[可复现声明]
数据文件、脚本与随机种子均随报告归档；所有图表可由 \texttt{make all} 重新生成。
\end{repro}

\section{数据来源与口径}
说明数据来源、采集时间、样本量与缺失处理方式，并给出字段定义。

\begin{table}[htbp]
  \centering
  \caption{变量说明}
  \begin{tabular}{lll}
    \toprule
    变量 & 含义 & 单位/取值 \\
    \midrule
    \texttt{id} & 样本编号 & 字符串 \\
    \texttt{y} & 响应变量 & \si{\micro\gram\per\litre} \\
    \texttt{x1} & 主解释变量 & \si{\metre} \\
    \bottomrule
  \end{tabular}
\end{table}

\section{方法}
\begin{enumerate}[label=\arabic*.]
  \item 描述性统计：均值、标准差、分位数与异常值检查。
  \item 建模：以最小二乘为例，
  \[
    \hat{\beta}=(X^{\mathsf T}X)^{-1}X^{\mathsf T}y .
  \]
  \item 验证：五折交叉验证，报告 $R^2$ 与 RMSE。
\end{enumerate}

\section{结果}
\begin{table}[htbp]
  \centering
  \caption{主要结果}
  \begin{tabular}{S[table-format=2.2] S[table-format=1.3] S[table-format=1.3]}
    \toprule
    {模型} & {$R^2$} & {RMSE} \\
    \midrule
    1.00 & 0.812 & 0.341 \\
    2.00 & 0.874 & 0.262 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{代码与运行环境}
\begin{lstlisting}[language=Python]
import pandas as pd
df = pd.read_csv("data/sample.csv")
print(df.describe())
\end{lstlisting}

\section{讨论与局限}
指出样本代表性、共线性、时间漂移等风险，并说明结论的适用边界。

\section{结论与建议}
用三条要点总结发现、决策建议与后续验证计划。

\end{document}
"""

LIT_REVIEW_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.4cm]{geometry}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{array}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{hyperref}
\setlist{nosep,leftmargin=2em}
\newtcolorbox{gap}[1][]{colback=orange!3,colframe=orange!45,boxrule=0.5pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\title{文献综述：\textnormal{研究主题}}
\author{姓名：\underline{\hspace{3cm}}\quad 课程/导师：\underline{\hspace{3cm}}}
\date{\today}
\begin{document}
\maketitle

\section{检索策略}
说明数据库（Web of Science、Scopus、CNKI）、检索式、时间范围与纳入排除标准，
并给出最终纳入文献数量。

\section{文献矩阵}
\begin{longtable}{p{2.6cm}p{1.4cm}p{2.6cm}p{2.4cm}p{4.2cm}}
  \caption{核心文献对照表}\\
  \toprule
  作者（年份） & 方法 & 数据/样本 & 主要结论 & 局限 \\
  \midrule
  \endfirsthead
  \toprule
  作者（年份） & 方法 & 数据/样本 & 主要结论 & 局限 \\
  \midrule
  \endhead
  Smith (2021) & 回归 & 320 站点 & 显著正相关 & 空间自相关未处理 \\
  Li 等 (2023) & 随机森林 & 10 年遥感 & 非线性阈值 & 缺少地面验证 \\
  Wang (2024) & 元分析 & 48 篇 & 效应量中等 & 发表偏倚 \\
  \bottomrule
\end{longtable}

\section{主题综述}
\subsection{共识}
概括已被多项研究支持的主要结论。

\subsection{分歧}
说明样本、口径或方法差异造成的结论冲突，避免简单罗列。

\subsection{方法演进}
从传统统计到机器学习再到机理模型，指出各自的适用边界。

\begin{gap}[研究空白]
指出尚未回答的问题、数据缺口与可检验的假设，作为后续研究起点。
\end{gap}

\section{结论}
用一段话收束综述，明确本文的问题定位。

\begin{thebibliography}{99}
\bibitem{smith2021} Smith J. A study of environmental gradients[J]. Journal of Examples, 2021, 12(3): 45--67.
\bibitem{li2023} Li M, Chen Y. Machine learning for spatial estimation[J]. Remote Sensing Letters, 2023, 14(2): 101--115.
\bibitem{wang2024} Wang L. A meta-analysis of published effects[J]. Reviews in Example Science, 2024, 8(1): 1--20.
\end{thebibliography}

\end{document}
"""

EXAM_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.2cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{enumitem}
\usepackage{booktabs}
\usepackage{fancyhdr}
\usepackage{tcolorbox}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 课程名称\quad 2026 年秋季学期}
\fancyhead[R]{\small 姓名：\underline{\hspace{2.2cm}}\quad 学号：\underline{\hspace{2.6cm}}}
\fancyfoot[C]{\small 第 \thepage\ 页\quad 共 \pageref{LastPage} 页}
\usepackage{lastpage}
\setlist{nosep,leftmargin=2em}
\newcounter{qno}
\newenvironment{question}{\refstepcounter{qno}\par\medskip\noindent\textbf{第 \theqno 题}\quad}{\par\medskip}
\newcommand{\score}[1]{\hfill\textbf{（#1 分）}}
\newcommand{\answerlines}[1]{\par\vspace{0.4em}\foreach \x in {1,...,#1}{\noindent\makebox[\linewidth]{\dotfill}\par}}
\usepackage{pgffor}
\title{\vspace{-1.2cm}期中考试试卷}
\author{考试时间：120 分钟\qquad 满分：100 分\qquad 闭卷}
\date{}
\begin{document}
\maketitle

\begin{tcolorbox}[colback=black!3,colframe=black!35,boxrule=0.5pt,arc=2pt]
\textbf{考生须知：}答题前请在密封线内填写姓名与学号；答案写在指定区域，
字迹清晰；计算结果保留两位小数；不得使用具有通信功能的计算设备。
\end{tcolorbox}

\section*{一、选择题（每题 4 分，共 20 分）}
\begin{question}\score{4}
下列哪一项最准确地描述了该概念？
\begin{enumerate}[label=\Alph*.,itemsep=2pt]
  \item 选项一 \quad \item 选项二 \quad \item 选项三 \quad \item 选项四
\end{enumerate}
\end{question}

\section*{二、填空题（每空 3 分，共 15 分）}
\begin{question}\score{15}
设 $f(x)=x^2-2x+1$，则 $f'(x)=$\underline{\hspace{3cm}}，最小值点为\underline{\hspace{2cm}}。
\end{question}

\section*{三、计算题（每题 10 分，共 40 分）}
\begin{question}\score{10}
求解方程 $2x^2-5x+3=0$，并说明判别式的意义。
\answerlines{6}
\end{question}

\section*{四、论述题（25 分）}
\begin{question}\score{25}
结合课程内容，论述该方法的适用条件与局限，并给出一个可验证的改进思路。
\answerlines{10}
\end{question}

\begin{table}[htbp]
  \centering
  \begin{tabular}{lccccc}
    \toprule
    题号 & 一 & 二 & 三 & 四 & 总分 \\
    \midrule
    得分 & & & & & \\
    \bottomrule
  \end{tabular}
\end{table}

\end{document}
"""

POSTER_A1 = r"""\documentclass[11pt]{ctexart}
\usepackage[paperwidth=594mm,paperheight=841mm,margin=16mm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{graphicx}
\usepackage[hidelinks]{hyperref}
\pagestyle{empty}
\definecolor{brandA}{HTML}{7A1F35}
\definecolor{brandB}{HTML}{1D2B53}
\newcommand{\blocktitle}[1]{\textbf{\large #1}\par\vspace{2mm}}
\newtcolorbox{panel}[1][]{colback=white,colframe=brandB!25,boxrule=0.8pt,arc=3pt,
  left=8mm,right=8mm,top=6mm,bottom=6mm,fonttitle=\bfseries,title=#1}
\newenvironment{threecol}{\noindent\begin{minipage}[t]{0.317\textwidth}}{\end{minipage}}
\begin{document}

\begin{tcolorbox}[colback=brandA,colframe=brandA,coltext=white,arc=4pt,left=10mm,right=10mm,top=9mm,bottom=9mm]
  {\fontsize{30}{34}\selectfont\bfseries 学术海报标题：一项可复现的研究}\\[3mm]
  {\large 作者一\textsuperscript{1}，作者二\textsuperscript{2}，通讯作者\textsuperscript{1}}\\[2mm]
  {\normalsize \textsuperscript{1}单位名称 \quad \textsuperscript{2}合作单位 \quad 邮箱：name@example.edu}
\end{tcolorbox}

\vspace{6mm}
\begin{threecol}
\begin{panel}[研究背景]
说明问题的重要性与现有缺口：一句话动机 + 两条关键事实。
\vspace{2mm}

\begin{itemize}
  \item 事实一：给出数值与来源。
  \item 事实二：指出现有方法的局限。
\end{itemize}
\end{panel}

\vspace{6mm}
\begin{panel}[研究问题]
\begin{enumerate}
  \item 核心问题是什么？
  \item 可检验的假设是什么？
\end{enumerate}
\end{panel}

\vspace{6mm}
\begin{panel}[数据与方法]
数据来源、样本量、时间范围；方法流程用三段式描述。
\[
  \hat{y}=f(\mathbf{x};\theta),\qquad
  \min_{\theta}\ \sum_{i=1}^{n}\left(y_i-\hat{y}_i\right)^2 .
\]
\end{panel}
\end{threecol}\hfill
\begin{threecol}
\begin{panel}[主要结果]
\begin{center}\small
  \begin{tabular}{lcc}
    \toprule
    模型 & $R^2$ & RMSE \\
    \midrule
    基线 & 0.71 & 0.42 \\
    本文 & 0.87 & 0.26 \\
    \bottomrule
  \end{tabular}
\end{center}
用一句话概括最重要的发现，并给出置信区间或效应量。
\end{panel}

\vspace{6mm}
\begin{panel}[图示占位]
\centering
\fbox{\parbox[c][62mm][c]{0.86\linewidth}{\centering 在此插入结果图\\（建议 300 dpi 以上矢量或高分辨率位图）}}
\end{panel}

\vspace{6mm}
\begin{panel}[讨论]
解释机制、比较文献值，说明与既有结论的一致与差异。
\end{panel}
\end{threecol}\hfill
\begin{threecol}
\begin{panel}[结论]
\begin{itemize}
  \item 结论一：可量化的主要贡献。
  \item 结论二：适用边界。
  \item 结论三：实践启示。
\end{itemize}
\end{panel}

\vspace{6mm}
\begin{panel}[局限与展望]
诚实说明样本、方法或外推的限制，给出下一步验证计划。
\end{panel}

\vspace{6mm}
\begin{panel}[参考文献]
\small
\begin{enumerate}
  \item Author A, Author B. Title of the paper. \emph{Journal}, 2024, 12(3): 45--67.
  \item Author C. Title of the preprint. arXiv:2401.00000, 2024.
\end{enumerate}
\end{panel}

\vspace{6mm}
\begin{panel}[致谢]
感谢基金项目、数据提供方与实验协助者。
\end{panel}
\end{threecol}

\end{document}
"""

CV_EN = r"""\documentclass[10.5pt]{article}
\usepackage[a4paper,margin=1.9cm]{geometry}
\usepackage{titlesec}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage[hidelinks]{hyperref}
\usepackage{fontawesome5}
\definecolor{ink}{HTML}{1D2B53}
\titleformat{\section}{\large\bfseries\color{ink}}{}{0em}{}[\vspace{-2pt}\titlerule]
\titlespacing*{\section}{0pt}{9pt}{5pt}
\setlist[itemize]{nosep,leftmargin=1.35em,label=\textbullet}
\pagestyle{empty}
\newcommand{\entry}[4]{\noindent\textbf{#1}\hfill #2\\[1pt]#3\hfill\textit{#4}\par\vspace{3pt}}
\begin{document}

{\fontsize{22}{26}\selectfont\bfseries Your Name}\\[2pt]
{\color{ink}\large Ph.D. Candidate in Geoinformatics}\\[3pt]
\small \faEnvelope\ \href{mailto:name@example.edu}{name@example.edu} \quad
\faGlobe\ example.edu/\~{}name \quad \faMapMarker*\ Nanjing, China

\section{Research Interests}
Remote sensing retrieval, radiative transfer modelling, machine learning for
vegetation parameters, reproducible geospatial pipelines.

\section{Education}
\entry{Ph.D. in Cartography and Geographic Information Science}{2026--present}{Nanjing Normal University}{Nanjing}
\entry{B.Sc. in Geographic Information Science}{2022--2026}{Your University}{City}

\section{Publications}
\begin{itemize}
  \item \textbf{Your Name}, Coauthor A, Coauthor B. Title of the paper.
        \emph{Journal Name}, 2025, 12(3): 45--67. (co-first author)
  \item Coauthor A, \textbf{Your Name}. Title of the second paper.
        \emph{Remote Sensing}, 2025, 17(4): 1234.
\end{itemize}

\section{Projects}
\entry{National Natural Science Foundation Project}{2025--2028}{Core member: model development and validation}{China}
\entry{Provincial Remote Sensing Survey}{2024--2025}{Data pipeline and accuracy assessment}{China}

\section{Skills}
\begin{itemize}
  \item Programming: Python (NumPy, pandas, PyTorch), MATLAB, \LaTeX, Git.
  \item Methods: radiative transfer models, retrieval inversion, spatial statistics.
  \item Languages: Chinese (native), English (CET-6, academic writing).
\end{itemize}

\section{Awards}
\begin{itemize}
  \item National Scholarship, 2025.
  \item Best Student Paper Award, Conference on Geoscience, 2024.
\end{itemize}

\section{Referees}
Available on request.

\end{document}
"""

APA_REPORT_EN = r"""\documentclass[12pt]{article}
\usepackage[letterpaper,margin=1in]{geometry}
\usepackage{setspace}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage[hidelinks]{hyperref}
\doublespacing
\setlength{\parindent}{0.5in}
\setlength{\parskip}{0pt}
\newcommand{\levelone}[1]{\begin{center}\textbf{#1}\end{center}}
\newcommand{\leveltwo}[1]{\noindent\textbf{#1}\par}
\pagestyle{plain}
\begin{document}

\begin{titlepage}
  \centering
  \vspace*{2.2in}
  {\large Title of the Paper: A Descriptive Subtitle\par}
  \vspace{1.4in}
  {\large Author Name\par}
  {\large Department, University\par}
  {\large Course Number and Name\par}
  {\large Instructor Name\par}
  \vfill
  {\large \today\par}
\end{titlepage}

\pagenumbering{arabic}
\begin{center}\textbf{Abstract}\end{center}
\noindent
Write a single paragraph of 150--250 words stating the problem, method, key
results with effect sizes, and the main conclusion. Do not indent the abstract.

\vspace{0.4in}
\noindent\textbf{\textit{Keywords:}} keyword one, keyword two, keyword three

\newpage
\levelone{Title of the Paper: A Descriptive Subtitle}
Opening paragraph introduces the topic, states the research question and ends
with the purpose of the study (Author, Year; Author, Year).

\levelone{Method}
\leveltwo{Participants}
Describe the sample, recruitment and inclusion criteria.

\leveltwo{Materials and Procedure}
Describe instruments, procedure and analysis plan, including the model
\begin{equation}
  y_i=\beta_0+\beta_1 x_i+\varepsilon_i .
\end{equation}

\levelone{Results}
Report descriptive statistics in Table~\ref{tab:desc} and inferential results in
text with exact statistics, $p$ values and confidence intervals.

\begin{table}[htbp]
  \centering
  \caption{Descriptive Statistics and Correlations}
  \label{tab:desc}
  \begin{tabular}{lccc}
    \toprule
    Variable & $M$ & $SD$ & 1 \\
    \midrule
    1. Outcome & 3.42 & 0.81 & -- \\
    2. Predictor & 4.05 & 0.66 & .42** \\
    \bottomrule
  \end{tabular}
\end{table}

\levelone{Discussion}
Interpret the findings, compare them with prior work, and state limitations and
implications for practice.

\newpage
\levelone{References}
\begingroup
\setlength{\parindent}{0pt}
\setlength{\hangindent}{0.5in}
Author, A. A., \& Author, B. B. (2023). Title of the article. \emph{Journal
Name}, \emph{12}(3), 45--67. https://doi.org/10.0000/example\\
Author, C. C. (2024). \emph{Title of the book} (2nd ed.). Publisher.\\
\endgroup

\end{document}
"""

PROPOSAL_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.4cm]{geometry}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{hyperref}
\setlist{nosep,leftmargin=2em}
\newtcolorbox{goal}[1][]{colback=teal!3,colframe=teal!45,boxrule=0.5pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\title{研究计划书：\textnormal{项目名称}}
\author{申请人：\underline{\hspace{3cm}}\quad 单位：\underline{\hspace{4cm}}\quad 日期：\today}
\date{}
\begin{document}
\maketitle

\begin{goal}[一句话摘要]
用不超过 80 字说明研究对象、关键方法与预期产出。
\end{goal}

\section{立项依据}
\subsection{研究背景}
说明国家需求或学科前沿，用两到三条有出处的数据支撑。

\subsection{国内外研究现状}
按方法路线归纳已有工作，指出共识、分歧与尚未解决的问题。

\subsection{科学问题}
凝练 1--2 个可检验的科学问题，避免空泛表述。

\section{研究内容与目标}
\begin{enumerate}[label=\arabic*.]
  \item 内容一：数据与样本构建。
  \item 内容二：模型或机理发展。
  \item 内容三：验证、不确定度评估与外推。
\end{enumerate}
对应目标应可量化，例如精度提升幅度、覆盖范围或样本规模。

\section{研究方案与技术路线}
\subsection{总体思路}
用“数据—方法—验证—应用”四段式描述，必要时给出公式：
\[
  \hat{\theta}=\arg\min_{\theta}\ \mathcal{L}\left(y, f(x;\theta)\right)+\lambda\Omega(\theta).
\]

\subsection{关键技术}
列出 2--3 项关键技术及可行性依据（预实验、已有平台、团队基础）。

\subsection{可行性分析}
从数据、方法、平台与人员四方面说明，每方面给出证据。

\section{进度安排}
\begin{table}[htbp]
  \centering
  \caption{年度研究计划}
  \begin{tabular}{p{2.4cm}p{6.2cm}p{4.2cm}}
    \toprule
    时间 & 工作内容 & 阶段成果 \\
    \midrule
    第 1 年 & 数据整编、方法预研 & 数据集与技术报告 \\
    第 2 年 & 模型构建与验证 & 学术论文 1--2 篇 \\
    第 3 年 & 区域应用与推广 & 论文与软件著作权 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{预期成果}
论文、专利或软著、数据集、人才培养与平台建设，逐项写明数量与质量要求。

\section{研究基础与条件}
列出前期论文、已获数据、实验平台与团队分工。

\section{经费预算（简表）}
\begin{table}[htbp]
  \centering
  \begin{tabular}{lrl}
    \toprule
    科目 & 金额（万元） & 说明 \\
    \midrule
    数据采集 & 6.0 & 野外与遥感数据购置 \\
    计算资源 & 4.0 & 服务器机时与存储 \\
    差旅与会议 & 3.0 & 学术交流 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{风险与应对}
列出 2--3 项主要风险（数据获取、方法失效、进度延误）与对应的替代方案。

\end{document}
"""


TEMPLATES = {
    "article_en": {
        "title": "英文学术论文", "badge": "ARTICLE", "desc": "完整摘要、公式、三线表与 BibTeX 引用", "engine": "pdflatex",
        "files": {"main.tex": ARTICLE_EN, "references.bib": BIB},
    },
    "article_zh": {
        "title": "中文学术论文", "badge": "中文 · XeLaTeX", "desc": "ctex 中文排版，内置 Fandol 宋体与黑体", "engine": "xelatex",
        "files": {"main.tex": ARTICLE_ZH},
    },
    "thesis_zh": {
        "title": "中文学位论文", "badge": "THESIS", "desc": "封面、摘要、目录、拆分章节与参考文献，适合毕业论文", "engine": "xelatex",
        "files": {"main.tex": THESIS_ZH, "chapter1.tex": THESIS_ZH_CH1, "chapter2.tex": THESIS_ZH_CH2},
    },
    "report": {
        "title": "研究报告 / 学位论文", "badge": "REPORT", "desc": "标题页、目录、章节拆分与参考文献", "engine": "pdflatex",
        "files": {"main.tex": REPORT_EN, "chapter2.tex": REPORT_EN_CHAPTER, "references.bib": REPORT_BIB},
    },
    "math_notes": {
        "title": "数理推导与定理", "badge": "MATH", "desc": "定义、定理、证明与例题环境，适合数学与理工笔记", "engine": "pdflatex",
        "files": {"main.tex": MATH_NOTES},
    },
    "slides": {
        "title": "学术演示文稿", "badge": "BEAMER", "desc": "16:9 学术报告幻灯片，可直接编译", "engine": "pdflatex",
        "files": {"main.tex": SLIDES_EN},
    },
    "reading_zh": {
        "title": "读书笔记", "badge": "NOTES", "desc": "重点卡片、概念推导、批判性思考与行动清单，适合课程报告", "engine": "xelatex",
        "files": {"main.tex": READING_ZH},
    },
    "cover_letter": {
        "title": "学术信函 / 投稿信", "badge": "LETTER", "desc": "简洁的英文 Cover Letter 版式，替换姓名即可使用", "engine": "pdflatex",
        "files": {"main.tex": COVER_LETTER},
    },
    "blank": {
        "title": "极简空白文档", "badge": "BLANK", "desc": "只有文档骨架，从第一行开始自由写作", "engine": "pdflatex",
        "files": {"main.tex": BLANK_TEX},
    },
    "lab_notebook_zh": {
        "title": "电子实验记录本", "badge": "LAB · XeLaTeX", "desc": "目的、原理、步骤、原始数据与误差讨论的规范记录格式", "engine": "xelatex",
        "files": {"main.tex": LAB_NOTEBOOK_ZH},
    },
    "chem_report_zh": {
        "title": "化学 / 生物实验报告", "badge": "CHEM", "desc": "mhchem 反应式、安全提示、产率计算与结果讨论", "engine": "xelatex",
        "files": {"main.tex": CHEM_REPORT_ZH},
    },
    "algo_notes_en": {
        "title": "计算机算法笔记", "badge": "CS", "desc": "伪代码、复杂度对照表、代码清单与正确性证明", "engine": "pdflatex",
        "files": {"main.tex": ALGO_CS_EN},
    },
    "data_report_zh": {
        "title": "数据分析与复现报告", "badge": "DATA", "desc": "变量说明、三线表、代码片段与可复现声明", "engine": "xelatex",
        "files": {"main.tex": DATA_REPORT_ZH},
    },
    "lit_review_zh": {
        "title": "文献综述", "badge": "REVIEW", "desc": "检索策略、文献矩阵长表、研究空白卡片与参考文献", "engine": "xelatex",
        "files": {"main.tex": LIT_REVIEW_ZH},
    },
    "exam_zh": {
        "title": "试卷 / 习题集", "badge": "EXAM", "desc": "题目与分值环境、答题横线、页眉页脚与评分表", "engine": "xelatex",
        "files": {"main.tex": EXAM_ZH},
    },
    "poster_a1": {
        "title": "学术海报（A1）", "badge": "POSTER", "desc": "A1 竖版三栏布局，含标题带、结果表与图示占位", "engine": "xelatex",
        "files": {"main.tex": POSTER_A1},
    },
    "cv_en": {
        "title": "学术简历（英文）", "badge": "CV", "desc": "教育、论文、项目与技能紧凑版式，一页可打印", "engine": "pdflatex",
        "files": {"main.tex": CV_EN},
    },
    "apa_report_en": {
        "title": "APA 英文课程论文", "badge": "APA", "desc": "标题页、摘要、双倍行距与悬挂缩进参考文献", "engine": "pdflatex",
        "files": {"main.tex": APA_REPORT_EN},
    },
    "proposal_zh": {
        "title": "研究计划 / 开题报告", "badge": "PROPOSAL", "desc": "立项依据、技术路线、进度表、预期成果与经费预算", "engine": "xelatex",
        "files": {"main.tex": PROPOSAL_ZH},
    },
}

# Domain and journal-standard templates live in small dedicated packs so the
# core catalogue stays readable: 5 international classes/layouts + 7 Chinese
# domain templates, all compiled offline with the bundled TinyTeX.
TEMPLATES.update(EXTRA_TEMPLATES)
# Complete publisher/journal packages shipped locally (IEEE, Elsevier, Nature/Springer, MDPI, Frontiers, Science).
TEMPLATES.update(journal_templates.template_entries())


def create_project(parent_dir: str | Path, name: str, template_key: str = "article_en") -> Project:
    if not valid_project_name(name):
        raise ValueError("工程名称包含无效字符，请使用字母、数字、中文、空格、短横线或下划线。")
    if template_key not in TEMPLATES:
        template_key = "article_en"
    tpl = TEMPLATES[template_key]
    parent = Path(parent_dir).resolve()
    parent.mkdir(parents=True, exist_ok=True)
    root = parent / name
    if root.exists():
        if any(root.iterdir()):
            raise FileExistsError("同名文件夹已存在且不为空，请更换名称或位置。")
    root.mkdir(parents=True, exist_ok=True)
    journal_id = tpl.get("journal_id")
    extra_config = {"template": template_key}
    if journal_id:
        # Publisher templates ship complete binary + text packages in assets.
        journal_templates.materialize_project(root, journal_id, overwrite=False)
        extra_config["journal_template"] = journal_id
        extra_config["publisher"] = tpl.get("publisher_en") or tpl.get("publisher") or ""
    else:
        for rel, content in tpl["files"].items():
            write_text_utf8(root / rel, content)
    project = Project(root=root.resolve(), main_file=(root / "main.tex").resolve(), engine=tpl["engine"])
    project.save_config(extra=extra_config)
    return project
