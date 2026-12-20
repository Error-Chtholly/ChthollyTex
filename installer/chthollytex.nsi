; ChthollyTeX 1.4.3 Volta - NSIS installer script (Simplified Chinese / English)
; Copyright (c) 2026 Error Chtholly. All rights reserved.
Unicode true
ManifestDPIAware true
SetCompressor /SOLID lzma
SetCompressorDictSize 32
!include "MUI2.nsh"
!include "FileFunc.nsh"
!define APP_NAME "ChthollyTeX"
!define APP_VERSION "1.4.3"
!define APP_CODENAME "Volta"
!define APP_CHANNEL "Stable"
!define APP_PUBLISHER "Error Chtholly"
!define APP_COPYRIGHT "Copyright (c) 2026 Error Chtholly. All rights reserved."
!define UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\ChthollyTeX"
!define APP_REG_KEY "Software\ChthollyTeX"
!define WORK_ROOT "D:\minitexlive\_chtholly_work"
!define SRC_DIR "D:\minitexlive\_chtholly_work\_out\dist\ChthollyTeX"
!define ASSET_DIR "${WORK_ROOT}\installer\assets"
!define ICON_FILE "${WORK_ROOT}\app\assets\logo.ico"
!define LICENSE_FILE "${WORK_ROOT}\installer\license.rtf"
Name "ChthollyTeX 1.4.3"
UninstallCaption "$(STR_UNINSTALL_CAPTION)"
Caption "$(STR_CAPTION)"
BrandingText "ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL}"
OutFile "${WORK_ROOT}\installer\ChthollyTeX-Setup-core-v1.4.3.exe"
InstallDir "$PROGRAMFILES64\ChthollyTeX"
InstallDirRegKey HKLM "${APP_REG_KEY}" "InstallDir"
RequestExecutionLevel admin
ShowInstDetails hide
ShowUninstDetails hide
VIProductVersion "1.4.3.0"
VIAddVersionKey /LANG=2052 "ProductName" "ChthollyTeX"
VIAddVersionKey /LANG=2052 "FileDescription" "ChthollyTeX 1.4.3 Volta Stable 安装程序"
VIAddVersionKey /LANG=2052 "FileVersion" "1.4.3.0"
VIAddVersionKey /LANG=2052 "ProductVersion" "1.4.3"
VIAddVersionKey /LANG=2052 "CompanyName" "Error Chtholly"
VIAddVersionKey /LANG=2052 "LegalCopyright" "Copyright (c) 2026 Error Chtholly. All rights reserved."
VIAddVersionKey /LANG=2052 "OriginalFilename" "ChthollyTeX-Setup-v1.4.3.exe"
VIAddVersionKey /LANG=1033 "ProductName" "ChthollyTeX"
VIAddVersionKey /LANG=1033 "FileDescription" "ChthollyTeX 1.4.3 Volta Stable Setup"
VIAddVersionKey /LANG=1033 "FileVersion" "1.4.3.0"
VIAddVersionKey /LANG=1033 "ProductVersion" "1.4.3"
VIAddVersionKey /LANG=1033 "CompanyName" "Error Chtholly"
VIAddVersionKey /LANG=1033 "LegalCopyright" "Copyright (c) 2026 Error Chtholly. All rights reserved."
VIAddVersionKey /LANG=1033 "OriginalFilename" "ChthollyTeX-Setup-v1.4.3.exe"
!define MUI_ABORTWARNING
!define MUI_ICON "${ICON_FILE}"
!define MUI_UNICON "${ICON_FILE}"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_BITMAP "${ASSET_DIR}\wizard_header.bmp"
!define MUI_HEADERIMAGE_RIGHT
!define MUI_WELCOMEFINISHPAGE_BITMAP "${ASSET_DIR}\wizard_sidebar.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "${ASSET_DIR}\wizard_sidebar.bmp"
!define MUI_COMPONENTSPAGE_SMALLDESC
!define MUI_INSTFILESPAGE_PROGRESSBAR colored
!define MUI_FINISHPAGE_NOREBOOTSUPPORT
!define MUI_UNFINISHPAGE_NOAUTOCLOSE
!define MUI_WELCOMEPAGE_TITLE "$(STR_WELCOME_TITLE)"
!define MUI_WELCOMEPAGE_TEXT "$(STR_WELCOME_TEXT)"
!define MUI_LICENSEPAGE_TEXT_TOP "$(STR_LICENSE_TOP)"
!define MUI_LICENSEPAGE_TEXT_BOTTOM "$(STR_LICENSE_BOTTOM)"
!define MUI_COMPONENTSPAGE_TEXT_TOP "$(STR_COMPONENTS_TOP)"
!define MUI_COMPONENTSPAGE_TEXT_DESCRIPTION_TITLE "$(STR_COMPONENTS_DESC_TITLE)"
!define MUI_COMPONENTSPAGE_TEXT_DESCRIPTION_INFO "$(STR_COMPONENTS_DESC_INFO)"
!define MUI_DIRECTORYPAGE_TEXT_TOP "$(STR_DIRECTORY_TOP)"
!define MUI_DIRECTORYPAGE_TEXT_DESTINATION "$(STR_DIRECTORY_DESTINATION)"
!define MUI_STARTMENUPAGE_DEFAULTFOLDER "ChthollyTeX"
!define MUI_STARTMENUPAGE_REGISTRY_ROOT "HKLM"
!define MUI_STARTMENUPAGE_REGISTRY_KEY "${APP_REG_KEY}"
!define MUI_STARTMENUPAGE_REGISTRY_VALUENAME "StartMenuFolder"
!define MUI_STARTMENUPAGE_TEXT_TOP "$(STR_STARTMENU_TOP)"
!define MUI_FINISHPAGE_TITLE "$(STR_FINISH_TITLE)"
!define MUI_FINISHPAGE_TEXT "$(STR_FINISH_TEXT)"
!define MUI_FINISHPAGE_RUN "$INSTDIR\ChthollyTeX.exe"
!define MUI_FINISHPAGE_RUN_TEXT "$(STR_FINISH_RUN)"
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\README.md"
!define MUI_FINISHPAGE_SHOWREADME_TEXT "$(STR_FINISH_README)"
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED
Var StartMenuFolder
Var DeleteUserDataFlag
Var KeepUserPrefs
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "${LICENSE_FILE}"
!insertmacro MUI_PAGE_COMPONENTS
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE ask_keep_prefs
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_STARTMENU "Application" $StartMenuFolder
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!define MUI_WELCOMEPAGE_TITLE "$(STR_UN_WELCOME_TITLE)"
!define MUI_WELCOMEPAGE_TEXT "$(STR_UN_WELCOME_TEXT)"
!define MUI_UNCONFIRMPAGE_TEXT_TOP "$(STR_UN_CONFIRM_TOP)"
!define MUI_UNCONFIRMPAGE_TEXT_LOCATION "$(STR_UN_CONFIRM_LOCATION)"
!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "English"
;----------------------------------------------------------------------------
; Localized UI strings
;----------------------------------------------------------------------------
LangString STR_CAPTION ${LANG_SIMPCHINESE} "安装 ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL}"
LangString STR_CAPTION ${LANG_ENGLISH} "Install ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL}"
LangString STR_UNINSTALL_CAPTION ${LANG_SIMPCHINESE} "卸载 ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL}"
LangString STR_UNINSTALL_CAPTION ${LANG_ENGLISH} "Uninstall ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL}"

LangString STR_WELCOME_TITLE ${LANG_SIMPCHINESE} "欢迎安装 ChthollyTeX 1.4.3 Volta"
LangString STR_WELCOME_TITLE ${LANG_ENGLISH} "Welcome to ChthollyTeX 1.4.3 Volta"
LangString STR_WELCOME_TEXT ${LANG_SIMPCHINESE} "欢迎使用 ChthollyTeX 1.4.3 Volta 稳定版。$\r$\n$\r$\n• 轻量一体：约 1 GB 集成精简 TinyTeX 离线排版引擎$\r$\n$\r$\n• 40 套模板（含 9 套期刊模板）· 在线优先补全与结构规则化$\r$\n$\r$\n• 可阅读、搜索、圈画标注的 PDF 工作区$\r$\n$\r$\n点击「下一步」继续；偏好设置存于 userdata。"
LangString STR_WELCOME_TEXT ${LANG_ENGLISH} "Welcome to ChthollyTeX 1.4.3 Volta Stable.$\r$\n$\r$\n• All-in-one: a slim TinyTeX offline typesetting engine in about 1 GB$\r$\n$\r$\n• 40 templates incl. 9 journal suites · online-first completion & formatting$\r$\n$\r$\n• A PDF workspace for reading, searching and freehand annotation$\r$\n$\r$\nClick Next to continue. Preferences are stored in userdata."

LangString STR_LICENSE_TOP ${LANG_SIMPCHINESE} "请阅读完整许可协议；滚动到底部后继续。"
LangString STR_LICENSE_TOP ${LANG_ENGLISH} "Read the full license agreement; scroll to the end to continue."
LangString STR_LICENSE_BOTTOM ${LANG_SIMPCHINESE} "同意许可条款后，点击「下一步」继续安装。"
LangString STR_LICENSE_BOTTOM ${LANG_ENGLISH} "Accept the license terms, then click Next to continue setup."

LangString STR_COMPONENTS_TOP ${LANG_SIMPCHINESE} "选择要安装的功能组件，然后单击「下一步」。"
LangString STR_COMPONENTS_TOP ${LANG_ENGLISH} "Choose the components to install, then click Next."
LangString STR_COMPONENTS_DESC_TITLE ${LANG_SIMPCHINESE} "说明"
LangString STR_COMPONENTS_DESC_TITLE ${LANG_ENGLISH} "Details"
LangString STR_COMPONENTS_DESC_INFO ${LANG_SIMPCHINESE} "选择组件以查看说明。"
LangString STR_COMPONENTS_DESC_INFO ${LANG_ENGLISH} "Select a component to see its details."

LangString STR_DIRECTORY_TOP ${LANG_SIMPCHINESE} "选择安装位置；精简引擎与 40 套模板约需 1 GB 磁盘空间。"
LangString STR_DIRECTORY_TOP ${LANG_ENGLISH} "Choose the install location. The slim engine and 40 templates (incl. 9 journal suites) need about 1 GB."
LangString STR_DIRECTORY_DESTINATION ${LANG_SIMPCHINESE} "安装到："
LangString STR_DIRECTORY_DESTINATION ${LANG_ENGLISH} "Install to:"
LangString STR_STARTMENU_TOP ${LANG_SIMPCHINESE} "选择开始菜单文件夹名称；卸载时会自动清理快捷方式。"
LangString STR_STARTMENU_TOP ${LANG_ENGLISH} "Choose a Start menu folder name. Shortcuts are removed automatically on uninstall."

LangString STR_FINISH_TITLE ${LANG_SIMPCHINESE} "ChthollyTeX 1.4.3 Volta 安装完成"
LangString STR_FINISH_TITLE ${LANG_ENGLISH} "ChthollyTeX 1.4.3 Volta is installed"
LangString STR_FINISH_TEXT ${LANG_SIMPCHINESE} "ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL} 安装完成。$\r$\n$\r$\n偏好保存在 userdata，卸载时可选择保留。"
LangString STR_FINISH_TEXT ${LANG_ENGLISH} "ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL} is installed.$\r$\n$\r$\nPreferences are stored in userdata and can be kept on uninstall."
LangString STR_FINISH_RUN ${LANG_SIMPCHINESE} "立即启动 ChthollyTeX"
LangString STR_FINISH_RUN ${LANG_ENGLISH} "Launch ChthollyTeX now"
LangString STR_FINISH_README ${LANG_SIMPCHINESE} "查看使用说明（README.md）"
LangString STR_FINISH_README ${LANG_ENGLISH} "View the user guide (README.md)"

LangString STR_UN_WELCOME_TITLE ${LANG_SIMPCHINESE} "卸载 ChthollyTeX 1.4.3 Volta"
LangString STR_UN_WELCOME_TITLE ${LANG_ENGLISH} "Uninstall ChthollyTeX 1.4.3 Volta"
LangString STR_UN_WELCOME_TEXT ${LANG_SIMPCHINESE} "即将卸载 ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL}。$\r$\n$\r$\n点击「下一步」继续，或点击「取消」退出。"
LangString STR_UN_WELCOME_TEXT ${LANG_ENGLISH} "ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL} will be uninstalled.$\r$\n$\r$\nClick Next to continue, or Cancel to exit."
LangString STR_UN_CONFIRM_TOP ${LANG_SIMPCHINESE} "即将卸载 ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL}。$\r$\n$\r$\n仅移除程序与 TinyTeX，论文工程保留。"
LangString STR_UN_CONFIRM_TOP ${LANG_ENGLISH} "ChthollyTeX 1.4.3 · Volta · ${APP_CHANNEL} will be uninstalled.$\r$\n$\r$\nOnly the application and TinyTeX are removed; paper projects are kept."
LangString STR_UN_CONFIRM_LOCATION ${LANG_SIMPCHINESE} "卸载位置："
LangString STR_UN_CONFIRM_LOCATION ${LANG_ENGLISH} "Uninstall from:"

LangString STR_MSG_RUNNING_INSTALL ${LANG_SIMPCHINESE} "检测到 ChthollyTeX 正在运行。$\r$\n$\r$\n安装程序需要先关闭它才能安全更新程序文件。是否立即关闭并继续安装？"
LangString STR_MSG_RUNNING_INSTALL ${LANG_ENGLISH} "ChthollyTeX is currently running.$\r$\n$\r$\nSetup must close it before updating program files. Close it now and continue?"
LangString STR_MSG_KEEP_PREFS ${LANG_SIMPCHINESE} "检测到该目录已有 ChthollyTeX 偏好配置（userdata）。$\r$\n$\r$\n是否在安装或更新后保留偏好设置与学习记录？$\r$\n$\r$\n选择「是」：保留（推荐，更新不会丢失配置）$\r$\n选择「否」：清理旧 userdata 后重新开始"
LangString STR_MSG_KEEP_PREFS ${LANG_ENGLISH} "Existing ChthollyTeX preferences (userdata) were found in this folder.$\r$\n$\r$\nKeep preferences and learning records after installing or updating?$\r$\n$\r$\nYes: keep them (recommended; updates will not reset your setup)$\r$\nNo: clear old userdata and start fresh"
LangString STR_MSG_RUNNING_UNINSTALL ${LANG_SIMPCHINESE} "检测到 ChthollyTeX 正在运行。$\r$\n$\r$\n卸载前需要先关闭它。是否立即关闭并继续卸载？"
LangString STR_MSG_RUNNING_UNINSTALL ${LANG_ENGLISH} "ChthollyTeX is currently running.$\r$\n$\r$\nIt must be closed before uninstalling. Close it now and continue?"
LangString STR_MSG_UNINSTALL_DATA ${LANG_SIMPCHINESE} "是否同时删除您的个人偏好设置、构建日志与错误日志（程序目录下的 userdata 文件夹）？$\r$\n$\r$\n选择「是」将删除 userdata（不会影响您的论文工程文件）；$\r$\n选择「否」将保留 userdata，方便日后重新安装时沿用配置。"
LangString STR_MSG_UNINSTALL_DATA ${LANG_ENGLISH} "Also delete your preferences, build logs and error logs (the userdata folder in the app directory)?$\r$\n$\r$\nYes: delete userdata (your paper projects are not affected).$\r$\nNo: keep userdata so it can be reused if you reinstall later."

LangString STR_SEC_MAIN ${LANG_SIMPCHINESE} "ChthollyTeX 主程序与离线排版引擎（必需）"
LangString STR_SEC_MAIN ${LANG_ENGLISH} "ChthollyTeX application and offline typesetting engine (required)"
LangString STR_SEC_DESKTOP ${LANG_SIMPCHINESE} "桌面快捷方式"
LangString STR_SEC_DESKTOP ${LANG_ENGLISH} "Desktop shortcut"
LangString STR_SEC_STARTMENU ${LANG_SIMPCHINESE} "开始菜单快捷方式"
LangString STR_SEC_STARTMENU ${LANG_ENGLISH} "Start menu shortcuts"
LangString STR_SEC_ASSOC ${LANG_SIMPCHINESE} "关联 .tex 文件（默认用 ChthollyTeX 打开）"
LangString STR_SEC_ASSOC ${LANG_ENGLISH} "Associate .tex files (open with ChthollyTeX by default)"
LangString STR_SEC_CONTEXT ${LANG_SIMPCHINESE} "文件夹右键菜单：用 ChthollyTeX 打开"
LangString STR_SEC_CONTEXT ${LANG_ENGLISH} "Folder context menu: Open with ChthollyTeX"
LangString STR_UN_SECTION ${LANG_SIMPCHINESE} "卸载"
LangString STR_UN_SECTION ${LANG_ENGLISH} "Uninstall"

LangString STR_SEC_MAIN_DESC ${LANG_SIMPCHINESE} "编辑器、TinyTeX 离线引擎、宏包字体、主题与模板（必需）"
LangString STR_SEC_MAIN_DESC ${LANG_ENGLISH} "Editor, TinyTeX offline engine, packages, fonts, themes and templates (required)"
LangString STR_SEC_DESKTOP_DESC ${LANG_SIMPCHINESE} "创建桌面快捷方式"
LangString STR_SEC_DESKTOP_DESC ${LANG_ENGLISH} "Create a desktop shortcut"
LangString STR_SEC_STARTMENU_DESC ${LANG_SIMPCHINESE} "创建开始菜单快捷方式、使用说明与卸载入口"
LangString STR_SEC_STARTMENU_DESC ${LANG_ENGLISH} "Create Start menu shortcuts, user guide and uninstall entry"
LangString STR_SEC_ASSOC_DESC ${LANG_SIMPCHINESE} "关联 .tex 文件，卸载时恢复原默认程序"
LangString STR_SEC_ASSOC_DESC ${LANG_ENGLISH} "Associate .tex files and restore the previous default on uninstall"
LangString STR_SEC_CONTEXT_DESC ${LANG_SIMPCHINESE} "文件夹右键菜单添加「用 ChthollyTeX 打开」"
LangString STR_SEC_CONTEXT_DESC ${LANG_ENGLISH} "Add 'Open with ChthollyTeX' to the folder context menu"

LangString STR_DETAIL_DEPLOY ${LANG_SIMPCHINESE} "正在部署 ChthollyTeX 编辑器、Qt 运行时与 TinyTeX 离线引擎..."
LangString STR_DETAIL_DEPLOY ${LANG_ENGLISH} "Deploying ChthollyTeX editor, Qt runtime and TinyTeX offline engine..."
LangString STR_DETAIL_UNINST ${LANG_SIMPCHINESE} "正在写入卸载程序与注册表信息..."
LangString STR_DETAIL_UNINST ${LANG_ENGLISH} "Writing uninstaller and registry entries..."
LangString STR_DETAIL_DESKTOP ${LANG_SIMPCHINESE} "正在创建桌面快捷方式..."
LangString STR_DETAIL_DESKTOP ${LANG_ENGLISH} "Creating desktop shortcut..."
LangString STR_DETAIL_STARTMENU ${LANG_SIMPCHINESE} "正在创建开始菜单快捷方式..."
LangString STR_DETAIL_STARTMENU ${LANG_ENGLISH} "Creating Start menu shortcuts..."
LangString STR_DETAIL_ASSOC ${LANG_SIMPCHINESE} "正在注册 .tex 文件关联..."
LangString STR_DETAIL_ASSOC ${LANG_ENGLISH} "Registering .tex file association..."
LangString STR_DETAIL_CONTEXT ${LANG_SIMPCHINESE} "正在注册文件夹右键菜单..."
LangString STR_DETAIL_CONTEXT ${LANG_ENGLISH} "Registering folder context menu..."
LangString STR_DETAIL_UN_SHORTCUT ${LANG_SIMPCHINESE} "正在移除快捷方式..."
LangString STR_DETAIL_UN_SHORTCUT ${LANG_ENGLISH} "Removing shortcuts..."
LangString STR_DETAIL_UN_RESTORE ${LANG_SIMPCHINESE} "正在恢复文件关联并清理注册表..."
LangString STR_DETAIL_UN_RESTORE ${LANG_ENGLISH} "Restoring file associations and cleaning the registry..."
LangString STR_DETAIL_UN_FILES ${LANG_SIMPCHINESE} "正在移除程序文件与 TinyTeX 排版引擎..."
LangString STR_DETAIL_UN_FILES ${LANG_ENGLISH} "Removing program files and the TinyTeX typesetting engine..."
LangString STR_DETAIL_UN_PREFS ${LANG_SIMPCHINESE} "正在按选择删除个人偏好与日志（userdata）..."
LangString STR_DETAIL_UN_PREFS ${LANG_ENGLISH} "Deleting preferences and logs (userdata) as selected..."
LangString STR_DETAIL_UN_DONE ${LANG_SIMPCHINESE} "卸载完成。"
LangString STR_DETAIL_UN_DONE ${LANG_ENGLISH} "Uninstall complete."

LangString STR_UNINSTALL_COMMENTS ${LANG_SIMPCHINESE} "便携式 LaTeX 编辑器与编译器 · 内置 TinyTeX 离线引擎 · Copyright (c) 2026 Error Chtholly"
LangString STR_UNINSTALL_COMMENTS ${LANG_ENGLISH} "Portable LaTeX editor and compiler · Bundled TinyTeX offline engine · Copyright (c) 2026 Error Chtholly"
LangString STR_SHORTCUT_DESC ${LANG_SIMPCHINESE} "ChthollyTeX 1.4.3 Volta Stable — 便携 LaTeX 编辑器与编译器"
LangString STR_SHORTCUT_DESC ${LANG_ENGLISH} "ChthollyTeX 1.4.3 Volta Stable — Portable LaTeX editor and compiler"
LangString STR_README_SHORTCUT ${LANG_SIMPCHINESE} "使用说明.lnk"
LangString STR_README_SHORTCUT ${LANG_ENGLISH} "User Guide.lnk"
LangString STR_README_DESC ${LANG_SIMPCHINESE} "ChthollyTeX 使用说明"
LangString STR_README_DESC ${LANG_ENGLISH} "ChthollyTeX User Guide"
LangString STR_UNINSTALL_SHORTCUT ${LANG_SIMPCHINESE} "卸载 ChthollyTeX.lnk"
LangString STR_UNINSTALL_SHORTCUT ${LANG_ENGLISH} "Uninstall ChthollyTeX.lnk"
LangString STR_UNINSTALL_DESC ${LANG_SIMPCHINESE} "卸载 ChthollyTeX 1.4.3 Volta"
LangString STR_UNINSTALL_DESC ${LANG_ENGLISH} "Uninstall ChthollyTeX 1.4.3 Volta"
LangString STR_TEX_FRIENDLY ${LANG_SIMPCHINESE} "LaTeX 文档"
LangString STR_TEX_FRIENDLY ${LANG_ENGLISH} "LaTeX Document"
LangString STR_CONTEXT_MENU ${LANG_SIMPCHINESE} "用 ChthollyTeX 打开"
LangString STR_CONTEXT_MENU ${LANG_ENGLISH} "Open with ChthollyTeX"

;----------------------------------------------------------------------------
; Installer init: language selection, close running app, reuse previous install location
;----------------------------------------------------------------------------
Function .onInit
  ; UI language: CHTHOLLY_SETUP_LANG (en/zh) -> registry Language -> system UI language
  ReadEnvStr $R3 "CHTHOLLY_SETUP_LANG"
  StrCpy $R4 $R3 2
  StrCmp $R4 "en" init_lang_en
  StrCmp $R4 "zh" init_lang_zh
  ReadRegStr $R3 HKLM "${APP_REG_KEY}" "Language"
  StrCpy $R4 $R3 2
  StrCmp $R4 "en" init_lang_en
  StrCmp $R4 "zh" init_lang_zh
  System::Call 'kernel32::GetUserDefaultUILanguage() i () .r2'
  IntOp $2 $2 & 0x3FF
  StrCmp $2 "4" init_lang_zh init_lang_en
init_lang_en:
  StrCpy $LANGUAGE 1033
  Goto init_lang_done
init_lang_zh:
  StrCpy $LANGUAGE 2052
init_lang_done:

  SetShellVarContext all
  SetRegView 64
  StrCpy $StartMenuFolder "ChthollyTeX"
  ReadEnvStr $R0 "CHTHOLLY_STARTMENU"
  StrCmp $R0 "" init_menu_name_ready
  StrCpy $StartMenuFolder $R0
init_menu_name_ready:

  ; The modern setup wrapper passes /D= explicitly and sets this marker so the
  ; legacy registry auto-detect never overrides the folder chosen in its UI.
  ReadEnvStr $R2 "CHTHOLLY_SETUP_FROM_WRAPPER"
  StrCmp $R2 "1" init_dir_decided

  ; /D=path is consumed by NSIS before .onInit and removed from $CMDLINE.
  ; If $INSTDIR still equals the built-in default, try to locate a previously
  ; installed copy (64-bit, 32-bit, machine or user scope) and reuse its folder.
  StrCmp $INSTDIR "$PROGRAMFILES64\ChthollyTeX" 0 init_dir_decided
  ReadRegStr $R1 HKLM "${UNINST_KEY}" "InstallLocation"
  StrCmp $R1 "" 0 init_check_prev
  ReadRegStr $R1 HKLM "${APP_REG_KEY}" "InstallDir"
  StrCmp $R1 "" 0 init_check_prev
  ReadRegStr $R1 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ChthollyTeX" "InstallLocation"
  StrCmp $R1 "" 0 init_check_prev
  ReadRegStr $R1 HKCU "${APP_REG_KEY}" "InstallDir"
  StrCmp $R1 "" 0 init_check_prev
  SetRegView 32
  ReadRegStr $R1 HKLM "${UNINST_KEY}" "InstallLocation"
  StrCmp $R1 "" 0 init_check_prev32
  ReadRegStr $R1 HKLM "${APP_REG_KEY}" "InstallDir"
  StrCmp $R1 "" 0 init_check_prev32
  ReadRegStr $R1 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ChthollyTeX" "InstallLocation"
  StrCmp $R1 "" 0 init_check_prev32
  ReadRegStr $R1 HKCU "${APP_REG_KEY}" "InstallDir"
init_check_prev32:
  SetRegView 64
init_check_prev:
  StrCmp $R1 "" init_dir_decided
  IfFileExists "$R1\ChthollyTeX.exe" 0 init_dir_decided
  StrCpy $INSTDIR $R1
init_dir_decided:

  nsExec::ExecToStack 'cmd /c tasklist /FI "IMAGENAME eq ChthollyTeX.exe" /NH | find /I "ChthollyTeX.exe" >nul'
  Pop $0
  Pop $1
  StrCmp $0 "0" 0 init_done
    IfSilent init_kill
    MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION "$(STR_MSG_RUNNING_INSTALL)" IDOK init_kill IDCANCEL init_abort
init_kill:
    nsExec::ExecToStack 'cmd /c taskkill /IM ChthollyTeX.exe /F /T >nul 2>&1'
    Pop $0
    Pop $1
    Sleep 900
    Goto init_done
init_abort:
    Abort
init_done:
FunctionEnd
;----------------------------------------------------------------------------
; Update/reinstall: ask whether to preserve existing preferences
;----------------------------------------------------------------------------
Function ask_keep_prefs
  StrCpy $KeepUserPrefs "keep"
  IfSilent ask_prefs_done
  IfFileExists "$INSTDIR\userdata\settings.json" 0 ask_prefs_done
  MessageBox MB_YESNO|MB_ICONQUESTION "$(STR_MSG_KEEP_PREFS)" IDYES ask_prefs_done IDNO ask_prefs_clear
ask_prefs_clear:
  StrCpy $KeepUserPrefs "clear"
ask_prefs_done:
FunctionEnd
;----------------------------------------------------------------------------
; Main program and engine (required)
;----------------------------------------------------------------------------
Section "$(STR_SEC_MAIN)" SEC_MAIN
  SectionIn RO
  SetShellVarContext all
  SetRegView 64
  SetOutPath "$INSTDIR"
  SetOverwrite on
  SetDetailsPrint both
  DetailPrint "$(STR_DETAIL_DEPLOY)"
  File /r "${SRC_DIR}\*.*"
  StrCmp $KeepUserPrefs "clear" 0 sec_keep_userdata_done
    RMDir /r "$INSTDIR\userdata"
  sec_keep_userdata_done:
  DetailPrint "$(STR_DETAIL_UNINST)"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKLM "${APP_REG_KEY}" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "${APP_REG_KEY}" "Version" "${APP_VERSION}"
  WriteRegStr HKLM "${APP_REG_KEY}" "StartMenuFolder" "$StartMenuFolder"
  StrCpy $R5 "zh"
  IntCmp $LANGUAGE 1033 sec_lang_en sec_lang_reg_done sec_lang_reg_done
  sec_lang_en:
    StrCpy $R5 "en"
  sec_lang_reg_done:
  WriteRegStr HKLM "${APP_REG_KEY}" "Language" "$R5"
  WriteRegStr HKLM "${UNINST_KEY}" "DisplayName" "ChthollyTeX ${APP_VERSION} · ${APP_CODENAME} · ${APP_CHANNEL}"
  WriteRegStr HKLM "${UNINST_KEY}" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKLM "${UNINST_KEY}" "Publisher" "${APP_PUBLISHER}"
  WriteRegStr HKLM "${UNINST_KEY}" "DisplayIcon" "$INSTDIR\ChthollyTeX.exe,0"
  WriteRegStr HKLM "${UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINST_KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKLM "${UNINST_KEY}" "QuietUninstallString" '"$INSTDIR\uninstall.exe" /S'
  WriteRegStr HKLM "${UNINST_KEY}" "Comments" "$(STR_UNINSTALL_COMMENTS)"
  WriteRegDWORD HKLM "${UNINST_KEY}" "VersionMajor" 1
  WriteRegDWORD HKLM "${UNINST_KEY}" "VersionMinor" 4
  WriteRegDWORD HKLM "${UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINST_KEY}" "NoRepair" 1
  WriteRegDWORD HKLM "${UNINST_KEY}" "EstimatedSize" 1029530
SectionEnd
;----------------------------------------------------------------------------
; Desktop shortcut
;----------------------------------------------------------------------------
Section "$(STR_SEC_DESKTOP)" SEC_DESKTOP
  ReadEnvStr $R0 "CHTHOLLY_OPT_DESKTOP"
  StrCmp $R0 "0" sec_desktop_done
  SetShellVarContext all
  DetailPrint "$(STR_DETAIL_DESKTOP)"
  CreateShortCut "$DESKTOP\ChthollyTeX.lnk" "$INSTDIR\ChthollyTeX.exe" "" "$INSTDIR\ChthollyTeX.exe" 0 SW_SHOWNORMAL "" "$(STR_SHORTCUT_DESC)"
sec_desktop_done:
SectionEnd
;----------------------------------------------------------------------------
; Start menu shortcuts
;----------------------------------------------------------------------------
Section "$(STR_SEC_STARTMENU)" SEC_STARTMENU
  ReadEnvStr $R0 "CHTHOLLY_OPT_STARTMENU"
  StrCmp $R0 "0" sec_startmenu_done
  SetShellVarContext all
  ReadEnvStr $R0 "CHTHOLLY_STARTMENU"
  StrCmp $R0 "" sec_startmenu_name_ready
  StrCpy $StartMenuFolder $R0
sec_startmenu_name_ready:
  !insertmacro MUI_STARTMENU_WRITE_BEGIN Application
    DetailPrint "$(STR_DETAIL_STARTMENU)"
    CreateDirectory "$SMPROGRAMS\$StartMenuFolder"
    CreateShortCut "$SMPROGRAMS\$StartMenuFolder\ChthollyTeX.lnk" "$INSTDIR\ChthollyTeX.exe" "" "$INSTDIR\ChthollyTeX.exe" 0 SW_SHOWNORMAL "" "$(STR_SHORTCUT_DESC)"
    CreateShortCut "$SMPROGRAMS\$StartMenuFolder\$(STR_README_SHORTCUT)" "$INSTDIR\README.md" "" "$INSTDIR\ChthollyTeX.exe" 0 SW_SHOWNORMAL "" "$(STR_README_DESC)"
    CreateShortCut "$SMPROGRAMS\$StartMenuFolder\$(STR_UNINSTALL_SHORTCUT)" "$INSTDIR\uninstall.exe" "" "$INSTDIR\uninstall.exe" 0 SW_SHOWNORMAL "" "$(STR_UNINSTALL_DESC)"
  !insertmacro MUI_STARTMENU_WRITE_END
sec_startmenu_done:
SectionEnd
;----------------------------------------------------------------------------
; .tex association
;----------------------------------------------------------------------------
Section "$(STR_SEC_ASSOC)" SEC_ASSOC
  ReadEnvStr $R0 "CHTHOLLY_OPT_ASSOC"
  StrCmp $R0 "0" sec_assoc_done
  SetRegView 64
  DetailPrint "$(STR_DETAIL_ASSOC)"
  ; Keep the previous default once so uninstall can restore it.
  ClearErrors
  ReadRegStr $2 HKLM "${APP_REG_KEY}\Backup" "OldTexProgId"
  IfErrors 0 assoc_have_backup
    ReadRegStr $0 HKCR ".tex" ""
    StrCmp $0 "ChthollyTeX.tex" assoc_have_backup
    WriteRegStr HKLM "${APP_REG_KEY}\Backup" "OldTexProgId" "$0"
assoc_have_backup:
  WriteRegStr HKCR ".tex" "" "ChthollyTeX.tex"
  WriteRegStr HKCR "ChthollyTeX.tex" "" "$(STR_TEX_FRIENDLY)"
  WriteRegStr HKCR "ChthollyTeX.tex\DefaultIcon" "" "$INSTDIR\ChthollyTeX.exe,0"
  WriteRegStr HKCR "ChthollyTeX.tex\shell\open\command" "" '"$INSTDIR\ChthollyTeX.exe" "%1"'
  WriteRegStr HKCR "ChthollyTeX.tex\shell\edit\command" "" '"$INSTDIR\ChthollyTeX.exe" "%1"'
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
sec_assoc_done:
SectionEnd
;----------------------------------------------------------------------------
; Folder context menu
;----------------------------------------------------------------------------
Section "$(STR_SEC_CONTEXT)" SEC_CONTEXT
  ReadEnvStr $R0 "CHTHOLLY_OPT_CONTEXT"
  StrCmp $R0 "0" sec_context_done
  SetRegView 64
  DetailPrint "$(STR_DETAIL_CONTEXT)"
  WriteRegStr HKCR "Directory\shell\ChthollyTeX" "" "$(STR_CONTEXT_MENU)"
  WriteRegStr HKCR "Directory\shell\ChthollyTeX" "Icon" "$INSTDIR\ChthollyTeX.exe,0"
  WriteRegStr HKCR "Directory\shell\ChthollyTeX\command" "" '"$INSTDIR\ChthollyTeX.exe" "%V"'
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
sec_context_done:
SectionEnd
;----------------------------------------------------------------------------
; Section descriptions
;----------------------------------------------------------------------------
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_MAIN} "$(STR_SEC_MAIN_DESC)"
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_DESKTOP} "$(STR_SEC_DESKTOP_DESC)"
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_STARTMENU} "$(STR_SEC_STARTMENU_DESC)"
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_ASSOC} "$(STR_SEC_ASSOC_DESC)"
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_CONTEXT} "$(STR_SEC_CONTEXT_DESC)"
!insertmacro MUI_FUNCTION_DESCRIPTION_END
;----------------------------------------------------------------------------
; Uninstaller init
;----------------------------------------------------------------------------
Function un.onInit
  ; UI language: CHTHOLLY_SETUP_LANG -> installed Language -> system UI language
  ReadEnvStr $R3 "CHTHOLLY_SETUP_LANG"
  StrCpy $R4 $R3 2
  StrCmp $R4 "en" un_lang_en
  StrCmp $R4 "zh" un_lang_zh
  ReadRegStr $R3 HKLM "${APP_REG_KEY}" "Language"
  StrCpy $R4 $R3 2
  StrCmp $R4 "en" un_lang_en
  StrCmp $R4 "zh" un_lang_zh
  System::Call 'kernel32::GetUserDefaultUILanguage() i () .r2'
  IntOp $2 $2 & 0x3FF
  StrCmp $2 "4" un_lang_zh un_lang_en
un_lang_en:
  StrCpy $LANGUAGE 1033
  Goto un_lang_done
un_lang_zh:
  StrCpy $LANGUAGE 2052
un_lang_done:

  SetShellVarContext all
  SetRegView 64
  nsExec::ExecToStack 'cmd /c tasklist /FI "IMAGENAME eq ChthollyTeX.exe" /NH | find /I "ChthollyTeX.exe" >nul'
  Pop $0
  Pop $1
  StrCmp $0 "0" 0 un_check_data
    IfSilent un_kill
    MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION "$(STR_MSG_RUNNING_UNINSTALL)" IDOK un_kill IDCANCEL un_abort
un_kill:
    nsExec::ExecToStack 'cmd /c taskkill /IM ChthollyTeX.exe /F /T >nul 2>&1'
    Pop $0
    Pop $1
    Sleep 900
    Goto un_check_data
un_abort:
    Abort
un_check_data:
  StrCpy $DeleteUserDataFlag "keep"
  IfSilent un_init_done
  MessageBox MB_YESNO|MB_ICONQUESTION "$(STR_MSG_UNINSTALL_DATA)" IDYES un_delete_data IDNO un_init_done
un_delete_data:
  StrCpy $DeleteUserDataFlag "delete"
un_init_done:
FunctionEnd
;----------------------------------------------------------------------------
; Uninstall
;----------------------------------------------------------------------------
Section "Uninstall"
  SetShellVarContext all
  SetRegView 64
  SetDetailsPrint both
  DetailPrint "$(STR_DETAIL_UN_SHORTCUT)"
  Delete "$DESKTOP\ChthollyTeX.lnk"
  !insertmacro MUI_STARTMENU_GETFOLDER Application $StartMenuFolder
  StrCmp $StartMenuFolder "" un_skip_startmenu
    Delete "$SMPROGRAMS\$StartMenuFolder\ChthollyTeX.lnk"
    Delete "$SMPROGRAMS\$StartMenuFolder\使用说明.lnk"
    Delete "$SMPROGRAMS\$StartMenuFolder\User Guide.lnk"
    Delete "$SMPROGRAMS\$StartMenuFolder\卸载 ChthollyTeX.lnk"
    Delete "$SMPROGRAMS\$StartMenuFolder\Uninstall ChthollyTeX.lnk"
    RMDir "$SMPROGRAMS\$StartMenuFolder"
un_skip_startmenu:
  DetailPrint "$(STR_DETAIL_UN_RESTORE)"
  ReadRegStr $0 HKCR ".tex" ""
  StrCmp $0 "ChthollyTeX.tex" 0 un_tex_not_ours
    ReadRegStr $1 HKLM "${APP_REG_KEY}\Backup" "OldTexProgId"
    StrCmp $1 "" 0 un_restore_tex
      DeleteRegValue HKCR ".tex" ""
      Goto un_tex_not_ours
un_restore_tex:
    WriteRegStr HKCR ".tex" "" "$1"
un_tex_not_ours:
  DeleteRegKey HKCR "ChthollyTeX.tex"
  DeleteRegKey HKCR "Directory\shell\ChthollyTeX"
  DeleteRegKey HKLM "${APP_REG_KEY}\Backup"
  DeleteRegKey HKLM "${APP_REG_KEY}"
  DeleteRegKey HKLM "${UNINST_KEY}"
  DetailPrint "$(STR_DETAIL_UN_FILES)"
  RMDir /r "$INSTDIR\_internal"
  RMDir /r "$INSTDIR\TinyTeX"
  Delete "$INSTDIR\ChthollyTeX.exe"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\THIRD_PARTY_NOTICES.txt"
  Delete "$INSTDIR\LICENSE.txt"
  Delete "$INSTDIR\uninstall.exe"
  StrCmp $DeleteUserDataFlag "delete" 0 un_keep_userdata
    DetailPrint "$(STR_DETAIL_UN_PREFS)"
    RMDir /r "$INSTDIR\userdata"
un_keep_userdata:
  RMDir "$INSTDIR"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
  DetailPrint "$(STR_DETAIL_UN_DONE)"
SectionEnd