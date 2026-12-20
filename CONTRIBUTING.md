# 参与贡献

感谢关注 ChthollyTeX。提交 Issue 或 Pull Request 前，请先阅读以下约定。

## 报告问题

- 使用 GitHub Issues 的问题模板，尽量附上 Windows 版本、ChthollyTeX 版本（例如 `v1.4.3 · Volta · Stable`）、复现步骤与截图。
- 涉及编译失败时，请附上「构建与诊断」中的日志或最小可复现 `.tex` 工程；请勿上传包含隐私内容的论文正文。
- 安全问题请按 [`SECURITY.md`](SECURITY.md) 私下联系，不要公开披露细节。

## 提交修改

1. 从 `main` 创建分支，保持改动聚焦，避免混入格式化无关文件。
2. 不修改正式版本号、版本代号与稳定版标识，除非维护者明确要求发布新版本。
3. 界面文案需同时维护中文原文与 `app/minitex/i18n_en.py` 中的英文翻译；可在本地运行：
   ```powershell
   python -m compileall -q app qa
   python qa\check_updater.py
   python qa\smoke_ui.py
   python qa\check_en_ui.py
   ```
4. 新增或调整 LaTeX 模板时，请使用 `qa\compile_templates.py` 验证离线编译通过。
5. 在 Pull Request 中说明改动目的、验证方式与影响范围；涉及界面变化请附图。

## 代码风格

- Python 3.13，遵循现有模块划分与命名习惯，避免引入不必要的大型依赖。
- 安装器外壳为 C# 5 / .NET Framework 4 语法（`csc.exe` 可直接编译），请勿使用较新语法。
- 文档使用 UTF-8，保持 Markdown 与现有排版风格一致。