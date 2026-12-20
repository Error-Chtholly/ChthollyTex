# ChthollyTeX v1.4.3 · Volta · Stable — 发布前多轮质量复查报告

- 版本：v1.4.3 · Volta · Stable（Build 20261220.1）
- 日期：2026-12-20（最终重建）
- 范围：源码、冻结 exe、期刊模板、安装器、便携包、官网、GitHub 源码包与发布文档
- 结论：本轮四类新增修复（期刊模板最新化、底部状态栏进度条、单页无滚动首页、反馈一键直发）以及发布前最终四项修复（已保存 PDF 标注覆盖保护、首页留白防挤压、OUTLINE 上下独立拖动持久化、41 首十四行诗名句）与历史问题全部通过自动化门禁；仅“管理员权限下的真实静默安装”和“用户邮箱点击 FormSubmit 激活链接”为非自动化项，已在文末如实说明。

## 十轮复查记录

| 轮次 | 检查对象 | 方法 / 证据 | 结果 |
|---|---|---|---|
| 1 | 最终源码自测 | `app/main.py --self-test`，输出 `cache/selftest_src.json` | 退出码 0，`ok=true`；`template_count=40`、`publisher_templates=9`、`publisher_missing={}`、`welcome_templates=40`、`progress_events=14`、`build_ok / feedback_ok / poetry_ok / missing_bst_detect_ok / diagnose_ok / lang_switch_en_ok` 等全部为 `true` |
| 2 | 冻结 exe 自测 | 新编 `_out/dist/ChthollyTeX/ChthollyTeX.exe`，清空 `CHTHOLLY_TINYTEX` 使用内置 TinyTeX 运行 `--self-test`；输出 `cache/selftest_frozen_final.json` | 退出码 0，`ok=true`；40 套模板 / 9 套出版商模板 / 进度事件 14 / 构建与导出 / 更新说明 / 英文切换全部通过 |
| 3 | 历史 UI 功能回归 | `qa/regress_v143_ui.py`（已修正 TinyTeX 路径为最终冻结目录）；日志 `cache/regress_ui_latest.log` | 退出码 0，`REGRESS_UI_FAILS=0`；覆盖文件树折叠、最近工程拖拽 / 删除 / 网格与列表、侧栏与日志面板缩放记忆、跨文件 Ctrl+单击（cite / ref / input / bib）、更新说明仅弹一次、旧版本不误弹 |
| 4 | 本轮专项回归 | 新增 `qa/regress_v143_final.py`；日志 `cache/regress_final_latest.log` | 退出码 0，`FINAL_REGRESS_FAILS=0`；见下方“本轮修复专项结果” |
| 5 | 布局防截断审计 | `qa/check_layout.py`：1440×900 / 1100×700 / 960×680，中英文，欢迎页 / 新建 / 设置 / 关于 / 期刊模板 / 更新说明 / 反馈对话框 / 工程工作区；日志 `cache/check_layout_latest.log` | `LAYOUT_FAILS=0`；欢迎页 0 个 `QScrollArea`、无可见滚动条、40 个模板按钮全部落在页面内、无可见控件截断 |
| 6 | 英文界面残留扫描 | `qa/check_en_ui.py`；日志 `cache/check_en_ui_latest.log` | `EN_UI_FAILS=0`；首页、对话框、反馈直发状态与错误提示等动态英文均为 0 中文残留 |
| 7 | 9 套期刊模板真实编译 | `cache/test_publisher_compile.py` 指向最终冻结 TinyTeX 与最终模板资产，逐套 `latexmk -pdf`；日志 `cache/publisher_compile_latest.log` | 9/9 `OK`，均生成非空 PDF：`elsevier_cas_dc` 161,161B、`elsevier_cas_sc` 154,710B、`elsevier_elsarticle` 118,052B、`frontiers` 146,287B、`ieee_conference` 107,437B、`ieee_journal` 119,248B、`mdpi` 114,813B、`nature_sn` 164,443B、`science` 117,875B |
| 8 | 期刊模板在线同步 / 离线回退 | `qa/check_journal_templates.py`；日志 `cache/check_journal_templates_latest.log` | `JOURNAL_QA_FAILS=0`；9/9 在线同步成功且 `changed=0`（本地已是最新），在线归档未覆盖的必需文件由本地完整包补齐（Nature 25+6、MDPI 12+1、Frontiers 19+1、Science 6+1 等，均满足 `verified + supplemental == 管理文件数`）；删除 `README` 与 `orcidlink.sty` 后离线回退 9/9 成功补回，用户 `main.tex` 保持不变 |
| 9 | 最终重新打包与完整性 | PyInstaller clean 重编；`qa/build_wrapper.py`（嵌入 `logo.png / license_zh.rtf / license_en.rtf` 并校验资源清单）；NSIS 重编核心；`pack_setup.py`；`make_portable.py` | wrapper 191,488B（3 项资源齐全）；NSIS core 407,064,172B；Setup 407,255,684B，24B 页脚 `CTPAY143` 且 `core_len=407064172`、`dist_total=1133930389` 精确匹配；Portable 35,541 条目、`testzip()=None`、无 `userdata`、README 与冻结 exe 哈希一致、9 个 manifest |
| 10 | 官网、GitHub 包与发布文档 | `_site_qa/i18n_qa_v143.js`；`ChthollyTex-v1.4.3-GitHub.zip` 逐文件逐字节比对 staging；`SHA256SUMS-v1.4.3.txt` 复核 | 官网双语与交互 QA 53/53；同步更新首页留白、OUTLINE 拖动、标注覆盖保护与 41 首十四行诗说明；GitHub zip 全部文件与 staging 字节一致、`testzip()=None`、无 `__pycache__` / `.pyc` / `.git` / 日志 |
| 11 | 发布前最终四项专项回归 | 新增 `qa/regress_v143_polish.py`；日志 `cache/polish_latest.log` | 退出码 0，`POLISH_FAILS=0`；覆盖已保存标注跨新视图 / 跨工程识别、仅已保存 / 仅未保存 / 混合组合、取消 / 另存副本 / 不另存、自动编译暂停、重建新 PDF 后旧标记失效；4×10 首页 1100×700 中英文无滚动无截断；OUTLINE 真实鼠标拖动 [350,248]→[386,212] 持久化恢复；41 首十四行诗结构与唯一性 |
| 12 | 源码 / 冻结版重编与最终自测 | 全量回归重跑后 PyInstaller clean 重编、`build_wrapper.py`、NSIS 重编、`pack_setup.py`、`make_portable.py`；源码与冻结 exe `--self-test` | `selftest_src.json` 与 `selftest_frozen_final.json` 均 `ok=true`、`ui_shot_ok=true`；wrapper 三项许可资源齐全；源码 / 冻结模板与 40 模板自测通过 |
| 13 | 41 首十四行诗扩容专项复检 | 修改 `poetry.py` 后重跑 polish / layout / en_ui / final / ui / journal / 官网 QA，并重编全部产物 | 41 条全含英文 / 中文 / 来源且唯一，同次启动稳定；全部回归 0 失败；官网 53/53；Setup / Portable / GitHub 包逐项校验通过 |

## 本轮修复专项结果（`regress_v143_final.py`）

- **首页单页无滚动与国际化**：中英文 × 4 种窗口尺寸（1100×700 / 1280×800 / 1440×900 / 1920×1080）均无 `QScrollArea`、无可见滚动条、40 个模板按钮全部可见且在页面边界内；分类计数 5 轮一致：全部 40、期刊/出版社 9、中文写作 16、英文学术 12、演示与海报 2、其他 1；英文筛选按钮与分类菜单无中文残留。
- **最近工程**：8 条记录时网格显示 6 条、列表显示 3 条，“全部”菜单列出 8 条；网格与列表均无重叠卡片 / 行；可见项重排后隐藏项不丢失且合并为完整 8 条；列表模式拖动重排与 Delete 删除均生效。
- **底部状态栏进度条**：不存在旧 `build_banner`；进度组件位于状态栏且不在 workspace 内；显示进度（42%、1.2 s）前后状态栏固定 27px、workspace 与 stack 几何完全一致；所有子控件落在 27px 状态栏内，无截断；隐藏后宽度 / 高度不回归。
- **反馈直发**：本地 HTTP 中继模拟验证 `send_direct` 的 `ok / needs_activation / HTTP 500 / 不可达` 四分支；请求 JSON 含 `_subject / _captcha=false / _template=box / message / kind / software_bug` 与 `Origin / Referer / UA`。反馈对话框成功时禁用按钮并阻止误关闭、完成后清除 pending 并关闭；需激活时保留对话框并同时恢复“直接发送 / 改用本机邮箱 / 暂不发送”，提示中英文正确；失败时保留草稿并展示错误；中英文均无控件截断。
- **期刊模板工作流**：9 套新工程均完整（必需文件含 `orcidlink.sty` 与 starters）；版本与 `verified_at=2026-12-20` 齐全；9/9 在线 / 镜像源配置存在；删除必需文件后可检测并离线补齐、保留用户 `main.tex`；`infer_from_missing_files` 可识别 `IEEEtran.bst`。UI 流程：已有工程定义缺少文件的期刊后自动进入 `define` 同步；重新打开已声明但文件不全的工程自动进入 `open` 同步；文件完整时不触发同步；未定义工程编译缺失时默认拒绝不修改工程，确认后推断 IEEE 并触发补全。

## 发布前最终四项修复专项结果（`regress_v143_polish.py`）

- **PDF 标注覆盖保护（未保存 + 已保存）**：`PdfView` 新增已保存标注计数与 `userdata/pdf_annot_state.json` 持久化（路径、`size:mtime_ns` 签名、数量），并检测 PDF 内已有原生 annotation；已保存标注跨新 `PdfView`、重新打开工程仍被识别；重新编译弹出“取消 / 另存副本并编译 / 不另存并编译”，仅已保存标注时通过 `shutil.copy2` 生成 `_annotated.pdf`，混合场景自动编号 `_annotated_2.pdf` 不覆盖旧副本；自动编译遇到已保存或待保存标注都会暂停并提示；选择不另存并编译可继续；实际生成新 PDF 后签名变化使旧标记自动失效；仅未保存标注的丢弃 / 另存流程保持正常。同时修复编辑中误写 `annotationsChanged.emit(False)` 导致的信号异常。
- **首页留白与防挤压**：欢迎页重排为 4 列 10 行（34px 模板按钮、11px 字号、水平 / 垂直间距 8/7、外边距 30/18/30/12、左右权重 37/63、间距 24），截图确认 1100×700 中英文均无 `QScrollArea`、无可见滚动条、40 个模板按钮全部落在页内、6 条最近工程与引文完整可见；“移除选中 / Remove”等头部按钮高度 34px 且文字 64/64、62/62、42/42、52/52 完整不截断，列表模式同理。
- **OUTLINE 上下独立拖动并持久化**：`sidebar.py` 用垂直 `AcademicSplitter`（handleWidth 7px、不可折叠、tree minHeight 126、outline minHeight 108、初始 stretch 3:2）承载 PROJECT 树与 OUTLINE，OUTLINE 标题带“↕”握柄提示与 tooltip，垂直手柄绘制三颗 grip 圆点；`settings.py` 新增 `sidebar_outline_sizes` 校验与 reset 保留；`window.py` 保存 / 恢复并纳入 `_capture_ui_state()`；隐藏状态下通过 `_pending_outline_sizes` 在展示后应用。测试中真实鼠标拖动 [350,248]→[386,212]，重开工程恢复 [386,212]。
- **十四行诗 41 首扩容**：`poetry.py` 扩至 41 条莎士比亚十四行诗中英对照（覆盖第 1/2/5/8/12/15/17/18/19/23/27/29/30/33/46/53/55/60/62/64/65/71/73/86/87/91/94/97/98/104/106/109/116/128/129/130/138/146/148/150 首，其中第 18 首收录两段），全部含英文、中文与来源，条目唯一，同次启动内随机结果稳定。

## 最终交付校验值

| 文件 | 字节数 | SHA-256 |
|---|---:|---|
| `ChthollyTeX-Setup-v1.4.3.exe` | 407,255,684 | `4d048322b5ec4df1c285f0c57b3bf974b414d92243f37314915c19a9cbc131d1` |
| `ChthollyTeX-Portable-v1.4.3.zip` | 582,590,437 | `8d3fa6049688ce1b39de7c36af05829e716f5379bcca1c2b2f86a356a7ca1dfa` |
| `ChthollyTex-v1.4.3-GitHub.zip` | 见 `SHA256SUMS-v1.4.3.txt` | 见 `SHA256SUMS-v1.4.3.txt` |

内部组成：`_out/wrapper.exe` 191,488B（内嵌 `logo.png` + `license_zh.rtf` + `license_en.rtf` 三项资源并自动校验）；`installer/ChthollyTeX-Setup-core-v1.4.3.exe` 407,064,172B；冻结 dist 合计 1,133,930,389B。Setup 24 字节页脚：`core_len=407064172`、`dist_total=1133930389`、`magic=CTPAY143`。

## 环境限制与如实说明

- **真实管理员安装**：当前终端进程为 Medium Integrity，而现代安装向导与 NSIS 核心均声明 `requireAdministrator`；为避免在用户桌面触发 UAC 交互阻塞自动化，未在当前会话内执行真实的管理员静默安装。安装器已通过 C# 编译、资源清单校验、NSIS 编译、载荷 / 页脚 / 字节级拼接校验与版本属性校验；建议发布后在管理员权限实机或虚拟机做一次安装 / 卸载冒烟确认。
- **反馈直发通道激活**：`feedback.send_direct` 已实现并经本地中继模拟及真实接口探测；当前 FormSubmit 接口返回“needs Activation”，且测试期间已向 `chthollytex@163.com` 发出至少一封 FormSubmit 激活邮件。用户需在官方邮箱点击一次 `Activate Form` 后直发通道才会真正投递；未激活时软件会明确提示，并提供「改用本机邮箱」、复制与保存兜底。未读取用户邮箱，故无法确认激活状态。
- **网站部署**：官网通过本地静态服务与无头浏览器完成 53/53 项审计；未实际推送 GitHub 或部署 GitHub Pages，交付物为可直接发布的完整源码与 GitHub 归档。