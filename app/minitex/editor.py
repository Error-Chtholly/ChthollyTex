"""LaTeX editor: syntax colouring, smart indentation, completion, search and outline helpers."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QSyntaxHighlighter,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextFormat,
    QKeyEvent,
    QTextOption,
    QPen,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QStyle,
    QStyledItemDelegate,
    QWidget,
    QTextEdit,
)

from . import i18n, theme


# ---------------------------------------------------------------------------
# Completion catalogue
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Completion:
    name: str
    snippet: str
    detail: str


# Chinese explanations for every completion entry.  The catalogue below keeps
# stable English keys so the same text can be translated by i18n at paint time;
# this table makes the default (Chinese) interface fully Chinese.
_DETAIL_ZH = {
    "Document class declaration": "文档类声明",
    "Load a LaTeX package": "载入宏包",
    "Begin environment": "环境开始",
    "End environment": "环境结束",
    "Document title": "文档标题",
    "Author list": "作者信息",
    "Document date": "文档日期",
    "Render the title block": "生成标题区",
    "Table of contents": "目录",
    "List of figures": "图目录",
    "List of tables": "表目录",
    "Start appendices": "开始附录",
    "Page break": "分页",
    "Flush floats and break page": "刷新浮动体并分页",
    "Include a source file": "插入源文件",
    "Include a chapter file": "插入章节文件",
    "Use a BibTeX database": "使用 BibTeX 文献库",
    "Set the BibTeX style": "设置 BibTeX 样式",
    "Register a biblatex database": "注册 biblatex 文献库",
    "Print the biblatex bibliography": "输出 biblatex 参考文献",
    "Configure PDF metadata": "设置 PDF 元信息",
    "Part heading": "篇标题",
    "Chapter heading": "章标题",
    "Section heading": "节标题",
    "Subsection heading": "小节标题",
    "Subsubsection heading": "次小节标题",
    "Paragraph heading": "段标题",
    "Float caption": "图表标题",
    "Cross-reference label": "交叉引用标签",
    "Footnote": "脚注",
    "Emphasised text": "强调文字",
    "Bold text": "粗体文字",
    "Italic text": "斜体文字",
    "Monospaced text": "等宽文字",
    "Small capitals": "小型大写字母",
    "Roman family text": "罗马字族",
    "Sans-serif text": "无衬线字族",
    "Underlined text": "下划线文字",
    "Coloured text": "彩色文字",
    "Switch colour": "切换文字颜色",
    "Unbreakable box": "不可断行盒子",
    "List item": "列表项",
    "Citation": "文献引用",
    "Parenthetical citation": "括号式文献引用",
    "Textual citation": "行文式文献引用",
    "Reference a label": "引用标签",
    "Reference an equation": "引用公式编号",
    "Automatic reference": "自动判断引用类型",
    "Clever reference": "智能多重引用",
    "URL": "网址",
    "Hyperlink": "超链接",
    "Insert a figure": "插入图片",
    "Figure float": "图片浮动体",
    "Table float": "表格浮动体",
    "Tabular environment": "表格环境",
    "Bulleted list": "无序列表",
    "Numbered list": "有序列表",
    "Description list": "描述列表",
    "Abstract environment": "摘要环境",
    "Centred block": "居中区块",
    "Verbatim block": "原样输出区块",
    "Quotation block": "引文区块",
    "Theorem environment": "定理环境",
    "Proof environment": "证明环境",
    "Numbered display equation": "带编号行间公式",
    "Aligned display equations": "多行对齐公式",
    "Gathered display equations": "多行居中公式",
    "Piecewise cases": "分段函数",
    "Parenthesised matrix": "圆括号矩阵",
    "Bracketed matrix": "方括号矩阵",
    "Fraction": "分数",
    "Display-style fraction": "行间大号分数",
    "Square root": "平方根",
    "Summation": "求和",
    "Product": "连乘",
    "Integral": "积分",
    "Double integral": "二重积分",
    "Contour integral": "环路积分",
    "Limit": "极限",
    "Partial derivative": "偏导符号",
    "Nabla operator": "梯度算子",
    "Infinity": "无穷大",
    "Greek alpha": "希腊字母 α",
    "Greek beta": "希腊字母 β",
    "Greek gamma": "希腊字母 γ",
    "Greek delta": "希腊字母 δ",
    "Greek epsilon": "希腊字母 ε",
    "Variant epsilon": "变体 ε",
    "Greek theta": "希腊字母 θ",
    "Greek lambda": "希腊字母 λ",
    "Greek mu": "希腊字母 μ",
    "Greek pi": "希腊字母 π",
    "Greek sigma": "希腊字母 σ",
    "Greek phi": "希腊字母 φ",
    "Greek omega": "希腊字母 ω",
    "Capital delta": "大写 Δ",
    "Capital sigma": "大写 Σ",
    "Capital omega": "大写 Ω",
    "Multiplication sign": "乘号",
    "Centred dot": "点乘号",
    "Less than or equal": "小于等于",
    "Greater than or equal": "大于等于",
    "Not equal": "不等于",
    "Approximately equal": "约等于",
    "Equivalent": "恒等于",
    "Proportional to": "正比于",
    "Element of": "属于",
    "Subset": "子集",
    "Right arrow": "右箭头",
    "Double right arrow": "推出箭头",
    "Auto-sized delimiters": "自适应括号",
    "Closing auto-sized delimiter": "自适应右括号",
    "Bold math": "数学粗体",
    "Roman math": "数学正体",
    "Calligraphic math": "数学花体",
    "Blackboard bold": "空心粗体",
    "Custom operator": "自定义算子",
    "Text inside math": "公式中的正文字",
    "Number with unit": "数值与单位",
    "Environment": "环境",
}

# English text for the entries authored in Chinese.
_DETAIL_EN = {
    "取消首行缩进": "No first-line indent",
    "内容居中": "Centre content",
    "垂直间距，如 1em": "Vertical space, e.g. 1em",
    "水平间距，如 1cm": "Horizontal space, e.g. 1cm",
    "弹性水平间距": "Stretchable horizontal space",
    "一个 em 宽空格": "One em of space",
    "两个 em 宽空格": "Two ems of space",
    "当前日期": "Today's date",
    "TeX 标志": "TeX logo",
    "LaTeX 标志": "LaTeX logo",
    "省略号": "Ellipsis",
    "小号注释文字": "Footnote-size text",
    "稍大号文字": "Slightly larger text",
    "声明定理环境": "Declare a theorem environment",
    "微调表格行高": "Tune table row height",
    "调整段落或间距": "Adjust paragraph or spacing",
    "括号式文献引用": "Parenthetical citation",
    "行文式文献引用": "Textual citation",
    "只引用作者": "Cite author only",
    "只引用年份": "Cite year only",
    "引用页码": "Reference a page",
    "引用章节标题": "Reference a section title",
    "关键词行": "Keywords line",
    "公式内对齐块": "Aligned block inside maths",
    "长公式折行": "Split a long equation",
    "引理环境": "Lemma environment",
    "定义环境": "Definition environment",
    "例题环境": "Example environment",
    "注记环境": "Remark environment",
    "并排小页面": "Side-by-side mini page",
    "代码清单环境": "Code listing block",
    "自动换行表格": "Auto-wrapping table",
    "TikZ 绘图": "TikZ drawing",
    "上划线": "Overline",
    "帽子符号": "Hat accent",
    "波浪符号": "Tilde accent",
    "向量箭头": "Vector arrow",
    "短横线": "Bar accent",
    "任意量词": "For all quantifier",
    "存在量词": "Exists quantifier",
    "不属于": "Not an element of",
    "子集或相等": "Subset or equal",
    "并集": "Union",
    "交集": "Intersection",
    "空集": "Empty set",
    "手写体 l": "Script ell",
}


def _build_completions() -> list[Completion]:
    rows: list[tuple[str, str, str]] = [
        # document structure
        ("\\documentclass", "\\documentclass[11pt]{article}", "Document class declaration"),
        ("\\usepackage", "\\usepackage{|}", "Load a LaTeX package"),
        ("\\begin", "\\begin{|}\n    \n\\end{}", "Begin environment"),
        ("\\end", "\\end{|}", "End environment"),
        ("\\title", "\\title{|}", "Document title"),
        ("\\author", "\\author{|}", "Author list"),
        ("\\date", "\\date{|}", "Document date"),
        ("\\maketitle", "\\maketitle", "Render the title block"),
        ("\\tableofcontents", "\\tableofcontents", "Table of contents"),
        ("\\listoffigures", "\\listoffigures", "List of figures"),
        ("\\listoftables", "\\listoftables", "List of tables"),
        ("\\appendix", "\\appendix", "Start appendices"),
        ("\\newpage", "\\newpage", "Page break"),
        ("\\clearpage", "\\clearpage", "Flush floats and break page"),
        ("\\input", "\\input{|}", "Include a source file"),
        ("\\include", "\\include{|}", "Include a chapter file"),
        ("\\bibliography", "\\bibliography{|}", "Use a BibTeX database"),
        ("\\bibliographystyle", "\\bibliographystyle{|}", "Set the BibTeX style"),
        ("\\addbibresource", "\\addbibresource{|}", "Register a biblatex database"),
        ("\\printbibliography", "\\printbibliography", "Print the biblatex bibliography"),
        ("\\hypersetup", "\\hypersetup{pdftitle={|}}", "Configure PDF metadata"),
        # sectioning
        ("\\part", "\\part{|}", "Part heading"),
        ("\\chapter", "\\chapter{|}", "Chapter heading"),
        ("\\section", "\\section{|}", "Section heading"),
        ("\\subsection", "\\subsection{|}", "Subsection heading"),
        ("\\subsubsection", "\\subsubsection{|}", "Subsubsection heading"),
        ("\\paragraph", "\\paragraph{|}", "Paragraph heading"),
        ("\\caption", "\\caption{|}", "Float caption"),
        ("\\label", "\\label{|}", "Cross-reference label"),
        ("\\footnote", "\\footnote{|}", "Footnote"),
        ("\\emph", "\\emph{|}", "Emphasised text"),
        ("\\textbf", "\\textbf{|}", "Bold text"),
        ("\\textit", "\\textit{|}", "Italic text"),
        ("\\texttt", "\\texttt{|}", "Monospaced text"),
        ("\\textsc", "\\textsc{|}", "Small capitals"),
        ("\\textrm", "\\textrm{|}", "Roman family text"),
        ("\\textsf", "\\textsf{|}", "Sans-serif text"),
        ("\\underline", "\\underline{|}", "Underlined text"),
        ("\\textcolor", "\\textcolor{|}{}", "Coloured text"),
        ("\\color", "\\color{|}", "Switch colour"),
        ("\\mbox", "\\mbox{|}", "Unbreakable box"),
        ("\\item", "\\item |", "List item"),
        # references & links
        ("\\cite", "\\cite{|}", "Citation"),
        ("\\citep", "\\citep{|}", "Parenthetical citation"),
        ("\\citet", "\\citet{|}", "Textual citation"),
        ("\\ref", "\\ref{|}", "Reference a label"),
        ("\\eqref", "\\eqref{|}", "Reference an equation"),
        ("\\autoref", "\\autoref{|}", "Automatic reference"),
        ("\\cref", "\\cref{|}", "Clever reference"),
        ("\\url", "\\url{|}", "URL"),
        ("\\href", "\\href{|}{}", "Hyperlink"),
        ("\\includegraphics", "\\includegraphics[width=0.8\\linewidth]{|}", "Insert a figure"),
        # floats
        ("figure", "\\begin{figure}[htbp]\n    \\centering\n    \\includegraphics[width=0.8\\linewidth]{|}\n    \\caption{}\n    \\label{fig:}\n\\end{figure}", "Figure float"),
        ("table", "\\begin{table}[htbp]\n    \\centering\n    \\caption{|}\n    \\label{tab:}\n    \\begin{tabular}{lcc}\n        \\hline\n        A & B & C \\\\\n        \\hline\n    \\end{tabular}\n\\end{table}", "Table float"),
        ("tabular", "\\begin{tabular}{lcc}\n    \\hline\n    | & & \\\\\n    \\hline\n\\end{tabular}", "Tabular environment"),
        ("itemize", "\\begin{itemize}\n    \\item |\n\\end{itemize}", "Bulleted list"),
        ("enumerate", "\\begin{enumerate}\n    \\item |\n\\end{enumerate}", "Numbered list"),
        ("description", "\\begin{description}\n    \\item[|] \n\\end{description}", "Description list"),
        ("abstract", "\\begin{abstract}\n    |\n\\end{abstract}", "Abstract environment"),
        ("center", "\\begin{center}\n    |\n\\end{center}", "Centred block"),
        ("verbatim", "\\begin{verbatim}\n|\n\\end{verbatim}", "Verbatim block"),
        ("quote", "\\begin{quote}\n    |\n\\end{quote}", "Quotation block"),
        ("theorem", "\\begin{theorem}\n    |\n\\end{theorem}", "Theorem environment"),
        ("proof", "\\begin{proof}\n    |\n\\end{proof}", "Proof environment"),
        # math
        ("equation", "\\begin{equation}\n    |\n    \\label{eq:}\n\\end{equation}", "Numbered display equation"),
        ("align", "\\begin{align}\n    | &= \n\\end{align}", "Aligned display equations"),
        ("gather", "\\begin{gather}\n    |\n\\end{gather}", "Gathered display equations"),
        ("cases", "\\begin{cases}\n    |, & x > 0 \\\\\n    0, & x \\le 0\n\\end{cases}", "Piecewise cases"),
        ("pmatrix", "\\begin{pmatrix}\n    | & \\\\\n    & \n\\end{pmatrix}", "Parenthesised matrix"),
        ("bmatrix", "\\begin{bmatrix}\n    | & \\\\\n    & \n\\end{bmatrix}", "Bracketed matrix"),
        ("\\frac", "\\frac{|}{}", "Fraction"),
        ("\\dfrac", "\\dfrac{|}{}", "Display-style fraction"),
        ("\\sqrt", "\\sqrt{|}", "Square root"),
        ("\\sum", "\\sum_{| = 1}^{n}", "Summation"),
        ("\\prod", "\\prod_{| = 1}^{n}", "Product"),
        ("\\int", "\\int_{|}^{} ", "Integral"),
        ("\\iint", "\\iint_{|}^{} ", "Double integral"),
        ("\\oint", "\\oint_{|}^{} ", "Contour integral"),
        ("\\lim", "\\lim_{| \\to 0}", "Limit"),
        ("\\partial", "\\partial |", "Partial derivative"),
        ("\\nabla", "\\nabla |", "Nabla operator"),
        ("\\infty", "\\infty", "Infinity"),
        ("\\alpha", "\\alpha", "Greek alpha"),
        ("\\beta", "\\beta", "Greek beta"),
        ("\\gamma", "\\gamma", "Greek gamma"),
        ("\\delta", "\\delta", "Greek delta"),
        ("\\epsilon", "\\epsilon", "Greek epsilon"),
        ("\\varepsilon", "\\varepsilon", "Variant epsilon"),
        ("\\theta", "\\theta", "Greek theta"),
        ("\\lambda", "\\lambda", "Greek lambda"),
        ("\\mu", "\\mu", "Greek mu"),
        ("\\pi", "\\pi", "Greek pi"),
        ("\\sigma", "\\sigma", "Greek sigma"),
        ("\\phi", "\\phi", "Greek phi"),
        ("\\omega", "\\omega", "Greek omega"),
        ("\\Delta", "\\Delta", "Capital delta"),
        ("\\Sigma", "\\Sigma", "Capital sigma"),
        ("\\Omega", "\\Omega", "Capital omega"),
        ("\\times", "\\times", "Multiplication sign"),
        ("\\cdot", "\\cdot", "Centred dot"),
        ("\\leq", "\\leq", "Less than or equal"),
        ("\\geq", "\\geq", "Greater than or equal"),
        ("\\neq", "\\neq", "Not equal"),
        ("\\approx", "\\approx", "Approximately equal"),
        ("\\equiv", "\\equiv", "Equivalent"),
        ("\\propto", "\\propto", "Proportional to"),
        ("\\in", "\\in", "Element of"),
        ("\\subset", "\\subset", "Subset"),
        ("\\rightarrow", "\\rightarrow", "Right arrow"),
        ("\\Rightarrow", "\\Rightarrow", "Double right arrow"),
        ("\\left", "\\left(|\\right)", "Auto-sized delimiters"),
        ("\\right", "\\right|", "Closing auto-sized delimiter"),
        ("\\mathbf", "\\mathbf{|}", "Bold math"),
        ("\\mathrm", "\\mathrm{|}", "Roman math"),
        ("\\mathcal", "\\mathcal{|}", "Calligraphic math"),
        ("\\mathbb", "\\mathbb{|}", "Blackboard bold"),
        ("\\operatorname", "\\operatorname{|}", "Custom operator"),
        ("\\text", "\\text{|}", "Text inside math"),
        ("\\SI", "\\SI{|}{}", "Number with unit"),
        # common text & spacing helpers
        ("\\noindent", "\\noindent |", "取消首行缩进"),
        ("\\centering", "\\centering\n|", "内容居中"),
        ("\\vspace", "\\vspace{|}", "垂直间距，如 1em"),
        ("\\hspace", "\\hspace{|}", "水平间距，如 1cm"),
        ("\\hfill", "\\hfill |", "弹性水平间距"),
        ("\\quad", "\\quad |", "一个 em 宽空格"),
        ("\\qquad", "\\qquad |", "两个 em 宽空格"),
        ("\\today", "\\today", "当前日期"),
        ("\\TeX", "\\TeX", "TeX 标志"),
        ("\\LaTeX", "\\LaTeX", "LaTeX 标志"),
        ("\\dots", "\\dots", "省略号"),
        ("\\footnotesize", "{\\footnotesize |}", "小号注释文字"),
        ("\\large", "{\\large |}", "稍大号文字"),
        # structure, cross references and bibliography
        ("\\newtheorem", "\\newtheorem{theorem}{Theorem}[section]", "声明定理环境"),
        ("\\renewcommand", "\\renewcommand{\\arraystretch}{1.15}", "微调表格行高"),
        ("\\setlength", "\\setlength{\\parindent}{0pt}", "调整段落或间距"),
        ("\\parencite", "\\parencite{|}", "括号式文献引用"),
        ("\\textcite", "\\textcite{|}", "行文式文献引用"),
        ("\\citeauthor", "\\citeauthor{|}", "只引用作者"),
        ("\\citeyear", "\\citeyear{|}", "只引用年份"),
        ("\\pageref", "\\pageref{|}", "引用页码"),
        ("\\nameref", "\\nameref{|}", "引用章节标题"),
        ("\\keywords", "\\noindent\\textbf{Keywords:} |", "关键词行"),
        # extra environments
        ("aligned", "\\begin{aligned}\n    | &= \\\\\n\\end{aligned}", "公式内对齐块"),
        ("multline", "\\begin{multline}\n    | \\\\\n    \n\\end{multline}", "长公式折行"),
        ("lemma", "\\begin{lemma}\n    |\n\\end{lemma}", "引理环境"),
        ("definition", "\\begin{definition}\n    |\n\\end{definition}", "定义环境"),
        ("example", "\\begin{example}\n    |\n\\end{example}", "例题环境"),
        ("remark", "\\begin{remark}\n    |\n\\end{remark}", "注记环境"),
        ("minipage", "\\begin{minipage}{0.48\\linewidth}\n    |\n\\end{minipage}", "并排小页面"),
        ("lstlisting", "\\begin{lstlisting}[language=Python]\n|\n\\end{lstlisting}", "代码清单环境"),
        ("tabularx", "\\begin{tabularx}{\\linewidth}{lX}\n    | & \\\\\n\\end{tabularx}", "自动换行表格"),
        ("tikzpicture", "\\begin{tikzpicture}\n    |\n\\end{tikzpicture}", "TikZ 绘图"),
        # more math symbols
        ("\\overline", "\\overline{|}", "上划线"),
        ("\\hat", "\\hat{|}", "帽子符号"),
        ("\\tilde", "\\tilde{|}", "波浪符号"),
        ("\\vec", "\\vec{|}", "向量箭头"),
        ("\\bar", "\\bar{|}", "短横线"),
        ("\\forall", "\\forall |", "任意量词"),
        ("\\exists", "\\exists |", "存在量词"),
        ("\\notin", "\\notin |", "不属于"),
        ("\\subseteq", "\\subseteq |", "子集或相等"),
        ("\\cup", "\\cup |", "并集"),
        ("\\cap", "\\cap |", "交集"),
        ("\\emptyset", "\\emptyset", "空集"),
        ("\\ell", "\\ell |", "手写体 l"),
    ]
    items: list[Completion] = []
    for name, snippet, detail in rows:
        if not name.startswith("\\") and not name[0].isalpha():
            continue
        items.append(Completion(name, snippet, _DETAIL_ZH.get(detail, detail)))
    # environment completions are triggered by plain names after \begin{
    envs = ["equation", "equation*", "align", "align*", "gather", "multline", "figure", "figure*", "table", "table*", "tabular", "tabularx", "itemize", "enumerate", "description", "abstract", "theorem", "lemma", "definition", "example", "proof", "cases", "pmatrix", "bmatrix", "split", "aligned", "center", "quote", "verbatim", "minipage", "lstlisting", "tikzpicture"]
    existing = {c.name for c in items}
    for e in envs:
        if e not in existing:
            items.append(Completion(e, e, "环境"))
    return items


COMPLETIONS = _build_completions()

_COMPLETION_COUNT_ROLE = Qt.ItemDataRole.UserRole + 3
_BEGIN_END_RE = re.compile(r"\\(begin|end)\s*\{([^{}\n]+)\}")
_VERBATIM_ENVS = {"verbatim", "verbatim*", "lstlisting", "minted", "Verbatim", "alltt"}


def _strip_line_comment(line: str) -> str:
    """Return the part of a line before an unescaped ``%`` comment."""
    out = []
    backslashes = 0
    for ch in line:
        if ch == "%" and backslashes % 2 == 0:
            break
        out.append(ch)
        if ch == "\\":
            backslashes += 1
        else:
            backslashes = 0
    return "".join(out)


def _line_env_stats(masked: str) -> tuple[int, int, int]:
    """Return (leading end count, begin count, total end count) for a line."""
    lead = 0
    rest = masked.lstrip()
    while True:
        m = re.match(r"\\end\s*\{([^{}]+)\}\s*", rest)
        if not m:
            break
        if m.group(1).strip() != "document":
            lead += 1
        rest = rest[m.end():]
    begins = 0
    ends = 0
    for m in _BEGIN_END_RE.finditer(masked):
        env = m.group(2).strip()
        if env == "document":
            continue
        if m.group(1) == "begin":
            begins += 1
        else:
            ends += 1
    return lead, begins, ends


def _env_depth_before(text: str, pos: int) -> int:
    depth = 0
    prefix = text[:max(0, pos)]
    for line in prefix.split("\n"):
        masked = _strip_line_comment(line)
        _lead, begins, ends = _line_env_stats(masked)
        depth = max(0, depth + begins - ends)
    return depth


def format_latex_structure(text: str, tab_width: int = 4, base_depth: int = 0) -> str:
    """Normalise indentation and whitespace according to LaTeX environment nesting.

    The transformation is deliberately conservative: it never rewrites command
    arguments or text content.  It normalises line endings, expands tabs, trims
    trailing whitespace, rebuilds structural indentation from ``\\begin`` /
    ``\\end`` nesting, collapses runs of blank lines, and leaves verbatim
    environments untouched internally.  ``document`` itself is not indented.
    """
    if not text:
        return text
    tab_width = max(1, int(tab_width or 4))
    had_final_newline = text.endswith(("\n", "\r"))
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalised.split("\n")
    if had_final_newline and lines and lines[-1] == "":
        lines = lines[:-1]
    depth = max(0, int(base_depth))
    verbatim_env: str | None = None
    out: list[str] = []
    prev_blank = False
    for raw in lines:
        expanded = raw.expandtabs(tab_width).rstrip()
        if verbatim_env is not None:
            masked = _strip_line_comment(expanded)
            if re.search(r"\\end\s*\{" + re.escape(verbatim_env) + r"\}", masked):
                lead, begins, ends = _line_env_stats(masked)
                indent_depth = max(0, depth - lead)
                stripped = expanded.strip()
                out.append(" " * (indent_depth * tab_width) + stripped if stripped else "")
                depth = max(0, depth + begins - ends)
                verbatim_env = None
                prev_blank = False
            else:
                out.append(expanded)
                prev_blank = False
            continue
        if not expanded.strip():
            if prev_blank:
                continue
            out.append("")
            prev_blank = True
            continue
        prev_blank = False
        masked = _strip_line_comment(expanded)
        lead, begins, ends = _line_env_stats(masked)
        indent_depth = max(0, depth - lead)
        stripped = expanded.strip()
        out.append(" " * (indent_depth * tab_width) + stripped)
        depth = max(0, depth + begins - ends)
        if "\n" not in stripped:
            for m in _BEGIN_END_RE.finditer(masked):
                if m.group(1) == "begin" and m.group(2).strip() in _VERBATIM_ENVS:
                    # Same-line begin+end is already balanced; only enter verbatim
                    # mode when the environment remains open after this line.
                    env = m.group(2).strip()
                    if not re.search(r"\\end\s*\{" + re.escape(env) + r"\}", masked[m.end():]):
                        verbatim_env = env
                    break
    result = "\n".join(out)
    if had_final_newline and not result.endswith("\n"):
        result += "\n"
    return result


def extract_latex_tokens(text: str) -> set[str]:
    """Extract command and environment identifiers from LaTeX source for learning."""
    tokens: set[str] = set()
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        masked = _strip_line_comment(line)
        for m in _BEGIN_END_RE.finditer(masked):
            if m.group(1) == "begin":
                env = m.group(2).strip()
                if env and env != "document":
                    tokens.add(env)
        for m in re.finditer(r"\\[A-Za-z@]+\*?", masked):
            cmd = m.group(0)
            if cmd not in ("\\begin", "\\end") and len(cmd) > 1:
                tokens.add(cmd)
    return tokens


class CompletionDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return QSize(410, 31)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = option.rect.adjusted(4, 1, -4, -1)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        if selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(theme.color(theme.ACCENT, 0.18))
            painter.drawRoundedRect(rect, 7, 7)
        elif hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(theme.overlay_qcolor(0.045))
            painter.drawRoundedRect(rect, 7, 7)
        name = index.data(Qt.ItemDataRole.UserRole + 1) or ""
        detail = index.data(Qt.ItemDataRole.UserRole + 2) or ""
        count = int(index.data(_COMPLETION_COUNT_ROLE) or 0)
        nf = theme.mono_font(12, 600)
        df = theme.ui_font(11, 400)
        if count > 0 and not selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(theme.color(theme.ACCENT, 0.085))
            painter.drawRoundedRect(rect, 7, 7)
        if count > 0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.ACCENT))
            painter.drawRoundedRect(QRect(rect.left() + 2, rect.top() + 7, 3, rect.height() - 14), 1.5, 1.5)
        painter.setFont(nf)
        if count > 0:
            painter.setPen(QColor(theme.ACCENT_HOVER if not selected else theme.TEXT))
        else:
            painter.setPen(QColor(theme.TEXT if selected else theme.TEXT2))
        name_rect = QRect(rect.left() + 12, rect.top(), 152, rect.height())
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, i18n.tr(name))
        badge_w = 78 if count > 0 else 0
        painter.setFont(df)
        painter.setPen(QColor(theme.TEXT2 if selected else theme.MUTED))
        detail_rect = QRect(rect.left() + 164, rect.top(), max(30, rect.width() - 172 - badge_w), rect.height())
        metric = painter.fontMetrics()
        painter.drawText(detail_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, metric.elidedText(i18n.tr(detail), Qt.TextElideMode.ElideRight, detail_rect.width()))
        if count > 0:
            bf = theme.ui_font(9, 600)
            painter.setFont(bf)
            painter.setPen(QColor(theme.ACCENT_HOVER))
            badge_rect = QRect(rect.right() - 82, rect.top(), 74, rect.height())
            painter.drawText(badge_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                             ("Used ×%d" % count) if i18n.is_en() else ("常用 ×%d" % count))
        painter.restore()


# ---------------------------------------------------------------------------
# LaTeX syntax highlighter
# ---------------------------------------------------------------------------
class _Fmt:
    def __init__(self):
        self.command = QTextCharFormat(); self.command.setForeground(QColor(theme.SYN_COMMAND)); self.command.setFontWeight(QFont.Weight.DemiBold)
        self.command_dim = QTextCharFormat(); self.command_dim.setForeground(QColor(theme.SYN_COMMAND_DIM))
        self.env = QTextCharFormat(); self.env.setForeground(QColor(theme.SYN_ENV)); self.env.setFontWeight(QFont.Weight.DemiBold)
        self.math = QTextCharFormat(); self.math.setForeground(QColor(theme.SYN_MATH))
        self.brace = QTextCharFormat(); self.brace.setForeground(QColor(theme.SYN_BRACE))
        self.option = QTextCharFormat(); self.option.setForeground(QColor(theme.SYN_OPTION))
        self.number = QTextCharFormat(); self.number.setForeground(QColor(theme.SYN_NUMBER))
        self.comment = QTextCharFormat(); self.comment.setForeground(QColor(theme.SYN_COMMENT)); self.comment.setFontItalic(True)
        self.special = QTextCharFormat(); self.special.setForeground(QColor(theme.SYN_SPECIAL))
        self.key = QTextCharFormat(); self.key.setForeground(QColor(theme.SYN_KEY))
        self.string = QTextCharFormat(); self.string.setForeground(QColor(theme.SYN_STRING))


class LatexHighlighter(QSyntaxHighlighter):
    COMMAND = re.compile(r"\\[A-Za-z@]+\*?")
    ENV = re.compile(r"\\(?:begin|end)\s*\{([^{}]*)\}")
    REFS = re.compile(
        r"\\(?P<cmd>cite[a-zA-Z]*|ref|eqref|pageref|autoref|cref|Cref|label|url|href|includegraphics|bibliography|bibliographystyle|input|include|addbibresource)\*?"
        r"(?:\s*\[[^\]]*\])?\s*\{(?P<arg>[^{}]*)\}"
    )
    OPT = re.compile(r"\[[^\[\]\n]{1,70}\]")
    NUMBER = re.compile(r"(?<![A-Za-z\\])\d+(?:\.\d+)?")
    SPECIAL = re.compile(r"\\\\(?:\[[^\]]*\])?|[$&_^~]")
    BRACES = re.compile(r"[{}]")
    MATH_OPEN = re.compile(
        r"\\\[|\$\$|\\\(|\\begin\{(equation\*?|align\*?|multline\*?|gather\*?|eqnarray\*?|displaymath|math)\}|(?<!\\)\$"
    )
    TERMINATORS = {
        1: re.compile(r"\\\]"),
        2: re.compile(r"\$\$"),
        3: re.compile(r"\\\)"),
        4: re.compile(r"(?<!\\)\$"),
    }

    def __init__(self, document):
        super().__init__(document)
        self.f = _Fmt()

    @staticmethod
    def _comment_start(text: str) -> int:
        i = 0
        n = len(text)
        while i < n:
            if text[i] == "%":
                backslashes = 0
                j = i - 1
                while j >= 0 and text[j] == "\\":
                    backslashes += 1
                    j -= 1
                if backslashes % 2 == 0:
                    return i
            i += 1
        return n

    def _apply_normal(self, text: str, start: int, end: int, fmt_allowed: bool = True):
        f = self.f
        if end <= start:
            return
        def setf(rx, fmt, group=0):
            for m in rx.finditer(text, start, end):
                s = m.start(group)
                e = m.end(group)
                if s >= start and e <= end and e > s:
                    self.setFormat(s, e - s, fmt)

        self.setFormat(start, end - start, QTextCharFormat())
        setf(self.COMMAND, f.command)
        setf(self.SPECIAL, f.special)
        setf(self.NUMBER, f.number)
        setf(self.OPT, f.option)
        setf(self.BRACES, f.brace)
        # Environment names
        for m in self.ENV.finditer(text, start, end):
            s, e = m.start(1), m.end(1)
            if s >= start and e <= end:
                self.setFormat(s, e - s, f.env)
        # Reference and path arguments
        for m in self.REFS.finditer(text, start, end):
            cmd = m.group("cmd")
            s, e = m.start("arg"), m.end("arg")
            if s >= start and e <= end and e > s:
                self.setFormat(s, e - s, f.key if cmd.startswith("cite") or cmd in {"ref", "eqref", "pageref", "autoref", "cref", "Cref", "label"} else f.string)

    def _apply_math_detail(self, text: str, start: int, end: int):
        f = self.f
        if end <= start:
            return
        self.setFormat(start, end - start, f.math)
        for m in self.COMMAND.finditer(text, start, end):
            s, e = m.start(), min(m.end(), end)
            if s >= start:
                self.setFormat(s, e - s, f.command)
        for m in self.NUMBER.finditer(text, start, end):
            s, e = m.start(), min(m.end(), end)
            if s >= start:
                self.setFormat(s, e - s, f.number)
        for m in self.BRACES.finditer(text, start, end):
            if start <= m.start() < end:
                self.setFormat(m.start(), 1, f.brace)

    def highlightBlock(self, text: str):
        n = len(text)
        comment = self._comment_start(text)
        work_end = comment
        state_in = self.previousBlockState()
        if state_in is None or state_in < 0:
            state_in = 0
        state_out = 0
        math_ranges: list[tuple[int, int]] = []
        pos = 0

        env_terms = {
            "equation": 5, "equation*": 5, "align": 6, "align*": 6, "gather": 7, "gather*": 7,
            "multline": 8, "multline*": 8, "eqnarray": 9, "eqnarray*": 9, "displaymath": 10, "math": 11,
        }
        term_text = {5: r"\\end\{equation\*?\}", 6: r"\\end\{align\*?\}", 7: r"\\end\{gather\*?\}", 8: r"\\end\{multline\*?\}", 9: r"\\end\{eqnarray\*?\}", 10: r"\\end\{displaymath\}", 11: r"\\end\{math\}"}
        for k, v in term_text.items():
            if k not in self.TERMINATORS:
                self.TERMINATORS[k] = re.compile(v)

        if state_in and state_in in self.TERMINATORS:
            m = self.TERMINATORS[state_in].search(text, 0, work_end)
            if m:
                math_ranges.append((0, m.end()))
                pos = m.end()
            else:
                math_ranges.append((0, work_end))
                state_out = state_in
                pos = work_end

        while pos < work_end and state_out == 0:
            m = self.MATH_OPEN.search(text, pos, work_end)
            if not m:
                break
            opener = m.group(0)
            state = 0
            if opener == "\\[":
                state = 1
            elif opener == "$$":
                state = 2
            elif opener == "\\(":
                state = 3
            elif opener == "$":
                state = 4
            else:
                state = env_terms.get(m.group(1), 1)
            term_rx = self.TERMINATORS.get(state)
            close = term_rx.search(text, m.end(), work_end) if term_rx else None
            if close:
                math_ranges.append((m.start(), close.end()))
                pos = close.end()
            else:
                math_ranges.append((m.start(), work_end))
                state_out = state
                break

        self._apply_normal(text, 0, work_end)
        for s, e in math_ranges:
            self._apply_math_detail(text, s, e)
        if comment < n:
            self.setFormat(comment, n - comment, self.f.comment)
        self.setCurrentBlockState(state_out)


# ---------------------------------------------------------------------------
# Line-number gutter
# ---------------------------------------------------------------------------
class LineNumberArea(QWidget):
    def __init__(self, editor: "LatexEditor"):
        super().__init__(editor)
        self.editor = editor
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)

    def mousePressEvent(self, event):
        self.editor.gutter_click(event.position().y())
        event.accept()


# ---------------------------------------------------------------------------
# Editor widget
# ---------------------------------------------------------------------------
class LatexEditor(QPlainTextEdit):
    cursorInfoChanged = Signal(int, int, int)
    statsChanged = Signal(int, int, int)
    saveRequested = Signal()
    formatApplied = Signal(str)
    tokenUsed = Signal(str)
    referenceClicked = Signal(str, str)

    def __init__(self, text: str = "", font_size: int = 14, tab_width: int = 4, parent=None,
                 line_spacing: float = 1.55, font_family: str = "", auto_pair: bool = True,
                 auto_complete: bool = True, wrap: bool = True, highlight_current: bool = True,
                 show_whitespace: bool = False):
        super().__init__(parent)
        self.font_size = font_size
        self.tab_width = tab_width
        self.show_line_numbers = True
        self.line_spacing = float(line_spacing or 1.55)
        self.font_family = font_family or ""
        self.auto_pair = bool(auto_pair)
        self.auto_complete = bool(auto_complete)
        self.wrap_enabled = bool(wrap)
        self.highlight_current = bool(highlight_current)
        self.show_whitespace = bool(show_whitespace)
        self.show_indent_guides = True
        self.symbol_provider = None
        self.token_counts_provider = None
        self.context_menu_provider = None
        self._last_token_emit: tuple[str, float] = ("", 0.0)
        self._search_term = ""
        self._search_flags = {"case": False, "word": False, "regex": False}
        self._search_ranges: list[tuple[int, int]] = []
        self._search_current: tuple[int, int] | None = None
        self._flash_span: tuple[int, int] | None = None
        self._flash_on = False
        self._flash_timer = QTimer(self)
        self._flash_timer.setInterval(230)
        self._flash_timer.timeout.connect(self._tick_flash)
        self._flash_ticks = 0
        self._stats_timer = QTimer(self)
        self._stats_timer.setSingleShot(True)
        self._stats_timer.setInterval(260)
        self._stats_timer.timeout.connect(self._emit_stats)

        self.setFrameShape(QPlainTextEdit.Shape.NoFrame)
        self._apply_wrap_mode()
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * tab_width)
        self.setCursorWidth(2)
        self.setCenterOnScroll(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self._update_line_number_area_width)
        self.updateRequest.connect(self._update_line_number_area)
        self.cursorPositionChanged.connect(self._on_cursor_moved)
        self.textChanged.connect(self._on_text_changed)
        self.selectionChanged.connect(self._update_extra_selections)

        self.highlighter = LatexHighlighter(self.document())
        self.setFont(self._editor_font())
        self.setStyleSheet(f"QPlainTextEdit {{ background: {theme.EDITOR_BG}; color: {theme.TEXT}; padding: 0; }}")
        self.setPlaceholderText(i18n.tr("在这里输入 LaTeX 源码 · 输入 \\ 可唤出补全列表，Ctrl+Space 手动补全，Ctrl+Enter 编译"))
        self.document().setDocumentMargin(16)
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)
        self.setPlainText(text)
        self._apply_line_spacing()
        self._apply_whitespace_option()

        # completion popup
        self._popup: QListWidget | None = None
        self._popup_items: list = []
        self._popup_start = 0
        self._popup_query = ""
        self._completion_mode = "command"

        self._apply_editor_palette()
        self._update_line_number_area_width(0)
        self._update_extra_selections()
        self._emit_stats()

    # ---- appearance -------------------------------------------------------
    def _editor_font(self):
        return theme.mono_font(self.font_size, family=self.font_family or None)

    def _apply_wrap_mode(self):
        if self.wrap_enabled:
            self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
            self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        else:
            self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            self.setWordWrapMode(QTextOption.WrapMode.NoWrap)

    def _apply_line_spacing(self):
        """Set proportional line height on every block for airy, readable code."""
        doc = self.document()
        was_modified = doc.isModified()
        pos = self.textCursor().position()
        doc.setUndoRedoEnabled(False)
        cur = QTextCursor(doc)
        cur.select(QTextCursor.SelectionType.Document)
        fmt = QTextBlockFormat()
        fmt.setLineHeight(float(max(100, int(round(self.line_spacing * 100)))), int(QTextBlockFormat.LineHeightTypes.ProportionalHeight.value))
        cur.mergeBlockFormat(fmt)
        doc.setUndoRedoEnabled(True)
        doc.setModified(was_modified)
        cur = self.textCursor()
        cur.setPosition(min(pos, len(self.toPlainText())))
        self.setTextCursor(cur)

    def _apply_whitespace_option(self):
        opt = self.document().defaultTextOption()
        flags = opt.flags()
        if self.show_whitespace:
            flags |= QTextOption.Flag.ShowTabsAndSpaces
        else:
            flags &= ~QTextOption.Flag.ShowTabsAndSpaces
        opt.setFlags(flags)
        self.document().setDefaultTextOption(opt)
        self.viewport().update()

    def _apply_editor_palette(self):
        pal = self.palette()
        pal.setColor(pal.ColorRole.Base, QColor(theme.EDITOR_BG))
        pal.setColor(pal.ColorRole.Text, QColor(theme.TEXT))
        pal.setColor(pal.ColorRole.Highlight, QColor(theme.SELECT_BG))
        pal.setColor(pal.ColorRole.HighlightedText, QColor(theme.SELECT_TEXT))
        self.setPalette(pal)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * self.tab_width)
        self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.show_indent_guides:
            self._paint_indent_guides(event.rect())

    def _paint_indent_guides(self, clip_rect: QRect):
        """Subtle vertical guides for leading indentation and wrapped lines."""
        if not self.isVisible() or self.blockCount() <= 1:
            return
        block = self.firstVisibleBlock()
        if not block.isValid():
            return
        offset = self.contentOffset()
        space_w = max(3.0, float(self.fontMetrics().horizontalAdvance(" ")))
        tab_w = max(1, int(self.tab_width))
        base_x = offset.x() + float(self.document().documentMargin()) + 0.5
        bottom = clip_rect.bottom()
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cur_block_no = self.textCursor().blockNumber()
        guide_base = QColor(theme.ACCENT)
        painted = 0
        while block.isValid() and painted < 140:
            geo = self.blockBoundingGeometry(block)
            top = int(round(geo.translated(offset).top()))
            height = int(round(self.blockBoundingGeometry(block).height()))
            if top > bottom:
                break
            if geo.bottom() + offset.y() >= clip_rect.top():
                text = block.text()
                if text:
                    lead_len = len(text) - len(text.lstrip(" \t"))
                    cols = 0
                    for ch in text[:lead_len]:
                        cols += (tab_w - (cols % tab_w)) if ch == "\t" else 1
                    if cols > 0:
                        is_cur = block.blockNumber() == cur_block_no
                        col = QColor(guide_base)
                        col.setAlpha(52 if is_cur else 30)
                        painter.setPen(QPen(col, 1.0))
                        k = tab_w
                        # For already-indented lines draw guides from the first level
                        # up to and including the line's own indentation column.
                        while k <= cols:
                            gx = int(round(base_x + k * space_w))
                            if clip_rect.left() - 2 <= gx <= clip_rect.right() + 2:
                                painter.drawLine(gx, top + 3, gx, top + max(4, height - 3))
                            k += tab_w
                painted += 1
            block = block.next()
        painter.end()
        self.line_number_area.update()
        self.viewport().update()

    def apply_preferences(self, font_size: int, tab_width: int, show_line_numbers: bool = True,
                          line_spacing: float | None = None, font_family: str | None = None,
                          auto_pair: bool | None = None, auto_complete: bool | None = None,
                          wrap: bool | None = None, highlight_current: bool | None = None,
                          show_whitespace: bool | None = None):
        self.font_size = int(font_size)
        self.tab_width = int(tab_width)
        self.show_line_numbers = bool(show_line_numbers)
        changed_metrics = False
        if line_spacing is not None:
            new_sp = float(line_spacing)
            changed_metrics = changed_metrics or abs(new_sp - self.line_spacing) > 1e-3
            self.line_spacing = new_sp
        if font_family is not None and font_family != self.font_family:
            self.font_family = font_family
            changed_metrics = True
        if auto_pair is not None:
            self.auto_pair = bool(auto_pair)
        if auto_complete is not None:
            self.auto_complete = bool(auto_complete)
        if wrap is not None:
            self.wrap_enabled = bool(wrap)
            self._apply_wrap_mode()
        if highlight_current is not None:
            self.highlight_current = bool(highlight_current)
        if show_whitespace is not None:
            self.show_whitespace = bool(show_whitespace)
            self._apply_whitespace_option()
        self.setFont(self._editor_font())
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * tab_width)
        if changed_metrics:
            self._apply_line_spacing()
        self._apply_editor_palette()
        self._update_line_number_area_width(0)
        self._update_extra_selections()
        self.viewport().update()

    def set_plain_text_keep_undo(self, text: str):
        self.setPlainText(text)
        self._apply_line_spacing()
        self._apply_whitespace_option()
        self.document().setModified(False)

    # ---- gutter -----------------------------------------------------------
    def line_number_area_width(self) -> int:
        if not self.show_line_numbers:
            return 12
        digits = max(2, len(str(max(1, self.blockCount()))))
        fm = theme.mono_font(max(10, self.font_size - 2))
        from PySide6.QtGui import QFontMetrics
        w = QFontMetrics(fm).horizontalAdvance("9") * digits
        return max(50, w + 32)

    def _update_line_number_area_width(self, _count=0):
        self.setViewportMargins(self.line_number_area_width() if self.show_line_numbers else 0, 0, 0, 16 if self.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff else 0)
        self.line_number_area.resize(self.line_number_area_width(), self.height())
        self.line_number_area.update()

    def _update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor(theme.EDITOR_GUTTER))
        painter.setPen(QColor(theme.GUTTER_LINE))
        painter.drawLine(self.line_number_area.width() - 1, event.rect().top(), self.line_number_area.width() - 1, event.rect().bottom())
        if not self.show_line_numbers:
            painter.end()
            return
        block = self.firstVisibleBlock()
        number = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())
        current = self.textCursor().blockNumber()
        painter.setFont(theme.mono_font(max(10, self.font_size - 2), 500))
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                is_current = number == current
                painter.setPen(QColor(theme.ACCENT_HOVER if is_current else theme.LINE_NUM))
                painter.drawText(0, top + 5, self.line_number_area.width() - 14, self.fontMetrics().height() + 2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, str(number + 1))
                if is_current:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QColor(theme.ACCENT))
                    painter.drawRoundedRect(6, top + 8, 2, self.fontMetrics().height() - 4, 1, 1)
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            number += 1
        painter.end()

    def gutter_click(self, y: float):
        cursor = self.cursorForPosition(QPoint(4, int(y)))
        self.setTextCursor(cursor)
        self.setFocus()

    # ---- extra selections --------------------------------------------------
    def _char_format(self, background=None, foreground=None, underline=None):
        fmt = QTextCharFormat()
        if background is not None:
            fmt.setBackground(background)
        if foreground is not None:
            fmt.setForeground(foreground)
        if underline is not None:
            fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
            fmt.setUnderlineColor(underline)
        return fmt

    def _update_extra_selections(self):
        selections = []
        # current line
        if self.highlight_current:
            sel = QTextEdit.ExtraSelection()
            sel.format = self._char_format(background=theme.overlay_qcolor(0.045))
            sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            selections.append(sel)

        # error flash highlight
        if self._flash_span is not None:
            s, e = self._flash_span
            text_len = len(self.toPlainText())
            if 0 <= s <= text_len:
                e = max(s + 1, min(e, text_len))
                cur = QTextCursor(self.document())
                cur.setPosition(s)
                cur.setPosition(e, QTextCursor.MoveMode.KeepAnchor)
                fs = QTextEdit.ExtraSelection()
                if self._flash_on:
                    fs.format = self._char_format(
                        background=theme.color(theme.RED, 0.42),
                        foreground=QColor(theme.SELECT_TEXT),
                        underline=QColor(theme.RED),
                    )
                else:
                    fs.format = self._char_format(
                        background=theme.color(theme.AMBER, 0.10),
                        underline=QColor(theme.AMBER),
                    )
                fs.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                fs.cursor = cur
                selections.append(fs)

        # search hits
        text = self.toPlainText()
        for s, e in self._search_ranges[:800]:
            if e > len(text):
                continue
            cur = QTextCursor(self.document())
            cur.setPosition(s)
            cur.setPosition(e, QTextCursor.MoveMode.KeepAnchor)
            fs = QTextEdit.ExtraSelection()
            is_current = self._search_current == (s, e)
            fs.format = self._char_format(
                background=theme.color(theme.SEARCH_CUR_BG if is_current else theme.SEARCH_BG, 0.78 if is_current else 0.24),
                foreground=QColor(theme.SEARCH_TEXT) if is_current else None,
                underline=QColor(theme.GOLD),
            )
            fs.cursor = cur
            selections.append(fs)

        # matching brackets
        match = self._matching_bracket_positions()
        if match:
            for p in match:
                cur = QTextCursor(self.document())
                cur.setPosition(p)
                cur.setPosition(p + 1, QTextCursor.MoveMode.KeepAnchor)
                fs = QTextEdit.ExtraSelection()
                fs.format = self._char_format(background=theme.color(theme.BRACKET_BG, 0.34), foreground=QColor(theme.BRACKET_TEXT))
                fs.cursor = cur
                selections.append(fs)

        # matching LaTeX environment pair (\begin{...} ... \end{...})
        for s, e in self._matching_environment_ranges():
            cur = QTextCursor(self.document())
            cur.setPosition(s)
            cur.setPosition(e, QTextCursor.MoveMode.KeepAnchor)
            fs = QTextEdit.ExtraSelection()
            fs.format = self._char_format(
                background=theme.color(theme.ACCENT, 0.13),
                foreground=QColor(theme.ACCENT_HOVER),
                underline=theme.color(theme.ACCENT, 0.55),
            )
            fs.cursor = cur
            selections.append(fs)

        self.setExtraSelections(selections)

    # ---- diagnostic flash ---------------------------------------------------
    def flash_range(self, start: int, end: int, duration_ticks: int = 10):
        text_len = len(self.toPlainText())
        if text_len == 0:
            return
        start = max(0, min(start, text_len - 1))
        end = max(start + 1, min(end, text_len))
        self._flash_span = (start, end)
        self._flash_on = True
        self._flash_ticks = duration_ticks
        self._flash_timer.start()
        self._update_extra_selections()

    def clear_flash(self):
        self._flash_timer.stop()
        self._flash_span = None
        self._flash_on = False
        self._update_extra_selections()

    def _tick_flash(self):
        self._flash_ticks -= 1
        if self._flash_ticks <= 0:
            self.clear_flash()
            return
        self._flash_on = not self._flash_on
        self._update_extra_selections()

    def flash_line(self, line: int, col: int = 1, select_len: int = 0):
        """Jump to a diagnostic location and pulse a high-contrast highlight."""
        self.goto_line(line, col, select_len)
        block = self.document().findBlockByNumber(max(0, line - 1))
        if not block.isValid():
            return
        if select_len and select_len > 0:
            start = block.position() + max(0, col - 1)
            end = start + select_len
        else:
            start = block.position()
            end = block.position() + max(1, len(block.text()))
        self.flash_range(start, end)

    def _matching_bracket_positions(self):
        cursor = self.textCursor()
        text = self.toPlainText()
        n = len(text)
        if n == 0:
            return None
        pairs = {"(": ")", "[": "]", "{": "}"}
        reverse = {v: k for k, v in pairs.items()}
        pos = cursor.position()
        candidates = []
        if pos > 0 and text[pos - 1] in pairs:
            candidates.append(pos - 1)
        if pos < n and text[pos] in reverse:
            candidates.append(pos)
        if not candidates:
            return None
        start = candidates[0]
        ch = text[start]
        if ch in pairs:
            opening, closing = ch, pairs[ch]
            depth = 0
            for i in range(start, min(n, start + 12000)):
                if text[i] == opening:
                    depth += 1
                elif text[i] == closing:
                    depth -= 1
                    if depth == 0:
                        return (start, i)
        else:
            opening, closing = reverse[ch], ch
            depth = 0
            for i in range(start, max(-1, start - 12000), -1):
                if text[i] == closing:
                    depth += 1
                elif text[i] == opening:
                    depth -= 1
                    if depth == 0:
                        return (i, start)
        return None

    def _matching_environment_ranges(self) -> list[tuple[int, int]]:
        """Highlight the matching \\begin{env} / \\end{env} pair around the caret."""
        cur = self.textCursor()
        block = cur.block()
        if not block.isValid():
            return []
        line = block.text()
        if "\\begin" not in line and "\\end" not in line:
            return []
        col = cur.positionInBlock()
        rx = re.compile(r"\\(begin|end)\s*\{([^{}\n]+)\}")
        hit = None
        for m in rx.finditer(line):
            if m.start() - 1 <= col <= m.end() + 1:
                hit = m
                break
        if hit is None:
            return []
        env = hit.group(2).strip()
        if not env:
            return []
        text = self.toPlainText()
        token_rx = re.compile(r"\\(begin|end)\s*\{" + re.escape(env) + r"\}")
        base = block.position()
        active_start = base + hit.start()
        active_end = base + hit.end()
        partner = None
        if hit.group(1) == "begin":
            depth = 0
            for m in token_rx.finditer(text, active_start):
                if m.group(1) == "begin":
                    depth += 1
                else:
                    depth -= 1
                    if depth == 0:
                        partner = m
                        break
        else:
            depth = 0
            matches = list(token_rx.finditer(text, 0, active_end))
            for m in reversed(matches):
                if m.group(1) == "end":
                    depth += 1
                else:
                    depth -= 1
                    if depth == 0:
                        partner = m
                        break
        if partner is None:
            return []
        return [(active_start, active_end), (partner.start(), partner.end())]

    def _on_cursor_moved(self):
        self._update_extra_selections()
        cur = self.textCursor()
        self.cursorInfoChanged.emit(cur.blockNumber() + 1, cur.positionInBlock() + 1, len(cur.selectedText()))
        self.line_number_area.update()

    def _on_text_changed(self):
        self._stats_timer.start()
        if self._search_term:
            self._recompute_search_ranges()
        self._update_extra_selections()

    def _emit_stats(self):
        plain = self.toPlainText()
        cleaned = re.sub(r"(?<!\\)%.*", "", plain)
        cleaned = re.sub(r"\\[A-Za-z@]+\*?", " ", cleaned)
        cjk = len(re.findall(r"[\u3400-\u9fff\uf900-\ufaff]", cleaned))
        latin = len(re.findall(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*", cleaned))
        self.statsChanged.emit(cjk + latin, len(plain), plain.count("\n") + (1 if plain else 0))

    # ---- editing behaviours ------------------------------------------------
    def _indent_unit(self) -> str:
        return " " * self.tab_width

    def indent_selection(self, dedent: bool = False):
        cur = self.textCursor()
        start = cur.selectionStart()
        end = cur.selectionEnd()
        doc = self.document()
        first = doc.findBlock(start)
        last = doc.findBlock(end if end == start or not cur.hasSelection() or end > doc.findBlock(end).position() else end - 1)
        if cur.hasSelection() and end == doc.findBlock(end).position() and last.blockNumber() > first.blockNumber():
            last = last.previous()
        block = first
        edit_cur = QTextCursor(doc)
        edit_cur.beginEditBlock()
        unit = self._indent_unit()
        while block.isValid():
            text = block.text()
            pos = block.position()
            if dedent:
                remove = 0
                if text.startswith("\t"):
                    remove = 1
                else:
                    while remove < min(self.tab_width, len(text)) and text[remove] == " ":
                        remove += 1
                if remove:
                    edit_cur.setPosition(pos)
                    edit_cur.setPosition(pos + remove, QTextCursor.MoveMode.KeepAnchor)
                    edit_cur.removeSelectedText()
            else:
                if text.strip():
                    edit_cur.setPosition(pos)
                    edit_cur.insertText(unit)
            if block.blockNumber() >= last.blockNumber():
                break
            block = block.next()
        edit_cur.endEditBlock()

    def _select_wrap(self, before: str, after: str, placeholder: str = ""):
        cur = self.textCursor()
        selected = cur.selectedText().replace("\u2029", "\n")
        cur.beginEditBlock()
        if cur.hasSelection():
            start = cur.selectionStart()
            cur.insertText(before + selected + after)
            cur.setPosition(start + len(before))
            cur.setPosition(start + len(before) + len(selected), QTextCursor.MoveMode.KeepAnchor)
        else:
            cur.insertText(before + placeholder + after)
            cur.setPosition(cur.position() - len(after) - len(placeholder))
            cur.setPosition(cur.position() + len(placeholder), QTextCursor.MoveMode.KeepAnchor)
        cur.endEditBlock()
        self.setTextCursor(cur)

    def wrap_bold(self):
        self._select_wrap("\\textbf{", "}", "文本")

    def wrap_italic(self):
        self._select_wrap("\\textit{", "}", "文本")

    def wrap_underline(self):
        self._select_wrap("\\underline{", "}", "文本")

    def toggle_comment(self):
        cur = self.textCursor()
        doc = self.document()
        first = doc.findBlock(cur.selectionStart())
        if cur.hasSelection() and cur.selectionEnd() > first.position():
            end_block = doc.findBlock(cur.selectionEnd())
            if cur.selectionEnd() == end_block.position() and end_block.blockNumber() > first.blockNumber():
                end_block = end_block.previous()
        else:
            end_block = first
        blocks = []
        b = first
        while b.isValid():
            blocks.append(b)
            if b.blockNumber() >= end_block.blockNumber():
                break
            b = b.next()
        all_commented = all(b.text().lstrip().startswith("%") for b in blocks if b.text().strip())
        edit = QTextCursor(doc)
        edit.beginEditBlock()
        for b in blocks:
            text = b.text()
            if not text.strip() and len(blocks) > 1:
                continue
            edit.setPosition(b.position())
            if all_commented:
                idx = text.find("%")
                if idx >= 0:
                    edit.setPosition(b.position() + idx)
                    end_idx = idx + 1
                    if end_idx < len(text) and text[end_idx] == " ":
                        end_idx += 1
                    edit.setPosition(b.position() + end_idx, QTextCursor.MoveMode.KeepAnchor)
                    edit.removeSelectedText()
            else:
                indent = len(text) - len(text.lstrip(" "))
                edit.setPosition(b.position() + indent)
                edit.insertText("% ")
        edit.endEditBlock()

    # ---- line operations & snippets ---------------------------------------
    def _selected_block_range(self):
        cur = self.textCursor()
        doc = self.document()
        first = doc.findBlock(cur.selectionStart())
        end = cur.selectionEnd()
        last = doc.findBlock(end)
        if cur.hasSelection() and end == last.position() and last.blockNumber() > first.blockNumber():
            last = last.previous()
        if not cur.hasSelection():
            last = first
        return first, last, cur

    def select_line(self):
        cur = self.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        cur.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(cur)

    def duplicate_line(self):
        first, last, cur = self._selected_block_range()
        doc = self.document()
        lines = []
        b = first
        while b.isValid() and b.blockNumber() <= last.blockNumber():
            lines.append(b.text())
            b = b.next()
        text = "\n".join(lines)
        edit = QTextCursor(doc)
        edit.beginEditBlock()
        insert_pos = last.position() + len(last.text())
        edit.setPosition(insert_pos)
        edit.insertText("\n" + text)
        edit.endEditBlock()
        new_start = insert_pos + 1
        sel_off = cur.selectionStart() - first.position()
        sel_len = cur.selectionEnd() - cur.selectionStart()
        out = QTextCursor(doc)
        if sel_len > 0:
            out.setPosition(new_start + sel_off)
            out.setPosition(new_start + sel_off + sel_len, QTextCursor.MoveMode.KeepAnchor)
        else:
            out.setPosition(new_start + (cur.position() - first.position()))
        self.setTextCursor(out)
        self.ensureCursorVisible()

    def delete_line(self):
        first, last, cur = self._selected_block_range()
        doc = self.document()
        start = first.position()
        last_end = last.position() + len(last.text())
        edit = QTextCursor(doc)
        edit.beginEditBlock()
        if last.next().isValid():
            edit.setPosition(start)
            edit.setPosition(last.next().position(), QTextCursor.MoveMode.KeepAnchor)
            edit.removeSelectedText()
        elif first.previous().isValid():
            edit.setPosition(first.previous().position() + len(first.previous().text()))
            edit.setPosition(last_end, QTextCursor.MoveMode.KeepAnchor)
            edit.removeSelectedText()
        else:
            edit.setPosition(0)
            edit.setPosition(last_end, QTextCursor.MoveMode.KeepAnchor)
            edit.removeSelectedText()
        edit.endEditBlock()
        self.setTextCursor(edit)
        self.ensureCursorVisible()

    def move_lines(self, up: bool):
        first, last, cur = self._selected_block_range()
        doc = self.document()
        had_sel = cur.hasSelection()
        sel_start = cur.selectionStart() - first.position()
        sel_len = cur.selectionEnd() - cur.selectionStart()
        caret_off = cur.position() - first.position()
        blocks = []
        b = first
        while b.isValid() and b.blockNumber() <= last.blockNumber():
            blocks.append(b.text())
            b = b.next()
        if up:
            if not first.previous().isValid():
                return
            neighbor = first.previous().text()
            region_start = first.previous().position()
            region_end = last.position() + len(last.text())
            new_region = "\n".join(blocks + [neighbor])
            delta = -(len(neighbor) + 1)
        else:
            if not last.next().isValid():
                return
            neighbor = last.next().text()
            region_start = first.position()
            region_end = last.next().position() + len(last.next().text())
            new_region = "\n".join([neighbor] + blocks)
            delta = len(neighbor) + 1
        edit = QTextCursor(doc)
        edit.beginEditBlock()
        edit.setPosition(region_start)
        edit.setPosition(region_end, QTextCursor.MoveMode.KeepAnchor)
        edit.insertText(new_region)
        edit.endEditBlock()
        base = region_start + (0 if up else len(neighbor) + 1)
        if had_sel:
            out = QTextCursor(doc)
            out.setPosition(base + sel_start)
            out.setPosition(base + sel_start + sel_len, QTextCursor.MoveMode.KeepAnchor)
        else:
            out = QTextCursor(doc)
            out.setPosition(base + caret_off)
        self.setTextCursor(out)
        self.ensureCursorVisible()

    def insert_snippet(self, snippet: str):
        """Insert a snippet at the caret, honouring a single ``|`` marker."""
        self._hide_completion()
        if "|" in snippet:
            clean = snippet.replace("|", "")
            marker = snippet.index("|")
        else:
            clean = snippet
            marker = len(clean)
        cur = self.textCursor()
        start = cur.selectionStart()
        cur.beginEditBlock()
        cur.insertText(clean)
        cur.endEditBlock()
        cur.setPosition(start + marker)
        cur.clearSelection()
        self.setTextCursor(cur)
        self.ensureCursorVisible()
        self.setFocus()

    def _smart_enter(self):
        cur = self.textCursor()
        block_text = cur.block().text()
        before = block_text[:cur.positionInBlock()]
        after = block_text[cur.positionInBlock():]
        base_match = re.match(r"[ \t]*", before)
        base = base_match.group(0) if base_match else ""
        unit = self._indent_unit()
        cur.beginEditBlock()

        begin_m = re.search(r"\\begin\{([A-Za-z*]+)\}\s*$", before)
        if begin_m and not re.search(r"\\end\{[A-Za-z*]+\}\s*$", before):
            env = begin_m.group(1)
            rest_after = after.lstrip()
            cur.insertText("\n" + base + unit, QTextCursor.MoveMode.MoveAnchor) if False else None
            if rest_after.startswith("\\end{" + env + "}"):
                cur.insertText("\n" + base + unit)
            else:
                # Place the matching \end{env} beneath the new indented line.
                closing = "\\end{" + env + "}"
                cur.insertText("\n" + base + unit + "\n" + base + closing)
                cur.setPosition(cur.position() - len(closing) - len(base) - 1)
            cur.endEditBlock()
            self.setTextCursor(cur)
            return

        # list items
        item_match = re.match(r"^([ \t]*)\\item(?:\s*\[[^\]]*\])?\s*(.*)$", before)
        if item_match and not after.strip():
            content = item_match.group(2)
            if content.strip():
                cur.insertText("\n" + base + "\\item ")
            else:
                cur.movePosition(QTextCursor.MoveOperation.StartOfBlock)
                cur.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
                cur.insertText(base)
                cur.insertText("\n" + base)
            cur.endEditBlock()
            self.setTextCursor(cur)
            return

        cur.insertText("\n" + base)
        cur.endEditBlock()
        self.setTextCursor(cur)

    # ---- preference learning hooks ----------------------------------------
    def _emit_token(self, token: str):
        token = str(token or "").strip()
        if not token:
            return
        now = time.monotonic()
        last_token, last_time = self._last_token_emit
        if token == last_token and now - last_time < 0.7:
            return
        self._last_token_emit = (token, now)
        self.tokenUsed.emit(token)

    def _learn_snippet_tokens(self, snippet: str, name: str = ""):
        if name.startswith("\\") and name not in ("\\begin", "\\end"):
            self._emit_token(name)
        for m in _BEGIN_END_RE.finditer(snippet or ""):
            if m.group(1) == "begin":
                env = m.group(2).strip()
                if env and env != "document":
                    self._emit_token(env)

    def _maybe_record_typed_token(self):
        cur = self.textCursor()
        block = cur.block()
        before = block.text()[:cur.positionInBlock()]
        env_m = re.search(r"\\begin\s*\{([A-Za-z][A-Za-z0-9*_-]{0,40})\}$", before)
        if env_m:
            env = env_m.group(1)
            if env != "document":
                self._emit_token(env)
            return
        cmd_m = re.search(r"(\\[A-Za-z@]+\*?)$", before)
        if cmd_m and len(cmd_m.group(1)) >= 2 and cmd_m.group(1) not in ("\\begin", "\\end"):
            self._emit_token(cmd_m.group(1))

    def _token_counts(self) -> dict:
        if callable(self.token_counts_provider):
            try:
                data = self.token_counts_provider() or {}
                if isinstance(data, dict):
                    return {str(k): int(v) for k, v in data.items() if int(v) > 0}
            except Exception:
                pass
        return {}

    # ---- one-click LaTeX structure normaliser ------------------------------
    def format_structure(self, mode: str = "smart") -> bool:
        """Normalise LaTeX environment indentation and whitespace.

        ``mode`` is ``"document"``, ``"selection"`` or ``"smart"`` (selection
        when present, otherwise the whole document).  The edit is one undo step.
        """
        cur = self.textCursor()
        has_selection = cur.hasSelection()
        if mode == "smart":
            mode = "selection" if has_selection else "document"
        if mode == "selection" and not has_selection:
            self.formatApplied.emit("no_selection")
            return False
        full = self.toPlainText()
        if mode == "selection":
            start, end = cur.selectionStart(), cur.selectionEnd()
            selected = cur.selectedText().replace("\u2029", "\n")
            base_depth = _env_depth_before(full, start)
            formatted = format_latex_structure(selected, self.tab_width, base_depth)
            if formatted == selected:
                self.formatApplied.emit("unchanged")
                return False
            edit = self.textCursor()
            edit.beginEditBlock()
            edit.setPosition(start)
            edit.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            edit.insertText(formatted)
            edit.endEditBlock()
            edit.setPosition(start)
            edit.setPosition(start + len(formatted), QTextCursor.MoveMode.KeepAnchor)
            self.setTextCursor(edit)
            self.formatApplied.emit("selection")
            return True
        formatted = format_latex_structure(full, self.tab_width, 0)
        if formatted == full:
            self.formatApplied.emit("unchanged")
            return False
        pos = cur.position()
        edit = QTextCursor(self.document())
        edit.beginEditBlock()
        edit.select(QTextCursor.SelectionType.Document)
        edit.insertText(formatted)
        edit.endEditBlock()
        edit.setPosition(min(pos, len(formatted)))
        self.setTextCursor(edit)
        self.ensureCursorVisible()
        self.formatApplied.emit("document")
        return True

    def contextMenuEvent(self, event):
        if callable(self.context_menu_provider):
            try:
                self.context_menu_provider(self, event.globalPos())
                return
            except Exception:
                pass
        menu = self.createStandardContextMenu()
        menu.addSeparator()
        act = menu.addAction(i18n.tr("一键规则化全文"))
        act.triggered.connect(lambda: self.format_structure("document"))
        menu.exec(event.globalPos())

    # ---- completion --------------------------------------------------------
    def _ensure_popup(self):
        if self._popup is None:
            win = self.window()
            self._popup = QListWidget(win)
            self._popup.setObjectName("CompletionPopup")
            self._popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
            self._popup.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._popup.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self._popup.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self._popup.setItemDelegate(CompletionDelegate(self._popup))
            self._popup.setStyleSheet(
                f"QListWidget#CompletionPopup {{ background: {theme.POPUP_BG}; border: 1px solid {theme.BORDER_STRONG}; border-radius: 10px; padding: 5px; outline: none; }}"
                f"QListWidget#CompletionPopup::item {{ border: none; padding: 0; margin: 0; }}"
            )
            self._popup.itemClicked.connect(self._complete_from_click)
            self._popup.hide()
        return self._popup

    _ENV_NAMES = (
    "document", "figure", "figure*", "table", "table*", "tabular", "tabularx", "longtable", "array",
    "itemize", "enumerate", "description", "abstract", "center", "flushleft", "flushright", "verbatim",
    "quote", "quotation", "theorem", "lemma", "proof", "definition", "equation", "equation*", "align",
    "align*", "gather", "gather*", "multline", "cases", "pmatrix", "bmatrix", "vmatrix", "split",
    "tikzpicture", "minipage", "subfigure", "algorithm", "algorithmic", "lstlisting", "frame", "columns",
    "column", "scope", "axis", "pspicture", "picture", "wrapfigure", "thebibliography",
)

    def _completion_token(self):
        self._completion_mode = "command"
        cur = self.textCursor()
        line_start = cur.block().position()
        before = cur.block().text()[:cur.positionInBlock()]
        cite_m = re.search(r"\\(?:[A-Za-z]*cite[A-Za-z]*)\*?(?:\[[^\]]*\])*\{([^{}]*)$", before)
        if cite_m:
            self._completion_mode = "cite"
            return line_start + cite_m.start(1), cite_m.group(1)
        ref_m = re.search(r"\\(?:ref|eqref|autoref|cref|Cref|pageref|nameref|vref|labelcref|hyperlink)\*?\{([^{}]*)$", before)
        if ref_m:
            self._completion_mode = "ref"
            return line_start + ref_m.start(1), ref_m.group(1)
        label_m = re.search(r"\\label\{([^{}]*)$", before)
        if label_m:
            self._completion_mode = "label"
            return line_start + label_m.start(1), label_m.group(1)
        # environment names directly after \begin{ or \end{
        env_m = re.search(r"\\(?:begin|end)\{([A-Za-z*]*)$", before)
        if env_m:
            self._completion_mode = "env"
            return line_start + env_m.start(1), env_m.group(1)
        m = re.search(r"\\([A-Za-z@*]*)$", before)
        if m:
            return line_start + m.start(), m.group(0)
        return None, ""

    def _symbol_lists(self):
        labels, cites = [], []
        if callable(self.symbol_provider):
            try:
                data = self.symbol_provider() or {}
                labels = list(data.get("labels", []))
                cites = list(data.get("cites", []))
            except Exception:
                labels, cites = [], []
        return labels, cites

    def _refresh_completion(self, force: bool = False):
        start, query = self._completion_token()
        mode = self._completion_mode
        if start is None:
            self._hide_completion()
            return
        if mode == "command" and len(query) < 1 and not force:
            self._hide_completion()
            return
        q = query.lower()
        counts = self._token_counts()
        results = []
        if mode in ("cite", "ref", "label"):
            labels, cites = self._symbol_lists()
            if mode == "cite":
                pool = cites
                detail = "文献条目 · BibTeX key"
            elif mode == "ref":
                pool = labels
                detail = "交叉引用 · 标签"
            else:
                pool = labels
                detail = "新建标签"
            # de-dup, prefix matches first then substring matches
            seen_keys = set()
            cleaned = []
            for k in pool:
                k = str(k).strip()
                if k and k not in seen_keys:
                    seen_keys.add(k)
                    cleaned.append(k)
            pref = [k for k in cleaned if k.lower().startswith(q)]
            rest = [k for k in cleaned if q in k.lower() and not k.lower().startswith(q)]
            for k in (pref + rest)[:40]:
                results.append(Completion(k, k, detail))
        elif mode == "env":
            known_envs = set(self._ENV_NAMES)
            for name in self._ENV_NAMES:
                if name.lower().startswith(q):
                    comp = next((c for c in COMPLETIONS if c.name == name), None)
                    if comp is not None:
                        results.append(Completion(name, comp.snippet, comp.detail))
                    else:
                        results.append(Completion(name, f"\\begin{{{name}}}\n    |\n\\end{{{name}}}", "LaTeX 环境"))
            for token, cnt in counts.items():
                if (not token.startswith("\\") and token.lower().startswith(q)
                        and token not in known_envs and re.match(r"^[A-Za-z][A-Za-z0-9*_-]{0,40}$", token)):
                    results.append(Completion(token, f"\\begin{{{token}}}\n    |\n\\end{{{token}}}", "常用环境 · 本地学习"))
        elif query.startswith("\\"):
            for c in COMPLETIONS:
                if c.name.startswith("\\") and c.name.lower().startswith(q):
                    results.append(c)
            known_cmds = {c.name for c in COMPLETIONS}
            for token, cnt in counts.items():
                if token.startswith("\\") and token.lower().startswith(q) and token not in known_cmds:
                    results.append(Completion(token, token + " ", "常用标识语 · 本地学习"))
            # \begin / \end environment suggestions
            if query in ("\\b", "\\be", "\\beg", "\\begi", "\\begin"):
                # Keep locally learned prefixes such as \bm while adding environment starters.
                env_names = ("figure", "table", "equation", "align", "itemize", "enumerate",
                             "abstract", "theorem", "proof")
                starters = [c for c in results if c.name in ("\\begin", "\\end")]
                envs = [c for c in COMPLETIONS if c.name in env_names]
                rest = [c for c in results if c.name not in ("\\begin", "\\end")
                        and c.name not in env_names]
                results = starters + envs + rest
        else:
            for c in COMPLETIONS:
                if not c.name.startswith("\\") and c.name.lower().startswith(q):
                    results.append(c)
        # keep stable priority, de-dup, then promote locally learned frequent tokens
        seen = set()
        unique = []
        for c in results:
            if c.name not in seen:
                seen.add(c.name)
                unique.append(c)
        unique = sorted(enumerate(unique), key=lambda pair: (
            0 if counts.get(pair[1].name, 0) > 0 else 1,
            -counts.get(pair[1].name, 0),
            pair[0],
        ))
        results = [c for _idx, c in unique[:40]]
        if not results:
            self._hide_completion()
            return
        self._popup_start = start
        self._popup_query = query
        self._popup_items = results
        popup = self._ensure_popup()
        popup.clear()
        for c in results:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, c)
            item.setData(Qt.ItemDataRole.UserRole + 1, c.name)
            item.setData(Qt.ItemDataRole.UserRole + 2, c.detail)
            item.setData(_COMPLETION_COUNT_ROLE, int(counts.get(c.name, 0)))
            item.setToolTip(f"{c.name} — {i18n.tr(c.detail)}")
            popup.addItem(item)
        popup.setCurrentRow(0)
        row_h = 31
        visible_rows = min(len(results), 8)
        popup.setFixedSize(416, visible_rows * row_h + 12)
        cr = self.cursorRect()
        win = self.window()
        vp_pos = self.viewport().mapTo(win, QPoint(cr.left(), cr.bottom() + 7))
        x = max(10, min(vp_pos.x(), win.width() - 428))
        y = vp_pos.y()
        if y + popup.height() > win.height() - 46:
            y = vp_pos.y() - cr.height() - popup.height() - 14
        popup.move(x, y)
        popup.show()
        popup.raise_()

    def _hide_completion(self):
        if self._popup is not None:
            self._popup.hide()

    def _completion_visible(self) -> bool:
        return self._popup is not None and self._popup.isVisible()

    def _complete_from_click(self, item):
        self._insert_completion(item)

    def _insert_completion(self, item: QListWidgetItem | None = None):
        popup = self._popup
        if popup is None:
            return
        if item is None:
            item = popup.currentItem()
        if item is None:
            return
        comp: Completion = item.data(Qt.ItemDataRole.UserRole)
        cur = self.textCursor()
        start = self._popup_start
        cur.setPosition(start)
        cur.setPosition(start + len(self._popup_query), QTextCursor.MoveMode.KeepAnchor)
        snippet = comp.snippet
        if "|" in snippet:
            clean = snippet.replace("|", "")
            marker = snippet.index("|")
            cur.insertText(clean)
            cursor_pos = start + marker
        else:
            clean = snippet
            cur.insertText(clean)
            cursor_pos = start + len(clean)
        cur.setPosition(cursor_pos)
        cur.clearSelection()
        self._hide_completion()
        self.setTextCursor(cur)
        self.ensureCursorVisible()
        self.setFocus()
        self._learn_snippet_tokens(snippet, comp.name)

    def _completion_key(self, event: QKeyEvent) -> bool:
        key = event.key()
        if key in (Qt.Key.Key_Down, Qt.Key.Key_Up, Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
            popup = self._popup
            row = popup.currentRow()
            if key == Qt.Key.Key_Down:
                row = min(row + 1, popup.count() - 1)
            elif key == Qt.Key.Key_Up:
                row = max(row - 1, 0)
            elif key == Qt.Key.Key_PageDown:
                row = min(row + 6, popup.count() - 1)
            elif key == Qt.Key.Key_PageUp:
                row = max(row - 6, 0)
            popup.setCurrentRow(row)
            return True
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Tab):
            self._insert_completion()
            return True
        if key == Qt.Key.Key_Escape:
            self._hide_completion()
            return True
        return False

    # ---- events ------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent):
        if self._completion_visible():
            if self._completion_key(event):
                event.accept()
                return
            if event.key() in (Qt.Key.Key_Backspace,) or (event.text() and event.text().isprintable()):
                super().keyPressEvent(event)
                if event.key() == Qt.Key.Key_Backspace:
                    self._refresh_completion()
                else:
                    self._refresh_completion()
                return
            self._hide_completion()

        mods = event.modifiers()
        key = event.key()
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        alt = bool(mods & Qt.KeyboardModifier.AltModifier)

        if ctrl and alt and key == Qt.Key.Key_Slash:
            self._maybe_record_typed_token()
            self.toggle_comment(); event.accept(); return
        if ctrl and shift and not alt and key == Qt.Key.Key_L:
            self.format_structure("smart"); event.accept(); return
        if ctrl and not alt and not shift and key == Qt.Key.Key_Slash:
            self.toggle_comment(); event.accept(); return
        if ctrl and not alt and key == Qt.Key.Key_B:
            self.wrap_bold(); event.accept(); return
        if ctrl and not alt and key == Qt.Key.Key_I:
            self.wrap_italic(); event.accept(); return
        if ctrl and not alt and key == Qt.Key.Key_U:
            self.wrap_underline(); event.accept(); return
        if ctrl and key == Qt.Key.Key_Space:
            self._refresh_completion(force=True)
            event.accept(); return
        if ctrl and not alt and not shift and key == Qt.Key.Key_D:
            self.duplicate_line(); event.accept(); return
        if ctrl and shift and not alt and key == Qt.Key.Key_K:
            self.delete_line(); event.accept(); return
        if ctrl and not alt and not shift and key == Qt.Key.Key_L:
            self.select_line(); event.accept(); return
        if alt and not ctrl and key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self.move_lines(up=(key == Qt.Key.Key_Up)); event.accept(); return

        if key == Qt.Key.Key_Tab and not ctrl and not alt:
            if self.textCursor().hasSelection():
                self.indent_selection(dedent=shift)
            elif shift:
                self.indent_selection(dedent=True)
            else:
                cur = self.textCursor()
                col = cur.positionInBlock()
                spaces = self.tab_width - (col % self.tab_width)
                cur.insertText(" " * spaces)
                self.setTextCursor(cur)
            event.accept()
            return
        if key == Qt.Key.Key_Backtab:
            self.indent_selection(dedent=True)
            event.accept()
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not ctrl and not alt:
            self._maybe_record_typed_token()
            self._hide_completion()
            self._smart_enter()
            event.accept()
            return

        if key == Qt.Key.Key_Backspace and not ctrl and not alt and not self.textCursor().hasSelection() and self.auto_pair:
            cur = self.textCursor()
            pos = cur.position()
            text = self.toPlainText()
            pairs = {"{": "}", "[": "]", "(": ")", "$": "$"}
            if 0 < pos < len(text) and text[pos - 1] in pairs and text[pos] == pairs[text[pos - 1]]:
                cur.beginEditBlock()
                cur.deletePreviousChar()
                cur.deleteChar()
                cur.endEditBlock()
                self.setTextCursor(cur)
                event.accept()
                return

        # Auto-pairing
        text_in = event.text()
        if self.auto_pair and text_in and not ctrl and not alt and len(text_in) == 1 and not self.textCursor().hasSelection():
            pairs = {"{": "}", "[": "]", "(": ")", "$": "$"}
            closing = {"}", "]", ")", "$"}
            cur = self.textCursor()
            pos = cur.position()
            plain = self.toPlainText()
            nxt = plain[pos] if pos < len(plain) else ""
            if text_in in pairs and (nxt == "" or nxt.isspace() or nxt in "}])$"):
                if text_in in ("{", "[", "$"):
                    self._maybe_record_typed_token()
                cur.beginEditBlock()
                cur.insertText(text_in + pairs[text_in])
                cur.setPosition(pos + 1)
                cur.endEditBlock()
                self.setTextCursor(cur)
                self._maybe_record_typed_token()
                event.accept()
                return
            if text_in in closing and nxt == text_in:
                cur.setPosition(pos + 1)
                self.setTextCursor(cur)
                self._maybe_record_typed_token()
                event.accept()
                return

        if text_in in (" ", ",", ";", ":", "\t"):
            self._maybe_record_typed_token()
        super().keyPressEvent(event)

        if text_in == "\\":
            if self.auto_complete:
                self._refresh_completion(force=True)
        elif self._completion_visible() and event.key() in (Qt.Key.Key_Backspace,):
            self._refresh_completion()
        elif self.auto_complete and text_in and text_in.isprintable() and (text_in.isalnum() or text_in in "*{_-"):
            token, _query = self._completion_token()
            if token is not None:
                self._refresh_completion(force=(text_in == "{" and self._completion_mode in ("cite", "ref", "label")))

    def focusOutEvent(self, event):
        self._hide_completion()
        super().focusOutEvent(event)

    def hideEvent(self, event):
        self._hide_completion()
        super().hideEvent(event)

    def _reference_at(self, pos) -> tuple[str, str] | None:
        """Resolve a LaTeX cross-reference / citation / file command under the pointer.

        Returns ``(kind, value)`` where kind is one of ``cite``, ``ref``,
        ``label_def``, ``file_input``, ``file_graphics`` or ``file_bib``.
        """
        try:
            cur = self.cursorForPosition(pos)
            block = cur.block()
            text = block.text()
            offset = cur.position() - block.position()
        except Exception:
            return None
        labels_cmds = r"cite[a-zA-Z*]*|nocite|parencite|textcite|autocite|Cite|parencite|textcite|ref|eqref|autoref|pageref|cref|Cref|label"
        for m in re.finditer(r"\\(?P<cmd>" + labels_cmds + r")\*?\s*(?:\[[^\]]*\]\s*){0,2}\{(?P<body>[^{}]*)\}", text):
            if not (m.start() <= offset <= m.end()):
                continue
            body_start, body_end = m.span("body")
            local = max(0, min(len(m.group("body")), offset - body_start))
            # pick the comma-separated key under the cursor
            seg_start = 0
            chosen = m.group("body")
            pos_in_body = local
            for seg in m.group("body").split(","):
                seg_end = seg_start + len(seg)
                if seg_start - 1 <= pos_in_body <= seg_end + 1:
                    chosen = seg.strip()
                    break
                seg_start = seg_end + 1
            if not chosen:
                chosen = m.group("body").strip()
            cmd = m.group("cmd")
            if cmd == "label":
                return ("label_def", chosen)
            if cmd == "nocite":
                return ("cite", chosen)
            if any(k in cmd.lower() for k in ("cite",)):
                return ("cite", chosen)
            return ("ref", chosen)
        for m in re.finditer(r"\\(?P<cmd>input|include|subfile|includegraphics|bibliography|addbibresource)\*?\s*(?:\[[^\]]*\]\s*)?\{(?P<body>[^{}]*)\}", text):
            if not (m.start() <= offset <= m.end()):
                continue
            cmd = m.group("cmd").lower()
            body = m.group("body").strip()
            body_start = m.start("body")
            local = max(0, min(len(body), offset - body_start))
            if cmd == "bibliography":
                seg_start = 0
                chosen = body
                for seg in body.split(","):
                    seg_end = seg_start + len(seg)
                    if seg_start - 1 <= local <= seg_end + 1:
                        chosen = seg.strip()
                        break
                    seg_start = seg_end + 1
                return ("file_bib", chosen)
            if cmd == "addbibresource":
                return ("file_bib", body)
            if cmd == "includegraphics":
                return ("file_graphics", body)
            return ("file_input", body)
        return None

    def mousePressEvent(self, event):
        self._hide_completion()
        try:
            if event.button() == Qt.MouseButton.LeftButton and bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                ref = self._reference_at(event.position().toPoint())
                if ref is not None and ref[1]:
                    self.referenceClicked.emit(ref[0], ref[1])
                    event.accept()
                    return
        except Exception:
            pass
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        try:
            if bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                ref = self._reference_at(event.position().toPoint())
                if ref is not None and ref[1]:
                    self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
                    tip = i18n.tr("Ctrl+单击跳转到引用 / 标签 / 文件位置")
                    if self.toolTip() != tip:
                        self.setToolTip(tip)
                else:
                    self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
                    if self.toolTip():
                        self.setToolTip("")
            else:
                if self.viewport().cursor().shape() != Qt.CursorShape.IBeamCursor:
                    self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
                if self.toolTip():
                    self.setToolTip("")
        except Exception:
            pass
        super().mouseMoveEvent(event)

    # ---- search & replace --------------------------------------------------
    def set_search(self, term: str, case: bool = False, word: bool = False, regex: bool = False):
        self._search_term = term
        self._search_flags = {"case": case, "word": word, "regex": regex}
        self._search_current = None
        self._recompute_search_ranges()
        self._update_extra_selections()

    def _pattern(self):
        if not self._search_term:
            return None
        term = self._search_term
        if not self._search_flags.get("regex"):
            term = re.escape(term)
        if self._search_flags.get("word"):
            term = r"(?<!\w)" + term + r"(?!\w)"
        flags = 0 if self._search_flags.get("case") else re.IGNORECASE
        try:
            return re.compile(term, flags)
        except re.error:
            return None

    def _recompute_search_ranges(self):
        rx = self._pattern()
        if rx is None:
            self._search_ranges = []
            return
        text = self.toPlainText()
        ranges = []
        for i, m in enumerate(rx.finditer(text)):
            if m.end() == m.start():
                continue
            ranges.append((m.start(), m.end()))
            if i > 2000:
                break
        self._search_ranges = ranges
        if self._search_current not in ranges:
            self._search_current = None

    def search_count(self) -> int:
        return len(self._search_ranges)

    def search_next(self, forward: bool = True, wrap: bool = True) -> bool:
        if not self._search_term:
            return False
        if not self._search_ranges:
            self._recompute_search_ranges()
        if not self._search_ranges:
            self._search_current = None
            self._update_extra_selections()
            return False
        cur = self.textCursor()
        if forward:
            anchor = cur.selectionEnd() if cur.hasSelection() else cur.position()
            target = next(((s, e) for s, e in self._search_ranges if s >= anchor), None)
            if target is None and wrap:
                target = self._search_ranges[0]
        else:
            anchor = cur.selectionStart() if cur.hasSelection() else cur.position()
            target = next(((s, e) for s, e in reversed(self._search_ranges) if e <= anchor), None)
            if target is None and wrap:
                target = self._search_ranges[-1]
        if target is None:
            return False
        self._search_current = target
        self._select_match(target)
        return True

    def _select_match(self, target):
        cur = self.textCursor()
        cur.setPosition(target[0])
        cur.setPosition(target[1], QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(cur)
        self.ensureCursorVisible()
        self._update_extra_selections()

    def replace_current(self, replacement: str) -> bool:
        cur = self.textCursor()
        if not cur.hasSelection() or self._search_current is None:
            if not self.search_next(True):
                return False
            cur = self.textCursor()
        text = cur.selectedText().replace("\u2029", "\n")
        rx = self._pattern()
        if rx is None:
            return False
        m = rx.fullmatch(text)
        if not m:
            return self.search_next(True)
        if self._search_flags.get("regex"):
            try:
                new_text = m.expand(replacement)
            except re.error:
                new_text = replacement
        else:
            new_text = replacement
        start = cur.selectionStart()
        cur.beginEditBlock()
        cur.insertText(new_text)
        cur.endEditBlock()
        cur.setPosition(start + len(new_text))
        self.setTextCursor(cur)
        self._recompute_search_ranges()
        self.search_next(True)
        return True

    def replace_all(self, replacement: str) -> int:
        if not self._search_term:
            return 0
        text = self.toPlainText()
        rx = self._pattern()
        if rx is None:
            return 0
        try:
            new_text, count = rx.subn(replacement, text)
        except re.error:
            return 0
        if count:
            cur = self.textCursor()
            cur.beginEditBlock()
            cur.select(QTextCursor.SelectionType.Document)
            cur.insertText(new_text)
            cur.endEditBlock()
            cur.setPosition(0)
            self.setTextCursor(cur)
            self._recompute_search_ranges()
            self._update_extra_selections()
        return count

    # ---- navigation & outline ---------------------------------------------
    def goto_line(self, line: int, col: int = 1, select_len: int = 0):
        block = self.document().findBlockByNumber(max(0, line - 1))
        if not block.isValid():
            block = self.document().lastBlock()
        cur = QTextCursor(block)
        cur.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.MoveAnchor, max(0, col - 1))
        if select_len > 0:
            cur.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, select_len)
        self.setTextCursor(cur)
        self.centerCursor()
        self.setFocus()

    def outline_items(self):
        items = []
        rx = re.compile(r"^\s*\\(part|chapter|section|subsection|subsubsection|paragraph)\*?\s*(?:\[[^\]]*\])?\s*\{")
        for i, line in enumerate(self.toPlainText().splitlines()):
            m = rx.match(line)
            if not m:
                continue
            # find matching closing brace
            start = m.end()
            depth = 1
            j = start
            while j < len(line) and depth > 0:
                if line[j] == "{" and (j == 0 or line[j - 1] != "\\"):
                    depth += 1
                elif line[j] == "}" and (j == 0 or line[j - 1] != "\\"):
                    depth -= 1
                j += 1
            title = line[start:j - 1] if depth == 0 else line[start:]
            title = title.replace("\\textbf{", "").replace("\\emph{", "").replace("}", "").strip()
            level = {"part": 0, "chapter": 0, "section": 1, "subsection": 2, "subsubsection": 3, "paragraph": 4}.get(m.group(1), 1)
            items.append((level, title or m.group(1), i + 1, m.group(1)))
        return items

    def current_page_cursor(self):
        cur = self.textCursor()
        return cur.blockNumber() + 1, cur.positionInBlock() + 1