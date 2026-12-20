"""Offline help topics for the in-app Help Centre (searchable, dependency-free)."""
from __future__ import annotations

from .branding import APP_CHANNEL, APP_CODENAME, APP_NAME, APP_VERSION, COPYRIGHT, AUTHOR

HELP_CATEGORIES = [
    "快速上手",
    "编辑与快捷键",
    "构建与 PDF",
    "错误排查",
    "工程与模板",
    "主题与偏好",
    "日志与诊断",
    "关于与许可",
]

HELP_TOPICS: list[dict] = [
    # --- 快速上手 -----------------------------------------------------------
    {
        "cat": "快速上手",
        "title": "新手五步走：从空白到 PDF",
        "keywords": "beginner start quick five steps 新手 入门 教程 五步 流程 快速开始",
        "body": (
            "第一次使用 LaTeX 也不必紧张，按下面五步就能完成一篇可提交的文档：\n\n"
            "1. 新建工程（Ctrl + N）：输入工程名称，选择保存位置，挑选一个模板（例如「中文学术论文」或「英文学术论文」），点击「创建工程」。\n"
            "2. 认识三个区域：左侧是工程文件树与大纲，中间是编辑器，右侧是 PDF 预览；底部日志面板可用 Ctrl + J 展开。\n"
            "3. 开始写作：直接修改模板中的文字。标题用 \\section{标题}，加粗用 \\textbf{文字}，公式写在 $ ... $ 或 \\begin{equation} ... \\end{equation} 中。\n"
            "4. 编译与预览（Ctrl + Enter）：右侧会同步显示排版结果；若出错，会弹出错误窗口，点「跳转并高亮」即可回到出错行。\n"
            "5. 保存并导出：Ctrl + S 保存，点击标题栏「导出」选择「无损原稿」或「高清印刷」等质量档位即可导出 PDF。\n\n"
            "输入反斜杠 \\ 或按 Ctrl + Space 会弹出补全列表，按 Tab / Enter 接受、↑↓ 选择，不确定的命令可以在列表右侧看到说明。"
        ),
    },
    {
        "cat": "快速上手",
        "title": "LaTeX 常用写法速查（新手）",
        "keywords": "beginner cheat sheet word 常用 写法 语法 加粗 标题 图片 表格 公式 目录 新手",
        "body": (
            "把下面的写法当作“LaTeX 版快捷键”，写作时随查随用：\n\n"
            "• 章节：\\section{一级标题}、\\subsection{二级标题}、\\subsubsection{三级标题}；\\chapter{章标题} 用于 report 或 ctexbook 文档类。\n"
            "• 强调：\\textbf{加粗}、\\textit{斜体}、\\underline{下划线}、\\emph{强调}；也可选中文字后按 Ctrl + B / I / U。\n"
            "• 公式：行内公式写 $a^2 + b^2 = c^2$；整行编号公式写 \\begin{equation} ... \\label{eq:x} ... \\end{equation}，引用时写 \\eqref{eq:x}。\n"
            "• 列表：有序列表用 \\begin{enumerate} ... \\item ... \\end{enumerate}；无序列表把 enumerate 换成 itemize。\n"
            "• 插图：\\begin{figure}[htbp] \\centering \\includegraphics[width=0.8\\linewidth]{fig.png} \\caption{图注} \\label{fig:x} \\end{figure}，图片文件放在工程目录中。\n"
            "• 表格：先写 \\begin{tabular}{lcc} ... \\end{tabular}，再加 \\begin{table}[htbp] 包起来并写 \\caption；使用 booktabs 时用 \\toprule / \\midrule / \\bottomrule。\n"
            "• 注释：行首或行内使用 % 之后的内容不会出现在 PDF 中；Ctrl + / 可以批量注释或取消注释选中的整段。\n"
            "• 目录与引用：\\tableofcontents 生成目录；\\label{sec:intro} 打标签，\\ref{sec:intro} 引用编号，\\cite{key} 引用 references.bib 中的文献。\n\n"
            "记不住命令时，直接输入 \\ 开头的几个字母，或用主菜单「插入」中的 LaTeX 片段，让编辑器替你补全。"
        ),
    },
    {
        "cat": "快速上手",
        "title": "欢迎页与新建工程",
        "keywords": "welcome new project template 模板 新建 欢迎页 空白 论文 报告 幻灯片 学位论文 信函 读书笔记 实验 算法 综述 海报 简历 开题",
        "command": "new_project",
        "body": (
            "启动后首先看到欢迎页。点击「新建工程」或按 Ctrl + N，可从四十种内置模板中选择起点，模板区支持按标题或说明搜索：\n\n"
            "• 论文与报告：英文学术论文、中文学术论文、中文学位论文、研究报告 / 学位论文、APA 英文课程论文；\n"
            "• 笔记与推导：数理推导与定理、读书笔记 / 课程报告、计算机算法笔记；\n"
            "• 实验与数据：电子实验记录本、化学 / 生物实验报告、数据分析与复现报告；\n"
            "• 写作与展示：文献综述、学术演示文稿（Beamer）、学术海报（A1）、学术简历（英文）；\n"
            "• 教学与事务：试卷 / 习题集、研究计划 / 开题报告、学术信函 / 投稿信、极简空白文档；\n"
            "• 标准与学科：ACS 化学期刊、APS 物理、MNRAS 天文、AMS 数学、双栏工科会议、数学建模竞赛、电气电子实验、医学研究、法学案例、经济金融分析、软件设计说明书、工程设计计算书；\n"
            "• 期刊与出版社：IEEE 期刊（IEEEtran）、IEEE 会议、Elsevier（elsarticle / cas-dc / cas-sc）、Nature Portfolio（sn-jnl）、MDPI、Frontiers、Science——每套均包含 .cls / .bst / .sty 与 ORCID 等全部必要文件，新建工程即可直接起稿。\n\n"
            "填写工程名称并选择保存位置后，ChthollyTeX 会在该文件夹中创建主文档、.chtholly 编译目录与 .chtholly.json 工程配置。所有模板均已通过离线 TinyTeX 编译验证，创建后可直接按 Ctrl + Enter 查看效果。\n\n"
            "欢迎页底部会列出最近的工程卡片，单击即可重新打开；右键或悬停可查看路径。"
        ),
    },
    {
        "cat": "快速上手",
        "title": "打开已有工程或单个 .tex 文件",
        "keywords": "open project file 打开 工程 单文件 tex 文件夹",
        "command": "open_project",
        "body": (
            "按 Ctrl + O 打开一个包含 LaTeX 源码的文件夹，ChthollyTeX 会自动发现主文档（优先读取 .chtholly.json，其次寻找含 \\documentclass 的 main.tex 等文件）。\n\n"
            "按 Ctrl + Shift + O 或使用欢迎页「打开 .tex 文件」，可直接打开单个文档并在其所在目录建立工程上下文。\n\n"
            "You can also drag a project folder or .tex file onto the window / executable, or pass a path as a command-line argument."
        ),
    },
    {
        "cat": "快速上手",
        "title": "界面布局一览",
        "keywords": "layout sidebar preview tabs status 界面 布局 侧栏 预览 标签 状态栏",
        "body": (
            "窗口从上到下依次为：品牌标题栏（编译 / 导出 / 日志 / 设置）、三栏工作区与底部状态栏。\n\n"
            "左侧栏（Ctrl + 1）：工程文件树与当前文档大纲。点击标题可折叠，文件树支持右键菜单（新建、重命名、设为工程主文档、移至回收站、在资源管理器中显示）。\n\n"
            "中间编辑区：多标签页源码编辑，标签右侧的 + 可新建文件；工具条提供查找、加粗、斜体、下划线、注释、保存快捷按钮。\n\n"
            "右侧预览区（Ctrl + 2）：高清 PDF 实时预览，支持缩放、适宽、适页、打开外部阅读器、切换引擎与自动编译。\n\n"
            "底部日志抽屉（Ctrl + J）：编译后显示问题列表、原始日志与错误历史。"
        ),
    },
    {
        "cat": "快速上手",
        "title": "第一次编译与预览",
        "keywords": "compile first build preview 编译 预览 首次 Ctrl+Enter F5",
        "command": "compile",
        "body": (
            "打开工程后按 Ctrl + Enter（或 F5，或点击标题栏「编译 PDF」）即可调用内置 TinyTeX 进行排版。\n\n"
            "编译完成后，右侧预览自动刷新为最新 PDF，状态栏显示页数、耗时与提示数量。若编译失败，下方问题面板会自动展开，并列出错误位置与原因。\n\n"
            "编译是离线完成的，所有中间文件写入工程目录下的 .chtholly/build，不会污染源码目录。"
        ),
    },
    # --- 编辑与快捷键 -------------------------------------------------------
    {
        "cat": "编辑与快捷键",
        "title": "智能编辑与自动配对",
        "keywords": "auto pair indent bracket enter 自动补全 缩进 括号 配对 换行 回车",
        "body": (
            "编辑器提供接近专业 IDE 的 LaTeX 写作辅助：\n\n"
            "• 自动缩进：回车保持当前缩进；输入 \\item 后回车自动续写下一个 \\item。\n"
            "• 环境补全：在 \\begin{...} 后回车，自动补出缩进正文与匹配的 \\end{...}。\n"
            "• 括号配对：输入 { [ ( $ 自动补齐右括号或美元符号；在空配对中间按 Backspace 一次删除成对括号；输入右括号可跳过。可在偏好设置中关闭自动配对。\n"
            "• 选中文本后按 Tab / Shift + Tab 对整行块缩进或反缩进。\n"
            "• 支持 Ctrl + B / I / U 包裹加粗、斜体、下划线，Ctrl + / 切换行注释。"
        ),
    },
    {
        "cat": "编辑与快捷键",
        "title": "自动补全、标签与文献引用",
        "keywords": "completion cite ref label bib 补全 引用 交叉引用 标签 文献",
        "body": (
            "输入反斜杠会弹出命令补全窗口，包含 130 余个 LaTeX 常用命令、数学符号、环境与代码片段；使用 ↑ ↓ 选择，Enter / Tab 插入，Esc 关闭。\n\n"
            "补全片段中的 | 表示插入后的光标落点，例如 \\frac{|}{} 会把光标放进分子位置。\n\n"
            "在 \\cite{、\\ref{、\\eqref{、\\autoref{、\\cref{、\\label{ 中输入左花括号后，会自动提示当前工程内已定义的文献键与 \\label 标签。文献键来自工程目录下的 .bib 文件，标签来自工程内所有 .tex 文件。\n\n"
            "按 Ctrl + Space 可手动唤出补全。可在偏好设置中关闭自动补全。"
        ),
    },
    {
        "cat": "编辑与快捷键",
        "title": "查找、替换与全工程搜索",
        "keywords": "find replace project search 查找 替换 搜索 工程 Ctrl+F Ctrl+H Ctrl+Shift+F",
        "command": "project_search",
        "body": (
            "Ctrl + F 打开当前文件的查找条，Ctrl + H 展开替换输入框。支持区分大小写、全词匹配与正则表达式；Enter 跳到下一处，Shift + Enter 上一处，全部匹配会高亮。\n\n"
            "Ctrl + Shift + F 打开「全工程搜索」：在整个工程的所有 .tex、.bib、.sty、.cls、.txt 文本中检索，支持区分大小写与正则表达式，结果按 文件:行号 列出，双击结果直接跳转到对应位置并闪烁高亮。\n\n"
            "顶部的命令面板（Ctrl + Shift + P）可按名称搜索并执行任意菜单命令。"
        ),
    },
    {
        "cat": "编辑与快捷键",
        "title": "行操作与快速导航",
        "keywords": "line duplicate move delete select goto 行操作 复制 移动 删除 跳转行 Ctrl+G Ctrl+D",
        "command": "goto_line",
        "body": (
            "每次编辑都保持整洁的代码布局：\n\n"
            "• Ctrl + G：跳转到指定行，输入行号后光标立即定位并高亮该行。\n"
            "• Ctrl + D：复制当前行（或选中的多行）到下方。\n"
            "• Alt + ↑ / Alt + ↓：把当前行或选中的多行上移 / 下移。\n"
            "• Ctrl + Shift + K：删除当前行或选中的多行。\n"
            "• Ctrl + L：选中当前行。\n"
            "• 左侧大纲面板列出 \\part / \\chapter / \\section / \\subsection 等标题，点击即可跳转。"
        ),
    },
    {
        "cat": "编辑与快捷键",
        "title": "编辑器外观：行距、换行与空白",
        "keywords": "line spacing wrap whitespace font theme 行距 字体 换行 空白 主题 偏好",
        "command": "settings",
        "body": (
            "在偏好设置（Ctrl + ,）中可调整编辑器体验：字号 11–28 px、等宽字体（Consolas / Cascadia Code / JetBrains Mono / Courier New）、1.15–2.4 倍行距、Tab 宽度 2/4/8、显示行号、自动换行、显示空白字符、高亮当前行、自动配对与自动补全。\n\n"
            "默认行距为 1.55 倍，文本不会密密麻麻挤在一起；当行号或字号变化时，Editor 会自动重新计算留白。\n\n"
            "所有偏好均实时写入本机设置文件，下次启动自动恢复。"
        ),
    },
    {
        "cat": "编辑与快捷键",
        "title": "完整快捷键速查",
        "keywords": "shortcut hotkey keymap 快捷键 速查 键盘 F1 列表",
        "command": "shortcuts",
        "body": (
            "按 F1 可打开带搜索的功能说明与帮助中心，再点击「快捷键速查」按分类查看所有按键。常用快捷键：\n\n"
            "文件：Ctrl+N 新建工程，Ctrl+O 打开工程，Ctrl+Shift+O 打开 .tex，Ctrl+S 保存，Ctrl+Shift+S 另存为，Ctrl+W 关闭标签。\n"
            "编辑：Ctrl+Z 撤销，Ctrl+Y 重做，Ctrl+F 查找，Ctrl+H 替换，Ctrl+Shift+F 全工程搜索，Ctrl+G 跳转行，Ctrl+Space 补全，Ctrl+/ 注释，Ctrl+D 复制行，Alt+↑/↓ 移动行，Ctrl+Shift+K 删除行，Ctrl+L 选中行。\n"
            "视图：Ctrl+1 侧栏，Ctrl+2 预览，Ctrl+J 日志，Ctrl+= / Ctrl+- / Ctrl+0 缩放预览。\n"
            "构建：Ctrl+Enter 或 F5 编译，Ctrl+Shift+E 导出 PDF。\n"
            "其他：Ctrl+P 快速打开，Ctrl+Shift+P 命令面板，Ctrl+, 偏好设置，F1 功能说明与帮助。"
        ),
    },
    # --- 构建与 PDF ---------------------------------------------------------
    {
        "cat": "构建与 PDF",
        "title": "选择排版引擎：pdfLaTeX / XeLaTeX / LuaLaTeX",
        "keywords": "engine pdflatex xelatex lualatex latexmk 引擎 中文 ctex 字体",
        "body": (
            "预览工具栏左侧的引擎下拉框可随时切换 pdfLaTeX、XeLaTeX、LuaLaTeX，切换结果会保存进工程配置 .chtholly.json。\n\n"
            "• pdfLaTeX：英文论文与通用 IEEE / Elsevier / Springer 模板的稳妥选择，编译速度快。\n"
            "• XeLaTeX：中文排版、ctex、fontspec、系统字体（如 Fandol 宋体/黑体）必须使用；含中文的模板会自动选择 XeLaTeX。\n"
            "• LuaLaTeX：现代 Lua 宏包、复杂脚本与部分高级字体特性。\n\n"
            "ChthollyTeX 通过 latexmk 自动处理多轮编译、参考文献（BibTeX / Biber）与交叉引用。"
        ),
    },
    {
        "cat": "构建与 PDF",
        "title": "编译流程与辅助文件",
        "keywords": "build aux clean latexmk log 编译 辅助文件 清理 多轮",
        "command": "clean_aux",
        "body": (
            "每次编译运行内置 TinyTeX 的 latexmk，根据引擎自动附加 -pdf / -xelatex / -lualatex 参数，并把输出 PDF 写到 .chtholly/build 目录。\n\n"
            "aux、log、toc、bbl、fls、fdb_latexmk 等中间文件都集中在 .chtholly/build 中。执行「清理辅助文件」会移除这些中间文件但保留最终 PDF。\n\n"
            "如果出现引用编号异常或缓存损坏，清理辅助文件后重新编译，会触发完整多轮编译。"
        ),
    },
    {
        "cat": "构建与 PDF",
        "title": "自动编译与保存",
        "keywords": "auto compile save debounce 自动编译 保存 防抖",
        "command": "toggle_auto",
        "body": (
            "预览工具栏上的「自动」开关可开启自动编译：内容改变并停止输入约 1 秒后，自动保存所有已修改标签并调用 TinyTeX 编译。\n\n"
            "该开关状态会随偏好保存。若上一次编译尚未结束，自动编译会等待其完成后再次触发，不会并发占用引擎。\n\n"
            "手动按 Ctrl + S 保存时，若自动编译已开启，也会在短暂延迟后触发编译。"
        ),
    },
    {
        "cat": "构建与 PDF",
        "title": "导出 PDF 与质量档位",
        "keywords": "export quality lossless dpi pdf 导出 质量 无损 压缩 印刷",
        "command": "export_pdf",
        "body": (
            "点击标题栏「导出」或按 Ctrl + Shift + E 打开导出面板。支持四个质量档位：\n\n"
            "• 无损原稿（LOSSLESS）：原始字节级复制，不重编码任何图像、字体或矢量对象，导出文件与排版 PDF 逐字节一致。\n"
            "• 高清印刷（300 DPI）：整理高分辨率位图，JPEG 质量 92，适合投稿、打印与归档，保留全部矢量与字体。\n"
            "• 均衡分享（200 DPI）：图像优化为 200 DPI，适合邮件、组会与预印本。\n"
            "• 轻巧归档（150 DPI）：优先减小文件体积，适合移动端快速阅读。\n\n"
            "导出面板会显示原文件大小与预计输出体积，并记住上次选择的档位。若优化后的文件反而更大，程序会自动回退为无损封装。"
        ),
    },
    # --- 错误排查 -----------------------------------------------------------
    {
        "cat": "错误排查",
        "title": "问题面板与错误精准定位",
        "keywords": "error line column issue locate flash 报错 定位 闪烁 高亮 问题面板",
        "body": (
            "编译失败时，问题面板会列出每个错误与警告，格式为 文件名:行号 与错误原因，并按错误优先排序。\n\n"
            "同时会弹出「编译未通过」窗口：列出前几处错误、所在行号与中文修正建议，可点击「跳转并高亮」或「定位第一处错误」直接回到源码并红色 / 琥珀色交替闪烁定位；也可以点「查看完整诊断日志」进入底部日志面板。\n\n"
            "单击问题面板中的任意条目，编辑器同样会打开对应文件、滚动到出错行与列并闪烁高亮该行（约 2 秒）。每条问题都带有中文修复建议与对应的源码上下文。"
        ),
    },
    {
        "cat": "错误排查",
        "title": "常见编译错误与修复建议",
        "keywords": "undefined control sequence missing dollar file not found environment 报错 原因 修复 建议",
        "body": (
            "• Undefined control sequence（未定义命令）：检查命令拼写；确认已在导言区加载对应宏包，例如 \\toprule 需要 booktabs，\\mathbb 需要 amssymb。\n"
            "• Missing $ inserted：数学符号不成对。检查 _{ }、^{ }、\\alpha 等是否意外出现在正文模式，或补全 $ ... $。\n"
            "• File `xxx.sty' not found：缺少宏包或文件。确认文件名拼写与相对路径，把图片/宏包放到工程目录；便携版 TinyTeX 已内置常用宏包，冷门宏包可复制到 TinyTeX 目录。\n"
            "• LaTeX Error: Environment xxx undefined：环境名拼写错误，或缺少对应宏包；检查 \\begin{...} 与 \\end{...} 是否成对且名称一致。\n"
            "• Unicode character not set up：含中文或 Unicode 字符时请切换 XeLaTeX 引擎并加载 ctex 宏包。\n"
            "• Reference / Citation undefined：标签或文献键拼写不一致，或需要重新编译；点击「清理辅助文件」后重新编译可强制完成多轮解析。\n"
            "• Overfull / Underfull \\hbox：排版溢出或松散警告，不是致命错误；可调整图片宽度、换行或使用 \\sloppy。"
        ),
    },
    {
        "cat": "错误排查",
        "title": "自动诊断与一键修复",
        "keywords": "auto debug diagnose fix 自动诊断 一键 修复 重试 清理 引擎",
        "command": "auto_debug",
        "body": (
            "编译失败后，问题面板上方的「自动诊断」会综合错误信息生成可执行的修复步骤：\n\n"
            "• 缺少宏包 / 文件：给出缺失名称与检查路径的建议。\n"
            "• 环境或括号不匹配：定位到对应行并提示配对检查。\n"
            "• 中文 / Unicode 问题：建议切换 XeLaTeX 并检查 ctex。\n"
            "• 引用或文献未解析：建议清理辅助文件后重新编译。\n\n"
            "诊断面板提供快捷操作：一键清理辅助文件并重新编译、切换引擎重试、复制完整日志、打开日志目录、查看异常日志。"
        ),
    },
    # --- 工程与模板 ---------------------------------------------------------
    {
        "cat": "工程与模板",
        "title": "工程文件结构与主文档",
        "keywords": "project structure main document .chtholly json 工程 主文档 配置 文件树",
        "body": (
            "一个 ChthollyTeX 工程就是普通的 LaTeX 文件夹，外加一个 .chtholly 目录（存放 build 输出）与 .chtholly.json 配置（记录主文档与默认引擎）。这两项会从文件树中隐藏，不会打扰写作。\n\n"
            "在文件树中右键任意 .tex 文件，可「打开」「设为工程主文档」「设为主文档并编译」，或通过「复制路径」复制相对路径、完整路径与 \\input{…} 语句；主文档决定编译入口与默认 PDF 名称。\n\n"
            "文件树右键还提供「全工程搜索…」「重命名…」「移至回收站…」「在资源管理器中显示」与「刷新」；开启偏好学习后，常用的右键动作会自动前置并加权。\n\n"
            "文件树支持新建文件、新建文件夹、重命名、移至系统回收站、在资源管理器中显示等操作；重命名文件夹时会同步更新已打开的标签与主文档路径。"
        ),
    },
    {
        "cat": "工程与模板",
        "title": "内置模板说明",
        "keywords": "template article thesis report beamer slides math notes letter reading lab chem algo data review exam poster cv apa proposal ieee elsevier nature mdpi frontiers science orcid 模板 论文 学位论文 中文 报告 幻灯片 定理 推导 信函 投稿信 读书笔记 实验 记录 化学 算法 数据 复现 综述 试卷 习题 海报 简历 开题 计划 期刊 出版社 投稿 模板补全",
        "body": (
            "新建工程时可从四十种模板中选择，全部可离线直接编译；对话框顶部支持按标题或说明搜索模板：\n\n"
            "• 英文学术论文：标准 article 结构，含摘要、章节、公式、三线表与 BibTeX 引用示例；\n"
            "• 中文学术论文：基于 ctexart + Fandol 字体，使用 XeLaTeX 编译，支持中文标题、摘要与目录；\n"
            "• 中文学位论文：ctexbook 结构，含封面、摘要、目录、chapter1.tex / chapter2.tex 拆分章节与参考文献，适合毕业论文；\n"
            "• 研究报告 / 学位论文：标题页、章节拆分与 BibTeX 引用，适合项目报告与技术文档；\n"
            "• 数理推导与定理：预置 definition / theorem / lemma / example / proof / remark 环境，适合理工科课程笔记与推导草稿；\n"
            "• 学术演示文稿（Beamer）：16:9 幻灯片，含标题页、分节与列表；\n"
            "• 读书笔记 / 课程报告：ctexart + tcolorbox 重点卡片、概念推导、批判性思考与行动清单；\n"
            "• 学术信函 / 投稿信：简洁的英文 Cover Letter 版式，替换姓名、单位与标题即可使用；\n"
            "• 极简空白文档：最小可编译的 article 文档，从零自由写作；\n"
            "• 电子实验记录本：目的、原理、步骤、原始数据、误差讨论与下次计划的标准记录格式；\n"
            "• 化学 / 生物实验报告：mhchem 反应式、安全提示框、试剂表、产率计算与结果讨论；\n"
            "• 计算机算法笔记：algpseudocode 伪代码、复杂度对照表、代码清单与正确性证明；\n"
            "• 数据分析与复现报告：变量说明表、三线表、代码片段与可复现声明；\n"
            "• 文献综述：检索策略、文献矩阵长表、主题综述与「研究空白」卡片；\n"
            "• 试卷 / 习题集：题目与分值环境、答题横线、页眉页脚与评分表；\n"
            "• 学术海报（A1）：A1 竖版三栏布局，含标题带、结果表与图示占位；\n"
            "• 学术简历（英文）：教育、论文、项目、技能与获奖的紧凑一页版式；\n"
            "• APA 英文课程论文：标题页、摘要、双倍行距与悬挂缩进的参考文献；\n"
            "• 研究计划 / 开题报告：立项依据、科学问题、技术路线、进度表、预期成果与经费预算；\n"
            "• ACS 化学期刊论文：achemso 官方文档类，含实验方法、三线表与 BibTeX；\n"
            "• APS 物理论文：revtex4-1 官方双栏版式与 APS 参考文献样式；\n"
            "• MNRAS 天文论文：mnras 官方类，标题块、关键词与参考文献；\n"
            "• AMS 数学论文：amsart 官方类，定理、证明、MSC 分类号与文献；\n"
            "• 双栏工科会议论文：双栏会议版式、摘要、公式、三线表与索引词；\n"
            "• 数学建模竞赛论文：摘要页、问题重述、符号表、组合预测与优化模型、灵敏度分析；\n"
            "• 电气电子实验报告：一阶 RC 滤波器实验，传递函数、siunitx 数据表与误差分析；\n"
            "• 医学研究报告：结构化摘要、资料与方法、基线表、局限性与伦理声明；\n"
            "• 法学案例论文：案情时间线、争议焦点卡片、规范分析、类案比较与脚注引注；\n"
            "• 经济金融分析报告：面板固定效应模型、变量表、回归三线表与稳健性分析；\n"
            "• 软件设计说明书：需求清单、分层架构、数据表、REST 接口与测试用例；\n"
            "• 工程设计计算书：门式刚架选型、荷载组合、内力与截面验算、校核汇总表；\n"
            "• IEEE 期刊（IEEEtran）：IEEEtran.cls、IEEEtran.bst 与 orcidlink，含作者 ORCID 与 IEEE 参考文献示例；\n"
            "• IEEE 会议：IEEEtran 会议模式，完整 .cls / .bst 与会议论文框架；\n"
            "• Elsevier elsarticle：elsarticle.cls、官方文献样式与投稿前元数据框架；\n"
            "• Elsevier cas-dc / cas-sc：CAS 双栏与单栏模板，包含 cas-common.sty、全部文献样式与示例图；\n"
            "• Nature Portfolio（sn-jnl）：sn-jnl.cls、sn-*.bst 文献样式系列、用户手册与示例文档；\n"
            "• MDPI：mdpi.cls、mdpi.bst、Definitions 与投稿排版所需全部官方文件；\n"
            "• Frontiers：Frontiers 官方 LaTeX 模板类、文献样式与投稿框架；\n"
            "• Science：Science 投稿类、scicite 与 Science.bst 等完整投稿文件。\n\n"
            "已有工程可通过「期刊 / 出版社模板」定义所属期刊：必需文件齐全时不改动工程；缺失时按「联网获取最新官方模板 → 无网络回退内置完整模板」自动补全（永不覆盖 main.tex 与 references.bib）。未定义期刊的工程若编译报错被识别为缺少 .cls / .bst / .sty，软件会先列出缺失文件并征得确认后再补全。"
        ),
    },
    # --- 主题与偏好 ---------------------------------------------------------
    {
        "cat": "主题与偏好",
        "title": "六套主题（四暗两淡）与实时切换",
        "keywords": "theme color dark light porcelain celadon crimson midnight jade plum 主题 颜色 换肤 浅色 淡色 白色 日间 绯蓝 午夜 黛青 绛紫 霁雪 青瓷",
        "command": "theme",
        "body": (
            "ChthollyTeX 1.4.3 提供六套内置主题，四套暗色、两套浅色，支持运行时切换：\n\n"
            "• 绯蓝夜幕（默认）：淡暗酒红与午夜靛蓝渐变，玫瑰红到靛蓝的主按钮，沉稳而富有层次。\n"
            "• 午夜墨蓝（经典）：深邃墨蓝配长春花蓝与静金。\n"
            "• 黛青鎏金：深黛青玉石底色，铜绿与静金点缀，安静耐看。\n"
            "• 绛紫星河：绛紫夜幕与星云玫光，适合夜间长时间写作。\n"
            "• 霁雪绯蓝（淡色）：月白宣纸底色，绯红与靛蓝点缀，编辑器象牙白底配深色语法高亮，白天与打印场景更舒适。\n"
            "• 青瓷素笺（淡色 · 暖）：暖宣米白底色，青瓷松墨与青花蓝，温润耐读。\n\n"
            "在偏好设置中点击主题卡片即可立即预览；保存后所有界面（标题栏、编辑器语法色、预览、对话框、欢迎页与启动画面）同步切换，并持久化到设置文件。也可用命令面板或「切换主题」快捷指令快速换肤。"
        ),
    },
    {
        "cat": "主题与偏好",
        "title": "偏好设置与便携数据位置",
        "keywords": "settings portable userdata backup reset 设置 保存位置 便携 恢复默认 重置",
        "command": "settings",
        "body": (
            "所有偏好（主题、编辑器排版、构建行为、最近工程、窗口几何）保存在 userdata/settings.json 中。\n\n"
            "绿色便携版：设置、日志与缓存都位于程序目录下的 userdata 文件夹，随整个文件夹拷贝即可迁移；若程序目录不可写（如只读介质），会自动退回系统的本地应用数据目录。\n"
            "安装版：数据保存在当前用户的本地应用数据目录，卸载时可选择保留或清除个人偏好。\n\n"
            "偏好设置底部提供「恢复默认」按钮，仅重置外观与编辑器偏好，不会清除最近工程列表。"
        ),
    },
    {
        "cat": "主题与偏好",
        "title": "PDF 预览操作",
        "keywords": "preview zoom fit width page 预览 缩放 适宽 适页 翻页 滚轮",
        "body": (
            "预览区支持高清、高 DPI 的连续滚动阅读：\n\n"
            "• 滚轮上下滚动，Ctrl + 滚轮缩放，或使用 Ctrl + = / Ctrl + - / Ctrl + 0。\n"
            "• 工具条的「适宽」「适页」按钮调整页面适配方式，缩放比例实时显示。\n"
            "• 「外部」按钮用系统默认 PDF 阅读器打开当前编译结果。\n"
            "• 切换预览可见性：Ctrl + 2；侧栏：Ctrl + 1；日志：Ctrl + J。"
        ),
    },
    {
        "cat": "构建与 PDF",
        "title": "PDF 阅读、搜索与标注编辑",
        "keywords": "pdf annotate highlight underline strikeout note textbox search copy 标注 高亮 下划线 删除线 圈画 便签 文本框 搜索 复制 扁平化 撤销 重做",
        "body": (
            "预览区同时是 PDF 阅读器与轻量标注编辑器，无需跳转到其他软件：\n\n"
            "• 选择与复制：默认「选择」工具下拖选页面文字，Ctrl + C 复制所选；右键可全选本页文字、高亮、下划线、删除线或波浪线标注。\n"
            "• 查找：焦点在 PDF 预览时按 Ctrl + F 打开预览内搜索条，输入关键词后按 Enter 跳到下一页匹配，Esc 关闭。\n"
            "• 标记工具：工具栏提供高亮、下划线、删除线、波浪线、矩形、椭圆、直线、自由圈画、文本框与便签；颜色提供琥珀黄、珊瑚红、晴空蓝、青草绿、紫藤紫、暖橙与墨黑七种。\n"
            "• 文本框与便签：文本框直接写入页面（保存后仍可复制、搜索，中文完整显示）；便签为可展开的原生批注。\n"
            "• 保存与导出：点击「保存」写回当前 PDF，或用「更多 → 另存为带标注的 PDF / 导出扁平化副本」保留原稿或生成合并副本。\n"
            "• 安全保护：存在未保存标注时自动编译会暂停；手动编译、切换 PDF 或退出前会询问保存、放弃或另存副本，避免标注丢失。\n"
            "• 撤销 / 重做：Ctrl + Z / Ctrl + Y 或工具栏按钮可回退未保存的标注操作。"
        ),
    },
    {
        "cat": "主题与偏好",
        "title": "界面语言与自适应偏好",
        "keywords": "language english chinese adaptive learn telemetry private 语言 中英文 英文 切换 自适应 偏好 记录 隐私 首次启动",
        "command": "settings",
        "body": (
            "首次启动时，ChthollyTeX 会弹出语言选择窗口，询问您希望使用简体中文还是 English 界面；随后会询问是否开启可选的偏好学习。两项选择都会写入偏好并在之后的启动中沿用，不会重复弹窗。\n\n"
            "• 界面语言：可在「偏好设置 → 语言与偏好学习」中随时切换。保存后整个界面（标题栏、菜单、对话框、编辑器提示、帮助中心与关于窗口）会即时重建为所选语言。\n"
            "• 偏好学习（默认关闭）：开启后仅在本机记录常用主题、代码字号、行距、缩进宽度、导出质量、预览适配与自动编译等偏好信号，以及使用过的模板与排版引擎；绝不记录文档内容，也不会上传。\n"
            "• 调整建议：开启后，偏好设置顶部会显示「应用建议」按钮，可一键采纳基于使用习惯推断的调整；也可随时关闭开关或点击「清除记录」删除全部本地记录。\n\n"
            "语言与偏好学习选项都在同一个设置分区内，修改后点击「保存设置」生效。"
        ),
    },
    # --- 日志与诊断 ---------------------------------------------------------
    {
        "cat": "日志与诊断",
        "title": "日志面板：问题、原始日志与历史",
        "keywords": "log panel raw history copy export 日志 面板 原始 历史 复制 导出 诊断",
        "command": "toggle_log",
        "body": (
            "按 Ctrl + J 切换底部日志面板。面板包含三个页签：\n\n"
            "• 问题：按错误 / 警告筛选，列出文件位置与中文提示；单击定位并闪烁高亮。选中条目后下方显示完整信息、源码上下文与修复建议。\n"
            "• 原始日志：完整 LaTeX 编译输出（等宽字体），支持搜索、复制全部与导出为 .log 文件。\n"
            "• 错误历史：保留最近若干次构建的问题摘要，方便对比排查。\n\n"
            "面板顶部显示本次构建状态、错误/警告计数与耗时，并可直接点击「自动诊断」「清理并重试」「复制日志」「导出日志」。"
        ),
    },
    {
        "cat": "日志与诊断",
        "title": "异常日志与崩溃记录",
        "keywords": "exception crash last_error.log traceback 异常 崩溃 错误日志",
        "command": "view_error_log",
        "body": (
            "当界面出现未预期的异常时，ChthollyTeX 会把完整堆栈写入 userdata/last_error.log，并弹出提示框，不会静默丢失信息。\n\n"
            "可通过「帮助 → 查看异常日志」或命令面板查看最近一次异常记录，并复制内容或打开所在目录。若无异常日志，面板会显示说明。\n\n"
            "反馈问题时附上该日志与编译原始日志，可以更快定位原因。"
        ),
    },
    # --- 关于与许可 ---------------------------------------------------------
    {
        "cat": "关于与许可",
        "title": "版本、版权与致谢",
        "keywords": f"about version copyright {APP_VERSION} 关于 版本 版权 作者 致谢",
        "command": "about",
        "body": (
            f"{APP_NAME} {APP_VERSION} · {APP_CODENAME} · {APP_CHANNEL} — 学术排版工作台。\n\n"
            f"{COPYRIGHT}\nAuthor & maintainer: {AUTHOR}\n\n"
            "核心组件：TinyTeX (TeX Live 2026) 提供离线 LaTeX 排版引擎；PyMuPDF 提供 PDF 解析与图像质量优化；Qt / PySide6 提供界面与高 DPI 渲染；Python 作为应用运行时。各组件的许可声明随程序附带于 THIRD_PARTY_NOTICES.txt。\n\n"
            "ChthollyTeX 不收集任何用户数据，所有编辑、编译与导出都在本机离线完成。"
        ),
    },
]

HELP_CATEGORIES_EN = [
    "Quick Start", "Editing & Shortcuts", "Build & PDF", "Troubleshooting",
    "Projects & Templates", "Themes & Preferences", "Logs & Diagnostics", "About & License",
]

HELP_TOPICS_EN: list[dict] = [
    {
        "cat": "Quick Start", "title": "Your first five steps: from blank page to PDF",
        "keywords": "beginner start quick five steps tutorial workflow first document",
        "body": (
            "New to LaTeX? Five steps are enough to produce a submission-ready document:\n\n"
            "1. Create a project (Ctrl + N): enter a name, choose a folder, pick a template (for example English Academic Paper or Chinese Academic Paper) and click Create Project.\n"
            "2. Know the three areas: project tree and outline on the left, editor in the middle, PDF preview on the right; press Ctrl + J to open the build log at the bottom.\n"
            "3. Start writing: edit the template text directly. Use \\section{Title} for headings, \\textbf{text} for bold, and put maths in $ ... $ or \\begin{equation} ... \\end{equation}.\n"
            "4. Compile and preview (Ctrl + Enter): the PDF refreshes on the right. If something fails, a Build Failed dialog appears — click Jump & Highlight to return to the offending line.\n"
            "5. Save and export: Ctrl + S saves; click Export in the title bar and pick Lossless Original or Print HD.\n\n"
            "Type a backslash \\ or press Ctrl + Space for completions. Use Tab / Enter to accept, arrow keys to choose, and read each command's hint on the right of the popup."
        ),
    },
    {
        "cat": "Quick Start", "title": "LaTeX cheat sheet for beginners",
        "keywords": "beginner cheat sheet syntax bold heading figure table equation toc",
        "body": (
            "Think of these as LaTeX shortcuts you can look up any time:\n\n"
            "• Sections: \\section{Title}, \\subsection{Subtitle}, \\subsubsection{Sub-subtitle}; \\chapter{Title} is for report or ctexbook classes.\n"
            "• Emphasis: \\textbf{bold}, \\textit{italic}, \\underline{underline}, \\emph{emphasis}; or select text and press Ctrl + B / I / U.\n"
            "• Maths: inline $a^2 + b^2 = c^2$; numbered display maths uses \\begin{equation} ... \\label{eq:x} ... \\end{equation}, referenced with \\eqref{eq:x}.\n"
            "• Lists: \\begin{enumerate} ... \\item ... \\end{enumerate} for numbered lists; swap enumerate for itemize for bullets.\n"
            "• Figures: \\begin{figure}[htbp] \\centering \\includegraphics[width=0.8\\linewidth]{fig.png} \\caption{Caption} \\label{fig:x} \\end{figure}; keep image files inside the project folder.\n"
            "• Tables: \\begin{tabular}{lcc} ... \\end{tabular}, wrapped in \\begin{table}[htbp] with a \\caption; with booktabs use \\toprule / \\midrule / \\bottomrule.\n"
            "• Comments: everything after % is ignored by LaTeX; Ctrl + / toggles comments for the selected lines.\n"
            "• Contents and references: \\tableofcontents builds the contents; \\label{sec:intro} names an anchor, \\ref{sec:intro} prints its number, \\cite{key} cites an entry in references.bib.\n\n"
            "When you forget a command, type a backslash and a few letters, or use Insert in the main menu to let the editor complete it for you."
        ),
    },
    {
        "cat": "Quick Start", "title": "Welcome page and new projects",
        "keywords": "welcome new project template thesis report slides letter notes blank",
        "command": "new_project",
        "body": (
            "The welcome page appears first. Click New Project or press Ctrl + N to start from one of 40 built-in templates (searchable by title or description):\n\n"
            "• Papers & reports: English Academic Paper, Chinese Academic Paper, Chinese Thesis, Research Report, APA-style Term Paper;\n"
            "• Notes & derivations: Math Notes & Theorems, Reading Notes, CS Algorithm Notes;\n"
            "• Labs & data: Electronic Lab Notebook, Chemistry / Biology Lab Report, Data Analysis & Reproducibility Report;\n"
            "• Writing & presentation: Literature Review, Beamer Slides, Academic Poster (A1), Academic CV, Cover Letter;\n"
            "• Teaching & planning: Exam / Problem Set, Research Proposal, Minimal Blank Document;\n"
            "• Standards & fields: ACS Chemistry (achemso), APS Physics (revtex4-1), MNRAS Astronomy, AMS Mathematics (amsart), Two-column Engineering Conference, Mathematical Modelling Contest, Electrical & Electronics Lab, Medical Research, Legal Case Study, Economics & Finance Analysis, Software Design Specification, Engineering Design Calculation;\n"
            "• Journals & publishers: IEEE Journal (IEEEtran), IEEE Conference, Elsevier (elsarticle / cas-dc / cas-sc), Nature Portfolio (sn-jnl), MDPI, Frontiers and Science — each ships complete required .cls / .bst / .sty files plus ORCID support, ready to start writing immediately.\n\n"
            "Every template has been compiled offline with the bundled TinyTeX and works immediately with Ctrl + Enter. Creating a project writes the main document, a hidden .chtholly build folder and a .chtholly.json project file.\n\n"
            "Recent projects appear as cards at the bottom of the welcome page; click one to reopen it."
        ),
    },
    {
        "cat": "Quick Start", "title": "Opening an existing project or single .tex file",
        "keywords": "open project file folder tex drag command line",
        "command": "open_project",
        "body": (
            "Press Ctrl + O to open a folder containing LaTeX sources. ChthollyTeX discovers the main document automatically (first from .chtholly.json, then by looking for main.tex or other files containing \\documentclass).\n\n"
            "Press Ctrl + Shift + O or use Open .tex File on the welcome page to open a single document; a project context is created in its folder.\n\n"
            "You can also drag a project folder or .tex file onto the window/executable, or pass a path as a command-line argument."
        ),
    },
    {
        "cat": "Quick Start", "title": "Window layout at a glance",
        "keywords": "layout sidebar preview tabs status bar workspace",
        "body": (
            "From top to bottom: the branded title bar (Compile / Export / Log / Settings), a three-pane workspace and a status bar.\n\n"
            "Left sidebar (Ctrl + 1): project file tree and current-document outline. Click headings to jump; right-click files for New, Rename, Set as Main Document, Move to Recycle Bin and Show in Explorer.\n\n"
            "Center editor: multi-tab source editing; the + button creates a new file. Its toolbar offers find, bold, italic, underline, comment and save.\n\n"
            "Right preview (Ctrl + 2): HD live PDF preview with zoom, fit width/page, external reader, engine selector and auto compile.\n\n"
            "Bottom log drawer (Ctrl + J): problems, raw log, diagnosis and build history."
        ),
    },
    {
        "cat": "Quick Start", "title": "First compile and preview",
        "keywords": "compile first build preview ctrl+enter f5",
        "command": "compile",
        "body": (
            "With a project open, press Ctrl + Enter (or F5, or click Compile PDF in the title bar) to typeset with the bundled TinyTeX.\n\n"
            "When compilation succeeds, the preview refreshes with the new PDF and the status bar shows page count, elapsed time and warning count. If it fails, the Problems panel opens automatically and a Build Failed dialog lists the error locations, causes and fixes.\n\n"
            "Compilation is fully offline. Intermediate files go to .chtholly/build inside the project folder, keeping your source directory clean."
        ),
    },
    {
        "cat": "Editing & Shortcuts", "title": "Smart editing and auto-pairing",
        "keywords": "auto pair indent bracket enter backspace snippet",
        "body": (
            "The editor provides IDE-grade LaTeX assistance:\n\n"
            "• Auto indent: Enter keeps the current indentation; after \\item it continues with the next \\item.\n"
            "• Environment completion: press Enter after \\begin{...} to insert an indented body and the matching \\end{...}.\n"
            "• Auto-pairing: typing { [ ( $ inserts the closing partner; Backspace inside an empty pair removes both; typing a closing bracket skips over it. Auto-pairing can be disabled in Preferences.\n"
            "• With a selection, Tab / Shift + Tab indents or unindents whole line blocks.\n"
            "• Ctrl + B / I / U wrap bold, italic and underline; Ctrl + / toggles line comments.\n"
            "• Ctrl + Space opens completions manually; Esc closes the popup."
        ),
    },
    {
        "cat": "Editing & Shortcuts", "title": "Completion, labels and citations",
        "keywords": "completion cite ref label bib citation cross reference",
        "body": (
            "Typing a backslash opens the completion popup with more than 180 LaTeX commands, maths symbols, environments and snippets. Use ↑ ↓ to choose, Enter / Tab to insert and Esc to close.\n\n"
            "In snippets the | marker is the final cursor position, for example \\frac{|}{} places the cursor in the numerator.\n\n"
            "After typing the opening brace in \\cite{, \\ref{, \\eqref{, \\autoref{, \\cref{ or \\label{, the editor suggests citation keys and labels defined in the current project (keys come from .bib files, labels from all .tex files).\n\n"
            "Completion can be turned off in Preferences."
        ),
    },
    {
        "cat": "Editing & Shortcuts", "title": "Find, replace and project-wide search",
        "keywords": "find replace project search ctrl+f ctrl+h ctrl+shift+f regex",
        "command": "project_search",
        "body": (
            "Ctrl + F opens the in-file find bar; Ctrl + H reveals the replace field. Toggle match case, whole word and regular expressions; Enter jumps to the next hit, Shift + Enter to the previous one, and all matches are highlighted.\n\n"
            "Ctrl + Shift + F opens Search Project, scanning every .tex, .bib, .sty, .cls and .txt file with case and regex options. Results are listed as file:line and double-clicking jumps to the hit with a flashing highlight.\n\n"
            "The Command Palette (Ctrl + Shift + P) finds and executes any menu command by name — in English or Chinese."
        ),
    },
    {
        "cat": "Editing & Shortcuts", "title": "Line operations and fast navigation",
        "keywords": "line duplicate move delete select goto ctrl+g ctrl+d outline",
        "command": "goto_line",
        "body": (
            "Keep your source tidy with line-level commands:\n\n"
            "• Ctrl + G: go to a line; typing line:column also places the cursor at that column.\n"
            "• Ctrl + D: duplicate the current line or selected lines.\n"
            "• Alt + ↑ / Alt + ↓: move the current line or selection up/down.\n"
            "• Ctrl + Shift + K: delete the current line or selection.\n"
            "• Ctrl + L: select the current line.\n"
            "• The outline on the left lists \\part, \\chapter, \\section and \\subsection headings; click to jump."
        ),
    },
    {
        "cat": "Editing & Shortcuts", "title": "Editor appearance: spacing, wrap and whitespace",
        "keywords": "line spacing wrap whitespace font size theme comfort",
        "command": "settings",
        "body": (
            "Preferences (Ctrl + ,) tune the writing experience: font size 11–28 px, monospace family (Consolas / Cascadia Code / JetBrains Mono / Courier New), line spacing 1.15–2.4×, tab width 2/4/8, line numbers, word wrap, whitespace markers, current-line highlight, auto-pairing and completion.\n\n"
            "The default 1.55× line spacing keeps long editing sessions airy and readable; gaps recalculate automatically when font size or line numbers change.\n\n"
            "All settings are written to the local settings file immediately and restored on next launch."
        ),
    },
    {
        "cat": "Editing & Shortcuts", "title": "Full keyboard shortcut reference",
        "keywords": "shortcut hotkey keymap keyboard f1 list",
        "command": "shortcuts",
        "body": (
            "Press F1 for the searchable Help Center, then open Keyboard Shortcuts for a categorised list. Essentials:\n\n"
            "File: Ctrl+N new project, Ctrl+O open project, Ctrl+Shift+O open .tex, Ctrl+S save, Ctrl+Shift+S save as, Ctrl+W close tab.\n"
            "Edit: Ctrl+Z undo, Ctrl+Y redo, Ctrl+F find, Ctrl+H replace, Ctrl+Shift+F project search, Ctrl+G go to line, Ctrl+Space complete, Ctrl+/ comment, Ctrl+D duplicate line, Alt+↑/↓ move line, Ctrl+Shift+K delete line, Ctrl+L select line.\n"
            "View: Ctrl+1 sidebar, Ctrl+2 preview, Ctrl+J log, Ctrl+= / Ctrl+- / Ctrl+0 zoom preview.\n"
            "Build: Ctrl+Enter or F5 compile, Ctrl+Shift+E export PDF.\n"
            "Other: Ctrl+P quick open, Ctrl+Shift+P command palette, Ctrl+, preferences, F1 help."
        ),
    },
    {
        "cat": "Build & PDF", "title": "Choosing an engine: pdfLaTeX / XeLaTeX / LuaLaTeX",
        "keywords": "engine pdflatex xelatex lualatex latexmk chinese ctex fonts",
        "body": (
            "The engine dropdown on the preview toolbar switches between pdfLaTeX, XeLaTeX and LuaLaTeX; the choice is stored in the project's .chtholly.json.\n\n"
            "• pdfLaTeX: reliable and fast for English papers and IEEE / Elsevier / Springer templates.\n"
            "• XeLaTeX: required for Chinese typesetting, ctex, fontspec and system fonts such as the bundled Fandol Song/Hei. Chinese templates select XeLaTeX automatically.\n"
            "• LuaLaTeX: modern Lua packages, complex scripts and advanced font features.\n\n"
            "ChthollyTeX drives latexmk to handle multiple passes, bibliographies (BibTeX / Biber) and cross-references automatically."
        ),
    },
    {
        "cat": "Build & PDF", "title": "Build pipeline and auxiliary files",
        "keywords": "build aux clean latexmk log multi pass",
        "command": "clean_aux",
        "body": (
            "Each build runs latexmk from the bundled TinyTeX with -pdf / -xelatex / -lualatex according to the chosen engine, writing the PDF to .chtholly/build.\n\n"
            "Intermediate files (aux, log, toc, bbl, fls, fdb_latexmk and so on) live in .chtholly/build. Clean Auxiliary Files removes them while keeping the final PDF.\n\n"
            "If references look wrong or caches are stale, clean auxiliary files and recompile to force a full multi-pass build."
        ),
    },
    {
        "cat": "Build & PDF", "title": "Auto compile and saving",
        "keywords": "auto compile save debounce auto save",
        "command": "toggle_auto",
        "body": (
            "Switch on Auto on the preview toolbar to save and compile automatically about one second after typing stops.\n\n"
            "The toggle is saved with your preferences. If a build is already running, auto compile waits for it to finish and then starts the next pass, so two engines never compete.\n\n"
            "When auto compile is on, saving manually with Ctrl + S also schedules a build after a short delay."
        ),
    },
    {
        "cat": "Build & PDF", "title": "Exporting PDFs and quality presets",
        "keywords": "export quality lossless dpi pdf print compact balanced",
        "command": "export_pdf",
        "body": (
            "Click Export in the title bar or press Ctrl + Shift + E to open the export dialog. Four quality presets are available:\n\n"
            "• Lossless Original: byte-for-byte copy with no re-encoding of images, fonts or vectors — identical to the typeset PDF.\n"
            "• Print HD (300 DPI): optimises high-resolution bitmaps at JPEG quality 92, keeping all vectors and fonts; best for submission, print and archiving.\n"
            "• Balanced Share (200 DPI): bitmaps optimised to 200 DPI for email, group meetings and preprints.\n"
            "• Light Archive (150 DPI): prioritises small file size for quick transfer and mobile reading.\n\n"
            "The dialog shows source size and estimated output size and remembers your last choice; if optimisation would make the file larger, it automatically falls back to lossless packaging."
        ),
    },
    {
        "cat": "Troubleshooting", "title": "Problems panel and precise error location",
        "keywords": "error line column issue locate flash highlight problems dialog",
        "body": (
            "When a build fails, the Problems list shows every error and warning as file:line with a message, errors first.\n\n"
            "A Build Failed dialog also appears with the first few errors, line numbers and suggested fixes. Click Jump & Highlight or Locate First Error to open the source and flash the line in alternating red / amber; click Open Full Diagnostics to reveal the log drawer.\n\n"
            "Clicking any item in the Problems list also opens the file, scrolls to the exact line and column and flashes the line for about two seconds. Every entry includes a fix suggestion and source context."
        ),
    },
    {
        "cat": "Troubleshooting", "title": "Common LaTeX errors and fixes",
        "keywords": "undefined control sequence missing dollar file not found environment error fix",
        "body": (
            "• Undefined control sequence: check spelling and confirm the package is loaded — \\toprule needs booktabs, \\mathbb needs amssymb.\n"
            "• Missing $ inserted: maths symbols appear in text mode. Check _{ }, ^{ }, \\alpha or wrap the expression in $ ... $ or an equation environment.\n"
            "• File 'xxx.sty' not found: wrong package or file path. Verify spelling and relative paths, place figures/packages in the project folder; TinyTeX bundles common packages, rarer ones can be copied into its texmf tree.\n"
            "• Environment xxx undefined: misspelled environment name or missing package; check \\begin{...} and \\end{...} names match.\n"
            "• Unicode character not set up: switch to XeLaTeX and load ctex for Chinese or Unicode text.\n"
            "• Reference / Citation undefined: label or cite key mismatch, or another pass is needed; clean auxiliary files and recompile.\n"
            "• Overfull / Underfull \\hbox: layout warnings, not fatal; adjust image widths, add line breaks or use \\sloppy."
        ),
    },
    {
        "cat": "Troubleshooting", "title": "Auto diagnosis and one-click repairs",
        "keywords": "auto debug diagnose fix one click clean engine retry",
        "command": "auto_debug",
        "body": (
            "After a failed build, Auto Diagnose above the Problems list turns error patterns into concrete repair steps:\n\n"
            "• Missing package / file: reports the missing name and where to check paths.\n"
            "• Mismatched environment or braces: points to the line and suggests checking pairs.\n"
            "• Chinese / Unicode issues: recommends XeLaTeX and ctex.\n"
            "• Unresolved citations or references: recommends cleaning auxiliary files and rebuilding.\n\n"
            "The Diagnosis tab offers one-click clean & retry, switch engine & retry, copy the raw log, export the log or open the exception log."
        ),
    },
    {
        "cat": "Projects & Templates", "title": "Project structure and main document",
        "keywords": "project structure main document .chtholly json file tree rename",
        "body": (
            "A ChthollyTeX project is an ordinary LaTeX folder plus a hidden .chtholly directory (build output) and .chtholly.json (main document and default engine). Both are hidden from the file tree.\n\n"
            "Right-click any .tex file in the tree to Open, Set as Main Document, Set as Main and Compile, or use Copy Path to copy the relative path, full path or an \\input{…} statement; the main document determines the compile entry point and default PDF name.\n\n"
            "The same menu offers Search Project…, Rename…, Move to Recycle Bin…, Show in Explorer and Refresh; with adaptive learning enabled, frequently used tree actions are promoted and highlighted automatically.\n\n"
            "The tree supports New File, New Folder, Rename, Move to Recycle Bin and Show in Explorer; renaming a folder updates open tabs and the main-document path."
        ),
    },
    {
        "cat": "Projects & Templates", "title": "Built-in templates",
        "keywords": "template article thesis report beamer slides math notes letter reading blank english chinese",
        "body": (
            "40 templates are available when creating a project (searchable by title or description); all compile offline out of the box:\n\n"
            "• English Academic Paper: article class with abstract, sections, equations, a booktabs table and BibTeX citations;\n"
            "• Chinese Academic Paper: ctexart + Fandol fonts, compiled with XeLaTeX;\n"
            "• Chinese Thesis: ctexbook with title page, abstract, contents, chapter1.tex / chapter2.tex and references;\n"
            "• Research Report / Dissertation: title page, split chapters and BibTeX;\n"
            "• Math Notes & Theorems: definition / theorem / lemma / example / proof / remark environments;\n"
            "• Academic Slides (Beamer): 16:9 beamer deck with title frame, sections and lists;\n"
            "• Reading Notes: ctexart + tcolorbox key-point cards, derivations, critical thinking and action list;\n"
            "• Academic Cover Letter: clean English cover-letter layout;\n"
            "• Minimal Blank Document: the smallest compilable article skeleton;\n"
            "• Electronic Lab Notebook: aim, theory, procedure, raw data, error discussion and next steps;\n"
            "• Chemistry / Biology Lab Report: mhchem equations, safety box, reagent table and yield calculation;\n"
            "• Computer Science Algorithm Notes: algpseudocode, complexity table, code listing and correctness proof;\n"
            "• Data Analysis & Reproducibility Report: variable table, booktabs, code snippets and reproducibility box;\n"
            "• Literature Review: search strategy, literature matrix longtable, themes and research-gap box;\n"
            "• Exam / Problem Set: question and score environments, answer lines, headers and marking table;\n"
            "• Academic Poster (A1): portrait three-column layout with title band, results and figure slot;\n"
            "• Academic CV (English): compact one-page layout for education, publications, projects and skills;\n"
            "• APA-style Term Paper (English): title page, abstract, double spacing and hanging-indent references;\n"
            "• Research Proposal: rationale, scientific questions, technical route, schedule, deliverables and budget;\n"
            "• ACS Chemistry Journal Article: official achemso class with methods, booktabs and BibTeX;\n"
            "• APS Physics Paper: official revtex4-1 two-column layout with APS reference style;\n"
            "• MNRAS Astronomy Paper: official mnras class with title block, keywords and references;\n"
            "• AMS Mathematics Paper: official amsart class with theorems, proofs, MSC codes and references;\n"
            "• Two-Column Engineering Conference Paper: conference layout with abstract, equations, booktabs and index terms;\n"
            "• Mathematical Modelling Contest Paper: summary sheet, problem restatement, notation, forecasting and optimisation models, sensitivity analysis;\n"
            "• Electrical & Electronics Lab Report: first-order RC filter experiment with transfer function, siunitx tables and error analysis;\n"
            "• Medical Research Report: structured abstract, methods, baseline table, limitations and ethics statement;\n"
            "• Legal Case Study Paper: case timeline, issue cards, doctrinal analysis, comparable cases and footnotes;\n"
            "• Economics & Finance Analysis Report: panel fixed-effects model, variable table, regression table and robustness checks;\n"
            "• Software Design Specification: requirements checklist, layered architecture, data tables, REST endpoints and test cases;\n"
            "• Engineering Design Calculation Report: portal frame selection, load combinations, internal forces, section checks and verification table;\n"
            "• IEEE Journal (IEEEtran): IEEEtran.cls, IEEEtran.bst and orcidlink, with author ORCID and IEEE reference examples;\n"
            "• IEEE Conference: IEEEtran conference mode with complete .cls / .bst and conference paper structure;\n"
            "• Elsevier elsarticle: elsarticle.cls, official bibliography styles and submission metadata structure;\n"
            "• Elsevier cas-dc / cas-sc: double- and single-column CAS templates with cas-common.sty, all bibliography styles and sample figures;\n"
            "• Nature Portfolio (sn-jnl): sn-jnl.cls, the sn-*.bst bibliography family, user manual and sample documents;\n"
            "• MDPI: mdpi.cls, mdpi.bst, Definitions and all official files required for submission formatting;\n"
            "• Frontiers: official Frontiers LaTeX class, bibliography styles and submission framework;\n"
            "• Science: Science submission class, scicite, Science.bst and all required submission files.\n\n"
            "For an existing project, define its journal/publisher under Journal / Publisher Template: when all required files are present the project is left untouched; when files are missing they are completed automatically with the online latest official templates first and the bundled complete templates as offline fallback (never overwriting main.tex or references.bib). If no journal is defined and a build error is recognised as a missing .cls / .bst / .sty, ChthollyTeX lists the missing files and asks for confirmation before completing them."
        ),
    },
    {
        "cat": "Themes & Preferences", "title": "Six curated themes (four dark, two light)",
        "keywords": "theme color dark light porcelain celadon crimson midnight jade plum switch live preview",
        "command": "theme",
        "body": (
            "ChthollyTeX 1.4.3 includes six carefully tuned academic themes — four dark and two light — switchable at runtime:\n\n"
            "• Crimson Nocturne (default): faded wine rose and midnight indigo gradients.\n"
            "• Midnight Ink: deep ink blue with periwinkle and muted gold.\n"
            "• Jade & Gilt: dark jade with muted gold and verdigris.\n"
            "• Plum Nebula: plum night with nebula rose light.\n"
            "• Porcelain Blush (light): moon-white paper with rose and indigo accents, ivory editor and dark syntax colours.\n"
            "• Celadon Paper (light, warm): warm rice paper with celadon ink and porcelain blue.\n\n"
            "Click a theme card in Preferences to preview it live; saving rebuilds every surface (title bar, syntax colours, preview, dialogs, welcome page and splash) and persists your choice. The Command Palette and theme shortcut cycle themes as well."
        ),
    },
    {
        "cat": "Themes & Preferences", "title": "Interface language and adaptive preferences",
        "keywords": "language english chinese adaptive learning privacy telemetry first run settings",
        "command": "settings",
        "body": (
            "On first launch ChthollyTeX asks whether you prefer Simplified Chinese or English, then asks whether optional adaptive preference learning may be enabled. Both answers are stored and never asked again on later launches.\n\n"
            "• Interface language: switch anytime in Preferences → Language & Adaptive Learning. Saving rebuilds the whole UI — title bar, menus, dialogs, editor hints, Help Center and About — in the chosen language.\n"
            "• Adaptive learning (off by default): when enabled it records local signals such as preferred theme, editor font size, line spacing, indent width, export quality, preview fit, auto compile, templates and engines. Document text is never recorded and nothing leaves the machine.\n"
            "• Suggestions: with learning on, Preferences shows an Apply Suggestions button that can adopt recommended adjustments in one click; you can disable learning or press Clear Records at any time."
        ),
    },
    {
        "cat": "Themes & Preferences", "title": "Preferences and portable data location",
        "keywords": "settings portable userdata backup reset location json",
        "command": "settings",
        "body": (
            "All preferences (theme, editor typography, build behaviour, language, recent projects and window geometry) are stored in userdata/settings.json.\n\n"
            "Portable edition: settings, logs and the optional usage profile live in the userdata folder beside the executable, so copying the whole folder migrates everything. If that folder is not writable (e.g. read-only media), the app falls back to the system local app-data directory.\n"
            "Installed edition: data lives in the current user's local app-data folder; the uninstaller can keep or remove it.\n\n"
            "Reset Defaults at the bottom of Preferences resets appearance, editor and build preferences while keeping recent projects, language and your adaptive-learning choice."
        ),
    },
    {
        "cat": "Themes & Preferences", "title": "PDF preview controls",
        "keywords": "preview zoom fit width page scroll external reader",
        "body": (
            "The preview renders high-resolution, high-DPI pages with continuous scrolling:\n\n"
            "• Scroll with the wheel; Ctrl + wheel zooms, or use Ctrl + = / Ctrl + - / Ctrl + 0.\n"
            "• Fit Width and Fit Page on the toolbar change the page fit mode; the zoom percentage is shown live.\n"
            "• The external button opens the current build in your system PDF reader.\n"
            "• Toggle panes: Ctrl + 2 preview, Ctrl + 1 sidebar, Ctrl + J build log."
        ),
    },
    {
        "cat": "Build & PDF", "title": "PDF reading, search and annotation editing",
        "keywords": "pdf annotate highlight underline strikeout squiggle note textbox search copy flatten undo redo",
        "body": (
            "The preview is both a PDF reader and a lightweight annotation editor, so you rarely need another app:\n\n"
            "• Select & copy: with the Select tool, drag over page text and press Ctrl + C; the context menu selects all text on the page or applies highlight, underline, strikeout or squiggle marks.\n"
            "• Search: with focus in the PDF preview, press Ctrl + F to open the in-preview search bar; Enter jumps to the next match and Esc closes it.\n"
            "• Markup tools: highlight, underline, strikeout, squiggle, rectangle, ellipse, line, freehand drawing, text box and sticky note; seven colours (amber, coral, sky blue, meadow green, wisteria, warm orange, ink black).\n"
            "• Text boxes & notes: text boxes are written into the page itself (still copyable and searchable after saving, with full Chinese glyph support); sticky notes remain expandable native annotations.\n"
            "• Save & export: Save writes back to the current PDF; More → Save annotated PDF as / Export flattened copy keeps the original or produces a flattened copy.\n"
            "• Safety: auto build pauses while annotations are unsaved; manual build, loading another PDF and exit ask whether to save, discard or save a copy.\n"
            "• Undo / redo: Ctrl + Z / Ctrl + Y or the toolbar buttons undo saved-pending annotation actions."
        ),
    },
    {
        "cat": "Logs & Diagnostics", "title": "Log panel: problems, raw log and history",
        "keywords": "log panel raw history copy export diagnosis toggle_log",
        "command": "toggle_log",
        "body": (
            "Press Ctrl + J to toggle the bottom log drawer, which has three tabs:\n\n"
            "• Problems: filter by errors / warnings, listed as file and line; click to locate and flash. Selecting an entry shows full details, source context and fix advice below.\n"
            "• Raw Log: the complete LaTeX output in a monospace view with search, copy all and export.\n"
            "• History: summaries of recent builds for comparison.\n\n"
            "The header shows build status, error / warning counts and elapsed time, with quick buttons for Auto Diagnose, Clean & Retry, Copy Log and Export Log."
        ),
    },
    {
        "cat": "Logs & Diagnostics", "title": "Exception log and crash records",
        "keywords": "exception crash last_error.log traceback error log",
        "command": "view_error_log",
        "body": (
            "If an unexpected exception occurs, ChthollyTeX writes the full traceback to userdata/last_error.log and shows a message instead of failing silently.\n\n"
            "Open Help → View Exception & Error Log (or use the Command Palette) to read the most recent traceback, copy it or open its folder. When no trace exists the panel explains where it will be saved.\n\n"
            "Include this log and the raw build log when reporting an issue to speed up diagnosis."
        ),
    },
    {
        "cat": "About & License", "title": "Version, copyright and acknowledgements",
        "keywords": f"about version copyright {APP_VERSION} author license acknowledgements",
        "command": "about",
        "body": (
            f"{APP_NAME} {APP_VERSION} · {APP_CODENAME} · {APP_CHANNEL} — Scholarly typesetting studio.\n\n"
            f"{COPYRIGHT}\nAuthor & maintainer: {AUTHOR}\n\n"
            "Core components: TinyTeX (TeX Live 2026) for the offline LaTeX engine; PyMuPDF for PDF parsing and image quality optimisation; Qt / PySide6 for the interface and high-DPI rendering; Python as the application runtime. Third-party licence notices ship in THIRD_PARTY_NOTICES.txt.\n\n"
            "ChthollyTeX collects no user data; editing, compiling and exporting all happen locally and offline."
        ),
    },
]


def get_help_categories() -> list[str]:
    try:
        from . import i18n
        if i18n.is_en():
            return HELP_CATEGORIES_EN
    except Exception:
        pass
    return HELP_CATEGORIES


def get_help_topics() -> list[dict]:
    try:
        from . import i18n
        if i18n.is_en():
            return HELP_TOPICS_EN
    except Exception:
        pass
    return HELP_TOPICS
