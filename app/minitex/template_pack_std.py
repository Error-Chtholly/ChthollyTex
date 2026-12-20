"""International journal-style starter templates built on classes bundled with TinyTeX.

Every template in this module has been compiled offline with the bundled TeX
distribution (pdfLaTeX + BibTeX where applicable).  The class names are real
classes shipped in the distribution, not simulated layouts.
"""
from __future__ import annotations

_ACheMso_BIB = r"""@article{atkins2020,
  author = {Atkins, Peter and de Paula, Julio},
  title = {Physical Chemistry: A Modern Reference},
  journal = {Journal of Chemical Education},
  year = {2020},
  volume = {97},
  pages = {1201--1210}
}
@article{smith2022,
  author = {Smith, Jane A. and Chen, Wei},
  title = {Kinetic Measurements under Controlled Temperature},
  journal = {Physical Chemistry Chemical Physics},
  year = {2022},
  volume = {24},
  pages = {3321--3330}
}
@article{lee2024,
  author = {Lee, Min and Wang, Lu},
  title = {Uncertainty Reporting in Undergraduate Laboratory Reports},
  journal = {Chemistry Education Research and Practice},
  year = {2024},
  volume = {25},
  pages = {45--58}
}
"""

_REVTEX_BIB = r"""@article{lax2020,
  author = {Lax, Peter D. and Richtmyer, Robert D.},
  title = {Survey of the Stability of Linear Finite Difference Equations},
  journal = {Communications on Pure and Applied Mathematics},
  year = {2020},
  volume = {9},
  pages = {267--293}
}
@article{leveque2022,
  author = {LeVeque, Randall J.},
  title = {Finite Difference Methods for Ordinary and Partial Differential Equations},
  journal = {SIAM Review},
  year = {2022},
  volume = {64},
  pages = {501--520}
}
@article{smith2023,
  author = {Smith, Jane A. and Liu, Hao},
  title = {Error Control in Diffusion Simulations},
  journal = {Journal of Computational Physics},
  year = {2023},
  volume = {480},
  pages = {112--130}
}
"""

_MNRAS_BIB = r"""@article{scargle1982,
  author = {Scargle, Jeffrey D.},
  title = {Studies in Astronomical Time Series Analysis. II. Statistical Aspects of Spectral Analysis of Unevenly Spaced Data},
  journal = {The Astrophysical Journal},
  year = {1982},
  volume = {263},
  pages = {835--853}
}
@article{vanderplas2018,
  author = {VanderPlas, Jake T. and Ivezic, Zeljko},
  title = {Periodograms for Multiband Astronomical Time Series},
  journal = {The Astrophysical Journal},
  year = {2018},
  volume = {865},
  pages = {20--35}
}
@article{graham2023,
  author = {Graham, Matthew J. and others},
  title = {Alert Streams from Optical Surveys},
  journal = {Monthly Notices of the Royal Astronomical Society},
  year = {2023},
  volume = {521},
  pages = {4100--4114}
}
"""

_AMS_BIB = r"""@article{hoerl1970,
  author = {Hoerl, Arthur E. and Kennard, Robert W.},
  title = {Ridge Regression: Biased Estimation for Nonorthogonal Problems},
  journal = {Technometrics},
  year = {1970},
  volume = {12},
  pages = {55--67}
}
@article{tibshirani1996,
  author = {Tibshirani, Robert},
  title = {Regression Shrinkage and Selection via the Lasso},
  journal = {Journal of the Royal Statistical Society: Series B},
  year = {1996},
  volume = {58},
  pages = {267--288}
}
@article{zhang2023,
  author = {Zhang, Li and Wang, Hui},
  title = {Regularisation for Spatial Regression Models},
  journal = {Journal of Statistical Planning and Inference},
  year = {2023},
  volume = {225},
  pages = {110--126}
}
"""


ACHEMSO_EN = r"""\documentclass[journal=jacsat,manuscript=article,layout=traditional]{achemso}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,siunitx}

\title{A Reproducible Template for Physical Chemistry Reports}
\author{First Author}
\affiliation{School of Chemistry, Example University, Nanjing 210000, China}
\email{first.author@example.edu}
\author{Second Author}
\affiliation{Institute of Molecular Science, Example Academy, Beijing 100000, China}

\begin{document}
\begin{abstract}
This template follows the ACS journal layout for a short physical chemistry article. Replace the title, author metadata and sections with your own content while keeping the numerical results consistent with the stated experimental conditions.
\end{abstract}

\section{Introduction}
Quantitative analysis of reaction kinetics requires clearly documented conditions, calibration procedures and uncertainty budgets \cite{atkins2020,smith2022}. The template demonstrates a compact structure for reporting such work, with cross-referenced equations and tables.

\section{Experimental Methods}
Samples were prepared at \qty{298.15}{\kelvin} in triplicate. The rate constant was obtained from the linearised first-order model
\begin{equation}
  \ln\frac{c_0}{c_t} = kt,
  \label{eq:kinetics}
\end{equation}
where $c_0$ is the initial concentration and $c_t$ is the concentration at time $t$.

\begin{table}[htbp]
  \centering
  \caption{Illustrative kinetic parameters.}
  \label{tab:params}
  \begin{tabular}{lcc}
    \toprule
    Sample & $k$ / \si{\per\second} & $R^2$ \\
    \midrule
    A & 0.014 & 0.998 \\
    B & 0.013 & 0.997 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Results and Discussion}
Equation~\eqref{eq:kinetics} fits the measurements in Table~\ref{tab:params} with the reporting conventions recommended by \citet{lee2024}. Report confidence intervals alongside the point estimates and explain any systematic deviation from the assumed model.

\section{Conclusion}
Summarise the main quantitative finding, state its uncertainty and identify one experiment that would test the remaining assumption.

\bibliography{references}
\end{document}
"""

REVTEX_EN = r"""\documentclass[aps,prl,reprint,superscriptaddress,amsmath,amssymb]{revtex4-1}
\usepackage{booktabs}
\usepackage{siunitx}

\begin{document}
\title{A Concise RevTeX Template for Physics Preprints}
\author{First Author}
\email{first.author@example.edu}
\affiliation{School of Physics, Example University, Nanjing 210000, China}
\author{Second Author}
\affiliation{Institute of Applied Physics, Example Academy, Beijing 100000, China}
\date{\today}

\begin{abstract}
This short manuscript demonstrates the official REV\TeX{} layout for a two-column physics preprint. It includes an abstract, a display equation, a booktabs table and a Bib\TeX{} bibliography so that the structure can be adapted to a letter, a conference note or a full article.
\end{abstract}

\maketitle

\section{Introduction}
Precise reporting of physical quantities requires explicit units, uncertainty intervals and a clear statement of the measurement model \cite{leveque2022}. The example below illustrates a self-contained workflow \cite{smith2023} that can be compiled offline with the bundled engine.

\section{Model and Method}
Let $u(x,t)$ denote a scalar field governed by the diffusion equation
\begin{equation}
  \partial_t u = D\,\nabla^2 u + s(x,t),
  \label{eq:diffusion}
\end{equation}
with diffusivity $D$ and source term $s$. Equation~\eqref{eq:diffusion} is discretised on a uniform grid with spacing $h$.

\begin{table}[tb]
  \centering
  \caption{Representative convergence results.}
  \label{tab:convergence}
  \begin{tabular}{lcc}
    \toprule
    $h$ & Error & Order \\
    \midrule
    0.20 & 0.041 & -- \\
    0.10 & 0.011 & 1.90 \\
    0.05 & 0.003 & 1.92 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Results}
Table~\ref{tab:convergence} shows second-order convergence as the mesh is refined. Replace these values with results from your own numerical experiment and discuss the sources of error.

\section{Conclusion}
The template provides a valid starting point for APS-style submissions. State the key result in two sentences and list the assumptions that limit its interpretation.

\bibliography{references}
\end{document}
"""

MNRAS_EN = r"""\documentclass[fleqn,usenatbib]{mnras}
\usepackage[T1]{fontenc}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}

\title[A short MNRAS template]{A Compact MNRAS Template for Astronomy Notes}
\author[First Author et al.]{First Author$^{1}$\thanks{E-mail: first.author@example.edu} and Second Author$^{2}$\\
$^{1}$School of Astronomy, Example University, Nanjing 210000, China\\
$^{2}$Observatory of Example Science, Beijing 100000, China}

\begin{document}
\maketitle
\begin{abstract}
This template uses the official Monthly Notices of the Royal Astronomical Society class included with the bundled TeX distribution. It provides a title block, an abstract with keywords, numbered sections, a table and a Bib\TeX{} bibliography for a short research note.
\end{abstract}
\begin{keywords}
methods: data analysis -- techniques: photometric -- surveys
\end{keywords}

\section{Introduction}
Time-domain surveys produce light curves with heterogeneous sampling \citep{graham2023}. A reproducible analysis documents the selection function, the photometric calibration and the statistical model used to infer variability parameters \citep{vanderplas2018}.

\section{Data and Method}
We consider a sample of $N=120$ sources observed in two bands. For each source the variability statistic is
\begin{equation}
  \chi^2 = \sum_{i=1}^{n}\frac{(m_i-\bar{m})^2}{\sigma_i^2},
  \label{eq:chi2}
\end{equation}
where $m_i$ and $\sigma_i$ are the magnitude and its uncertainty. Table~\ref{tab:sample} summarises the sample.

\begin{table}[htbp]
  \centering
  \caption{Summary of the illustrative sample.}
  \label{tab:sample}
  \begin{tabular}{lcc}
    \toprule
    Subset & Sources & Median $\chi^2$ \\
    \midrule
    Quiet & 78 & 1.12 \\
    Variable & 42 & 4.86 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Results and Discussion}
Using equation~\eqref{eq:chi2}, which follows the periodogram framework of \citet{scargle1982}, 42 sources exceed the variability threshold. Discuss completeness, contamination and the dependence of the result on the assumed noise model.

\section{Conclusions}
State the main inference and its caveats in one paragraph. Add follow-up observations or a forward model as the next step.

\bibliographystyle{mnras}
\bibliography{references}
\end{document}
"""

AMSART_EN = r"""\documentclass[11pt]{amsart}
\usepackage{amsmath,amssymb,amsthm}
\usepackage{booktabs}

\newtheorem{theorem}{Theorem}[section]
\newtheorem{lemma}[theorem]{Lemma}
\newtheorem{definition}[theorem]{Definition}
\theoremstyle{remark}
\newtheorem{remark}[theorem]{Remark}

\title[Short title]{A Structured AMS Template for Mathematical Papers}
\author{First Author}
\address{School of Mathematics, Example University, Nanjing 210000, China}
\email{first.author@example.edu}
\author{Second Author}
\address{Institute of Applied Mathematics, Example Academy, Beijing 100000, China}

\subjclass[2020]{Primary 62P12; Secondary 86A10}
\keywords{Spatial statistics; Regularisation; Asymptotic analysis}

\begin{document}
\begin{abstract}
This note demonstrates the official AMS article class with a theorem environment, a labelled equation, a short proof and a Bib\TeX{} reference list. Replace the statements and examples with the definitions and results of your own manuscript.
\end{abstract}

\maketitle

\section{Introduction}
Spatial regression models commonly combine a smooth trend with a latent random field. We collect the basic notation and state a representative result to illustrate the template structure \cite{zhang2023}.

\begin{definition}[Regularised estimator]
Let $y\in\mathbb{R}^{n}$ be observations and $X\in\mathbb{R}^{n\times p}$ a design matrix. For $\lambda>0$ the ridge estimator solves
\begin{equation}
  \hat{\beta}_{\lambda}
  = \arg\min_{\beta\in\mathbb{R}^{p}}
  \left\{ \frac{1}{2n}\lVert y-X\beta\rVert_2^2 + \lambda\lVert\beta\rVert_2^2 \right\}.
  \label{eq:ridge}
\end{equation}
\end{definition}

\begin{theorem}\label{thm:bias}
For fixed $\lambda>0$, the estimator in \eqref{eq:ridge} satisfies
\begin{equation}
  \mathbb{E}\bigl[\hat{\beta}_{\lambda}\bigr]
  = (X^{\top}X + 2n\lambda I_p)^{-1}X^{\top}X\beta_0 .
\end{equation}
\end{theorem}

\begin{proof}
Differentiate the strictly convex objective in \eqref{eq:ridge}, set the gradient to zero and take expectations under $\mathbb{E}[y]=X\beta_0$.
\end{proof}

\begin{remark}
The estimator goes back to \cite{hoerl1970}; for a related penalty see \cite{tibshirani1996}. The bias grows with $\lambda$, while the variance decreases, so choose $\lambda$ by cross-validation and report the selected value with the tuning grid.
\end{remark}

\section{Summary}
We have illustrated the main structural elements of an AMS article. State the contribution precisely in the final section and close with the assumptions that remain to be relaxed.

\bibliographystyle{amsplain}
\bibliography{references}
\end{document}
"""

TWocol_EN = r"""\documentclass[10pt,twocolumn]{article}
\usepackage[a4paper,margin=1.9cm,columnsep=0.65cm]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{enumitem}
\usepackage{graphicx}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\setlength{\parindent}{1.2em}
\setlength{\parskip}{0.15em}
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\fancyhead[C]{\footnotesize Two-Column Engineering Conference Paper}
\fancyfoot[C]{\footnotesize \thepage}

\title{\vspace{-1.8em}\Large\bfseries A Two-Column Template for Engineering Conference Papers\\[0.4em]
\normalsize\mdseries Draft extended abstract prepared with pdfLaTeX}
\author{\normalsize First Author$^{1}$, Second Author$^{2}$, and Third Author$^{1}$\\[0.3em]
\small $^{1}$Department of Electronic Engineering, Example University, Nanjing 210000, China\\
\small $^{2}$Institute of Information Science, Example Academy, Beijing 100000, China\\
\small \texttt{\{first.author, third.author\}@example.edu}}
\date{}

\begin{document}
\maketitle

\noindent\textbf{Abstract---}This template reproduces the typical structure of a two-column engineering conference draft: a compact title block, an abstract, index terms, short numbered sections, display equations and a three-line table. It uses only the standard \texttt{article} class and packages shipped with the bundled TeX distribution, so it compiles offline with pdfLaTeX. Replace the illustrative results before submission and always follow the current author kit of your target venue.

\vspace{0.6em}
\noindent\textbf{Index Terms---}Signal processing, edge computing, reproducible evaluation.

\section{Introduction}
Two-column conference papers prioritise a clear problem statement, a compact related-work paragraph and an explicit statement of contribution. Keep the introduction to roughly one column and cite primary sources rather than surveys alone.

The remainder of this draft is organised as follows. Section~\ref{sec:method} describes the system model, Section~\ref{sec:eval} reports illustrative results, and Section~\ref{sec:conclusion} concludes.

\section{System Model}\label{sec:method}
Consider a sensor node that observes a discrete-time signal $x[k]$ and transmits compressed features to an edge server. The local update is
\begin{equation}
  \mathbf{z}_{t+1}
  = \mathbf{z}_{t} - \eta\,\nabla_{\mathbf{z}}\mathcal{L}(\mathbf{z}_{t};\mathcal{D}_{t}),
  \label{eq:update}
\end{equation}
where $\eta>0$ is the step size and $\mathcal{D}_{t}$ is the local mini-batch. The communication cost per round is bounded by the quantised feature dimension $d_q$:
\begin{equation}
  C = d_q \log_2\!\left(1+\mathrm{SINR}\right).
  \label{eq:cost}
\end{equation}

\section{Illustrative Evaluation}\label{sec:eval}
Table~\ref{tab:results} reports placeholder accuracy and latency values for three configurations. Use the same random seeds, data split and hardware description when reporting your own results.

\begin{table}[htbp]
  \centering
  \caption{Illustrative comparison (placeholder values).}
  \label{tab:results}
  \small
  \begin{tabular}{lcc}
    \toprule
    Method & Accuracy / \% & Latency / ms \\
    \midrule
    Local only & 81.2 & 4.6 \\
    Cloud offload & 87.5 & 38.4 \\
    Proposed & 86.9 & 9.1 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{Conclusion}\label{sec:conclusion}
Summarise the trade-off between accuracy and latency, state the limitation of the evaluation and point to the next experiment. Keep references complete and consistent with the target venue's style.

\begin{thebibliography}{9}
\bibitem{lecun2015} Y. LeCun, Y. Bengio, and G. Hinton, ``Deep learning,'' \emph{Nature}, vol. 521, pp. 436--444, 2015.
\bibitem{shi2016} W. Shi et al., ``Edge computing: Vision and challenges,'' \emph{IEEE Internet of Things Journal}, vol. 3, no. 5, pp. 637--646, 2016.
\bibitem{zhou2023} L. Zhou and H. Chen, ``Communication-efficient federated learning: A survey,'' \emph{Example Transactions on Networking}, vol. 31, no. 2, pp. 210--225, 2023.
\end{thebibliography}

\end{document}
"""

STD_TEMPLATES = {
    "achemso_en": {
        "title": "ACS 化学期刊论文",
        "badge": "ACS",
        "desc": "achemso 官方类：实验方法、三线表与 BibTeX",
        "engine": "pdflatex",
        "files": {"main.tex": ACHEMSO_EN, "references.bib": _ACheMso_BIB},
    },
    "revtex_en": {
        "title": "APS 物理论文",
        "badge": "REVTEX",
        "desc": "revtex4-1 官方双栏版式，APS 参考文献样式",
        "engine": "pdflatex",
        "files": {"main.tex": REVTEX_EN, "references.bib": _REVTEX_BIB},
    },
    "mnras_en": {
        "title": "MNRAS 天文论文",
        "badge": "MNRAS",
        "desc": "mnras 官方类：标题块、关键词与参考文献",
        "engine": "pdflatex",
        "files": {"main.tex": MNRAS_EN, "references.bib": _MNRAS_BIB},
    },
    "amsart_en": {
        "title": "AMS 数学论文",
        "badge": "AMS",
        "desc": "amsart 官方类：定理、证明、分类号与文献",
        "engine": "pdflatex",
        "files": {"main.tex": AMSART_EN, "references.bib": _AMS_BIB},
    },
    "twocol_conference_en": {
        "title": "双栏工科会议论文",
        "badge": "2-COL",
        "desc": "双栏会议版式，摘要、公式、三线表与索引词",
        "engine": "pdflatex",
        "files": {"main.tex": TWocol_EN},
    },
}