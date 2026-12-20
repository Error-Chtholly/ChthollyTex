"""Assemble the complete offline publisher template library shipped with ChthollyTeX.

Sources are fetched from official publisher / CTAN distribution archives into
``_chtholly_work/cache/publisher_templates`` (see README in that folder for the
exact upstream URLs).  This script only assembles deterministic local assets;
it never downloads anything at build time.  Run it again after refreshing the
cache.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"D:\minitexlive\_chtholly_work")
CACHE = ROOT / "cache" / "publisher_templates"
UNPACKED = CACHE / "unpacked"
OUT = ROOT / "app" / "assets" / "publisher_templates"

ORCIDLINK_FILES = ["orcidlink.sty", "orcidlink.dtx", "orcidlink.ins"]

REFERENCES_BIB = r"""@book{knuth1984tex,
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

@article{smith2024template,
  author  = {Smith, Jane and Li, Wei},
  title   = {Reproducible Manuscript Preparation with Publisher LaTeX Templates},
  journal = {Journal of Scholarly Typesetting},
  year    = {2024},
  volume  = {12},
  number  = {3},
  pages   = {45--67},
  doi     = {10.1000/example.2024.001}
}
"""

IEEE_JOURNAL_MAIN = r"""% IEEEtran journal manuscript starter (complete offline template)
% Class and bibliography style: IEEEtran.cls / IEEEtran.bst (shipped in this project)
% ORCID support: orcidlink.sty (also shipped in this project)
\documentclass[journal]{IEEEtran}

\IfFileExists{orcidlink.sty}{\usepackage{orcidlink}}{}
\providecommand{\orcidlink}[1]{}
\newcommand{\showorcid}[1]{\,\orcidlink{#1}}

\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{graphicx}
\usepackage{xcolor}
\usepackage{hyperref}
\hypersetup{colorlinks=true,linkcolor=blue!55!black,citecolor=blue!55!black,urlcolor=blue!55!black}

\title{A Reproducible IEEE Journal Manuscript Prepared with \LaTeX}

\author{First Author\,\showorcid{0000-0002-1825-0097}%
  \thanks{Manuscript prepared with the ChthollyTeX IEEE journal template.}%
  \and
  Second Author\,\showorcid{0000-0001-5109-3700}%
  \thanks{Both authors are with the Department of Example Science, Example University, City, Country (e-mail: author@example.edu).}}

\begin{document}
\maketitle

\begin{abstract}
This starter manuscript demonstrates the complete IEEE journal structure: title and author block with ORCID, abstract, index terms, numbered sections, equations, tables, figures, and IEEEtran BibTeX references. Replace the sample text with your own contribution and compile with pdfLaTeX.
\end{abstract}

\begin{IEEEkeywords}
Academic publishing, \LaTeX, reproducibility, template
\end{IEEEkeywords}

\section{Introduction}
A strong introduction states the problem, positions it within prior work \cite{knuth1984tex, lamport1994latex}, and summarises the contribution. Citations use IEEE numeric style and are resolved through \texttt{IEEEtran.bst}.

\section{Method}
Let $x_i$ denote observation $i$ and $f_\theta$ a parameterised model. A regularised objective is
\begin{equation}
  \mathcal{L}(\theta) = \frac{1}{n}\sum_{i=1}^{n}\left\|f_\theta(x_i)-y_i\right\|_2^2 + \lambda\|\theta\|_2^2,
  \label{eq:objective}
\end{equation}
where $\lambda \ge 0$ controls regularisation strength.

\section{Results}
Table~\ref{tab:comparison} summarises representative results. Replace these numbers with your measured values.
\begin{table}[t]
  \centering
  \caption{Comparison of representative methods.}
  \label{tab:comparison}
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

\section{Conclusion}
Summarise the evidence in one concise paragraph and state the main limitation and future direction.

\bibliographystyle{IEEEtran}
\bibliography{references}

\end{document}
"""

IEEE_CONFERENCE_MAIN = r"""% IEEEtran conference manuscript starter (complete offline template)
\documentclass[conference]{IEEEtran}
\IfFileExists{orcidlink.sty}{\usepackage{orcidlink}}{}
\providecommand{\orcidlink}[1]{}
\newcommand{\showorcid}[1]{\,\orcidlink{#1}}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{graphicx}
\usepackage{xcolor}
\usepackage{hyperref}
\hypersetup{colorlinks=true,linkcolor=blue!55!black,citecolor=blue!55!black,urlcolor=blue!55!black}

\title{A Reproducible IEEE Conference Paper Prepared with \LaTeX}

\author{\IEEEauthorblockN{First Author\showorcid{0000-0002-1825-0097}}
\IEEEauthorblockA{Department of Example Science\\ Example University\\ City, Country\\ author@example.edu}
\and
\IEEEauthorblockN{Second Author}
\IEEEauthorblockA{Department of Example Science\\ Example University\\ City, Country\\ coauthor@example.edu}}

\begin{document}
\maketitle

\begin{abstract}
This conference starter contains the standard IEEEtran two-column layout, ORCID-enabled author block, equations, tables, and BibTeX citations. Replace the sample material with your paper and compile with pdfLaTeX.
\end{abstract}

\begin{IEEEkeywords}
Conference paper, \LaTeX, IEEEtran, reproducibility
\end{IEEEkeywords}

\section{Introduction}
Introduce the problem and cite foundational references \cite{knuth1984tex, smith2024template}. State the contribution clearly in the final paragraph.

\section{Approach}
For an input $x$ and parameters $\theta$, consider
\begin{equation}
  \hat{y} = f_\theta(x), \qquad
  \mathcal{L}(\theta)=\sum_{i=1}^{n}\ell\bigl(f_\theta(x_i),y_i\bigr).
  \label{eq:loss}
\end{equation}

\section{Experiments}
Report quantitative comparisons in Table~\ref{tab:results}.
\begin{table}[t]
  \centering
  \caption{Representative comparison.}
  \label{tab:results}
  \begin{tabular}{lcc}
    \toprule
    Method & Score & Time (s) \\
    \midrule
    Baseline & 0.812 & 12.4 \\
    Proposed & \textbf{0.893} & 13.8 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Conclusion}
Close with the main finding, its scope, and one concrete next step.

\bibliographystyle{IEEEtran}
\bibliography{references}

\end{document}
"""

ELSARTICLE_MAIN = r"""% Elsevier elsarticle starter (complete offline template, including ORCID support)
\documentclass[preprint,12pt]{elsarticle}
\IfFileExists{orcidlink.sty}{\usepackage{orcidlink}}{}
\providecommand{\orcidlink}[1]{}
\newcommand{\showorcid}[1]{\,\orcidlink{#1}}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{graphicx}
\usepackage{hyperref}
\hypersetup{colorlinks=true,linkcolor=blue!55!black,citecolor=blue!55!black,urlcolor=blue!55!black}

\journal{Journal of Example Study}

\begin{document}
\begin{frontmatter}

\title{A Reproducible Elsevier Manuscript Prepared with \LaTeX}

\author[inst1]{First Author\showorcid{0000-0002-1825-0097}}
\affiliation[inst1]{organization={Department of Example Science, Example University},
  city={Example City}, country={Example Country}}

\author[inst2]{Second Author}
\affiliation[inst2]{organization={Institute of Example Research},
  city={Example City}, country={Example Country}}

\begin{abstract}
This starter manuscript demonstrates the Elsevier \texttt{elsarticle} class with ORCID author metadata, a structured front matter, numbered sections, equations, tables, and BibTeX citations using \texttt{elsarticle-num.bst}.
\end{abstract}

\begin{keyword}
LaTeX \sep Elsevier \sep template \sep reproducibility
\end{keyword}

\end{frontmatter}

\section{Introduction}
Introduce the research problem and cite relevant work \cite{knuth1984tex, smith2024template}.

\section{Method}
A regularised objective may be written as
\begin{equation}
  \mathcal{L}(\theta)=\frac{1}{n}\sum_{i=1}^{n}\ell\bigl(f_\theta(x_i),y_i\bigr)+\lambda\|\theta\|_2^2.
  \label{eq:objective}
\end{equation}

\section{Results}
Table~\ref{tab:results} provides a compact result summary.
\begin{table}[htbp]
  \centering
  \caption{Representative results.}
  \label{tab:results}
  \begin{tabular}{lcc}
    \toprule
    Method & Accuracy (\%) & Time (s) \\
    \midrule
    Baseline & 81.2 & 12.4 \\
    Proposed & \textbf{89.3} & 13.8 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Conclusion}
Summarise the key contribution and its limitations.

\bibliographystyle{elsarticle-num}
\bibliography{references}
\end{document}
"""

CAS_DC_MAIN = r"""% Elsevier CAS double-column template starter (els-cas-templates)
\documentclass[a4paper,fleqn]{cas-dc}
\usepackage[authoryear,longnamesfirst]{natbib}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{graphicx}

\begin{document}
\let\WriteBookmarks\relax
\def\floatpagepagefraction{1}
\def\textpagefraction{.001}
\shorttitle{Elsevier CAS Double-Column Starter}
\shortauthors{First Author et al.}
\title[mode=title]{A Reproducible Elsevier CAS Double-Column Manuscript}
\author[1]{First Author}[orcid=0000-0002-1825-0097]
\affiliation[1]{organization={Department of Example Science, Example University},
  city={Example City}, country={Example Country}}
\author[2]{Second Author}
\affiliation[2]{organization={Institute of Example Research},
  city={Example City}, country={Example Country}}
\begin{abstract}
This starter demonstrates the Elsevier CAS double-column class with author ORCID metadata, front matter, equations, tables, and citation support.
\end{abstract}
\begin{keywords}
LaTeX \sep Elsevier \sep CAS \sep template
\end{keywords}
\maketitle

\section{Introduction}
Introduce the problem and cite foundational references \citep{knuth1984tex, smith2024template}.

\section{Method}
A representative objective is
\begin{equation}
  \mathcal{L}(\theta)=\sum_{i=1}^{n}\ell\bigl(f_\theta(x_i),y_i\bigr)+\lambda\|\theta\|_2^2.
\end{equation}

\section{Results}
Table~\ref{tab:results} summarises representative outcomes.
\begin{table}[htbp]
  \centering
  \caption{Representative results.}
  \label{tab:results}
  \begin{tabular}{lcc}
    \toprule
    Method & Score & Time (s) \\
    \midrule
    Baseline & 0.812 & 12.4 \\
    Proposed & \textbf{0.893} & 13.8 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Conclusion}
Summarise the contribution and outline future work.

\bibliographystyle{cas-model2-names}
\bibliography{references}
\end{document}
"""

CAS_SC_MAIN = CAS_DC_MAIN.replace(
    "% Elsevier CAS double-column template starter (els-cas-templates)\n\\documentclass[a4paper,fleqn]{cas-dc}",
    "% Elsevier CAS single-column template starter (els-cas-templates)\n\\documentclass[a4paper,fleqn]{cas-sc}",
).replace("CAS Double-Column", "CAS Single-Column").replace("double-column class", "single-column class")

SN_MAIN = r"""% Springer Nature sn-jnl starter (sn-article-template, version 3.1)
\documentclass[pdflatex,sn-basic]{sn-jnl}
\usepackage{graphicx}
\usepackage{multirow}
\usepackage{amsmath,amssymb,amsfonts}
\usepackage{amsthm}
\usepackage{booktabs}
\usepackage{xcolor}

\begin{document}
\title[Short Running Title]{A Reproducible Springer Nature Manuscript Prepared with \LaTeX}

\author*[1]{\fnm{First} \sur{Author}}\email{author@example.edu}
\author[2]{\fnm{Second} \sur{Author}}\email{coauthor@example.edu}

\affil*[1]{\orgdiv{Department of Example Science}, \orgname{Example University}, \orgaddress{\city{Example City}, \country{Example Country}}}
\affil[2]{\orgdiv{Institute of Example Research}, \orgname{Example Organisation}, \orgaddress{\city{Example City}, \country{Example Country}}}

\abstract{This starter manuscript uses the official Springer Nature \texttt{sn-jnl} class with author metadata, structured front matter, equations, tables, and BibTeX references. Replace the sample content with your manuscript.}

\keywords{Springer Nature, LaTeX, template, reproducibility}

\maketitle

\section{Introduction}\label{sec1}
Introduce the research context and cite relevant literature \cite{knuth1984tex, smith2024template}.

\section{Method}\label{sec2}
A compact objective is
\begin{equation}
  \mathcal{L}(\theta)=\frac{1}{n}\sum_{i=1}^{n}\left(y_i-f_\theta(x_i)\right)^2+\lambda\|\theta\|_2^2.
  \label{eq:objective}
\end{equation}

\section{Results}\label{sec3}
Table~\ref{tab:results} reports representative values.
\begin{table}[htbp]
  \centering
  \caption{Representative results.}
  \label{tab:results}
  \begin{tabular}{lcc}
    \toprule
    Method & Score & Time (s) \\
    \midrule
    Baseline & 0.812 & 12.4 \\
    Proposed & \textbf{0.893} & 13.8 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Conclusion}\label{sec4}
Summarise the contribution and state the main limitation.

\bibliography{references}

\end{document}
"""

MDPI_MAIN = r"""% MDPI journal template starter (ACS reference style, official 2027 template)
\documentclass[journal,article,submit,moreauthors]{Definitions/mdpi}

\firstpage{1}
\makeatletter
\setcounter{page}{\@firstpage}
\makeatother
\MSidnumber{0}
\pubvolume{1}
\articlenumber{0}
\pubyear{2027}
\copyrightyear{2027}
\datereceived{}
\datedecision{}
\dateaccepted{}
\datepublished{}

\Title{A Reproducible MDPI Manuscript Prepared with \LaTeX}

\newcommand{\orcidauthorA}{0000-0002-1825-0097}
\Author{First Author \authormark{1}\orcidA{}, Second Author \authormark{2} and Third Author \authormark{2,*}}
\AuthorNames{First Author, Second Author and Third Author}
\address{%
$^{1}$ \quad Department of Example Science, Example University, City 000000, Country; author@example.edu\\
$^{2}$ \quad Institute of Example Research, City 000000, Country; coauthor@example.edu}
\corres{Correspondence: author@example.edu}

\abstract{This starter manuscript uses the official MDPI journal class with author ORCID metadata, structured sections, equations, tables, and ACS-style citations. Replace the sample content with your manuscript and select the appropriate journal option for submission.}

\keyword{LaTeX; MDPI; template; reproducibility}

\begin{document}

\section{Introduction}
Introduce the research problem in a broad context and cite relevant literature \citep{knuth1984tex, smith2024template}.

\section{Materials and Methods}
Describe data, methods, and reproducibility details. A representative objective is
\begin{equation}
  \mathcal{L}(\theta)=\frac{1}{n}\sum_{i=1}^{n}\left(y_i-f_\theta(x_i)\right)^2+\lambda\|\theta\|_2^2.
\end{equation}

\section{Results}
Table~\ref{tab:results} summarises representative results.
\begin{table}[H]
\caption{Representative results.\label{tab:results}}
\begin{tabularx}{\textwidth}{lcc}
\toprule
Method & Score & Time (s) \\
\midrule
Baseline & 0.812 & 12.4 \\
Proposed & \textbf{0.893} & 13.8 \\
\bottomrule
\end{tabularx}
\end{table}

\section{Conclusions}
Summarise the contribution and state limitations and future work.

\authorcontributions{Conceptualization, F.A.; methodology, F.A. and S.A.; writing---original draft preparation, F.A.; writing---review and editing, S.A. and T.A. All authors have read and agreed to the published version of the manuscript.}

\funding{This research received no external funding.}

\dataavailability{Data sharing is not applicable to this template article.}

\conflictsofinterest{The authors declare no conflicts of interest.}

\abbreviations{Abbreviations}{The following abbreviations are used in this manuscript: \LaTeX{} \quad Document Preparation System; MDPI \quad Multidisciplinary Digital Publishing Institute.}

\reftitle{References}

\begin{thebibliography}{999}
\bibitem{knuth1984tex}
Knuth, D.E. \emph{The {\TeX}book}; Addison-Wesley: Reading, MA, USA, 1984.
\end{thebibliography}

\end{document}
"""

FRONTIERS_MAIN = r"""% Frontiers manuscript starter (official Frontiers LaTeX Templates v3.4)
\documentclass[utf8]{FrontiersinHarvard}
\usepackage{url,hyperref,lineno,microtype,subcaption}
\usepackage[onehalfspacing]{setspace}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{graphicx}

\linenumbers
\def\keyFont{\fontsize{8}{11}\helveticabold}
\def\firstAuthorLast{Author {et~al.}}
\def\Authors{First Author\,$^{1,*}$, Second Author\,$^{2}$ and Third Author\,$^{1,2}$}
\def\Address{$^{1}$Department of Example Science, Example University, City, Country \\
$^{2}$Institute of Example Research, City, Country}
\def\corrAuthor{First Author}
\def\corrEmail{author@example.edu}

\begin{document}
\onecolumn
\firstpage{1}
\title[Short Running Title]{A Reproducible Frontiers Manuscript Prepared with \LaTeX}
\author[\firstAuthorLast]{\Authors}
\address{}
\correspondance{}
\extraAuth{}
\maketitle

\begin{abstract}
This starter uses the official Frontiers LaTeX class with structured author metadata, numbered lines for review, equations, tables, and bibliography support.
\end{abstract}

\section*{Introduction}
Introduce the research question and cite relevant work \cite{knuth1984tex, smith2024template}.

\section*{Materials and Methods}
Describe the data and methods. A representative objective is
\begin{equation}
  \mathcal{L}(\theta)=\frac{1}{n}\sum_{i=1}^{n}\left(y_i-f_\theta(x_i)\right)^2+\lambda\|\theta\|_2^2.
\end{equation}

\section*{Results}
Table~\ref{tab:results} summarises representative outcomes.
\begin{table}[htbp]
  \centering
  \caption{Representative results.}
  \label{tab:results}
  \begin{tabular}{lcc}
    \toprule
    Method & Score & Time (s) \\
    \midrule
    Baseline & 0.812 & 12.4 \\
    Proposed & \textbf{0.893} & 13.8 \\
    \bottomrule
  \end{tabular}
\end{table}

\section*{Discussion}
Interpret the results, compare with prior work, and state limitations.

\section*{Conclusion}
Summarise the contribution and outline future work.

\section*{Data Availability Statement}
Data sharing is not applicable to this template article.

\section*{Author Contributions}
F.A. and S.A. designed the study and wrote the manuscript; T.A. revised the manuscript. All authors approved the final version.

\section*{Funding}
This research received no external funding.

\section*{Conflict of Interest}
The authors declare no competing interests.

\bibliographystyle{Frontiers-Harvard}
\bibliography{references}
\end{document}
"""

SCIENCE_MAIN = r"""% Science manuscript starter (official Science template, scicite + Science.bst)
\documentclass[12pt]{article}
\usepackage{scicite}
\usepackage{times}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\IfFileExists{orcidlink.sty}{\usepackage{orcidlink}}{}
\providecommand{\orcidlink}[1]{}
\newcommand{\showorcid}[1]{\,\orcidlink{#1}}

\topmargin 0.0cm
\oddsidemargin 0.2cm
\textwidth 16cm
\textheight 21cm
\footskip 1.0cm

\newenvironment{sciabstract}{%
\begin{quote}\bf}{\end{quote}}
\renewcommand\refname{References and Notes}
\newcounter{lastnote}
\newenvironment{scilastnote}{%
\setcounter{lastnote}{\value{enumiv}}%
\addtocounter{lastnote}{+1}%
\begin{list}%
{\arabic{lastnote}.}%
{\setlength{\leftmargin}{.22in}}%
{\setlength{\labelsep}{.5em}}}%
{\end{list}}

\title{A Reproducible {\it Science\/} Manuscript Prepared with \LaTeX}
\author
{First Author,$^{1\ast}$ Second Author,$^{1}$ Third Author$^{2}$\\
\normalsize{$^{1}$Department of Example Science, Example University, City, Country}\\
\normalsize{$^{2}$Institute of Example Research, City, Country}\\
\normalsize{$^\ast$To whom correspondence should be addressed. E-mail: author@example.edu}
}
\date{}

\begin{document}
\baselineskip24pt
\maketitle

\begin{sciabstract}
This starter manuscript follows the Science journal template and uses \texttt{scicite.sty} together with \texttt{Science.bst} for numbered citations. Replace the sample text with your research and check the current Science author instructions before submission.
\end{sciabstract}

\section*{Introduction}
Introduce the problem and cite foundational references \cite{knuth1984tex, smith2024template}.

\section*{Approach}
Formulate a representative objective:
\begin{equation}
  \mathcal{L}(\theta)=\sum_{i=1}^{n}\ell\left(f_\theta(x_i),y_i\right)+\lambda\|\theta\|_2^2.
\end{equation}

\section*{Results}
Table~\ref{tab:results} reports representative values.
\begin{table}[htbp]
  \centering
  \caption{Representative results.}
  \label{tab:results}
  \begin{tabular}{lcc}
    \toprule
    Method & Score & Time (s) \\
    \midrule
    Baseline & 0.812 & 12.4 \\
    Proposed & \textbf{0.893} & 13.8 \\
    \bottomrule
  \end{tabular}
\end{table}

\section*{Conclusion}
Summarise the main finding and its implications.

\bibliography{references}
\bibliographystyle{Science}

\begin{scilastnote}
\item We thank colleagues for thoughtful comments. This work received no external funding.
\end{scilastnote}
\end{document}
"""


def copy_tree(src: Path, dst: Path, exclude_suffixes=()):
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() in exclude_suffixes:
            continue
        rel = p.relative_to(src)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)


def copy_files(src_dir: Path, dst_dir: Path, names: list[str], preserve: bool = False):
    for name in names:
        src = src_dir / name
        if not src.exists():
            continue
        target = dst_dir / (name if preserve else Path(name).name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)


ONLINE = {
    "ieee_journal": [
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/IEEEtran.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/IEEEtran.zip",
            "https://mirror.ctan.org/macros/latex/contrib/IEEEtran.zip",
        ], "flatten_from": "IEEEtran/", "flatten_dirs": ["IEEEtran", "IEEEtran/bibtex", "IEEEtran/tools", "IEEEtran/extras"]},
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirror.ctan.org/macros/latex/contrib/orcidlink.zip",
        ], "flatten_from": "orcidlink/", "flatten_dirs": ["orcidlink"], "generate_from": "orcidlink.ins"},
    ],
    "ieee_conference": [
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/IEEEtran.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/IEEEtran.zip",
            "https://mirror.ctan.org/macros/latex/contrib/IEEEtran.zip",
        ], "flatten_from": "IEEEtran/", "flatten_dirs": ["IEEEtran", "IEEEtran/bibtex", "IEEEtran/tools", "IEEEtran/extras"]},
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirror.ctan.org/macros/latex/contrib/orcidlink.zip",
        ], "flatten_from": "orcidlink/", "flatten_dirs": ["orcidlink"], "generate_from": "orcidlink.ins"},
    ],
    "elsevier_elsarticle": [
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/elsarticle.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/elsarticle.zip",
            "https://mirror.ctan.org/macros/latex/contrib/elsarticle.zip",
        ], "flatten_from": "elsarticle/", "flatten_dirs": ["elsarticle"], "generate_from": "elsarticle.ins"},
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirror.ctan.org/macros/latex/contrib/orcidlink.zip",
        ], "flatten_from": "orcidlink/", "flatten_dirs": ["orcidlink"], "generate_from": "orcidlink.ins"},
    ],
    "elsevier_cas_dc": [
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/els-cas-templates.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/els-cas-templates.zip",
            "https://mirror.ctan.org/macros/latex/contrib/els-cas-templates.zip",
        ], "flatten_from": "els-cas-templates/", "flatten_dirs": ["els-cas-templates"]},
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirror.ctan.org/macros/latex/contrib/orcidlink.zip",
        ], "flatten_from": "orcidlink/", "flatten_dirs": ["orcidlink"], "generate_from": "orcidlink.ins"},
    ],
    "elsevier_cas_sc": [
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/els-cas-templates.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/els-cas-templates.zip",
            "https://mirror.ctan.org/macros/latex/contrib/els-cas-templates.zip",
        ], "flatten_from": "els-cas-templates/", "flatten_dirs": ["els-cas-templates"]},
        {"type": "zip", "urls": [
            "https://mirrors.aliyun.com/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirrors.ustc.edu.cn/CTAN/macros/latex/contrib/orcidlink.zip",
            "https://mirror.ctan.org/macros/latex/contrib/orcidlink.zip",
        ], "flatten_from": "orcidlink/", "flatten_dirs": ["orcidlink"], "generate_from": "orcidlink.ins"},
    ],
    "nature_sn": [
        {"type": "zip", "urls": [
            "https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/18782940/data/v12",
            "https://resource-cms.springernature.com/springer-cms/rest/v1/content/18782940/data/v12",
        ], "flatten_from": "sn-article-template/", "flatten_dirs": ["sn-article-template"]},
    ],
    "mdpi": [
        {"type": "zip", "urls": [
            "https://res.mdpi.com/data/MDPI_template_ACS.zip?v=20261215",
            "https://res.mdpi.com/data/MDPI_template_ACS.zip",
        ], "flatten_from": "", "flatten_dirs": []},
    ],
    "frontiers": [
        {"type": "zip", "urls": [
            "https://www.frontiersin.org/design/zip/Frontiers_LaTeX_Templates.zip",
            "https://static2.frontierspartnerships.org/journalimages/ARC%20LaTeX_Templates.zip",
        ], "flatten_from": "", "flatten_dirs": []},
    ],
    "science": [
        {"type": "files", "urls": [
            "https://www.science.org/cms/asset/b7828fbf-d59a-4277-b199-753782283f9e/science_template_v1.1.zip",
        ], "mirror_base": [
            "https://li.mit.edu/Archive/Activities/PubFormat/Science/LaTeX/",
            "http://li.mit.edu/Archive/Activities/PubFormat/Science/LaTeX/",
        ], "mirror_files": ["Science.bst", "scicite.sty", "scifile.tex", "scibib.bib", "TeXguide.pdf", "scifile.pdf"]},
    ],
}


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    specs = []

    # ---------------- IEEE journal / conference ----------------
    for key, title, title_en, desc, desc_en, main in [
        ("ieee_journal", "IEEE 期刊论文（IEEEtran）", "IEEE Journal Article (IEEEtran)",
         "IEEEtran 期刊完整模板：cls/bst/sty、全部示例与 ORCID 支持，含可编译起点",
         "Complete IEEEtran journal package with class, BST styles, ORCID support and a compilable starter", IEEE_JOURNAL_MAIN),
        ("ieee_conference", "IEEE 会议论文（IEEEtran）", "IEEE Conference Paper (IEEEtran)",
         "IEEEtran 会议双栏模板，完整宏包与 ORCID 支持，含可编译起点",
         "Complete IEEEtran conference package with two-column starter and ORCID support", IEEE_CONFERENCE_MAIN),
    ]:
        dst = OUT / key
        dst.mkdir(parents=True)
        src = UNPACKED / "ieee" / "IEEEtran"
        copy_files(src, dst, [
            "IEEEtran.cls", "README", "changelog.txt", "IEEEtran_HOWTO.pdf",
            "bare_jrnl.tex", "bare_jrnl_compsoc.tex", "bare_jrnl_comsoc.tex", "bare_jrnl_transmag.tex",
            "bare_conf.tex", "bare_conf_compsoc.tex", "bare_adv.tex",
        ])
        copy_files(src / "bibtex", dst, [
            "IEEEtran.bst", "IEEEtranN.bst", "IEEEtranS.bst", "IEEEtranSA.bst", "IEEEtranSN.bst",
            "IEEEabrv.bib", "IEEEfull.bib", "IEEEexample.bib", "README", "changelog.txt", "IEEEtran_bst_HOWTO.pdf",
        ])
        copy_files(src / "tools", dst, ["IEEEtrantools.sty", "IEEEtrantools_doc.txt", "README"])
        copy_files(src / "extras", dst, ["tux.eps", "tux.pdf", "README"])
        orci = UNPACKED / "orcidlink" / "orcidlink"
        (dst / "orcidlink").mkdir(exist_ok=True)
        copy_files(orci, dst, ["orcidlink.sty", "orcidlink.dtx", "orcidlink.ins"])
        copy_files(orci, dst / "orcidlink", ["orcidlink.sty", "orcidlink.dtx", "orcidlink.ins", "README.md", "orcidlink.pdf"])
        (dst / "main.tex").write_text(main, encoding="utf-8", newline="\n")
        (dst / "references.bib").write_text(REFERENCES_BIB, encoding="utf-8", newline="\n")
        specs.append(dict(id=key, publisher="IEEE", publisher_en="IEEE", title=title, title_en=title_en,
                          desc=desc, desc_en=desc_en, badge="IEEE", engine="pdflatex", main="main.tex",
                          version="CTAN IEEEtran latest", orcid=True))

    # ---------------- Elsevier elsarticle ----------------
    dst = OUT / "elsevier_elsarticle"
    dst.mkdir(parents=True)
    src = UNPACKED / "elsarticle" / "elsarticle"
    copy_tree(src, dst, exclude_suffixes=(".log", ".aux", ".pdf"))
    for extra_pdf in ["doc/elsdoc.pdf"]:
        sp = src / extra_pdf
        if sp.exists():
            (dst / extra_pdf).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, dst / extra_pdf)
    orci = UNPACKED / "orcidlink" / "orcidlink"
    copy_files(orci, dst, ["orcidlink.sty"])
    (dst / "orcidlink").mkdir(exist_ok=True)
    copy_files(orci, dst / "orcidlink", ["orcidlink.sty", "orcidlink.dtx", "orcidlink.ins", "README.md", "orcidlink.pdf"])
    (dst / "main.tex").write_text(ELSARTICLE_MAIN, encoding="utf-8", newline="\n")
    (dst / "references.bib").write_text(REFERENCES_BIB, encoding="utf-8", newline="\n")
    specs.append(dict(id="elsevier_elsarticle", publisher="Elsevier", publisher_en="Elsevier",
                      title="Elsevier 期刊论文（elsarticle）", title_en="Elsevier Journal Article (elsarticle)",
                      desc="elsarticle 完整包：cls 与全部 .bst 样式、官方模板、ORCID 支持与可编译起点",
                      desc_en="Full elsarticle package with class, all BST styles, official samples, ORCID support and starter",
                      badge="ELSEVIER", engine="pdflatex", main="main.tex", version="CTAN elsarticle latest", orcid=True))

    # ---------------- Elsevier CAS DC / SC ----------------
    for key, title, title_en, desc, desc_en, main in [
        ("elsevier_cas_dc", "Elsevier CAS 双栏（cas-dc）", "Elsevier CAS Double Column (cas-dc)",
         "Elsevier CAS 双栏完整包：cas-dc.cls、cas-common.sty、bst、示例图与 ORCID 元数据",
         "Complete Elsevier CAS double-column bundle with cas-dc.cls, cas-common.sty, BST, figures and ORCID", CAS_DC_MAIN),
        ("elsevier_cas_sc", "Elsevier CAS 单栏（cas-sc）", "Elsevier CAS Single Column (cas-sc)",
         "Elsevier CAS 单栏完整包：cas-sc.cls、cas-common.sty、bst、示例图与 ORCID 元数据",
         "Complete Elsevier CAS single-column bundle with cas-sc.cls, cas-common.sty, BST, figures and ORCID", CAS_SC_MAIN),
    ]:
        dst = OUT / key
        dst.mkdir(parents=True)
        src = UNPACKED / "els-cas" / "els-cas-templates"
        copy_tree(src, dst)
        orci = UNPACKED / "orcidlink" / "orcidlink"
        copy_files(orci, dst, ["orcidlink.sty"])
        (dst / "orcidlink").mkdir(exist_ok=True)
        copy_files(orci, dst / "orcidlink", ["orcidlink.sty", "orcidlink.dtx", "orcidlink.ins", "README.md", "orcidlink.pdf"])
        (dst / "main.tex").write_text(main, encoding="utf-8", newline="\n")
        ref_src = src / "cas-refs.bib"
        shutil.copy2(ref_src, dst / "references.bib")
        specs.append(dict(id=key, publisher="Elsevier", publisher_en="Elsevier", title=title, title_en=title_en,
                          desc=desc, desc_en=desc_en, badge="ELSEVIER CAS", engine="pdflatex", main="main.tex",
                          version="CTAN els-cas-templates latest", orcid=True))

    # ---------------- Springer Nature sn-jnl ----------------
    dst = OUT / "nature_sn"
    dst.mkdir(parents=True)
    src = UNPACKED / "sn-jnl" / "sn-article-template"
    copy_tree(src, dst)
    # Keep bst/ directory as shipped AND expose the BST styles at project root so
    # the official \bibliographystyle{sn-basic} syntax resolves without setup.
    for _bst in (src / "bst").glob("*.bst"):
        shutil.copy2(_bst, dst / _bst.name)
    orci = UNPACKED / "orcidlink" / "orcidlink"
    copy_files(orci, dst, ["orcidlink.sty"])
    (dst / "orcidlink").mkdir(exist_ok=True)
    copy_files(orci, dst / "orcidlink", ["orcidlink.sty", "orcidlink.dtx", "orcidlink.ins", "README.md", "orcidlink.pdf"])
    (dst / "main.tex").write_text(SN_MAIN, encoding="utf-8", newline="\n")
    (dst / "references.bib").write_text(REFERENCES_BIB, encoding="utf-8", newline="\n")
    specs.append(dict(id="nature_sn", publisher="Springer Nature", publisher_en="Springer Nature",
                      title="Nature / Springer（sn-jnl 系列）", title_en="Nature / Springer (sn-jnl series)",
                      desc="sn-jnl 完整模板包：全部 sn-*.bst、示例、手册与可编译起点，兼容 Nature Portfolio 期刊",
                      desc_en="Complete sn-jnl bundle with all sn-*.bst styles, official samples, manual and starter",
                      badge="NATURE · SN", engine="pdflatex", main="main.tex", version="Springer Nature v3.1 (Dec 2024)", orcid=True))

    # ---------------- MDPI ----------------
    dst = OUT / "mdpi"
    dst.mkdir(parents=True)
    src = UNPACKED / "mdpi"
    copy_tree(src, dst)
    orci = UNPACKED / "orcidlink" / "orcidlink"
    copy_files(orci, dst, ["orcidlink.sty"])
    (dst / "main.tex").write_text(MDPI_MAIN, encoding="utf-8", newline="\n")
    (dst / "references.bib").write_text(REFERENCES_BIB, encoding="utf-8", newline="\n")
    specs.append(dict(id="mdpi", publisher="MDPI", publisher_en="MDPI",
                      title="MDPI 期刊论文（MDPI 模板）", title_en="MDPI Journal Article (MDPI template)",
                      desc="MDPI 官方完整模板：Definitions/mdpi.cls、全部 bst/sty、期刊名表、ORCID 标志与可编译起点",
                      desc_en="Official complete MDPI bundle: mdpi.cls, all BST/STY files, journal list, ORCID logo and starter",
                      badge="MDPI", engine="pdflatex", main="main.tex", version="MDPI ACS template 2027", orcid=True))

    # ---------------- Frontiers ----------------
    dst = OUT / "frontiers"
    dst.mkdir(parents=True)
    src = UNPACKED / "frontiers"
    copy_tree(src, dst)
    orci = UNPACKED / "orcidlink" / "orcidlink"
    copy_files(orci, dst, ["orcidlink.sty"])
    (dst / "main.tex").write_text(FRONTIERS_MAIN, encoding="utf-8", newline="\n")
    shutil.copy2(src / "test.bib", dst / "references.bib")
    specs.append(dict(id="frontiers", publisher="Frontiers", publisher_en="Frontiers",
                      title="Frontiers 期刊论文", title_en="Frontiers Journal Article",
                      desc="Frontiers 官方完整模板：全部 .cls、.bst、示例图（EPS/PDF）与可编译起点",
                      desc_en="Official complete Frontiers bundle: all CLS/BST files, sample EPS/PDF logos and starter",
                      badge="FRONTIERS", engine="pdflatex", main="main.tex", version="Frontiers template v3.4", orcid=False))

    # ---------------- Science ----------------
    dst = OUT / "science"
    dst.mkdir(parents=True)
    src = CACHE / "science"
    copy_tree(src, dst)
    orci = UNPACKED / "orcidlink" / "orcidlink"
    copy_files(orci, dst, ["orcidlink.sty"])
    (dst / "main.tex").write_text(SCIENCE_MAIN, encoding="utf-8", newline="\n")
    shutil.copy2(src / "scibib.bib", dst / "references.bib")
    specs.append(dict(id="science", publisher="AAAS / Science", publisher_en="AAAS / Science",
                      title="Science 投稿论文", title_en="Science Submission Manuscript",
                      desc="Science 投稿完整模板：scifile.tex、scicite.sty、Science.bst、scibib.bib、写作指南与可编译起点",
                      desc_en="Complete Science submission bundle: scifile, scicite.sty, Science.bst, bib database, guide and starter",
                      badge="SCIENCE", engine="pdflatex", main="main.tex", version="Science v1.1 template family (Science.bst + scicite)", orcid=True))

    # Write manifests (required_files = every shipped file; enables full integrity repair)
    for spec in specs:
        d = OUT / spec["id"]
        files = sorted(str(p.relative_to(d)).replace("\\", "/") for p in d.rglob("*") if p.is_file() and p.name != "manifest.json")
        manifest = dict(spec)
        manifest["required_files"] = files
        manifest["starter_files"] = ["main.tex", "references.bib"]
        manifest["online"] = ONLINE.get(spec["id"], [])
        manifest["license"] = {
            "IEEE": "IEEEtran (LaTeX Project Public License)", "Elsevier": "elsarticle / CAS (LPPL)",
            "Springer Nature": "sn-jnl (LPPL)", "MDPI": "MDPI template (LPPL)",
            "Frontiers": "Frontiers templates (LPPL)", "AAAS / Science": "Science template (author guidance)",
        }.get(spec["publisher"], "Publisher / LPPL")
        (d / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        size = sum(p.stat().st_size for p in d.rglob("*") if p.is_file())
        print(f"{spec['id']}: {len(files)} files, {size/1024/1024:.2f} MB")
    print(f"TOTAL: {len(specs)} publisher templates -> {OUT}")


if __name__ == "__main__":
    build()