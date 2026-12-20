<p align="center">
  <img src="app/assets/logo.png" alt="ChthollyTeX" width="128">
</p>

<h1 align="center">ChthollyTeX</h1>

<p align="center"><strong>v1.4.3 · Volta · Stable</strong><br>轻量化 LaTeX 排版工作台 · 约 1 GB 一体集成精简 TinyTeX · 40 套模板（含 9 套期刊 / 出版社完整模板）</p>

**Scholarly typesetting, beautifully engineered.**

ChthollyTeX 是面向 Windows 的离线 LaTeX 排版工作台。它把编辑器、精简 TinyTeX 编译引擎、可标注 PDF 阅读器与工程管理装进约 1 GB 的绿色目录，不需要另行部署数 GB 的完整 TeX Live，也不依赖网络或环境变量。界面提供六套主题与完整中英文双语，内置 40 套模板，其中 9 套为完整期刊 / 出版社投稿模板。

> 版本代号 **Volta**（转韵）：十四行诗中由铺陈转向顿悟的“转”。**v1.4.3** 聚焦“完整、透明、稳定”：补齐期刊投稿链条，修复反馈中的所有缺陷，并让每一步编译、切换与更新都清晰可见。

---

## v1.4.3 发布亮点

### 1. 9 套完整期刊 / 出版社模板（在线最新 + 离线兜底）

| 模板 ID | 出版社 / 期刊 | 主要类文件与文献样式 | 说明 |
|---|---|---|---|
| `ieee_journal` | IEEE 期刊（`IEEEtran`） | `IEEEtran.cls`、`IEEEtran.bst`、`orcidlink` | 完整必要文件，含 ORCID 支持 |
| `ieee_conference` | IEEE 会议（`IEEEtran`） | `IEEEtran.cls`、会议模式配置 | 双栏会议投稿 |
| `elsevier_elsarticle` | Elsevier `elsarticle` | `elsarticle.cls`、`elsarticle-num.bst` | 单 / 双栏、highlights、graphical abstract |
| `elsevier_cas_dc` | Elsevier `cas-dc` | `cas-dc.cls`、`cas-common.sty`、`cas-model2-names.bst` | 双栏现代模板 |
| `elsevier_cas_sc` | Elsevier `cas-sc` | `cas-sc.cls`、`cas-common.sty`、`cas-model2-names.bst` | 单栏现代模板 |
| `nature_sn` | Nature Portfolio `sn-jnl` | `sn-jnl.cls`、`sn-*.bst` 系列 | Nature 投稿格式 |
| `mdpi` | MDPI | `mdpi.cls`、`mdpi.bst`、`Definitions/` | 官方完整模板包 |
| `frontiers` | Frontiers | Frontiers LaTeX 模板类与文献样式 | 完整投稿结构 |
| `science` | Science | Science 投稿类、`scicite`、`Science.bst` | AAAS 投稿格式 |

- **新建工程直接起稿**：新建工程时选择任一模板，软件将完整模板文件物化到工程目录，开箱可编译；全部 9 套在 `app/assets/publisher_templates/` 中随仓库提供。
- **联网取最新，离线自动回退**：为工程定义期刊模板或新建工程时，联网优先从 CTAN 镜像、MDPI、Frontiers、Springer Nature、Science 镜像等官方 / 镜像源获取最新模板并写入工程；无法联网时使用内置完整模板兜底，不中断工作流。同步结果记录于 `.chtholly/template_sync.json`。
- **已有工程定义与缺失补全**：可为已有工程指定所属期刊 / 出版社；软件检查 `.cls / .bst / .sty` 等必需文件，缺失时按同样的“在线最新 → 离线完整”逻辑自动补全，并保留您的 `main.tex` 与 `references.bib` 不被覆盖。
- **未定义工程不静默修改**：如果用户没有为工程定义期刊，编译错误被识别为缺少期刊必要模板文件时，界面列出缺失清单，**仅在用户确认后**才执行补全；用户拒绝时不会改动工程文件或配置。

### 2. 编译体验：底部状态栏进度条、阶段、耗时与停止

编译在后台线程执行，不阻塞界面；编译期间在**底部状态栏固定区域**实时显示进度条、百分比、已耗时与“停止编译”按钮，当前阶段同步显示在状态栏左侧，**不会撑大或抖动主布局**。中英文界面均正常显示。缺少参考文献样式时，正文 PDF 已生成但参考文献失败会以**警告状态**呈现，并保留正文 PDF。

### 3. 编译诊断根因优先

- 解析 `.blg` 与 `latexmk` 输出，识别缺失的 `.cls / .bst / .sty` 模板文件。
- 不再把 `perl.exe ... latexmk.pl ...` 启动命令行当作第 0 行的错误正文。
- 缺少 `IEEEtran.bst` 时直接提示根因，建议导入 / 补全期刊模板或临时改用内置 `ieeetr.bst`，不再被大量 `Citation ... undefined` 引用警告淹没。
- 正文 PDF 已生成但参考文献失败 → 警告状态，而非笼统“编译失败”。

### 4. 界面、交互与国际化修复

- **工程文件树折叠**：修复左侧 PROJECT 文件树点击箭头无法折叠目录的问题。
- **跨文件 Ctrl+单击跳转**：编辑器支持对引用、标签、`\input` / `\include` 路径、文献路径等按住 `Ctrl` 单击，自动打开目标文件并定位；跨文件引用解析不可靠的问题已修复（覆盖 `.bib` 条目、`\ref` 标签、`\input` 文件等）。
- **面板可拖拽缩放并记忆**：左侧 PROJECT 文件树与 OUTLINE 大纲为上下可拖动的独立分栏（带握柄与最小高度），左侧栏、底部 Build & diagnostics 独立面板、中间编辑/预览区均支持拖动分割条调整尺寸并持久化。
- **PDF 标注覆盖保护**：未保存标注与已写入当前 PDF 的标注都会被跟踪；重新编译时弹出提示，可取消、先另存带标注副本再编译或明确不另存并编译；自动编译检测到标注即暂停并提示，避免覆盖手写批注。
- **最近工程**：支持拖动排序、列表 / 框格卡片布局切换、右键或选中移除记录、打开所在位置、路径复制等操作。
- **单页无滚动首页**：欢迎页重排为留白充足的 4 列 10 行单页双栏布局（34px 按钮、加大间距），整页无滚动条，全部 40 套模板一次性完整显示；分类筛选计数准确（期刊 / 出版社 9、中文写作 16、英文学术 12、演示与海报 2、其他 1），中英文切换无残留中文、无控件截断；最近工程操作按钮完整显示。
- **全英文界面补齐**：修复英文模式下大量中文残留（包括警告状态、修复建议、最近工程菜单、模板同步提示、更新错误提示、日志单复数等），动态英文界面扫描为 0 中文残留。
- **界面裁切修复**：修复偏好设置、关于、新建工程模板网格、期刊模板对话框、All problems 下拉、Third-party Licences 按钮等右侧或文字被截断的问题；全局调整最小尺寸、内边距与弹性布局，中英文自适应。
- **随机十四行诗名句**：内置 41 首莎士比亚十四行诗中英双语名句（覆盖 40 首十四行诗，第 18 首两段），每次人工主动打开主界面随机展示一首（同次启动保持稳定），不干扰打开工程与编辑。
- **更新说明弹窗**：检查更新时读取 GitHub Release `body` 与资产；用户确认更新并重启完成后，弹出更新说明窗口，展示版本号、主要变更、修复问题与注意事项（支持中英文）。拒绝更新的用户不会收到说明弹窗。
- **反馈规则**：只有软件自身缺陷（崩溃、内部错误、UI 缺陷等）才允许进入自动反馈队列；用户文档错误、缺少模板 / 宏包 / 文献样式、工程文件问题、普通 LaTeX 编写错误、外部环境问题等只做本地提示，**绝不自动外发邮件**。

---

## 下载与发布（Releases）

本仓库保存源码、模板、安装器脚本与文档。TinyTeX 离线引擎约 1 GB，加上 Python 依赖和构建产物会超过 GitHub 源码仓库上传与托管限制，因此这些大文件不提交到仓库，统一通过 **GitHub Releases** 提供：

- **发布总览**：[Releases 页面](https://github.com/Error-Chtholly/ChthollyTex/releases) · [最新发布](https://github.com/Error-Chtholly/ChthollyTex/releases/latest) · [v1.4.3 发布页](https://github.com/Error-Chtholly/ChthollyTex/releases/tag/v1.4.3)
- **绿色便携版压缩包** [`ChthollyTeX-Portable-v1.4.3.zip`](https://github.com/Error-Chtholly/ChthollyTex/releases/download/v1.4.3/ChthollyTeX-Portable-v1.4.3.zip)：约 582 MB，解压即用，已内置完整精简 TinyTeX 与 9 套期刊模板；压缩包保持干净状态，**不包含 `userdata`**，首次启动由软件生成个人偏好。
- **exe 安装程序** [`ChthollyTeX-Setup-v1.4.3.exe`](https://github.com/Error-Chtholly/ChthollyTex/releases/download/v1.4.3/ChthollyTeX-Setup-v1.4.3.exe)：约 407 MB，现代安装向导，可自动检测系统中已安装的旧版本目录并原地替换，也允许用户自选安装路径；安装或更新时询问是否保留旧偏好，卸载时也单独询问是否保留 `userdata`，绝不影响论文工程文件。

项目主页位于 [`website/index.html`](website/index.html)，样式与脚本分别位于 [`website/css/style.css`](website/css/style.css) 与 [`website/js/main.js`](website/js/main.js)，支持简体中文 / English 即时切换与移动端适配，可直接在浏览器打开，也可将 `website/` 目录作为 GitHub Pages 发布；页面动态读取最新 Release 并同步下载入口，网络异常或仓库尚未发布 Release 时自动回退到默认下载与提示状态。

安装后的程序目录约 1.1 GB（含 `ChthollyTeX.exe`、`_internal/` 与 `TinyTeX/`）。更新检查读取 `Error-Chtholly/ChthollyTex` 的 GitHub Release：发现更高版本时在标题栏显示「有可用更新」，由用户自行确认是否下载替换；当前为最新版本或无法连接 GitHub 时也会显示对应状态，不会静默无响应。

---

## 功能概览

- **轻量一体**：约 1 GB 集成精简 TinyTeX / TeX Live 2026 内核（含中文 Fandol 字体、BibTeX / Biber 与常用宏包）、Qt 6 / PySide6 界面与 PyMuPDF 渲染，解压或安装后即可离线排版。
- **40 套 LaTeX 模板**：英文学术论文、中文学术论文与学位论文、研究报告、数理推导、Beamer 演示、读书笔记、学术信函、空白文档、电子实验记录本、化学与生物实验报告、算法笔记、数据分析与复现报告、文献综述、试卷习题集、A1 学术海报、英文简历、APA 课程论文、开题报告；ACS、APS、MNRAS、AMS、双栏工科会议、数学建模、电气电子实验、医学研究、法学案例、经济金融分析、软件设计说明书、工程设计计算书；以及 v1.4.3 新增的 IEEE 期刊 / 会议、Elsevier `elsarticle` / `cas-dc` / `cas-sc`、Nature `sn-jnl`、MDPI、Frontiers、Science 九套完整期刊 / 出版社模板。全部模板均经内置 TinyTeX 实际编译验证。
- **PDF 阅读与标注**：文字选择复制、页内搜索、高亮 / 下划线 / 删除线 / 波浪线 / 矩形 / 椭圆 / 直线 / 自由圈画 / 文本框 / 便签，七种颜色与四档粗细，支持撤销重做、保存回原 PDF、另存与扁平化导出；未保存标注会在编译、切换或退出前提醒，已写入当前 PDF 的标注在重新编译前同样会被保护，自动编译遇到标注暂停。
- **编辑器体验**：语法高亮、缩进参考线、`\begin{…}` / `\end{…}` 成对环境高亮、自动换行、自动补全与 LaTeX 命令中文解释、一键规则化全文 / 所选结构、行操作、全工程搜索、跨文件 `Ctrl+单击` 跳转与可搜索帮助中心。
- **工程与编译诊断**：文件夹即工程，自动识别主文档与引擎；支持切换主文档、编译进度条、错误行闪烁定位、12 类常见问题诊断建议、期刊模板检查补全与构建历史。
- **自适应偏好与本地学习**：可选开启，默认关闭。只在本机 `userdata/usage_profile.json` 记录常用 LaTeX 标识语、结构片段、菜单与命令面板动作；输入 `\` 时常用项提前并高亮，常用菜单与命令前加 `★`；可随时关闭、清空或备份 / 恢复偏好 zip。
- **更新检查与反馈**：标题栏常驻三种状态——有可用更新、当前为最新版本、GitHub 断连；只在用户确认后下载官方 Release 安装包并保留 `userdata`。问题反馈可由用户随时手动发起；在反馈对话框中点击「直接发送」即经加密 HTTPS 中继投递官方邮箱，**无需启动本机邮箱**（首次需在官方邮箱点击一次 FormSubmit 激活链接，未激活或断网时给出明确提示并保留本机邮箱、复制与保存兜底）。仅软件缺陷自动进入反馈队列；非软件问题仅在本地提示，不自动发送邮件。

---

## 快速开始（源码运行）

```powershell
# 环境：Windows 10/11 x64，Python 3.13+
python -m pip install -r requirements.txt
python app/main.py
```

- 运行期截图 / 布局审计与回归脚本位于 `qa/`：`check_en_ui.py`、`check_layout.py`、`regress_v143_ui.py`、`check_updater.py`、`compile_templates.py` 等。
- 打包脚本：`spec_v2/ChthollyTeX.spec`（PyInstaller）、`installer/chthollytex.nsi`（NSIS 核心）、`installer/wrapper/ChthollyInstaller.cs`（现代安装向导包装器）、`qa/make_portable.py` 与 `qa/pack_setup.py`。
- 发布前请确认 `app/assets/publisher_templates/` 中 9 套 manifest 及所有必需文件齐全，并运行 `python app/main.py --self-test` 检查版本、模板、期刊模板、十四行诗、诊断、进度与更新说明等集成步骤。

## 目录结构

```
ChthollyTex/
├─ app/
│  ├─ main.py                    应用入口（含 --self-test 集成自检）
│  ├─ minitex/                   编辑器、编译、诊断、模板、更新与反馈模块
│  └─ assets/
│     ├─ publisher_templates/    9 套期刊 / 出版社完整模板与 manifest
│     └─ logo*.png / icons/      品牌资源
├─ installer/                    NSIS 脚本、现代安装向导 C# 源码与资源
├─ qa/                           回归测试与打包辅助脚本
├─ spec_v2/                      PyInstaller 构建配置
├─ website/                      双语官网（静态，可部署 GitHub Pages）
├─ CHANGELOG.md                  版本记录
├─ README.md
└─ LICENSE / THIRD_PARTY_NOTICES.txt
```

## 开源许可与致谢

ChthollyTeX 以开源方式发布，欢迎提交 Issue 与 Pull Request。使用到的第三方字体、Qt / PySide6、PyMuPDF、TinyTeX 等组件及其许可证见 [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt) 与 [`LICENSE`](LICENSE)。

- 问题反馈：[GitHub Issues](https://github.com/Error-Chtholly/ChthollyTex/issues)
- 联系邮箱：chthollytex@163.com
- 项目主页：[website/index.html](website/index.html)

Copyright © 2026 Error Chtholly. All rights reserved.