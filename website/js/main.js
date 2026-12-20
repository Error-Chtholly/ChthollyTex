
(function(){
  'use strict';

  var $ = function(sel, root){ return (root || document).querySelector(sel); };
  var $$ = function(sel, root){ return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var reduceMotion = false;
  try { reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch(e) {}
  var finePointer = false;
  try { finePointer = window.matchMedia && window.matchMedia('(pointer: fine)').matches; } catch(e) {}

  /* ---------- Language: Chinese / English ---------- */
  var LANG_KEY = 'chthollytex-site-lang';
  var lang = 'zh';
  try {
    var storedLang = window.localStorage.getItem(LANG_KEY);
    if(storedLang === 'zh' || storedLang === 'en'){
      lang = storedLang;
    } else {
      var navLang = String(navigator.language || navigator.userLanguage || 'zh').toLowerCase();
      lang = navLang.indexOf('zh') === 0 ? 'zh' : 'en';
    }
  } catch(e){}
  function L(zh, en){ return lang === 'en' ? en : zh; }

  var HEAD_COPY = {
    zh: {
      title: 'ChthollyTeX · v1.4.3 Volta · 轻量化 LaTeX 排版工作台',
      desc: 'ChthollyTeX 是面向 Windows 的离线 LaTeX 排版工作台：约 1 GB 集成精简 TinyTeX 编译引擎、40 套模板、可标注 PDF 编辑器与轻量 IDE，开箱即用，不依赖环境变量。',
      keywords: 'ChthollyTeX, LaTeX, LaTeX 编辑器, TinyTeX, 学术排版, PDF 标注, 论文模板, Windows, 离线编译, 轻量化',
      ogTitle: 'ChthollyTeX · v1.4.3 Volta · 轻量化 LaTeX 排版工作台',
      ogDesc: '约 1 GB 的离线 LaTeX 工作台：编辑器、精简 TinyTeX 编译、可标注 PDF 与 40 套模板，一个窗口完成从起稿到成稿。'
    },
    en: {
      title: 'ChthollyTeX · v1.4.3 Volta · Lightweight LaTeX Workbench',
      desc: 'ChthollyTeX is an offline LaTeX typesetting workbench for Windows: a ~1 GB build with a slim TinyTeX engine, 40 templates, an annotatable PDF editor, and a lightweight IDE. No environment setup.',
      keywords: 'ChthollyTeX, LaTeX, LaTeX editor, TinyTeX, academic typesetting, PDF annotation, paper templates, Windows, offline compilation, lightweight',
      ogTitle: 'ChthollyTeX · v1.4.3 Volta · Lightweight LaTeX Workbench',
      ogDesc: 'A ~1 GB offline LaTeX workbench: editor, slim TinyTeX compiler, annotatable PDF, and 40 templates in one window, from first draft to final PDF.'
    }
  };

  var STATIC_EN = {
    '1.4.3 新特性': "What's New in 1.4.3",
    '含 9 套期刊模板': 'Incl. 9 journal suites',
    '全部离线内置': 'all bundled offline',
    '按学科与出版标准整理，全部随软件离线内置。升级至 v1.4.3：新增 9 套 IEEE / Elsevier / Nature / MDPI / Frontiers / Science 完整期刊模板，全部核对至最新官方版本，联网取最新，离线自动兜底；Windows 首页单页完整展示全部 40 套模板。': 'Organized by field and publishing standard and bundled offline. New in v1.4.3: nine complete IEEE / Elsevier / Nature / MDPI / Frontiers / Science journal suites, verified against the latest official releases — latest fetched online, complete fallback offline. The Windows home page shows all 40 templates in one scroll-free page.',
    'ChthollyTeX 内置的是按论文常用宏包精简过的 TinyTeX（基于 TeX Live 2026 内核），安装后程序目录约 1 GB；完整 TeX Live 通常在数 GB 级别。中文 Fandol 字体、BibTeX / Biber 与 40 套模板（含 9 套期刊 / 出版社完整模板）所需宏包都已随包提供，不用另装编辑器，也不需要配置 PATH 或环境变量。': 'ChthollyTeX bundles a TinyTeX build slimmed for common paper packages (based on TeX Live 2026). After installation the program folder is about 1 GB; a full TeX Live usually takes several GB. Fandol Chinese fonts, BibTeX / Biber, and the packages needed by all 40 templates (including nine complete journal / publisher suites) are bundled, so no separate editor or PATH configuration is required.',
    '跳到主要内容': 'Skip to main content',
    '启用 JavaScript 后可体验界面演示、模板筛选与最新 Release 动态检查；静态内容与 GitHub 链接始终可用。': 'Enable JavaScript for the interface demo, template filters, and live Release checks. Static content and GitHub links work without it.',
    '功能特性': 'Features',
    '模板库': 'Templates',
    '界面演示': 'Demo',
    '软件与框架': 'Architecture',
    '下载': 'Download',
    '常见问题': 'FAQ',
    '联系开发者': 'Contact',
    '把论文的最后一公里，': 'Keep the final mile of your paper',
    '留在本地完成。': 'right on your machine.',
    '下笔有据，成稿有度。': 'Every line grounded, every draft complete.',
    'ChthollyTeX 把 LaTeX 编辑器、精简 TinyTeX 编译引擎、可标注 PDF 与工程管理装进一个离线工作台——': 'ChthollyTeX brings a LaTeX editor, slim TinyTeX compiler, annotatable PDF, and project management into one offline workbench—',
    '约 1 GB，解压即用': 'about 1 GB, ready on unzip',
    '，不必再部署数 GB 的完整 TeX Live。': ', with no multi-gigabyte TeX Live install.',
    '下载 v1.4.3': 'Download v1.4.3',
    '体验界面演示': 'Try the interface demo',
    '访问 GitHub 开源项目': 'View source on GitHub',
    '集成精简 TeX Live 2026': 'Slim TeX Live 2026',
    '离线编译引擎': 'offline compile engine',
    '套': '',
    '跨学科、跨标准': 'Cross-disciplinary, standards-ready',
    '开箱即用模板': 'templates, ready to use',
    '深浅主题': 'Light and dark themes',
    '完整中英双语': 'Full bilingual UI',
    '配置': 'setup',
    '不装环境变量': 'No PATH setup',
    '不依赖云端': 'No cloud dependency',
    '编译成功 0.8s': 'Compiled in 0.8s',
    '工程': 'Project',
    '大纲': 'Outline',
    '1　引言': '1  Introduction',
    '2　数据与方法': '2  Data & Methods',
    '3　结果与讨论': '3  Results & Discussion',
    '地表能量平衡分析': 'Surface Energy Balance',
    '组会报告 · 2026': 'Group Meeting 2026',
    '本文利用多层湍流观测，': 'Using multi-level flux data,',
    '分析通量随高度的变化。': 'to analyze flux by height.',
    '引言': 'Introduction',
    '交换系数': 'Coefficient',
    '决定通量廓线。': 'sets flux.',
    '% 全文一键规则化': '% One-click format',
    '地理信息科学 · 组会报告': 'GIS · Group Meeting',
    '地表能量平衡的垂直廓线分析': 'Vertical Flux Profiles',
    'ChthollyTeX 示例文档 · 2026 年冬': 'ChthollyTeX sample · Winter 2026',
    '摘要': 'Abstract',
    '本文利用多层湍流通量观测，分析感热与潜热通量随高度的变化，并讨论能量闭合度的垂直差异。': 'Multi-level flux data reveal how sensible and latent heat fluxes vary with height.',
    '湍流交换系数': 'Exchange coefficient',
    '的垂直结构直接决定动量与热量在冠层—大气之间的再分配过程。': 'controls heat and momentum transfer.',
    '(z) 随高度呈幂律衰减，与多层观测得到的通量廓线保持一致。': '(z) decays with height, matching multi-level flux profiles.',
    '图 1　交换系数垂直廓线（示意）': 'Figure 1  Exchange profile',
    'ChthollyTeX · 本地编译': 'ChthollyTeX · local build',
    '离线编译': 'Offline builds',
    'TinyTeX 内置，不联网可用': 'TinyTeX included, works without internet',
    '40 套模板': '40 templates',
    '论文 · 期刊 · 实验 · 专业文书': 'Papers · Journals · Lab notes · Professional docs',
    'PDF 可标注': 'Annotatable PDF',
    '高亮 · 圈画 · 便签 · 扁平化': 'Highlights · Shapes · Sticky notes · Flattening',
    '向下浏览': 'Scroll down',
    '01 — 核心功能': '01 — Core features',
    '轻量，但不做减法。': 'Lightweight, without cutting corners.',
    '从第一行': 'From the first',
    '到带批注的成稿 PDF，常用能力都在同一个窗口里完成。': 'to an annotated final PDF, everyday tools stay in one window.',
    '轻量一体': 'All-in-one build',
    '约 1 GB，把整个排版车间装进绿色目录': 'About 1 GB: a full typesetting workshop in a portable folder',
    '内置精简 TinyTeX（基于 TeX Live 2026），带 XeLaTeX、pdfLaTeX、BibTeX / Biber、Fandol 中文字体与常用宏包。没有完整 TeX Live 数 GB 的负担，也不需要配置 PATH 或另装编辑器。': 'A slim TinyTeX build (based on TeX Live 2026) ships with XeLaTeX, pdfLaTeX, BibTeX / Biber, Fandol Chinese fonts, and common packages. You skip the multi-gigabyte TeX Live install, PATH setup, and separate editor.',
    '约 1 GB': 'about 1 GB',
    '完整 TeX Live': 'Full TeX Live',
    '数 GB': 'several GB',
    '安装后程序目录体积': 'Installed program folder size',
    '相对体积示意': 'Relative size illustration',
    '解压即用': 'Unzip and run',
    '中文开箱可用': 'Chinese out of the box',
    '不写系统环境变量': 'No system PATH changes',
    'PDF 阅读 + 标注': 'PDF reading + annotation',
    'PDF 不只是预览，也是可落笔的稿面': 'More than a preview: a PDF you can mark up',
    '编译结果直接进入同步预览；拖选文字、复制、': 'Compiled output opens in the synced preview; drag to select and copy,',
    '搜索，高亮、下划线、删除线、波浪线、矩形、椭圆、直线、自由圈画、文本框与便签都随手可用。': 'to search, then highlight, underline, strike through, draw squiggles, rectangles, ellipses, lines, freehand marks, text boxes, and sticky notes.',
    '的垂直结构直接决定动量与热量在冠层—大气之间的再分配。': 'directly controls how momentum and heat are redistributed between the canopy and the atmosphere.',
    '(z) 随高度呈幂律衰减': '(z) decays as a power law with height',
    '，与多层观测得到的': ', matching the',
    '通量廓线': 'flux profiles',
    '保持一致。': 'from multi-level observations.',
    '分层参数化能够改善近地层通量估计，并为后续敏感性分析提供稳定基线。': 'Layered parameterization improves near-surface flux estimates and provides a stable baseline for sensitivity analysis.',
    '注': 'Note',
    '高亮 / 下划线 / 波浪线': 'Highlight / underline / squiggle',
    '圈画 / 框选 / 文本框': 'Circle / box / text box',
    '便签 · 7 色 · 4 种粗细': 'Notes · 7 colors · 4 weights',
    '撤销重做 · 保存扁平化': 'Undo, redo, flatten on save',
    '编辑器体验': 'Editing experience',
    '写 LaTeX 时，提示说的是中文': 'Write LaTeX with hints that make sense',
    '语法高亮、缩进参考线、': 'Syntax highlighting, indent guides,',
    '成对高亮、自动换行与': 'pair highlighting, word wrap, and',
    '补全一应俱全。补全列表逐条给出中文解释，常用命令会根据本地使用习惯前置并高亮。': 'completions are built in. Every completion entry carries a plain explanation, and frequently used commands move up and light up based on your local habits.',
    '已保存': 'Saved',
    '数据与方法': 'Data and methods',
    '\\frac{分子}{分母}': '\\frac{numerator}{denominator}',
    '分式 · 常用命令前置': 'Fraction · pinned from frequent use',
    '一键规则化全文 / 所选结构': 'One-click format: whole file / selection',
    '右键功能集': 'Context menus',
    '全工程搜索': 'Project-wide search',
    '行操作与自动换行': 'Line actions and word wrap',
    '40 套内置模板': '40 built-in templates',
    '40 套跨学科起点，覆盖不同出版标准': '40 starting points across research fields and publishing standards',
    '从中文毕业论文、英文期刊、APS / ACS / AMS / MNRAS 官方类，到数学建模、实验记录、工程计算书、医学报告、法学与经管文书，每套模板都经过实际编译验证。': 'From Chinese theses, English journal articles, and official APS / ACS / AMS / MNRAS classes to math modeling, lab records, engineering calculations, medical reports, law, economics, and software design, every template has been compiled and checked.',
    '中文学位论文': 'Chinese thesis',
    '双栏会议': 'Two-column conference',
    '实验记录': 'Lab notebook',
    '套模板 · 全部离线内置': 'templates · all offline',
    'APA 课程论文': 'APA course paper',
    'ACS 化学': 'ACS Chemistry',
    'APS 物理': 'APS Physics',
    'AMS 数学': 'AMS Math',
    'MNRAS 天文': 'MNRAS Astronomy',
    '数学建模竞赛': 'Math modeling contest',
    '电气 / 医学 / 化学实验': 'EE / medical / chemistry labs',
    '法学 / 经济 / 软件设计': 'Law / economics / software design',
    '浏览全部模板': 'Browse all templates',
    '自适应偏好': 'Adaptive preferences',
    '越用越顺手的本地偏好学习': 'Preference learning that settles into your habits',
    '常用 LaTeX 标识语、结构片段、右键操作与菜单项会按使用频次加权前置并高亮；一切只记录在本机，默认关闭，随时可以关闭、清空或导出备份。': 'Frequently used LaTeX commands, structural snippets, context-menu actions, and menu items move up and highlight by usage. Everything stays on this machine, is off by default, and can be turned off, cleared, or exported as a backup at any time.',
    '"规则化所选结构"': '"Format selected structure"',
    '"插入三线表"': '"Insert booktabs table"',
    '// 默认不启用': '// disabled by default',
    '关闭即清除记录': 'Turning it off clears records',
    'zip 偏好备份': 'Zip backup for preferences',
    '重装可保留': 'Survives reinstall',
    '不上传云端': 'Never uploaded',
    '更新与反馈': 'Updates and feedback',
    '更新有三种状态，反馈有两条路径': 'Three update states, one-click direct feedback',
    '更新有三种状态，反馈可一键直发': 'Three update states, one-click direct feedback',
    '检查 GitHub Release 后，标题栏会明确显示「有可用更新」「已是最新」或「GitHub 断连」，绝不静默；只有你确认才会下载替换，且不删除用户配置。': 'After checking GitHub Releases, the title bar clearly shows Update available, Up to date, or GitHub offline. It never stays silent. Nothing is downloaded or replaced until you confirm, and your settings are never removed.',
    '发现更高版本': 'Newer version found',
    '有可用更新': 'Update available',
    '当前已是最新': 'You are up to date',
    '最新版本': 'Up to date',
    '无法连接 GitHub': 'GitHub unreachable',
    '断连状态': 'Offline',
    '软件内可自主反馈，也可附上未捕获异常或编译失败诊断草稿，发送至': 'Send feedback from inside the app, optionally with a sanitized crash or compile-failure draft, to',
    '02 — 模板库': '02 — Template library',
    '40 套起点，不止一种写法。': '40 starting points, not one way to write.',
    '按学科与出版标准整理，全部随软件离线内置，新建工程时直接选用即可起稿。': 'Grouped by discipline and publishing standard. Every template ships offline with the app—pick one when creating a project and start writing.',
    '全部': 'All',
    '论文与学位': 'Papers & theses',
    '期刊与会议': 'Journals & conferences',
    '理工与实验': 'STEM & lab reports',
    '人文与专业': 'Humanities & professional',
    '显示 40 / 40 套模板': 'Showing 40 / 40 templates',
    '全部模板均随软件离线内置': 'All templates are included offline',
    '没有找到匹配的模板。换一个关键词，或清除当前筛选。': 'No template matched. Try another keyword or clear the current filters.',
    '清除筛选': 'Clear filters',
    '03 — 界面实例': '03 — Interface demo',
    '把窗口当成工作台，而不是预览器。': 'Treat the window as a workbench, not a previewer.',
    '下面是一份可直接操作的网页演示：切换六套主题、模拟编译、打开命令面板，再在 PDF 上落一笔标注。': 'This is a working web demo: switch among six themes, run a mock build, open the command palette, then mark up the PDF.',
    '以下为网页内的交互演示，并非真实编辑器；完整编辑、编译与文件操作请体验桌面版。': 'This is an in-page interactive demo, not the real editor. For full editing, compilation, and file operations, try the desktop app.',
    'surface_energy / main.tex — 交互演示': 'surface_energy / main.tex — interactive demo',
    '主题': 'Theme',
    '绯蓝夜幕': 'Crimson Nightfall',
    '午夜墨蓝': 'Midnight Ink',
    '黛青鎏金': 'Jade & Gilt',
    '绛紫星河': 'Violet Nebula',
    '霁雪绯蓝': 'Snow & Indigo',
    '青瓷素笺': 'Celadon Paper',
    '编译 PDF': 'Compile PDF',
    '命令面板': 'Command palette',
    '观测站点与质量控制': 'Observation sites & QC',
    '结果与讨论': 'Results & discussion',
    '\\ 补全': '\\ completion',
    '输入 \\ 后的补全提示': 'Completion hints after typing \\',
    '常用命令已前置': 'Frequent commands moved up',
    '分式': 'Fraction',
    '公式环境 · 自动补全 \\end': 'Equation environment · auto-closes \\end',
    '文献引用': 'Citation',
    '本文基于多层湍流通量观测资料，讨论感热与潜热通量随高度的变化，并分析能量闭合度的垂直差异。': 'Using multi-level turbulent flux observations, this study examines how sensible and latent heat fluxes vary with height and compares energy closure across levels.',
    '的垂直结构直接决定动量与热量在冠层—大气之间的再分配过程。已有研究指出，交换系数随高度呈幂律衰减，但其廓线参数对稳定度条件较为敏感。': 'directly controls how momentum and heat are redistributed between the canopy and the atmosphere. Previous work reports a power-law decay of the exchange coefficient with height, though its profile parameters are sensitive to stability.',
    '本文使用四个观测层位的涡度相关系统，结合莫宁—奥布霍夫相似理论拟合交换系数，并比较不同稳定性条件下能量闭合度的差异。': 'We use eddy-covariance systems at four observation levels, fit the exchange coefficient with Monin–Obukhov similarity theory, and compare energy closure under different stability conditions.',
    '图 1　通量交换系数随高度的变化（示意）': 'Figure 1  Exchange coefficient versus height (schematic)',
    '就绪 · 点击页面左上角工具在 PDF 上标注': 'Ready · pick a tool at the top left and click the PDF to annotate',
    '左侧切换文件，代码与状态栏会同步更新': 'Switch files on the left to update the code and status bar',
    '工具栏支持六套主题实时切换': 'Six themes switch live from the toolbar',
    '命令面板可用键盘上下选择并回车执行': 'Use arrow keys in the command palette and press Enter to run',
    'PDF 页面上点击即可添加标注，支持撤销与缩放': 'Click the PDF page to add a mark, undo it, or zoom',
    '04 — 软件与框架': '04 — Software and architecture',
    '分层清楚，所以轻而稳。': 'Clear layers keep it light and stable.',
    '界面、领域逻辑与服务能力各自成层。编译和网络任务离开主线程，本地数据只落在便携目录。': 'Interface, domain logic, and services each live in their own layer. Compilation and network work run off the main thread, and local data stays in the portable folder.',
    '入口层': 'Entry',
    '应用启动、主题与语言装配、启动画面、首次向导、异常钩子': 'App startup, theme and language setup, splash screen, first-run wizard, crash hooks',
    '界面层': 'Interface',
    '主窗口、侧栏、编辑器、PDF 预览、对话框、主题与图标': 'Main window, sidebar, editor, PDF preview, dialogs, themes, and icons',
    '领域层': 'Domain',
    '工程配置、编译线程、PDF 操作与 40 套模板': 'Project config, build worker, PDF operations, and 40 templates',
    '服务层': 'Services',
    '本地设置、偏好学习、更新检查、反馈草稿与路径解析': 'Local settings, preference learning, update checks, feedback drafts, and path resolution',
    '领域层把 LaTeX 工程、编译流程、PDF 操作与 40 套模板封装成不依赖窗口控件的模块。编译在 BuildWorker 的独立线程中运行 latexmk，错误输出被解析为 12 类诊断信息并回传编辑器定位。': 'The domain layer wraps LaTeX projects, the build pipeline, PDF operations, and 40 templates into modules that do not depend on window controls. Builds run latexmk on a dedicated BuildWorker thread; compiler output is parsed into 12 diagnostic types and sent back to the editor for locating errors.',
    'PDF 标注可保存回当前 PDF 或另存 / 扁平化副本；重新编译前会检测未保存与已写入的标注，自动编译遇到标注暂停，避免手写批注被覆盖。': 'PDF annotations can be saved into the current PDF, exported, or flattened. Rebuilds detect both unsaved and already-saved annotations, and auto build pauses while annotations exist so hand-drawn marks are never overwritten.',
    '编辑 .tex': 'Edit .tex',
    '高亮 · 补全 · 规则化': 'Highlight · complete · format',
    '工程配置': 'Project config',
    'QThread · 不阻塞界面': 'QThread · keeps UI responsive',
    '生成 PDF 与编译日志': 'Produces PDF and build log',
    '预览与标注': 'Preview and annotate',
    '同步视图 · pdf_ops': 'Synced view · pdf_ops',
    '运行时': 'Runtime',
    '桌面界面与 PDF 渲染都在本地': 'Desktop UI and PDF rendering stay local',
    'PySide6 / Qt 6 构建原生窗口，PyMuPDF 负责 PDF 渲染、文字选择与标注写回；不需要浏览器内核或云端服务。': 'PySide6 / Qt 6 builds the native window, while PyMuPDF handles PDF rendering, text selection, and annotation write-back. No browser engine or cloud service is needed.',
    '编译引擎': 'Compiler',
    '精简 TinyTeX，离线直接出稿': 'Slim TinyTeX, ready to build offline',
    '内置 XeLaTeX、pdfLaTeX、latexmk、BibTeX / Biber、Fandol 中文字体与常用宏包，模板与论文工程都能离线编译。': 'Ships with XeLaTeX, pdfLaTeX, latexmk, BibTeX / Biber, Fandol Chinese fonts, and common packages, so templates and paper projects compile offline.',
    '打包与安装': 'Packaging',
    '绿色目录与现代安装向导同源': 'Portable folder and modern installer share one build',
    'PyInstaller 生成 onedir 绿色目录；现代 C# WinForms 安装外壳内嵌 NSIS 核心，自动检测旧版本目录并允许自选路径。': 'PyInstaller produces the onedir portable folder. A modern C# WinForms setup wrapper embeds the NSIS core, detects previous install directories, and lets you choose another path.',
    '05 — 下载与更新': '05 — Download and updates',
    '取一个版本，离线开工。': 'Pick a build and start offline.',
    '源码与文档留在 GitHub，大体积离线引擎与可执行文件通过 Releases 分发；页面会实时读取仓库的最新发布。': 'Source and docs live on GitHub; the large offline engine and executables are distributed through Releases. This page reads the latest release from the repository.',
    '最新 GitHub Release': 'Latest GitHub Release',
    '正在检查…': 'Checking…',
    '正在连接 GitHub API 获取仓库的最新发布…': 'Connecting to the GitHub API for the latest release…',
    '展开全部': 'Show all',
    '在 GitHub 查看 Release': 'View Release on GitHub',
    '全部版本 →': 'All releases →',
    '暂时无法读取最新 Release。你仍可通过下方入口前往 GitHub Releases 查看并下载。': 'Could not load the latest Release. You can still open GitHub Releases from the links below.',
    '重新检查': 'Check again',
    '打开 Releases 页面': 'Open Releases page',
    '推荐 · 免安装': 'Recommended · no install',
    '绿色便携版': 'Portable ZIP',
    '约 583 MB · 解压即用 · 内置 TinyTeX · 不含 userdata': 'About 583 MB · unzip and run · TinyTeX included · no userdata',
    '干净状态': 'Clean state',
    '现代安装向导': 'Modern setup wizard',
    'Windows 安装程序': 'Windows installer',
    '约 407 MB · 自动检测旧版本目录 · 支持自选路径 · 可保留偏好': 'About 407 MB · finds previous installs · custom path · keeps preferences',
    '自动定位旧版': 'Finds old versions',
    '自选路径': 'Custom path',
    '保留 userdata': 'Keeps userdata',
    '取回安装包': 'Get the package',
    '便携版解压即用；安装版会自动定位并替换旧目录': 'Unzip the portable build, or let the installer find and replace the old folder',
    '放入工程文件夹': 'Open a project folder',
    '直接打开既有论文目录，或从 40 套模板新建工程': 'Open an existing paper directory, or start from 40 templates',
    '编译、批注、导出': 'Compile, annotate, export',
    '离线编译后同步预览，高亮圈画与便签随文档保存': 'Build offline, preview in sync; highlights, shapes, and notes save with the document',
    'Windows 10 / 11（64 位）· 安装或更新不影响论文工程文件 · 卸载时单独询问是否保留 userdata': 'Windows 10 / 11 (64-bit) · Install or update never touches paper files · Uninstall asks separately whether to keep userdata',
    '在 GitHub Releases 查看全部版本 ↗': 'View all versions on GitHub Releases ↗',
    '06 — 常见问题': '06 — FAQ',
    '先把疑问说清，再安心动笔。': 'Clear up the questions before you start writing.',
    '体积、离线能力、更新与偏好配置，这里集中说明几件最常被问到的事。': 'Size, offline use, updates, and preference files—the questions that come up most.',
    '还有别的问题？联系开发者': 'Still have a question? Contact the developer',
    'ChthollyTeX 与安装完整 TeX Live 有什么区别？': 'How is ChthollyTeX different from a full TeX Live install?',
    'ChthollyTeX 内置的是按论文常用宏包精简过的 TinyTeX（基于 TeX Live 2026 内核），安装后程序目录约 1 GB；完整 TeX Live 通常在数 GB 级别。中文 Fandol 字体、BibTeX / Biber 与 40 套模板所需宏包都已随包提供，不用另装编辑器，也不需要配置 PATH 或环境变量。': 'ChthollyTeX bundles a slim TinyTeX (built on the TeX Live 2026 kernel) trimmed for common paper packages; the installed folder is about 1 GB, while a full TeX Live install usually runs several GB. Fandol Chinese fonts, BibTeX / Biber, and all packages needed by the 40 templates are included, so you do not need a separate editor, PATH setup, or environment variables.',
    '完全断网时还能编译和标注 PDF 吗？': 'Can I compile and annotate PDFs with no internet?',
    '可以。编译使用本地 TinyTeX，PDF 渲染、文字选择与标注都在本机完成。只有检查更新和读取项目主页的 GitHub Release 需要网络；断网或连不上 GitHub 时，软件更新区会明确显示断连状态，不会静默无响应。': 'Yes. Compilation uses the local TinyTeX build, and PDF rendering, text selection, and annotation all run on this machine. Only update checks and the latest Release lookup need a network connection. When you are offline or GitHub is unreachable, the update area clearly shows an offline state instead of doing nothing.',
    '更新或卸载会动到论文工程吗？偏好文件放在哪里？': 'Will updating or uninstalling touch my paper project? Where are preferences stored?',
    '不会改动论文工程文件。安装或更新时会询问是否保留旧偏好，卸载时也单独询问是否保留 userdata。偏好学习默认关闭，记录只保存在本机 userdata/usage_profile.json，可随时关闭、清空，或导出 zip 备份。': 'Your paper project is never touched. The installer asks whether to keep old preferences during an install or update, and the uninstaller asks separately whether to keep userdata. Preference learning is off by default; records live only in userdata/usage_profile.json on this machine and can be turned off, cleared, or exported as a zip backup at any time.',
    '40 套模板覆盖哪些学科与出版标准？': 'Which fields and publishing standards do the 40 templates cover?',
    '模板覆盖中英文论文、学位论文、研究计划、双栏会议，以及 APS、ACS、AMS、MNRAS 等期刊官方类，也包含数学建模、电子实验记录、化学与生物实验、医学研究、法学案例、经济金融分析、软件设计说明书与工程设计计算书。每套模板都经过内置 TinyTeX 实际编译验证。': 'They cover Chinese and English papers, theses, research proposals, two-column conference papers, and official APS, ACS, AMS, and MNRAS journal classes, plus math modeling, electronic lab notebooks, chemistry and biology lab reports, medical studies, law case notes, economics and finance analysis, software design specs, and engineering calculation sheets. Every template has been compiled with the bundled TinyTeX.',
    '界面只有中文吗？是否有浅色主题？': 'Is the interface Chinese only? Are there light themes?',
    '内置简体中文与 English 完整切换，菜单、对话框、帮助中心、更新状态与反馈入口都有对应文案。界面提供六套深浅主题：绯蓝夜幕、午夜墨蓝、黛青鎏金、绛紫星河、霁雪绯蓝与青瓷素笺，可在工具栏或偏好设置中切换。': 'The app switches fully between Simplified Chinese and English, including menus, dialogs, the help center, update states, and feedback. Six light and dark themes are included: Crimson Nightfall, Midnight Ink, Jade & Gilt, Violet Nebula, Snow & Indigo, and Celadon Paper. Switch them from the toolbar or preferences.',
    '07 — 联系开发者': '07 — Contact the developer',
    '遇到问题，把现场寄过来。': 'Run into a problem? Send us the details.',
    '写清复现步骤、系统版本与期望结果，比一句“用不了”更容易被一次修好。': 'Steps to reproduce, your Windows version, and the result you expected make a fix far more likely than a single sentence.',
    '软件内已经内置反馈入口：可自主描述问题，也可在未捕获异常或编译失败时附带脱敏诊断草稿。网页这边同样可以直接生成邮件，或到 GitHub 提交 Issue。': 'The app has a built-in feedback entry: describe the issue yourself, or attach a sanitized diagnostic draft on an uncaught exception or failed build. Here on the site you can generate an email directly or open an Issue on GitHub.',
    '官方邮箱': 'Official email',
    '复制邮箱': 'Copy email',
    '提交可复现的 bug 与功能建议': 'Report reproducible bugs and request features',
    '打开 Issues': 'Open Issues',
    '项目文档': 'Documentation',
    'README · 框架结构 · 构建说明': 'README · architecture · build notes',
    '查看 README': 'View README',
    '直接给开发者写信': 'Write to the developer',
    '填写后会调用你电脑上的默认邮件应用，收件人为 chthollytex@163.com；网页不会上传或保存你填写的内容。': 'Submitting opens your default mail app with chthollytex@163.com as the recipient. The page never uploads or stores what you type.',
    '反馈类型': 'Feedback type',
    '问题反馈': 'Bug report',
    '功能建议': 'Feature request',
    '安装与更新': 'Install and update',
    '其他': 'Other',
    '怎么称呼你（选填）': 'How should we address you? (optional)',
    '想告诉开发者什么': 'What would you like to tell us?',
    '生成并打开邮件': 'Compose and open email',
    '复制邮件内容': 'Copy email text',
    '小提示：如果系统没有配置默认邮件客户端，可以点「复制邮件内容」，再手动粘贴到任意邮箱发送。': 'Tip: if no default mail client is set up, click Copy email text and paste it into any mailbox.',
    '功能': 'Features',
    '模板': 'Templates',
    '界面': 'Demo',
    '框架': 'Architecture',
    '联系': 'Contact',
    '更新日志': 'Changelog',
    '许可协议': 'License',
    '独立开源项目 · TeX Live、TinyTeX 等第三方组件归各自权利人所有': 'Independent open-source project · TeX Live, TinyTeX, and other third-party components belong to their respective owners',
    '组会报告 · 2026 年冬': 'Group Meeting · Winter 2026',
    '本文利用多层湍流通量观测，分析感热与潜热通量': 'Using multi-level flux data, we analyze',
    '随高度的变化，并讨论能量闭合度的垂直差异。': 'sensible and latent fluxes by height.',
    '的垂直结构直接决定...': 'controls flux...',
    '方法与数据': 'Methods and data',
    '观测站点': 'Observation sites',
    '站点位于干旱半干旱过渡带，覆盖四个观测层位。': 'Semi-arid site with four observation levels.',
    '观测层高度与仪器配置': 'Observation heights & sensors',
    '层位 & 高度 (m) & 仪器': 'Level & height (m) & sensor',
    '1 & 2.0 & 超声风速仪': '1 & 2.0 & Sonic anemometer',
    '2 & 8.0 & 涡度相关系统': '2 & 8.0 & Eddy-covariance system',
    '能量闭合度按': 'Energy closure',
    '计算。': 'is computed.'
  };

  var ATTR_EN = {
    'ChthollyTeX 首页': 'ChthollyTeX home',
    '界面语言': 'Interface language',
    '简体中文': 'Chinese (Simplified)',
    '主导航': 'Main navigation',
    '访问 GitHub 开源项目': 'View the open-source project on GitHub',
    '打开导航菜单': 'Open navigation menu',
    '关闭导航菜单': 'Close navigation menu',
    '核心数据': 'Key numbers',
    'ChthollyTeX 桌面界面预览：左侧工程文件树、中间 LaTeX 编辑器与右侧 PDF 预览': 'ChthollyTeX desktop preview: project file tree on the left, LaTeX editor in the center, PDF preview on the right',
    '向下浏览功能特性': 'Scroll down to features',
    '相对体积示意：ChthollyTeX 约 1 GB，完整 TeX Live 数 GB': 'Relative size illustration: ChthollyTeX about 1 GB, full TeX Live several GB',
    '按分类筛选模板': 'Filter templates by category',
    '搜索模板：论文、实验、APA…': 'Search templates: paper, lab, APA…',
    '搜索模板': 'Search templates',
    '切换演示主题': 'Switch demo theme',
    '绯蓝夜幕': 'Crimson Nightfall',
    '午夜墨蓝': 'Midnight Ink',
    '黛青鎏金': 'Jade & Gilt',
    '绛紫星河': 'Violet Nebula',
    '霁雪绯蓝': 'Snow & Indigo',
    '青瓷素笺': 'Celadon Paper',
    '工程文件': 'Project files',
    '编辑器演示': 'Editor demo',
    '分式': 'Fraction',
    '公式环境': 'Equation environment',
    '文献引用': 'Citation',
    'PDF 预览与标注演示': 'PDF preview and annotation demo',
    'PDF 标注工具': 'PDF annotation tools',
    '高亮标注': 'Highlight tool',
    '高亮': 'Highlight',
    '下划线标注': 'Underline tool',
    '下划线': 'Underline',
    '圈画标注': 'Circle tool',
    '圈画': 'Circle',
    '便签标注': 'Sticky note tool',
    '便签': 'Sticky note',
    '撤销上一处标注': 'Undo last annotation',
    '撤销标注': 'Undo annotation',
    '缩放预览': 'Zoom preview',
    '缩小 PDF': 'Zoom out',
    '放大 PDF': 'Zoom in',
    'PDF 预览页面示例。选择标注工具后点击页面即可添加标注，也可按回车在页面上添加标注。': 'Example PDF preview page. Pick an annotation tool and click the page to add a mark, or press Enter to add one.',
    '命令面板演示': 'Command palette demo',
    '输入命令，例如：编译、主题、规则化、保存…': 'Type a command: compile, theme, format, save…',
    '命令面板搜索': 'Search commands',
    '可用命令': 'Available commands',
    '选择框架分层': 'Choose an architecture layer',
    '编译数据流': 'Compile data flow',
    '重新检查最新 Release': 'Check the latest Release again',
    '重新检查': 'Check again',
    '三步开始使用': 'Three steps to get started',
    '例如：南师大同学': 'e.g. a lab teammate',
    '发生了什么、你期待的结果，以及复现步骤。若与版本有关，请写清是 v1.4.3 还是其他版本。': 'What happened, what you expected, and how to reproduce it. If it relates to a version, mention v1.4.3 or the one you used.',
    '页脚导航': 'Footer navigation',
    '回到页面顶部': 'Back to top'
  };

  var langListeners = [];
  function onLangChange(fn){ langListeners.push(fn); }

  function translateTextNode(node, toEn){
    if(!node || node.nodeType !== 3) return;
    var raw = node.nodeValue;
    if(raw == null) return;
    if(typeof node.__zhText !== 'string') node.__zhText = raw;
    raw = node.__zhText;
    if(!toEn){ node.nodeValue = raw; return; }
    var parts = raw.match(/^(\s*)([\s\S]*?)(\s*)$/);
    if(!parts){ return; }
    var lead = parts[1], core = parts[2], trail = parts[3];
    if(!core){ node.nodeValue = raw; return; }
    if(Object.prototype.hasOwnProperty.call(STATIC_EN, core)){
      var en = STATIC_EN[core];
      if(/^[.,;:!?)…]/.test(en)) lead = '';
      node.nodeValue = lead + en + trail;
    } else {
      node.nodeValue = raw;
    }
  }
  function translateAttrs(el, toEn){
    if(!el || el.nodeType !== 1) return;
    var attrs = ['placeholder', 'aria-label', 'title', 'alt', 'data-name'];
    if(!el.__zhAttrs) el.__zhAttrs = {};
    attrs.forEach(function(name){
      if(!el.hasAttribute(name)) return;
      if(typeof el.__zhAttrs[name] !== 'string') el.__zhAttrs[name] = el.getAttribute(name);
      var raw = el.__zhAttrs[name];
      if(!toEn){ el.setAttribute(name, raw); return; }
      if(raw && Object.prototype.hasOwnProperty.call(ATTR_EN, raw)) el.setAttribute(name, ATTR_EN[raw]);
      else el.setAttribute(name, raw);
    });
  }
  function translateTree(root, toEn){
    if(!root) return;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var node;
    while((node = walker.nextNode())){
      var p = node.parentNode && node.parentNode.nodeName;
      if(p === 'SCRIPT' || p === 'STYLE') continue;
      translateTextNode(node, toEn);
    }
    if(root.querySelectorAll){
      $$('[placeholder],[aria-label],[title],[alt],[data-name]', root).forEach(function(el){ translateAttrs(el, toEn); });
    }
    if(root.nodeType === 1) translateAttrs(root, toEn);
  }
  function applyStaticLanguage(){
    var toEn = lang === 'en';
    document.documentElement.lang = toEn ? 'en' : 'zh-CN';
    var head = HEAD_COPY[toEn ? 'en' : 'zh'];
    document.title = head.title;
    var metaDesc = document.querySelector('meta[name="description"]');
    if(metaDesc) metaDesc.setAttribute('content', head.desc);
    var metaKw = document.querySelector('meta[name="keywords"]');
    if(metaKw) metaKw.setAttribute('content', head.keywords);
    var ogTitle = document.querySelector('meta[property="og:title"]');
    if(ogTitle) ogTitle.setAttribute('content', head.ogTitle);
    var ogDesc = document.querySelector('meta[property="og:description"]');
    if(ogDesc) ogDesc.setAttribute('content', head.ogDesc);
    if(document.body) translateTree(document.body, toEn);
    $$('template').forEach(function(tpl){ translateTree(tpl.content, toEn); });
  }
  function updateLangToggle(){
    $$('.lang-btn').forEach(function(btn){
      var active = btn.getAttribute('data-lang') === lang;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });
  }
  function setLanguage(next){
    if(next !== 'zh' && next !== 'en') return;
    if(next === lang){ updateLangToggle(); return; }
    lang = next;
    try { window.localStorage.setItem(LANG_KEY, lang); } catch(e){}
    applyStaticLanguage();
    updateLangToggle();
    langListeners.forEach(function(fn){
      try { fn(lang); } catch(e){}
    });
  }
  $$('.lang-btn').forEach(function(btn){
    btn.addEventListener('click', function(){ setLanguage(btn.getAttribute('data-lang')); });
  });
  applyStaticLanguage();
  updateLangToggle();

  function escapeHtml(value){
    return String(value == null ? '' : value).replace(/[&<>"']/g, function(ch){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch];
    });
  }

  var toastEl = $('#toast');
  var toastTimer = null;
  function showToast(message, duration){
    if(!toastEl || !message) return;
    toastEl.textContent = message;
    toastEl.classList.add('is-visible');
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function(){ toastEl.classList.remove('is-visible'); }, duration || 2600);
  }
  onLangChange(function(){
    if(toastEl) toastEl.classList.remove('is-visible');
    window.clearTimeout(toastTimer);
  });

  /* ---------- Header, progress, mobile nav ---------- */
  var header = $('#siteHeader');
  var progressBar = $('#progressBar');
  var backTop = $('#backTop');
  var navToggle = $('#navToggle');
  var mainNav = $('#mainNav');
  var navScrim = $('#navScrim');
  var navLinks = $$('#mainNav a');
  var navSections = ['highlights', 'features', 'templates', 'workspace', 'architecture', 'releases', 'faq', 'contact'];
  var navTicking = false;

  function setNavOpen(open){
    if(!navToggle || !mainNav || !navScrim) return;
    navToggle.setAttribute('aria-expanded', String(open));
    navToggle.setAttribute('aria-label', open ? L('关闭导航菜单', 'Close navigation menu') : L('打开导航菜单', 'Open navigation menu'));
    mainNav.classList.toggle('is-open', open);
    navScrim.classList.toggle('is-open', open);
  }
  if(navToggle){
    navToggle.addEventListener('click', function(){
      setNavOpen(navToggle.getAttribute('aria-expanded') !== 'true');
    });
  }
  onLangChange(function(){
    if(navToggle) setNavOpen(navToggle.getAttribute('aria-expanded') === 'true');
  });
  if(navScrim){
    navScrim.addEventListener('click', function(){ setNavOpen(false); });
  }
  navLinks.forEach(function(link){
    link.addEventListener('click', function(){ setNavOpen(false); });
  });
  window.addEventListener('resize', function(){
    if(window.innerWidth > 960) setNavOpen(false);
  }, {passive:true});

  function updateActiveNav(){
    var probe = window.innerHeight * 0.34 + 70;
    var current = '';
    navSections.forEach(function(id){
      var el = document.getElementById(id);
      if(el && el.getBoundingClientRect().top <= probe) current = id;
    });
    navLinks.forEach(function(link){
      var id = (link.getAttribute('href') || '').replace(/^#/, '');
      link.classList.toggle('active', id === current);
    });
    navTicking = false;
  }
  function requestNavUpdate(){
    if(navTicking) return;
    navTicking = true;
    window.requestAnimationFrame(updateActiveNav);
  }

  function onScroll(){
    var y = window.scrollY || document.documentElement.scrollTop || 0;
    if(header) header.classList.toggle('is-scrolled', y > 14);
    if(progressBar){
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var pct = max > 0 ? Math.min(100, Math.max(0, (y / max) * 100)) : 0;
      progressBar.style.width = pct.toFixed(2) + '%';
    }
    if(backTop) backTop.classList.toggle('is-visible', y > 560);
    requestNavUpdate();
  }
  window.addEventListener('scroll', onScroll, {passive:true});
  window.addEventListener('resize', onScroll, {passive:true});
  onScroll();
  if(backTop){
    backTop.addEventListener('click', function(){
      window.scrollTo({top:0, behavior: reduceMotion ? 'auto' : 'smooth'});
    });
  }

  /* ---------- Reveal on scroll ---------- */
  var revealEls = $$('.reveal');
  function revealAll(){ revealEls.forEach(function(el){ el.classList.add('is-visible'); }); }
  if(reduceMotion || !('IntersectionObserver' in window)){
    revealAll();
  } else {
    var revealObserver = new IntersectionObserver(function(entries){
      entries.forEach(function(entry){
        if(entry.isIntersecting){
          entry.target.classList.add('is-visible');
          revealObserver.unobserve(entry.target);
        }
      });
    }, {threshold:0.06, rootMargin:'0px 0px -6% 0px'});
    revealEls.forEach(function(el){ revealObserver.observe(el); });
  }

  /* ---------- Hero tilt & feature card spotlight ---------- */
  var heroStage = $('#heroStage');
  var heroWindow = $('#heroWindow');
  if(heroStage && heroWindow && finePointer && !reduceMotion){
    var heroRaf = null;
    heroStage.addEventListener('pointermove', function(e){
      var rect = heroStage.getBoundingClientRect();
      if(!rect.width || !rect.height) return;
      var px = (e.clientX - rect.left) / rect.width - 0.5;
      var py = (e.clientY - rect.top) / rect.height - 0.5;
      if(heroRaf) window.cancelAnimationFrame(heroRaf);
      heroRaf = window.requestAnimationFrame(function(){
        heroWindow.style.transform = 'rotateY(' + (px * 4.5).toFixed(2) + 'deg) rotateX(' + (-py * 3.5).toFixed(2) + 'deg) translateY(-2px)';
      });
    });
    heroStage.addEventListener('pointerleave', function(){
      if(heroRaf) window.cancelAnimationFrame(heroRaf);
      heroWindow.style.transform = '';
    });
  }
  if(finePointer && !reduceMotion){
    $$('.feature-card').forEach(function(card){
      card.addEventListener('pointermove', function(e){
        var rect = card.getBoundingClientRect();
        if(!rect.width || !rect.height) return;
        card.style.setProperty('--mx', ((e.clientX - rect.left) / rect.width * 100).toFixed(1) + '%');
        card.style.setProperty('--my', ((e.clientY - rect.top) / rect.height * 100).toFixed(1) + '%');
      });
    });
  }

  /* ---------- Template explorer ---------- */
  var templates = [
    {nameZh:'英文学术论文', nameEn:'English Academic Paper', cat:'paper', catZh:'论文与学位', catEn:'Papers & theses', engine:'pdfLaTeX', descZh:'完整摘要、公式、三线表与 BibTeX 引用', descEn:'Full abstract, equations, booktabs tables, and BibTeX citations'},
    {nameZh:'中文学术论文', nameEn:'Chinese Academic Paper', cat:'paper', catZh:'论文与学位', catEn:'Papers & theses', engine:'XeLaTeX', descZh:'ctex 中文排版，内置 Fandol 宋体与黑体', descEn:'ctex Chinese typesetting with built-in Fandol Song and Hei fonts'},
    {nameZh:'中文学位论文', nameEn:'Chinese Thesis', cat:'paper', catZh:'论文与学位', catEn:'Papers & theses', engine:'XeLaTeX', descZh:'封面、摘要、目录、拆分章节与参考文献，适合毕业论文', descEn:'Cover, abstract, contents, split chapters, and bibliography for graduation theses'},
    {nameZh:'研究报告 / 学位论文', nameEn:'Research Report / Thesis', cat:'paper', catZh:'论文与学位', catEn:'Papers & theses', engine:'pdfLaTeX', descZh:'标题页、目录、章节拆分与参考文献', descEn:'Title page, contents, chapter files, and references'},
    {nameZh:'数理推导与定理', nameEn:'Math Notes & Theorems', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'pdfLaTeX', descZh:'定义、定理、证明与例题环境，适合数学与理工笔记', descEn:'Definition, theorem, proof, and example environments for math and science notes'},
    {nameZh:'学术演示文稿', nameEn:'Academic Slides', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'pdfLaTeX', descZh:'16:9 学术报告幻灯片，可直接编译', descEn:'16:9 presentation deck for talks, compiles as-is'},
    {nameZh:'读书笔记', nameEn:'Reading Notes', cat:'humanities', catZh:'人文与专业', catEn:'Humanities & professional', engine:'XeLaTeX', descZh:'重点卡片、概念推导、批判性思考与行动清单，适合课程报告', descEn:'Key-point cards, concept derivations, critical notes, and action lists for coursework'},
    {nameZh:'学术信函 / 投稿信', nameEn:'Academic Letter / Cover Letter', cat:'paper', catZh:'论文与学位', catEn:'Papers & theses', engine:'pdfLaTeX', descZh:'简洁的英文 Cover Letter 版式，替换姓名即可使用', descEn:'Clean English cover-letter layout; swap in your name and details'},
    {nameZh:'极简空白文档', nameEn:'Minimal Blank Document', cat:'humanities', catZh:'人文与专业', catEn:'Humanities & professional', engine:'pdfLaTeX', descZh:'只有文档骨架，从第一行开始自由写作', descEn:'Just the document skeleton, free to write from line one'},
    {nameZh:'电子实验记录本', nameEn:'Electronic Lab Notebook', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'XeLaTeX', descZh:'目的、原理、步骤、原始数据与误差讨论的规范记录格式', descEn:'Structured record of purpose, principle, procedure, raw data, and error analysis'},
    {nameZh:'化学 / 生物实验报告', nameEn:'Chemistry / Biology Lab Report', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'XeLaTeX', descZh:'mhchem 反应式、安全提示、产率计算与结果讨论', descEn:'mhchem reactions, safety notes, yield calculations, and discussion'},
    {nameZh:'计算机算法笔记', nameEn:'Algorithm Notes', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'pdfLaTeX', descZh:'伪代码、复杂度对照表、代码清单与正确性证明', descEn:'Pseudocode, complexity tables, code listings, and correctness proofs'},
    {nameZh:'数据分析与复现报告', nameEn:'Data Analysis & Reproducibility Report', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'XeLaTeX', descZh:'变量说明、三线表、代码片段与可复现声明', descEn:'Variable notes, booktabs tables, code snippets, and a reproducibility statement'},
    {nameZh:'文献综述', nameEn:'Literature Review', cat:'paper', catZh:'论文与学位', catEn:'Papers & theses', engine:'XeLaTeX', descZh:'检索策略、文献矩阵长表、研究空白卡片与参考文献', descEn:'Search strategy, literature matrix, research-gap cards, and references'},
    {nameZh:'试卷 / 习题集', nameEn:'Exam / Problem Set', cat:'humanities', catZh:'人文与专业', catEn:'Humanities & professional', engine:'XeLaTeX', descZh:'题目与分值环境、答题横线、页眉页脚与评分表', descEn:'Question and score environments, answer lines, headers, and grading table'},
    {nameZh:'学术海报（A1）', nameEn:'Academic Poster (A1)', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'XeLaTeX', descZh:'A1 竖版三栏布局，含标题带、结果表与图示占位', descEn:'A1 portrait three-column layout with title band, results table, and figure placeholders'},
    {nameZh:'学术简历（英文）', nameEn:'Academic CV (English)', cat:'humanities', catZh:'人文与专业', catEn:'Humanities & professional', engine:'pdfLaTeX', descZh:'教育、论文、项目与技能紧凑版式，一页可打印', descEn:'Compact education, publications, projects, and skills on one printable page'},
    {nameZh:'APA 英文课程论文', nameEn:'APA Course Paper', cat:'paper', catZh:'论文与学位', catEn:'Papers & theses', engine:'pdfLaTeX', descZh:'标题页、摘要、双倍行距与悬挂缩进参考文献', descEn:'Title page, abstract, double spacing, and hanging-indent references'},
    {nameZh:'研究计划 / 开题报告', nameEn:'Research Proposal', cat:'paper', catZh:'论文与学位', catEn:'Papers & theses', engine:'XeLaTeX', descZh:'立项依据、技术路线、进度表、预期成果与经费预算', descEn:'Background, technical route, timeline, expected outcomes, and budget'},
    {nameZh:'ACS 化学期刊论文', nameEn:'ACS Chemistry Article', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'achemso 官方类：实验方法、三线表与 BibTeX', descEn:'Official achemso class: experimental methods, tables, and BibTeX'},
    {nameZh:'APS 物理论文', nameEn:'APS Physics Paper', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'revtex4-1 官方双栏版式，APS 参考文献样式', descEn:'Official revtex4-1 two-column layout with APS reference style'},
    {nameZh:'MNRAS 天文论文', nameEn:'MNRAS Astronomy Paper', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'mnras 官方类：标题块、关键词与参考文献', descEn:'Official mnras class: title block, keywords, and references'},
    {nameZh:'AMS 数学论文', nameEn:'AMS Math Paper', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'amsart 官方类：定理、证明、分类号与文献', descEn:'Official amsart class: theorems, proofs, classification codes, and references'},
    {nameZh:'双栏工科会议论文', nameEn:'Two-Column Engineering Conference Paper', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'双栏会议版式，摘要、公式、三线表与索引词', descEn:'Two-column conference format with abstract, equations, tables, and keywords'},
    {nameZh:'数学建模竞赛论文', nameEn:'Math Modeling Contest Paper', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'XeLaTeX', descZh:'摘要页、问题重述、符号表、预测模型与灵敏度分析', descEn:'Summary page, problem restatement, notation table, model, and sensitivity analysis'},
    {nameZh:'电气电子实验报告', nameEn:'Electrical & Electronics Lab Report', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'XeLaTeX', descZh:'一阶 RC 滤波器实验：传递函数、siunitx 数据表与误差分析', descEn:'First-order RC filter lab: transfer function, siunitx data table, and error analysis'},
    {nameZh:'医学研究报告', nameEn:'Medical Research Report', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'XeLaTeX', descZh:'结构化摘要、资料与方法、基线表、局限性、伦理与数据声明', descEn:'Structured abstract, materials and methods, baseline table, limitations, ethics, and data statement'},
    {nameZh:'法学案例论文', nameEn:'Law Case Analysis', cat:'humanities', catZh:'人文与专业', catEn:'Humanities & professional', engine:'XeLaTeX', descZh:'案情时间线、争议焦点卡片、规范分析、类案比较与脚注引注', descEn:'Case timeline, issue cards, doctrinal analysis, comparable cases, and footnote citations'},
    {nameZh:'经济金融分析报告', nameEn:'Economics & Finance Report', cat:'humanities', catZh:'人文与专业', catEn:'Humanities & professional', engine:'XeLaTeX', descZh:'面板固定效应模型、变量表、回归三线表、稳健性与风险提示', descEn:'Panel fixed-effects model, variable table, regression tables, robustness, and risk notes'},
    {nameZh:'软件设计说明书', nameEn:'Software Design Specification', cat:'humanities', catZh:'人文与专业', catEn:'Humanities & professional', engine:'XeLaTeX', descZh:'需求清单、分层架构、数据表、REST 接口与测试用例模板', descEn:'Requirements, layered architecture, data tables, REST endpoints, and test-case templates'},
    {nameZh:'工程设计计算书', nameEn:'Engineering Calculation Sheet', cat:'stem', catZh:'理工与实验', catEn:'STEM & lab reports', engine:'XeLaTeX', descZh:'门式刚架选型、荷载组合、内力与截面验算、校核汇总表', descEn:'Portal frame selection, load combinations, member checks, and summary table'},
    {nameZh:'IEEE 期刊论文（IEEEtran）', nameEn:'IEEE Journal Paper (IEEEtran)', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'IEEEtran 官方期刊类 + IEEEtran.bst + orcidlink，完整必要模板文件，联网取最新 / 离线兜底', descEn:'Official IEEEtran journal class + IEEEtran.bst + orcidlink, complete required files, online latest / offline fallback'},
    {nameZh:'IEEE 会议论文（IEEEtran）', nameEn:'IEEE Conference Paper (IEEEtran)', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'IEEEtran 会议模式：双栏摘要、索引词、公式与参考文献样式，支持在线补全', descEn:'IEEEtran conference mode: two-column abstract, keywords, equations, and references with online completion'},
    {nameZh:'Elsevier elsarticle 论文', nameEn:'Elsevier elsarticle Paper', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'elsarticle 官方文档类与 elsarticle-num.bst，含 highlights / graphical abstract 结构', descEn:'Official elsarticle class and elsarticle-num.bst, with highlights and graphical abstract structure'},
    {nameZh:'Elsevier cas-dc 双栏模板', nameEn:'Elsevier cas-dc (Double Column)', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'cas-dc 官方类、cas-common.sty、cas-model2-names.bst 等全部必需文件', descEn:'Official cas-dc class, cas-common.sty, cas-model2-names.bst, and all required files'},
    {nameZh:'Elsevier cas-sc 单栏模板', nameEn:'Elsevier cas-sc (Single Column)', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'cas-sc 单栏官方版式，含完整样式、文献样式与作者元数据文件', descEn:'Official cas-sc single-column format with complete style, bibliography, and metadata files'},
    {nameZh:'Nature Portfolio sn-jnl', nameEn:'Nature Portfolio (sn-jnl)', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'sn-jnl 系列官方类与 sn-*.bst 文献样式，按 Nature 投稿要求组织', descEn:'Official sn-jnl class family and sn-*.bst bibliography styles matching Nature submission requirements'},
    {nameZh:'MDPI 期刊模板', nameEn:'MDPI Journal Template', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'mdpi.cls、mdpi.bst 与 Definitions 等官方宏包，完整投稿骨架', descEn:'mdpi.cls, mdpi.bst, Definitions, and official macros in a complete submission skeleton'},
    {nameZh:'Frontiers 期刊模板', nameEn:'Frontiers Journal Template', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'Frontiers 官方 LaTeX 模板类、参考文献样式与投稿结构', descEn:'Official Frontiers LaTeX class, reference style, and submission structure'},
    {nameZh:'Science 投稿模板', nameEn:'Science Submission Template', cat:'journal', catZh:'期刊与会议', catEn:'Journals & conferences', engine:'pdfLaTeX', descZh:'Science 官方投稿类、scicite 与 Science.bst，完整可编译', descEn:'Official Science submission class, scicite, and Science.bst, complete and compilable'}
  ];
  var templateGrid = $('#templateGrid');
  var templateCount = $('#templateCount');
  var templateEmpty = $('#templateEmpty');
  var templateSearch = $('#templateSearch');
  var templateReset = $('#templateReset');
  var templateFilterWrap = $('#templateFilters');
  var currentFilter = 'all';
  var currentQuery = '';
  var filterButtons = $$('.filter-tab', templateFilterWrap);
  var templateCatIcons = {paper:'ico-cap', journal:'ico-journal', stem:'ico-flask', humanities:'ico-feather'};
  $$('.publisher-card').forEach(function(card){
    card.addEventListener('click', function(){
      if(!templateSearch) return;
      templateSearch.value = card.getAttribute('data-search') || '';
      templateSearch.dispatchEvent(new Event('input', {bubbles: true}));
      var toolbar = $('.template-toolbar');
      if(toolbar && toolbar.scrollIntoView) toolbar.scrollIntoView({behavior: reduceMotion ? 'auto' : 'smooth', block: 'center'});
      showToast(L('已筛选：' + (card.getAttribute('data-label-zh') || ''), 'Filtered: ' + (card.getAttribute('data-label-en') || '')));
    });
  });

  function normalizeSearch(value){
    return String(value || '').toLowerCase().replace(/\s+/g, '');
  }
  function renderTemplates(){
    if(!templateGrid) return;
    var q = normalizeSearch(currentQuery);
    var list = templates.filter(function(t){
      var filterOk = currentFilter === 'all' || t.cat === currentFilter;
      var haystack = normalizeSearch(t.nameZh + t.nameEn + t.descZh + t.descEn + t.catZh + t.catEn + t.engine);
      return filterOk && (!q || haystack.indexOf(q) !== -1);
    });
    if(templateCount) templateCount.textContent = L('显示 ' + list.length + ' / ' + templates.length + ' 套模板', 'Showing ' + list.length + ' / ' + templates.length + ' templates');
    if(templateEmpty) templateEmpty.hidden = list.length !== 0;
    templateGrid.style.display = list.length ? 'grid' : 'none';
    if(!list.length){ templateGrid.innerHTML = ''; return; }
    var en = lang === 'en';
    templateGrid.innerHTML = list.map(function(t){
      var idx = templates.indexOf(t) + 1;
      var delay = Math.min(templates.indexOf(t) * 16, 180);
      return '<article class="template-card" style="animation-delay:' + delay + 'ms">' +
        '<div class="template-card-top"><span class="template-idx">' + String(idx).padStart(2, '0') + '</span><span class="template-engine">' + escapeHtml(t.engine) + '</span></div>' +
        '<h3>' + escapeHtml(en ? t.nameEn : t.nameZh) + '</h3>' +
        '<p>' + escapeHtml(en ? t.descEn : t.descZh) + '</p>' +
        '<div class="template-card-foot"><span class="template-cat"><svg class="ico" aria-hidden="true"><use href="#' + (templateCatIcons[t.cat] || 'ico-grid') + '"/></svg>' + escapeHtml(en ? t.catEn : t.catZh) + '</span><span>' + L('离线内置', 'Included offline') + '</span></div>' +
        '</article>';
    }).join('');
  }
  onLangChange(renderTemplates);
  filterButtons.forEach(function(btn){
    btn.addEventListener('click', function(){
      currentFilter = btn.getAttribute('data-filter') || 'all';
      filterButtons.forEach(function(other){
        var active = other === btn;
        other.classList.toggle('active', active);
        other.setAttribute('aria-pressed', String(active));
      });
      renderTemplates();
    });
  });
  if(templateSearch){
    templateSearch.addEventListener('input', function(){
      currentQuery = templateSearch.value || '';
      renderTemplates();
    });
  }
  if(templateReset){
    templateReset.addEventListener('click', function(){
      currentFilter = 'all';
      currentQuery = '';
      if(templateSearch) templateSearch.value = '';
      filterButtons.forEach(function(btn){
        var active = btn.getAttribute('data-filter') === 'all';
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-pressed', String(active));
      });
      renderTemplates();
      if(templateSearch) templateSearch.focus();
    });
  }
  renderTemplates();

  /* ---------- Workspace interactive demo ---------- */
  var demo = $('#workspaceDemo');
  if(demo){
    var demoCode = $('#demoCode');
    var demoCodeScroll = $('#demoCodeScroll');
    var demoTabName = $('#demoTabName');
    var demoFileStatus = $('#demoFileStatus');
    var demoEngine = $('#demoEngine');
    var demoSaved = $('#demoSaved');
    var demoStatus = $('#demoStatus');
    var demoThemeNames = {
      crimson: ['绯蓝夜幕', 'Crimson Nightfall'],
      midnight: ['午夜墨蓝', 'Midnight Ink'],
      jade: ['黛青鎏金', 'Jade & Gilt'],
      plum: ['绛紫星河', 'Violet Nebula'],
      porcelain: ['霁雪绯蓝', 'Snow & Indigo'],
      celadon: ['青瓷素笺', 'Celadon Paper']
    };
    var demoThemeOrder = ['crimson', 'midnight', 'jade', 'plum', 'porcelain', 'celadon'];
    var currentTheme = 'crimson';
    var themeSwatches = $$('.theme-swatch', demo);
    var demoThemeCurrent = $('#demoThemeCurrent');
    var savedState = 'saved';
    var savedLabels = {saved:['已保存','Saved'], compiling:['编译中','Building'], regularized:['已规则化','Formatted'], inserted:['已插入','Inserted']};
    var lastDemoStatus = {zh:'就绪 · 点击页面左上角工具在 PDF 上标注', en:'Ready · pick a tool at the top left and click the PDF to annotate', tone:''};

    function renderDemoStatus(){
      if(!demoStatus) return;
      demoStatus.textContent = L(lastDemoStatus.zh, lastDemoStatus.en);
      demoStatus.classList.toggle('is-busy', lastDemoStatus.tone === 'busy');
      demoStatus.classList.toggle('is-warn', lastDemoStatus.tone === 'warn');
    }
    function setDemoStatus(zh, en, tone){
      lastDemoStatus = {zh:zh, en:en, tone:tone || ''};
      renderDemoStatus();
    }
    function setSavedState(state){
      savedState = state;
      var pair = savedLabels[state] || savedLabels.saved;
      if(demoSaved) demoSaved.textContent = L(pair[0], pair[1]);
    }
    function themeLabel(id){
      var pair = demoThemeNames[id];
      return pair ? L(pair[0], pair[1]) : '';
    }
    function applyTheme(id, announce){
      if(!demoThemeNames[id]) return;
      currentTheme = id;
      demo.setAttribute('data-demo-theme', id);
      if(demoThemeCurrent) demoThemeCurrent.textContent = themeLabel(id);
      themeSwatches.forEach(function(btn){
        var active = btn.getAttribute('data-theme') === id;
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-pressed', String(active));
      });
      if(announce) showToast(L('已切换主题：', 'Switched to theme: ') + themeLabel(id));
    }
    themeSwatches.forEach(function(btn){
      btn.addEventListener('click', function(){ applyTheme(btn.getAttribute('data-theme'), true); });
    });
    applyTheme('crimson', false);

    var demoFiles = {
      main: {name:'main.tex', engine:'XeLaTeX', tpl:'tpl-file-main'},
      method: {name:'method.tex', engine:'XeLaTeX', tpl:'tpl-file-method'},
      refs: {name:'refs.bib', engine:'BibTeX', tpl:'tpl-file-refs'}
    };
    var activeFile = 'main';
    var fileButtons = $$('.demo-file-btn', demo);

    function loadDemoFile(id, keepStatus){
      var file = demoFiles[id];
      if(!file || !demoCode) return;
      var keepSaved = savedState;
      activeFile = id;
      fileButtons.forEach(function(btn){
        var active = btn.getAttribute('data-file') === id;
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-pressed', String(active));
      });
      if(demoTabName) demoTabName.textContent = file.name;
      if(demoFileStatus) demoFileStatus.textContent = file.name;
      if(demoEngine) demoEngine.textContent = file.engine;
      var tpl = document.getElementById(file.tpl);
      demoCode.innerHTML = '';
      if(tpl) demoCode.appendChild(tpl.content.cloneNode(true));
      if(demoCodeScroll) demoCodeScroll.scrollTop = 0;
      setSavedState(keepStatus ? keepSaved : 'saved');
      if(!keepStatus) setDemoStatus('已打开 ' + file.name + ' · 文件演示', 'Opened ' + file.name + ' · file demo', '');
    }
    fileButtons.forEach(function(btn){
      btn.addEventListener('click', function(){ loadDemoFile(btn.getAttribute('data-file')); });
    });
    loadDemoFile('main');

    /* Completion popup */
    var completionBtn = $('#completionBtn');
    var completionPopup = $('#completionPopup');
    function setCompletionOpen(open){
      if(!completionPopup || !completionBtn) return;
      completionPopup.hidden = !open;
      completionBtn.setAttribute('aria-expanded', String(open));
    }
    if(completionBtn && completionPopup){
      completionBtn.addEventListener('click', function(){ setCompletionOpen(completionPopup.hidden); });
      var completionNames = {'分式':['分式','Fraction'], '公式环境':['公式环境','Equation environment'], '文献引用':['文献引用','Citation']};
      $$('.demo-comp-item', demo).forEach(function(item){
        item.addEventListener('click', function(){
          var insert = item.getAttribute('data-insert') || '';
          var rawName = (item.__zhAttrs && item.__zhAttrs['data-name']) || item.getAttribute('data-name') || '命令';
          var pair = completionNames[rawName] || [rawName, rawName];
          setCompletionOpen(false);
          setSavedState('inserted');
          setDemoStatus('已插入 ' + insert + ' · ' + pair[0], 'Inserted ' + insert + ' · ' + pair[1], '');
          showToast(L('已插入 ' + insert + ' · ' + pair[0], 'Inserted ' + insert + ' · ' + pair[1]));
        });
      });
      if(window.innerWidth <= 840) setCompletionOpen(false);
    }

    /* Compile simulation */
    var compileBtn = $('#compileBtn');
    var compileBtnText = $('#compileBtnText');
    var pdfPage = $('#pdfPage');
    var compiling = false;
    function compileDemo(){
      if(compiling || !compileBtn) return;
      compiling = true;
      compileBtn.disabled = true;
      compileBtn.classList.add('is-loading');
      if(compileBtnText) compileBtnText.textContent = L('编译中…', 'Building…');
      setSavedState('compiling');
      setDemoStatus('正在编译 main.tex · XeLaTeX…', 'Compiling main.tex · XeLaTeX…', 'busy');
      var demoProgress = $('#compileProgressBar');
      var demoProgressTrack = $('#compileProgress');
      var demoPct = 0;
      if(demoProgressTrack) demoProgressTrack.classList.add('is-active');
      var demoStages = [
        [18, '解析项目结构 · 1/5', 'Inspecting project · 1/5'],
        [42, 'XeLaTeX 第一遍 · 2/5', 'XeLaTeX pass 1 · 2/5'],
        [68, 'BibTeX 文献处理 · 3/5', 'BibTeX bibliography · 3/5'],
        [88, 'XeLaTeX 终稿排版 · 4/5', 'XeLaTeX final pass · 4/5'],
        [100, '生成 PDF · 5/5', 'Rendering PDF · 5/5']
      ];
      demoStages.forEach(function(stage, idx){
        window.setTimeout(function(){
          if(!compiling) return;
          demoPct = stage[0];
          if(demoProgress) demoProgress.style.width = demoPct + '%';
          setDemoStatus(stage[0] + '% · ' + L(stage[1], stage[2]), stage[0] + '% · ' + L(stage[1], stage[2]), 'busy');
        }, 120 + idx * 150);
      });
      window.setTimeout(function(){
        compiling = false;
        compileBtn.disabled = false;
        compileBtn.classList.remove('is-loading');
        if(demoProgressTrack) demoProgressTrack.classList.remove('is-active');
        if(demoProgress) demoProgress.style.width = '0%';
        if(compileBtnText) compileBtnText.textContent = L('编译 PDF', 'Compile PDF');
        setSavedState('saved');
        setDemoStatus('编译成功 · 0.9 s · PDF 已同步更新', 'Build succeeded · 0.9 s · PDF updated in sync', '');
        if(pdfPage){
          pdfPage.classList.remove('is-compiled');
          void pdfPage.offsetWidth;
          pdfPage.classList.add('is-compiled');
          window.setTimeout(function(){ pdfPage.classList.remove('is-compiled'); }, 900);
        }
        showToast(L('PDF 已同步更新 · main.tex', 'PDF updated in sync · main.tex'));
      }, 900);
    }
    if(compileBtn) compileBtn.addEventListener('click', compileDemo);

    /* Zoom */
    var zoom = 1;
    var zoomLabel = $('#zoomLabel');
    var zoomOut = $('#zoomOut');
    var zoomIn = $('#zoomIn');
    function applyZoom(){
      if(!pdfPage) return;
      pdfPage.style.setProperty('--zoom', zoom.toFixed(2));
      if(zoomLabel) zoomLabel.textContent = Math.round(zoom * 100) + '%';
      if(zoomOut) zoomOut.disabled = zoom <= 0.8;
      if(zoomIn) zoomIn.disabled = zoom >= 1.25;
    }
    if(zoomOut) zoomOut.addEventListener('click', function(){ if(zoom > 0.8){ zoom = Math.max(0.8, Math.round((zoom - 0.1) * 10) / 10); applyZoom(); } });
    if(zoomIn) zoomIn.addEventListener('click', function(){ if(zoom < 1.25){ zoom = Math.min(1.25, Math.round((zoom + 0.1) * 10) / 10); applyZoom(); } });
    applyZoom();

    /* PDF annotations */
    var annotLayer = $('#annotLayer');
    var undoAnnot = $('#undoAnnot');
    var toolButtons = $$('.demo-tool[data-tool]', demo);
    var activeTool = 'highlight';
    var annotations = [];
    var annConfig = {
      highlight: {cls:'annot annot-highlight', w:31, h:5.2, clampX:66, label:['高亮','highlight']},
      underline: {cls:'annot annot-underline', w:27, h:0, clampX:71, label:['下划线','underline']},
      circle: {cls:'annot annot-circle', w:8, h:5.4, clampX:90, label:['圈画','circle']},
      note: {cls:'annot annot-note', w:0, h:0, clampX:92, label:['便签','sticky note']}
    };
    function updateUndoState(){
      if(undoAnnot) undoAnnot.disabled = annotations.length === 0;
    }
    function setTool(tool){
      if(!annConfig[tool]) return;
      activeTool = tool;
      toolButtons.forEach(function(btn){
        var active = btn.getAttribute('data-tool') === tool;
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-pressed', String(active));
      });
    }
    toolButtons.forEach(function(btn){
      btn.addEventListener('click', function(){ setTool(btn.getAttribute('data-tool')); });
    });
    function addAnnotation(xPct, yPct){
      var cfg = annConfig[activeTool];
      if(!cfg || !annotLayer) return;
      var x = Math.min(cfg.clampX, Math.max(4, xPct));
      var y = Math.min(88, Math.max(7, yPct));
      var el = document.createElement('span');
      el.className = cfg.cls;
      el.style.left = x.toFixed(1) + '%';
      el.style.top = y.toFixed(1) + '%';
      if(cfg.w) el.style.width = cfg.w + '%';
      if(cfg.h) el.style.height = cfg.h + '%';
      if(activeTool === 'note') el.textContent = L('注', 'Note');
      annotLayer.appendChild(el);
      annotations.push({el:el, type:activeTool});
      updateUndoState();
      setDemoStatus('已添加' + cfg.label[0] + '标注 · 共 ' + annotations.length + ' 处', 'Added ' + cfg.label[1] + ' annotation · ' + annotations.length + ' total', '');
    }
    if(pdfPage){
      pdfPage.addEventListener('click', function(e){
        var rect = pdfPage.getBoundingClientRect();
        if(!rect.width || !rect.height) return;
        addAnnotation((e.clientX - rect.left) / rect.width * 100, (e.clientY - rect.top) / rect.height * 100);
      });
      pdfPage.addEventListener('keydown', function(e){
        if(e.key === 'Enter' || e.key === ' '){
          e.preventDefault();
          var n = annotations.length;
          addAnnotation(26 + (n * 13) % 38, 34 + (n * 9) % 40);
        }
      });
    }
    if(undoAnnot){
      undoAnnot.addEventListener('click', function(){
        var last = annotations.pop();
        if(!last) return;
        if(last.el && last.el.parentNode) last.el.parentNode.removeChild(last.el);
        updateUndoState();
        setDemoStatus(annotations.length ? '已撤销上一处标注 · 剩余 ' + annotations.length + ' 处' : '已撤销标注 · PDF 暂无标注', annotations.length ? 'Undid last annotation · ' + annotations.length + ' left' : 'Undid annotation · no marks remain', '');
      });
    }
    updateUndoState();

    /* Command palette (demo) */
    var palette = $('#demoPalette');
    var paletteBtn = $('#paletteBtn');
    var paletteInput = $('#paletteInput');
    var paletteList = $('#paletteList');
    var paletteOpen = false;
    var paletteIndex = 0;
    var paletteFiltered = [];
    var paletteCommands = [
      {labelZh:'编译当前工程', labelEn:'Compile current project', hintZh:'Enter', hintEn:'Enter', icon:'ico-play', run: compileDemo},
      {labelZh:'切换至下一套主题', labelEn:'Switch to next theme', hintZh:'主题', hintEn:'Theme', icon:'ico-palette', run: function(){
        var idx = demoThemeOrder.indexOf(currentTheme);
        applyTheme(demoThemeOrder[(idx + 1) % demoThemeOrder.length], true);
      }},
      {labelZh:'规则化全文结构', labelEn:'Format whole document', hintZh:'格式', hintEn:'Format', icon:'ico-wand', run: function(){
        setSavedState('regularized');
        setDemoStatus('已规则化全文结构 · 缩进与成对环境已整理', 'Formatted the whole document · indent and paired environments aligned', '');
        showToast(L('已规则化全文结构（演示）', 'Formatted the whole document (demo)'));
      }},
      {labelZh:'切换 \\ 补全提示', labelEn:'Toggle \\ completion hints', hintZh:'补全', hintEn:'Completion', icon:'ico-braces', run: function(){
        if(!completionPopup) return;
        setCompletionOpen(completionPopup.hidden);
        showToast(completionPopup.hidden ? L('已隐藏补全提示', 'Completion hints hidden') : L('已显示补全提示', 'Completion hints shown'));
      }},
      {labelZh:'保存当前文件', labelEn:'Save current file', hintZh:'Ctrl+S', hintEn:'Ctrl+S', icon:'ico-save', run: function(){
        setSavedState('saved');
        var fileName = demoFiles[activeFile].name;
        setDemoStatus(fileName + ' 已保存', fileName + ' saved', '');
        showToast(L('已保存当前文件（演示）', 'Saved the current file (demo)'));
      }}
    ];
    function renderPalette(){
      if(!paletteList) return;
      var q = (paletteInput ? paletteInput.value : '').trim().toLowerCase();
      paletteFiltered = paletteCommands.filter(function(cmd){
        if(!q) return true;
        return (cmd.labelZh + ' ' + cmd.labelEn + ' ' + cmd.hintZh + ' ' + cmd.hintEn).toLowerCase().indexOf(q) !== -1;
      });
      if(paletteIndex >= paletteFiltered.length) paletteIndex = 0;
      if(!paletteFiltered.length){
        paletteList.innerHTML = '<li class="palette-empty">' + escapeHtml(L('没有匹配的命令，试试“编译”“主题”“保存”', 'No matching command. Try “compile”, “theme”, or “save”.')) + '</li>';
        return;
      }
      paletteList.innerHTML = paletteFiltered.map(function(cmd, i){
        var selected = i === paletteIndex;
        var label = L(cmd.labelZh, cmd.labelEn);
        var hint = L(cmd.hintZh, cmd.hintEn);
        return '<li role="presentation"><button class="palette-item' + (selected ? ' selected' : '') + '" type="button" role="option" aria-selected="' + String(selected) + '" data-index="' + i + '">' +
          '<span class="palette-item-label"><svg class="ico" aria-hidden="true"><use href="#' + (cmd.icon || 'ico-command') + '"/></svg>' + escapeHtml(label) + '</span><kbd>' + escapeHtml(hint) + '</kbd></button></li>';
      }).join('');
    }
    function openPalette(){
      if(!palette) return;
      paletteOpen = true;
      palette.hidden = false;
      if(paletteInput) paletteInput.value = '';
      paletteIndex = 0;
      renderPalette();
      window.setTimeout(function(){ if(paletteOpen && paletteInput) paletteInput.focus(); }, 20);
    }
    function closePalette(focusTrigger){
      if(!palette) return;
      paletteOpen = false;
      palette.hidden = true;
      if(focusTrigger && paletteBtn) paletteBtn.focus();
    }
    function runPaletteIndex(index){
      var cmd = paletteFiltered[index];
      if(!cmd) return;
      closePalette(true);
      cmd.run();
    }
    if(paletteBtn && palette){
      paletteBtn.addEventListener('click', openPalette);
      palette.addEventListener('click', function(e){
        if(e.target === palette) closePalette(true);
      });
    }
    if(paletteInput){
      paletteInput.addEventListener('input', function(){ paletteIndex = 0; renderPalette(); });
      paletteInput.addEventListener('keydown', function(e){
        if(e.key === 'ArrowDown'){
          e.preventDefault();
          if(paletteFiltered.length){ paletteIndex = (paletteIndex + 1) % paletteFiltered.length; renderPalette(); }
        } else if(e.key === 'ArrowUp'){
          e.preventDefault();
          if(paletteFiltered.length){ paletteIndex = (paletteIndex - 1 + paletteFiltered.length) % paletteFiltered.length; renderPalette(); }
        } else if(e.key === 'Enter'){
          e.preventDefault();
          if(paletteFiltered.length) runPaletteIndex(paletteIndex);
        } else if(e.key === 'Escape'){
          e.preventDefault();
          closePalette(true);
        }
      });
    }
    if(paletteList){
      paletteList.addEventListener('click', function(e){
        var btn = e.target.closest ? e.target.closest('.palette-item') : null;
        if(!btn) return;
        var idx = Number(btn.getAttribute('data-index'));
        if(!isNaN(idx)) runPaletteIndex(idx);
      });
    }
    document.addEventListener('keydown', function(e){
      if(e.key === 'Escape' && paletteOpen) closePalette(true);
      if(e.key === 'Escape' && navToggle && navToggle.getAttribute('aria-expanded') === 'true'){
        setNavOpen(false);
        navToggle.focus();
      }
    });
    onLangChange(function(){
      applyTheme(currentTheme, false);
      loadDemoFile(activeFile, true);
      annotations.forEach(function(a){ if(a.type === 'note' && a.el) a.el.textContent = L('注', 'Note'); });
      if(compiling && compileBtnText) compileBtnText.textContent = L('编译中…', 'Building…');
      renderDemoStatus();
      if(paletteOpen) renderPalette();
    });
  }

  /* ---------- Architecture layers ---------- */
  var layerData = {
    entry: {
      kicker:'01 / ENTRY',
      titleZh:'入口层', titleEn:'Entry Layer',
      descZh:'进程从单个入口启动：装配 Qt 应用、主题与中英双语，显示启动画面与首次运行向导，并安装全局异常钩子。命令行 --self-test 复用同一条启动链，完成冻结版的全链路自检。',
      descEn:'The process starts from a single entry: it assembles the Qt app, theme and language packs, shows the splash screen and first-run wizard, and installs global crash hooks. The --self-test command line reuses the same startup chain for a full frozen-build self-check.',
      modules:['main.py','QApplication','主题 / i18n','启动画面','首次向导','异常钩子','--self-test'],
      modulesEn:['main.py','QApplication','Theme / i18n','Splash screen','First-run wizard','Crash hooks','--self-test'],
      noteZh:'启动阶段不联网、不写工程目录，只读取本地 userdata；关闭窗口时不会等待卡住的网络线程。',
      noteEn:'Startup makes no network calls and writes nothing to project folders; it only reads local userdata. Closing the window does not wait for a hung network thread.'
    },
    ui: {
      kicker:'02 / INTERFACE',
      titleZh:'界面层', titleEn:'Interface Layer',
      descZh:'界面层围绕同一份工程状态组织：主窗口装配菜单、工具栏与三栏视图；编辑器负责语法高亮、补全与结构规则化；预览层承载 PDF 阅读与标注；主题与图标库向所有组件提供一致的视觉变量。',
      descEn:'The interface layer works from one project state: the main window assembles menus, the toolbar, and a three-pane view; the editor handles syntax highlighting, completion, and structural formatting; the preview hosts PDF reading and annotation; the theme and icon library give every component consistent visual tokens.',
      modules:['window.py','widgets.py','dialogs.py','sidebar.py','editor.py','preview.py','theme.py','icons.py'],
      modulesEn:['window.py','widgets.py','dialogs.py','sidebar.py','editor.py','preview.py','theme.py','icons.py'],
      noteZh:'六套主题共用语义色板，浅色主题不会反色破坏语法高亮；所有弹窗与菜单均提供中英文文案。',
      noteEn:'All six themes share semantic color tokens; light themes never invert syntax colors. Every dialog and menu has Chinese and English text.'
    },
    domain: {
      kicker:'03 / DOMAIN',
      titleZh:'领域层', titleEn:'Domain Layer',
      descZh:'领域层把 LaTeX 工程、编译流程、PDF 操作与 40 套模板封装成不依赖窗口控件的模块。编译在 BuildWorker 的独立线程中运行 latexmk，错误输出被解析为 12 类诊断信息并回传编辑器定位。',
      descEn:'The domain layer wraps LaTeX projects, the build pipeline, PDF operations, and 40 templates into modules that do not depend on window controls. Builds run latexmk on a dedicated BuildWorker thread; compiler output is parsed into 12 diagnostic types and sent back to the editor for locating errors.',
      modules:['project.py','compiler.py','pdf_ops.py','template_pack_std.py','template_pack_zh.py','templates_extra.py','help_content.py'],
      modulesEn:['project.py','compiler.py','pdf_ops.py','template_pack_std.py','template_pack_zh.py','templates_extra.py','help_content.py'],
      noteZh:'PDF 标注可保存回当前 PDF 或另存 / 扁平化副本；重新编译前会检测未保存与已写入的标注，自动编译遇到标注暂停，避免手写批注被覆盖。',
      noteEn:'PDF annotations can be saved into the current PDF, exported, or flattened. Rebuilds detect both unsaved and already-saved annotations, and auto build pauses while annotations exist so hand-drawn marks are never overwritten.'
    },
    infra: {
      kicker:'04 / SERVICES',
      titleZh:'服务层', titleEn:'Services Layer',
      descZh:'服务层负责本地设置、自适应偏好、版本检查、反馈草稿与路径解析。所有用户数据默认写在便携目录的 userdata/ 中，不写注册表；更新检查与下载都在线程中执行，错误分类后回到主线程显示。',
      descEn:'The services layer handles local settings, adaptive preferences, version checks, feedback drafts, and path resolution. All user data lives in userdata/ inside the portable folder by default, with nothing written to the registry. Update checks and downloads run on background threads and report classified errors back to the main thread.',
      modules:['settings.py','adaptive.py','feedback.py','updater.py','paths.py','branding.py','i18n.py','i18n_en.py'],
      modulesEn:['settings.py','adaptive.py','feedback.py','updater.py','paths.py','branding.py','i18n.py','i18n_en.py'],
      noteZh:'偏好学习默认关闭；关闭或清空后记录即刻移除，偏好备份导出为普通 zip 文件。',
      noteEn:'Preference learning is off by default. Turning it off or clearing it removes records immediately, and backups export as a plain zip file.'
    }
  };
  var layerButtons = $$('.layer-card');
  var layerDetail = $('#layerDetail');
  var currentLayer = 'domain';
  function renderLayer(key){
    var data = layerData[key];
    if(!data || !layerDetail) return;
    currentLayer = key;
    layerButtons.forEach(function(btn){
      var active = btn.getAttribute('data-layer') === key;
      btn.setAttribute('aria-pressed', String(active));
    });
    var en = lang === 'en';
    var mods = en ? data.modulesEn : data.modules;
    layerDetail.innerHTML =
      '<span class="layer-detail-kicker">' + escapeHtml(data.kicker) + '</span>' +
      '<h3>' + escapeHtml(en ? data.titleEn : data.titleZh) + '</h3>' +
      '<p>' + escapeHtml(en ? data.descEn : data.descZh) + '</p>' +
      '<div class="detail-modules">' + mods.map(function(m){ return '<span class="detail-module">' + escapeHtml(m) + '</span>'; }).join('') + '</div>' +
      '<p class="detail-note">' + escapeHtml(en ? data.noteEn : data.noteZh) + '</p>';
  }
  layerButtons.forEach(function(btn){
    btn.addEventListener('click', function(){ renderLayer(btn.getAttribute('data-layer')); });
  });
  renderLayer('domain');
  onLangChange(function(){ renderLayer(currentLayer); });

  /* ---------- GitHub Release dynamic fetch ---------- */
  var REPO = 'Error-Chtholly/ChthollyTex';
  var REPO_URL = 'https://github.com/' + REPO;
  var RELEASES_URL = REPO_URL + '/releases';
  var LATEST_API = 'https://api.github.com/repos/' + REPO + '/releases/latest';
  var FALLBACK_TAG = 'v1.4.3';
  var FALLBACK_LINKS = {
    portable: RELEASES_URL + '/download/v1.4.3/ChthollyTeX-Portable-v1.4.3.zip',
    installer: RELEASES_URL + '/download/v1.4.3/ChthollyTeX-Setup-v1.4.3.exe'
  };

  var releaseCard = $('#releaseCard');
  var releaseTag = $('#releaseTag');
  var releaseMessage = $('#releaseMessage');
  var releaseSkeleton = $('#releaseSkeleton');
  var releaseBody = $('#releaseBody');
  var releaseFallback = $('#releaseFallback');
  var fallbackText = $('#fallbackText');
  var releaseRefresh = $('#releaseRefresh');
  var fallbackRetry = $('#fallbackRetry');
  var releaseName = $('#releaseName');
  var releaseDate = $('#releaseDate');
  var releaseNotes = $('#releaseNotes');
  var releaseNotesToggle = $('#releaseNotesToggle');
  var releaseAssets = $('#releaseAssets');
  var releasePageLink = $('#releasePageLink');
  var downloadPortable = $('#downloadPortable');
  var downloadInstaller = $('#downloadInstaller');
  var portableFile = $('#portableFile');
  var installerFile = $('#installerFile');
  var releaseController = null;

  function safeHttpsUrl(value){
    if(typeof value !== 'string' || !value.trim()) return '';
    try {
      var url = new URL(value, window.location.href);
      return url.protocol === 'https:' ? url.href : '';
    } catch(e){ return ''; }
  }
  var releaseState = {mode:'loading', kind:'', data:null};
  var RELEASE_ERRORS = {
    file: {
      zh: ['本地预览模式', '当前以 file:// 打开页面，浏览器无法直接请求 GitHub API；部署到 GitHub Pages 或通过 HTTP 访问即可自动显示最新 Release。', '下方保留 v1.4.3 默认下载入口；你仍可打开 GitHub Releases 查看全部版本与附件。'],
      en: ['Local preview mode', 'This page was opened via file://, so the browser cannot call the GitHub API directly. Serve it over HTTP or open the GitHub Pages site to load the latest Release automatically.', 'The v1.4.3 download links below remain available; you can still open GitHub Releases for all versions and assets.']
    },
    notfound: {
      zh: ['GitHub 仓库暂未发布', '未找到仓库或 Release（404）。如果项目刚刚创建，请先发布第一个 Release；下方保留 v1.4.3 默认下载入口。', '发布完成后刷新本页即可自动读取最新版本，也可以打开 Releases 页面查看。'],
      en: ['No releases published yet', 'Repository or Release not found (404). If the project was just created, publish the first Release; the default v1.4.3 links remain below.', 'Refresh this page after publishing to load the latest version automatically, or open the Releases page.']
    },
    forbidden: {
      zh: ['GitHub API 暂时受限', 'GitHub 匿名 API 请求触发限流或暂不可用（403），通常稍等片刻即可恢复。', '你可以直接打开 GitHub Releases 页面查看全部版本与附件。'],
      en: ['GitHub API rate limit', 'Anonymous GitHub API requests are rate-limited or temporarily unavailable (403). It usually recovers in a few minutes.', 'You can open the GitHub Releases page directly for all versions and assets.']
    },
    invalid: {
      zh: ['Release 数据异常', 'GitHub 返回的 Release 数据格式不符合预期，请前往 GitHub 页面查看。', '你仍可前往 GitHub Releases 页面查看附件与说明。'],
      en: ['Unexpected Release data', 'The Release payload from GitHub did not match the expected format. Please check the GitHub page directly.', 'You can still open GitHub Releases for assets and notes.']
    },
    timeout: {
      zh: ['GitHub 连接超时', '请求 GitHub API 超过 8 秒未响应，请检查网络后点击右上角刷新重试。', '已下载的安装包不受影响；你也可以直接打开 GitHub Releases 页面查看全部版本。'],
      en: ['GitHub connection timed out', 'The GitHub API did not respond within 8 seconds. Check your network and press refresh at the top right to retry.', 'Any downloaded installer keeps working; you can also open the GitHub Releases page directly.']
    },
    offline: {
      zh: ['GitHub 未连接', '暂时无法连接 GitHub（网络、代理或 DNS 异常）。请检查网络后点击右上角刷新重试。', '已下载的安装包不受影响；你也可以直接打开 GitHub Releases 页面查看全部版本。'],
      en: ['GitHub unreachable', 'Could not reach GitHub (network, proxy, or DNS issue). Check your connection and press refresh at the top right to retry.', 'Any downloaded installer keeps working; you can also open the GitHub Releases page directly.']
    },
    render: {
      zh: ['Release 数据异常', '获取到了 Release 数据，但渲染更新说明时出现异常；请直接前往 GitHub 查看。', '你仍可前往 GitHub Releases 页面查看附件与说明。'],
      en: ['Release data error', 'Release data arrived, but rendering the notes failed. Please check GitHub directly.', 'You can still open the GitHub Releases page for assets and notes.']
    }
  };
  function formatDate(iso){
    if(!iso) return '';
    try {
      var d = new Date(iso);
      if(isNaN(d.getTime())) return '';
      return d.toLocaleDateString(L('zh-CN', 'en-US'), {year:'numeric', month:'long', day:'numeric'});
    } catch(e){ return ''; }
  }
  function formatBytes(bytes){
    var n = Number(bytes);
    if(!isFinite(n) || n <= 0) return '';
    if(n < 1000000) return Math.max(1, Math.round(n / 1000)) + ' KB';
    if(n < 1000000000) return (n / 1000000).toFixed(1) + ' MB';
    return (n / 1000000000).toFixed(2) + ' GB';
  }
  function resetDownloadsToFallback(){
    if(downloadPortable){
      downloadPortable.href = FALLBACK_LINKS.portable;
      downloadPortable.setAttribute('target', '_blank');
      downloadPortable.setAttribute('rel', 'noopener noreferrer');
    }
    if(downloadInstaller){
      downloadInstaller.href = FALLBACK_LINKS.installer;
      downloadInstaller.setAttribute('target', '_blank');
      downloadInstaller.setAttribute('rel', 'noopener noreferrer');
    }
    if(portableFile) portableFile.textContent = 'ChthollyTeX-Portable-v1.4.3.zip';
    if(installerFile) installerFile.textContent = 'ChthollyTeX-Setup-v1.4.3.exe';
  }
  function notesPlaceholder(){
    return L('该 Release 暂无更新说明，可前往 GitHub 查看附件与提交记录。', 'No release notes for this Release. Check GitHub for assets and commit history.');
  }
  function releaseNotesNeedLangNote(text){
    var s = String(text || '');
    var cjk = (s.match(/[\u4e00-\u9fff]/g) || []).length;
    if(lang === 'en') return cjk >= 6;
    var latin = (s.match(/[A-Za-z]/g) || []).length;
    return cjk < 6 && latin > 40;
  }
  function renderReleaseNotes(markdown){
    var lines = String(markdown || '').replace(/\r\n?/g, '\n').split('\n');
    var html = '';
    var inList = false;
    function closeList(){
      if(inList){ html += '</ul>'; inList = false; }
    }
    function inline(text){
      return escapeHtml(text)
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
        .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    }
    lines.forEach(function(raw){
      var line = raw.trim();
      if(!line){ closeList(); return; }
      var heading = line.match(/^#{1,4}\s+(.+)$/);
      if(heading){ closeList(); html += '<h4>' + inline(heading[1]) + '</h4>'; return; }
      if(/^[-*_]{3,}$/.test(line)){ closeList(); html += '<hr>'; return; }
      var quote = line.match(/^>\s?(.*)$/);
      if(quote){ closeList(); html += '<p class="notes-quote">' + inline(quote[1]) + '</p>'; return; }
      var item = line.match(/^[-*+]\s+(.+)$/);
      if(item){
        if(!inList){ html += '<ul>'; inList = true; }
        html += '<li>' + inline(item[1]) + '</li>';
        return;
      }
      closeList();
      html += '<p>' + inline(line) + '</p>';
    });
    closeList();
    return html || '<p class="notes-placeholder">' + escapeHtml(notesPlaceholder()) + '</p>';
  }
  function updateNotesToggle(){
    if(!releaseNotes || !releaseNotesToggle) return;
    var collapsible = releaseNotes.scrollHeight > 172;
    releaseNotes.classList.toggle('is-collapsible', collapsible);
    if(!collapsible){
      releaseNotes.classList.remove('is-expanded');
      releaseNotesToggle.hidden = true;
      releaseNotesToggle.textContent = L('展开全部', 'Show all');
      releaseNotesToggle.setAttribute('aria-expanded', 'false');
      return;
    }
    var expanded = releaseNotes.classList.contains('is-expanded');
    releaseNotesToggle.hidden = false;
    releaseNotesToggle.textContent = expanded ? L('收起更新说明', 'Collapse notes') : L('展开全部', 'Show all');
    releaseNotesToggle.setAttribute('aria-expanded', String(expanded));
  }
  if(releaseNotesToggle){
    releaseNotesToggle.addEventListener('click', function(){
      if(!releaseNotes) return;
      var expanded = releaseNotes.classList.toggle('is-expanded');
      releaseNotesToggle.textContent = expanded ? L('收起更新说明', 'Collapse notes') : L('展开全部', 'Show all');
      releaseNotesToggle.setAttribute('aria-expanded', String(expanded));
    });
  }
  function setReleaseLoading(){
    if(!releaseCard) return;
    releaseState = {mode:'loading', kind:'', data:null};
    releaseCard.setAttribute('data-state', 'loading');
    if(releaseTag) releaseTag.textContent = L('正在检查…', 'Checking…');
    if(releaseMessage) releaseMessage.textContent = L('正在连接 GitHub API 获取仓库的最新发布…', 'Connecting to the GitHub API for the latest release…');
    if(releaseSkeleton) releaseSkeleton.hidden = false;
    if(releaseBody) releaseBody.hidden = true;
    if(releaseFallback) releaseFallback.hidden = true;
    if(releaseRefresh){ releaseRefresh.classList.add('spinning'); releaseRefresh.disabled = true; }
  }
  function renderReleaseError(kind){
    if(!releaseCard) return;
    var key = RELEASE_ERRORS[kind] ? kind : 'offline';
    releaseState = {mode:'error', kind:key, data:null};
    var copy = RELEASE_ERRORS[key];
    var title = L(copy.zh[0], copy.en[0]);
    var message = L(copy.zh[1], copy.en[1]);
    var hint = L(copy.zh[2], copy.en[2]);
    releaseCard.setAttribute('data-state', 'error');
    if(releaseTag) releaseTag.textContent = title;
    if(releaseMessage) releaseMessage.textContent = message;
    if(releaseSkeleton) releaseSkeleton.hidden = true;
    if(releaseBody) releaseBody.hidden = true;
    if(releaseFallback) releaseFallback.hidden = false;
    if(fallbackText) fallbackText.textContent = hint;
    if(releaseRefresh){ releaseRefresh.classList.remove('spinning'); releaseRefresh.disabled = false; }
    if(releaseNotesToggle) releaseNotesToggle.hidden = true;
    resetDownloadsToFallback();
  }
  function pickAsset(assets, primaryRe, extRe){
    for(var i = 0; i < assets.length; i++){
      var name = String(assets[i].name || '');
      if(primaryRe.test(name) && extRe.test(name)) return assets[i];
    }
    return null;
  }
  function applyDownload(link, fileEl, asset, fallbackUrl, fallbackName, pageUrl){
    if(!link) return;
    if(asset){
      link.href = asset.browser_download_url;
      link.setAttribute('target', '_blank');
      link.setAttribute('rel', 'noopener noreferrer');
      if(fileEl) fileEl.textContent = asset.name || fallbackName;
    } else {
      link.href = pageUrl || RELEASES_URL;
      link.setAttribute('target', '_blank');
      link.setAttribute('rel', 'noopener noreferrer');
      if(fileEl) fileEl.textContent = L('前往 Release 页面查看附件', 'See assets on the Release page');
    }
  }
  function renderReleaseSuccess(data){
    var tag = data && typeof data.tag_name === 'string' && data.tag_name.trim() ? data.tag_name.trim() : FALLBACK_TAG;
    var pageUrl = safeHttpsUrl(data && data.html_url) || (RELEASES_URL + '/tag/' + encodeURIComponent(tag));
    if(!releaseCard) return;
    releaseState = {mode:'success', kind:'', data:data};
    releaseCard.setAttribute('data-state', 'success');
    if(releaseTag) releaseTag.textContent = tag;
    if(releaseMessage) releaseMessage.textContent = L('已从 GitHub API 获取最新发布。', 'Latest release loaded from the GitHub API.');
    if(releaseSkeleton) releaseSkeleton.hidden = true;
    if(releaseBody) releaseBody.hidden = false;
    if(releaseFallback) releaseFallback.hidden = true;
    if(releaseRefresh){ releaseRefresh.classList.remove('spinning'); releaseRefresh.disabled = false; }
    if(releasePageLink) releasePageLink.href = pageUrl;
    if(releaseName) releaseName.textContent = (data && data.name && String(data.name).trim()) ? String(data.name).trim() : 'Release ' + tag;
    if(releaseDate){
      var dateText = formatDate(data && data.published_at);
      releaseDate.textContent = dateText ? L('发布于 ' + dateText, 'Published ' + dateText) : '';
    }
    if(releaseNotes){
      var body = data && typeof data.body === 'string' ? data.body.trim() : '';
      releaseNotes.classList.remove('is-expanded');
      var notesHtml = body ? renderReleaseNotes(body) : '<p class="notes-placeholder">' + escapeHtml(notesPlaceholder()) + '</p>';
      if(body && releaseNotesNeedLangNote(body)){
        notesHtml = '<p class="notes-lang-note">' + escapeHtml(L(
          '以下更新说明按 GitHub 发布原文（英文）显示。',
          'Release notes below are shown in the language published on GitHub.'
        )) + '</p>' + notesHtml;
      }
      releaseNotes.innerHTML = notesHtml;
    }
    if(releaseNotesToggle){
      releaseNotesToggle.hidden = true;
      releaseNotesToggle.textContent = L('展开全部', 'Show all');
      releaseNotesToggle.setAttribute('aria-expanded', 'false');
    }
    window.requestAnimationFrame(updateNotesToggle);

    var assets = (data && Array.isArray(data.assets) ? data.assets : []).filter(function(asset){
      return asset && safeHttpsUrl(asset.browser_download_url);
    });
    if(releaseAssets){
      releaseAssets.innerHTML = '';
      if(!assets.length){
        var emptyNote = document.createElement('span');
        emptyNote.className = 'release-meta';
        emptyNote.textContent = L('该 Release 没有公开附件，请前往 GitHub 发布页查看。', 'This Release has no public assets. Check the GitHub release page.');
        releaseAssets.appendChild(emptyNote);
      } else {
        assets.slice(0, 8).forEach(function(asset){
          var link = document.createElement('a');
          link.className = 'release-asset';
          link.href = asset.browser_download_url;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          var nameWrap = document.createElement('span');
          nameWrap.className = 'release-asset-name';
          var b = document.createElement('b');
          b.textContent = asset.name || L('附件', 'Asset');
          var arrow = document.createElement('span');
          arrow.className = 'asset-arrow';
          arrow.setAttribute('aria-hidden', 'true');
          arrow.innerHTML = '<svg class="ico" aria-hidden="true"><use href="#ico-download"/></svg>';
          nameWrap.appendChild(arrow);
          nameWrap.appendChild(b);
          var size = document.createElement('small');
          size.textContent = formatBytes(asset.size) || L('下载', 'Download');
          link.appendChild(nameWrap);
          link.appendChild(size);
          releaseAssets.appendChild(link);
        });
      }
    }
    var portable = pickAsset(assets, /portable/i, /\.zip$/i);
    var installer = pickAsset(assets, /setup|installer/i, /\.exe$/i);
    applyDownload(downloadPortable, portableFile, portable, FALLBACK_LINKS.portable, 'ChthollyTeX-Portable-v1.4.3.zip', pageUrl);
    applyDownload(downloadInstaller, installerFile, installer, FALLBACK_LINKS.installer, 'ChthollyTeX-Setup-v1.4.3.exe', pageUrl);
  }
  function applyReleaseView(){
    if(!releaseCard) return;
    if(releaseState.mode === 'success' && releaseState.data){
      renderReleaseSuccess(releaseState.data);
    } else if(releaseState.mode === 'error'){
      renderReleaseError(releaseState.kind);
    } else {
      if(releaseTag) releaseTag.textContent = L('正在检查…', 'Checking…');
      if(releaseMessage) releaseMessage.textContent = L('正在连接 GitHub API 获取仓库的最新发布…', 'Connecting to the GitHub API for the latest release…');
    }
  }
  function loadRelease(){
    if(!releaseCard) return;
    setReleaseLoading();
    if(location.protocol === 'file:'){
      if(releaseController){ try{ releaseController.abort(); }catch(e){} }
      var localController = {aborted:false};
      releaseController = localController;
      window.setTimeout(function(){
        if(releaseController !== localController) return;
        releaseController = null;
        renderReleaseError('file');
      }, 420);
      return;
    }
    if(releaseController){ try{ releaseController.abort(); }catch(e){} }
    var controller = new AbortController();
    releaseController = controller;
    var timeoutId = window.setTimeout(function(){
      if(releaseController === controller){
        try{ controller.abort(); }catch(e){}
      }
    }, 8000);
    fetch(LATEST_API, {
      method:'GET',
      headers:{'Accept':'application/vnd.github+json'},
      cache:'no-store',
      signal: controller.signal
    }).then(function(response){
      if(!response.ok){
        var httpError = new Error('GitHub API HTTP ' + response.status);
        httpError.status = response.status;
        throw httpError;
      }
      return response.json();
    }).then(function(data){
      if(releaseController !== controller) return;
      window.clearTimeout(timeoutId);
      if(!data || typeof data !== 'object' || typeof data.tag_name !== 'string'){
        var invalid = new Error('Invalid release payload');
        invalid.status = 0;
        throw invalid;
      }
      try {
        renderReleaseSuccess(data);
        releaseController = null;
      } catch(renderError){
        releaseController = null;
        renderReleaseError('render');
      }
    }).catch(function(err){
      if(releaseController !== controller) return;
      window.clearTimeout(timeoutId);
      releaseController = null;
      var status = err && err.status;
      if(status === 404){
        renderReleaseError('notfound');
      } else if(status === 403){
        renderReleaseError('forbidden');
      } else if(status === 0){
        renderReleaseError('invalid');
      } else if(err && err.name === 'AbortError'){
        renderReleaseError('timeout');
      } else {
        renderReleaseError('offline');
      }
    });
  }
  if(releaseRefresh) releaseRefresh.addEventListener('click', loadRelease);
  if(fallbackRetry) fallbackRetry.addEventListener('click', loadRelease);
  window.addEventListener('resize', function(){
    if(releaseCard && releaseCard.getAttribute('data-state') === 'success') updateNotesToggle();
  }, {passive:true});
  onLangChange(function(){ applyReleaseView(); });
  loadRelease();

  /* ---------- Contact & copy ---------- */
  var OFFICIAL_EMAIL = 'chthollytex@163.com';
  var contactForm = $('#contactForm');
  var contactType = $('#contactType');
  var contactName = $('#contactName');
  var contactMessage = $('#contactMessage');
  var contactStatus = $('#contactStatus');
  var copyMailBtn = $('#copyMailBtn');
  var copyEmailBtn = $('#copyEmailBtn');
  var contactTypeEn = {'问题反馈':'Bug report', '功能建议':'Feature request', '安装与更新':'Install and update', '其他':'Other'};
  var lastContactStatus = null;
  var copyEmailTimer = null;

  function renderContactStatus(){
    if(!contactStatus || !lastContactStatus) return;
    contactStatus.textContent = L(lastContactStatus.zh, lastContactStatus.en);
    contactStatus.classList.toggle('is-warn', !!lastContactStatus.warn);
  }
  function setContactStatus(zh, en, warn){
    lastContactStatus = {zh:zh, en:en, warn:!!warn};
    renderContactStatus();
  }
  function buildMail(){
    var typeRaw = contactType && contactType.value ? contactType.value : '问题反馈';
    var typeLabel = L(typeRaw, contactTypeEn[typeRaw] || typeRaw);
    var name = contactName ? contactName.value.trim() : '';
    var message = contactMessage ? contactMessage.value.trim() : '';
    var subject = '[ChthollyTeX][' + typeLabel + '] ' + (name || L('来自项目主页', 'ChthollyTex website'));
    var source = location.protocol === 'file:' ? L('ChthollyTeX 项目主页（本地预览）', 'ChthollyTex website (local preview)') : location.href;
    var meta = L('\n\n---\n软件版本：ChthollyTeX v1.4.3 · Volta · Stable\n来源页面：', '\n\n---\nSoftware: ChthollyTeX v1.4.3 · Volta · Stable\nSource page: ');
    return {subject:subject, body:message + meta + source};
  }
  function fallbackCopy(text){
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      ta.setSelectionRange(0, ta.value.length);
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch(e){ return false; }
  }
  function copyText(text){
    if(navigator.clipboard && window.isSecureContext){
      return navigator.clipboard.writeText(text).then(function(){ return true; }).catch(function(){ return fallbackCopy(text); });
    }
    return Promise.resolve(fallbackCopy(text));
  }
  if(contactForm){
    contactForm.addEventListener('submit', function(e){
      e.preventDefault();
      var message = contactMessage ? contactMessage.value.trim() : '';
      if(message.length < 5){
        setContactStatus('请至少写 5 个字，说明遇到的问题或建议。', 'Please write at least 5 characters about the issue or suggestion.', true);
        if(contactMessage) contactMessage.focus();
        return;
      }
      var mail = buildMail();
      setContactStatus('正在调用系统邮件应用；若没有弹出，请点击「复制邮件内容」后手动发送。', 'Opening your mail app. If nothing opens, click Copy email text and send it manually.', false);
      window.location.href = 'mailto:' + OFFICIAL_EMAIL + '?subject=' + encodeURIComponent(mail.subject) + '&body=' + encodeURIComponent(mail.body);
    });
  }
  if(copyMailBtn){
    copyMailBtn.addEventListener('click', function(){
      var message = contactMessage ? contactMessage.value.trim() : '';
      if(message.length < 5){
        setContactStatus('请先填写反馈内容（至少 5 个字），再复制邮件。', 'Write your feedback first (at least 5 characters), then copy the email.', true);
        if(contactMessage) contactMessage.focus();
        return;
      }
      var mail = buildMail();
      var fullText = L('收件人：', 'To: ') + OFFICIAL_EMAIL + '\n' + L('主题：', 'Subject: ') + mail.subject + '\n\n' + mail.body;
      copyText(fullText).then(function(ok){
        setContactStatus(ok ? '邮件内容已复制，可粘贴到任意邮箱发送。' : '复制未成功，请手动复制内容或直接发邮件至 ' + OFFICIAL_EMAIL + '。', ok ? 'Email text copied. Paste it into any mailbox to send.' : 'Copy failed. Copy the text manually or email ' + OFFICIAL_EMAIL + '.', !ok);
      });
    });
  }
  if(copyEmailBtn){
    copyEmailBtn.addEventListener('click', function(){
      var action = $('.cc-label', copyEmailBtn) || $('.cc-action', copyEmailBtn);
      copyText(OFFICIAL_EMAIL).then(function(ok){
        if(ok){
          showToast(L('邮箱已复制：', 'Email copied: ') + OFFICIAL_EMAIL);
          if(action){
            action.textContent = L('已复制', 'Copied');
            window.clearTimeout(copyEmailTimer);
            copyEmailTimer = window.setTimeout(function(){ action.textContent = L('复制邮箱', 'Copy email'); }, 1800);
          }
        } else {
          showToast(L('复制失败，请手动复制 ', 'Copy failed. Copy manually: ') + OFFICIAL_EMAIL);
        }
      });
    });
  }
  onLangChange(function(){
    renderContactStatus();
    if(copyEmailBtn){
      window.clearTimeout(copyEmailTimer);
      var action = $('.cc-label', copyEmailBtn) || $('.cc-action', copyEmailBtn);
      if(action) action.textContent = L('复制邮箱', 'Copy email');
    }
  });
})();
