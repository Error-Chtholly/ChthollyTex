using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: System.Reflection.AssemblyTitle("ChthollyTeX Setup")]
[assembly: System.Reflection.AssemblyProduct("ChthollyTeX")]
[assembly: System.Reflection.AssemblyCompany("Error Chtholly")]
[assembly: System.Reflection.AssemblyCopyright("Copyright (c) 2026 Error Chtholly. All rights reserved.")]
[assembly: System.Reflection.AssemblyFileVersion("1.4.3.0")]
[assembly: System.Reflection.AssemblyVersion("1.4.3.0")]
[assembly: System.Reflection.AssemblyInformationalVersion("1.4.3 Volta Stable")]

namespace ChthollySetup
{
    internal static class Res
    {
        public static byte[] Bytes(string name)
        {
            using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
            {
                if (s == null) return null;
                using (MemoryStream ms = new MemoryStream())
                {
                    s.CopyTo(ms);
                    return ms.ToArray();
                }
            }
        }

        public static string Text(string name)
        {
            byte[] b = Bytes(name);
            if (b == null) return "";
            return System.Text.Encoding.UTF8.GetString(b);
        }
    }

    internal class PayloadInfo
    {
        public bool Valid;
        public long Offset;
        public long Length;
        public long ExpectedBytes;
        public string Error;
    }

    internal class InstallResult
    {
        public bool Success;
        public string Error;
    }

    internal static class Loc
    {
        public static bool English = false;

        public static void Init(string[] args)
        {
            string lang = null;
            if (args != null)
            {
                for (int i = 0; i < args.Length; i++)
                {
                    string a = args[i];
                    if (a == null) continue;
                    if (a.StartsWith("/LANG=", StringComparison.OrdinalIgnoreCase))
                        lang = a.Substring(6).Trim('"');
                    else if (a.Equals("/EN", StringComparison.OrdinalIgnoreCase))
                        lang = "en";
                    else if (a.Equals("/ZH", StringComparison.OrdinalIgnoreCase))
                        lang = "zh";
                }
            }
            if (string.IsNullOrEmpty(lang))
                lang = Environment.GetEnvironmentVariable("CHTHOLLY_SETUP_LANG");
            if (!string.IsNullOrEmpty(lang))
            {
                string l = lang.Trim().ToLowerInvariant();
                if (l == "en" || l.StartsWith("en-") || l.StartsWith("en_") || l == "english")
                {
                    English = true;
                    return;
                }
                if (l == "zh" || l.StartsWith("zh-") || l.StartsWith("zh_") || l == "cn" || l == "chinese")
                {
                    English = false;
                    return;
                }
            }
            try
            {
                string ui = System.Globalization.CultureInfo.CurrentUICulture.TwoLetterISOLanguageName;
                English = !string.Equals(ui, "zh", StringComparison.OrdinalIgnoreCase);
            }
            catch { English = false; }
        }

        public static string T(string zh, string en)
        {
            return English ? en : zh;
        }
    }

    internal static class InstallPaths
    {
        public const long RequiredBytes = 1080000000L;
        public const string ExecutableName = "ChthollyTeX.exe";

        public static string Normalize(string p)
        {
            if (p == null) return "";
            p = p.Trim().Trim('"');
            if (p.Length == 0) return "";
            string full = Path.GetFullPath(p);
            string root = Path.GetPathRoot(full);
            if (!string.Equals(full, root, StringComparison.OrdinalIgnoreCase))
                full = full.TrimEnd('\\', '/');
            return full;
        }

        public static string DefaultDir()
        {
            string pf = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            if (string.IsNullOrEmpty(pf)) pf = @"C:\Program Files";
            return Path.Combine(pf, "ChthollyTeX");
        }

        private static string ReadReg(RegistryHive hive, RegistryView view, string subkey, string value)
        {
            try
            {
                using (RegistryKey b = RegistryKey.OpenBaseKey(hive, view))
                using (RegistryKey k = b.OpenSubKey(subkey))
                {
                    if (k == null) return null;
                    object o = k.GetValue(value);
                    return o as string;
                }
            }
            catch { return null; }
        }

        public static string DetectExistingDir()
        {
            List<string> candidates = new List<string>();
            string[] keys = new string[] {
                @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\ChthollyTeX_is1",
                @"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\ChthollyTeX_is1",
                @"SOFTWARE\ChthollyTeX"
            };
            RegistryHive[] hives = new RegistryHive[] { RegistryHive.LocalMachine, RegistryHive.CurrentUser };
            RegistryView[] views = new RegistryView[] { RegistryView.Registry64, RegistryView.Registry32 };
            foreach (RegistryHive h in hives)
            {
                foreach (RegistryView v in views)
                {
                    foreach (string k in keys)
                    {
                        string a = ReadReg(h, v, k, "InstallLocation");
                        if (!string.IsNullOrEmpty(a)) candidates.Add(a);
                        string b = ReadReg(h, v, k, "InstallDir");
                        if (!string.IsNullOrEmpty(b)) candidates.Add(b);
                    }
                }
            }
            foreach (string c in candidates)
            {
                try
                {
                    string n = Normalize(c);
                    if (File.Exists(Path.Combine(n, ExecutableName))) return n;
                }
                catch { }
            }
            return DefaultDir();
        }

        public static bool HasUserData(string dir)
        {
            try { return File.Exists(Path.Combine(dir, "userdata", "settings.json")); }
            catch { return false; }
        }

        public static string DetectExistingStartMenuFolder()
        {
            string v = ReadReg(RegistryHive.LocalMachine, RegistryView.Registry64, @"SOFTWARE\ChthollyTeX", "StartMenuFolder");
            if (string.IsNullOrEmpty(v)) v = ReadReg(RegistryHive.LocalMachine, RegistryView.Registry32, @"SOFTWARE\ChthollyTeX", "StartMenuFolder");
            if (string.IsNullOrEmpty(v)) v = ReadReg(RegistryHive.CurrentUser, RegistryView.Registry64, @"SOFTWARE\ChthollyTeX", "StartMenuFolder");
            if (string.IsNullOrEmpty(v)) v = ReadReg(RegistryHive.CurrentUser, RegistryView.Registry32, @"SOFTWARE\ChthollyTeX", "StartMenuFolder");
            v = v == null ? "" : v.Trim();
            return v.Length > 0 ? v : "ChthollyTeX";
        }

        public static bool HasExistingExe(string dir)
        {
            try { return File.Exists(Path.Combine(dir, ExecutableName)); }
            catch { return false; }
        }

        public static string Validate(string raw, out long freeBytes)
        {
            freeBytes = -1;
            if (raw == null || raw.Trim().Length == 0)
                return Loc.T("请输入安装文件夹路径。", "Enter the installation folder path.");
            string trimmed = raw.Trim().Trim('"');
            bool absolute = (trimmed.Length >= 3 && char.IsLetter(trimmed[0]) && trimmed[1] == ':' && (trimmed[2] == '\\' || trimmed[2] == '/')) || trimmed.StartsWith(@"\\");
            if (!absolute)
                return Loc.T("请输入完整的绝对路径，例如 C:\\Program Files\\ChthollyTeX。",
                    "Enter a full absolute path, for example C:\\Program Files\\ChthollyTeX.");
            string full;
            try { full = Normalize(raw); }
            catch { return Loc.T("路径格式无效，请重新输入。", "The path format is invalid. Enter it again."); }
            if (full.Length == 0)
                return Loc.T("请输入安装文件夹路径。", "Enter the installation folder path.");
            try
            {
                string root = Path.GetPathRoot(full);
                if (string.Equals(full, root, StringComparison.OrdinalIgnoreCase))
                    return Loc.T("不能直接安装到磁盘根目录，请选择子文件夹。",
                        "Cannot install directly into a drive root. Choose a subfolder.");
                if (File.Exists(full))
                    return Loc.T("该路径是一个文件，请选择文件夹。",
                        "That path is a file. Choose a folder instead.");
                char[] bad = Path.GetInvalidFileNameChars();
                string rest = full.Substring(root.Length);
                string[] parts = rest.Split(new char[] { '\\', '/' }, StringSplitOptions.RemoveEmptyEntries);
                foreach (string part in parts)
                {
                    if (part.IndexOfAny(bad) >= 0)
                        return Loc.T("路径中包含非法字符，请重新选择。",
                            "The path contains invalid characters. Choose another folder.");
                }
                string driveRoot = Path.GetPathRoot(full);
                if (driveRoot.StartsWith(@"\\"))
                {
                    freeBytes = -1;
                }
                else
                {
                    DriveInfo di = new DriveInfo(driveRoot);
                    if (!di.IsReady)
                        return Loc.T("目标磁盘当前不可用。", "The target drive is not available.");
                    freeBytes = di.AvailableFreeSpace;
                    if (freeBytes < RequiredBytes)
                        return Loc.T("磁盘空间不足：需要约 1.0 GB，当前可用 " + FmtBytes(freeBytes) + "。",
                            "Not enough disk space: about 1.0 GB is required, " + FmtBytes(freeBytes) + " is available.");
                }
            }
            catch (Exception)
            {
                return Loc.T("无法访问该位置，请检查路径或权限。",
                    "Cannot access this location. Check the path and permissions.");
            }
            return null;
        }

        public static string FmtBytes(long b)
        {
            if (b < 0) return Loc.T("未知", "unknown");
            if (b >= 1073741824L) return (b / 1073741824.0).ToString("0.0") + " GB";
            if (b >= 1048576L) return (b / 1048576.0).ToString("0") + " MB";
            return (b / 1024.0).ToString("0") + " KB";
        }
    }

    internal sealed class InstallExtras
    {
        public bool DesktopShortcut = true;
        public bool StartMenuShortcuts = true;
        public string StartMenuFolder = "ChthollyTeX";
        public bool TexAssociation = true;
        public bool FolderContextMenu = true;
    }

    internal static class Engine
    {
        private const string Magic = "CTPAY143";

        public static PayloadInfo ReadPayload()
        {
            PayloadInfo info = new PayloadInfo();
            try
            {
                string self = Process.GetCurrentProcess().MainModule.FileName;
                using (FileStream fs = new FileStream(self, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                {
                    if (fs.Length < 24) { info.Error = Loc.T("未找到安装数据", "Installer data not found"); return info; }
                    fs.Seek(-24, SeekOrigin.End);
                    byte[] tail = new byte[24];
                    int got = 0;
                    while (got < 24)
                    {
                        int n = fs.Read(tail, got, 24 - got);
                        if (n <= 0) break;
                        got += n;
                    }
                    string magic = System.Text.Encoding.ASCII.GetString(tail, 16, 8);
                    if (magic != Magic) { info.Error = Loc.T("未找到有效的安装数据", "No valid installer data was found"); return info; }
                    ulong len = BitConverter.ToUInt64(tail, 0);
                    ulong expected = BitConverter.ToUInt64(tail, 8);
                    long fileLen = fs.Length;
                    if (len == 0 || len > (ulong)(fileLen - 24))
                    {
                        info.Error = Loc.T("安装数据不完整，请重新下载安装包", "Installer data is incomplete. Download the installer again");
                        return info;
                    }
                    info.Length = (long)len;
                    info.ExpectedBytes = (long)expected;
                    info.Offset = fileLen - 24 - (long)len;
                    info.Valid = true;
                    return info;
                }
            }
            catch (Exception ex)
            {
                info.Error = Loc.T("读取安装数据失败：", "Failed to read installer data: ") + ex.Message;
                return info;
            }
        }

        private static long DirSize(string dir, long cap)
        {
            long total = 0;
            try
            {
                if (!Directory.Exists(dir)) return 0;
                foreach (string file in Directory.EnumerateFiles(dir, "*", SearchOption.AllDirectories))
                {
                    try { total += new FileInfo(file).Length; }
                    catch { }
                    if (cap > 0 && total >= cap) return total;
                }
            }
            catch { }
            return total;
        }

        public static InstallResult Execute(PayloadInfo payload, string dir, bool keepPrefs, InstallExtras extras,
            Action<int, int, string> progress, out string tempFile)
        {
            tempFile = null;
            InstallResult res = new InstallResult();
            string core = null;
            try
            {
                if (payload == null || !payload.Valid)
                {
                    res.Error = (payload != null && !string.IsNullOrEmpty(payload.Error))
                        ? payload.Error
                        : Loc.T("安装数据无效，请重新下载完整安装包。", "Installer data is invalid. Download the complete installer again.");
                    return res;
                }
                string self = Process.GetCurrentProcess().MainModule.FileName;
                string tmpDir = Path.Combine(Path.GetTempPath(), "ChthollyTeXSetup");
                Directory.CreateDirectory(tmpDir);
                core = Path.Combine(tmpDir, "core_" + Guid.NewGuid().ToString("N") + ".exe");
                tempFile = core;
                progress(1, 0, Loc.T("正在准备安装引擎…", "Preparing setup engine…"));
                using (FileStream src = new FileStream(self, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 1048576, FileOptions.SequentialScan))
                using (FileStream dst = new FileStream(core, FileMode.Create, FileAccess.Write, FileShare.None, 1048576))
                {
                    src.Seek(payload.Offset, SeekOrigin.Begin);
                    byte[] buf = new byte[4 * 1024 * 1024];
                    long rem = payload.Length;
                    long done = 0;
                    while (rem > 0)
                    {
                        int want = (int)Math.Min((long)buf.Length, rem);
                        int n = src.Read(buf, 0, want);
                        if (n <= 0) throw new IOException(Loc.T("安装数据意外结束", "Installer data ended unexpectedly"));
                        dst.Write(buf, 0, n);
                        done += n;
                        rem -= n;
                        int pct = (int)(1 + 8.0 * done / payload.Length);
                        progress(pct, 0, Loc.T("正在准备安装引擎…", "Preparing setup engine…"));
                    }
                }
                FileInfo fi = new FileInfo(core);
                if (fi.Length != payload.Length) throw new IOException(Loc.T("安装引擎释放不完整", "Setup engine extraction was incomplete"));

                if (!keepPrefs)
                {
                    string ud = Path.Combine(dir, "userdata");
                    if (Directory.Exists(ud))
                    {
                        progress(9, 0, Loc.T("正在清理旧偏好设置…", "Clearing old preferences…"));
                        Directory.Delete(ud, true);
                    }
                }
                if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);

                progress(10, 1, Loc.T("正在写入主程序与运行时…", "Writing application and runtime…"));
                ProcessStartInfo psi = new ProcessStartInfo();
                psi.FileName = core;
                psi.Arguments = "/S /D=" + dir;
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;
                psi.WindowStyle = ProcessWindowStyle.Hidden;
                psi.WorkingDirectory = tmpDir;
                psi.EnvironmentVariables["CHTHOLLY_SETUP_FROM_WRAPPER"] = "1";
                psi.EnvironmentVariables["CHTHOLLY_SETUP_LANG"] = Loc.English ? "en" : "zh";
                InstallExtras opt = extras ?? new InstallExtras();
                string menuName = (opt.StartMenuFolder ?? "").Trim();
                if (menuName.Length == 0) menuName = "ChthollyTeX";
                psi.EnvironmentVariables["CHTHOLLY_OPT_DESKTOP"] = opt.DesktopShortcut ? "1" : "0";
                psi.EnvironmentVariables["CHTHOLLY_OPT_STARTMENU"] = opt.StartMenuShortcuts ? "1" : "0";
                psi.EnvironmentVariables["CHTHOLLY_OPT_ASSOC"] = opt.TexAssociation ? "1" : "0";
                psi.EnvironmentVariables["CHTHOLLY_OPT_CONTEXT"] = opt.FolderContextMenu ? "1" : "0";
                psi.EnvironmentVariables["CHTHOLLY_STARTMENU"] = menuName;
                using (Process proc = Process.Start(psi))
                {
                    if (proc == null) throw new Exception(Loc.T("无法启动安装核心", "Could not start the setup engine"));
                    long total = payload.ExpectedBytes > 0 ? payload.ExpectedBytes : InstallPaths.RequiredBytes;
                    long baseSize = DirSize(dir, total);
                    bool updateMode = baseSize > total / 2;
                    Stopwatch sw = Stopwatch.StartNew();
                    int lastPct = 10;
                    while (!proc.WaitForExit(700))
                    {
                        double ratio;
                        if (updateMode)
                        {
                            ratio = Math.Min(0.98, (double)sw.ElapsedMilliseconds / 45000.0);
                        }
                        else
                        {
                            ratio = Math.Min(1.0, (double)DirSize(dir, total) / (double)total);
                        }
                        int pct = 10 + (int)(ratio * 85.0);
                        if (pct > 95) pct = 95;
                        if (pct < lastPct) pct = lastPct;
                        lastPct = pct;
                        int step = pct < 48 ? 1 : (pct < 92 ? 2 : 3);
                        string st = step == 1 ? Loc.T("正在写入主程序与运行时…", "Writing application and runtime…") :
                                    (step == 2 ? Loc.T("正在部署 TinyTeX 离线引擎…", "Deploying TinyTeX offline engine…") :
                                        Loc.T("正在写入快捷方式与系统集成…", "Writing shortcuts and system integration…"));
                        progress(pct, step, st);
                    }
                    proc.WaitForExit();
                    if (proc.ExitCode != 0)
                    {
                        res.Error = Loc.T("安装核心返回错误代码 " + proc.ExitCode + "，安装未完整完成。",
                            "The setup engine returned error code " + proc.ExitCode + ". Installation did not finish.");
                        return res;
                    }
                }
                if (!File.Exists(Path.Combine(dir, InstallPaths.ExecutableName)))
                {
                    res.Error = Loc.T("安装完成后未找到 ChthollyTeX.exe，请检查磁盘空间与权限。",
                        "ChthollyTeX.exe was not found after installation. Check disk space and permissions.");
                    return res;
                }
                if (!File.Exists(Path.Combine(dir, "uninstall.exe")))
                {
                    res.Error = Loc.T("安装完成后未找到 uninstall.exe，安装可能不完整，请重试。",
                        "uninstall.exe was not found after installation. Setup may be incomplete; try again.");
                    return res;
                }
                progress(100, 4, Loc.T("安装完成", "Installation complete"));
                res.Success = true;
                return res;
            }
            catch (Exception ex)
            {
                res.Error = ex.Message;
                return res;
            }
            finally
            {
                try { if (core != null && File.Exists(core)) File.Delete(core); }
                catch { }
            }
        }
    }

    internal static class SilentRunner
    {
        public static int Run(string[] args)
        {
            string dir = null;
            bool clearPrefs = false;
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i];
                if (a.StartsWith("/D=", StringComparison.OrdinalIgnoreCase))
                    dir = a.Substring(3).Trim('"');
                else if (a.Equals("/CLEARPREFS", StringComparison.OrdinalIgnoreCase))
                    clearPrefs = true;
            }
            if (string.IsNullOrEmpty(dir)) dir = InstallPaths.DetectExistingDir();
            try { dir = InstallPaths.Normalize(dir); }
            catch (Exception ex) { WriteLog("ERR normalize: " + ex.Message); return 2; }
            PayloadInfo payload = Engine.ReadPayload();
            string tmp;
            InstallResult r = Engine.Execute(payload, dir, !clearPrefs, null, delegate(int pct, int step, string st) { }, out tmp);
            WriteLog(r.Success ? "OK " + dir : "ERR " + r.Error);
            return r.Success ? 0 : 1;
        }

        private static void WriteLog(string text)
        {
            try
            {
                string tmpDir = Path.Combine(Path.GetTempPath(), "ChthollyTeXSetup");
                Directory.CreateDirectory(tmpDir);
                File.WriteAllText(Path.Combine(tmpDir, "silent_result.txt"), text);
            }
            catch { }
        }
    }

    internal static class Program
    {
        [STAThread]
        private static int Main(string[] args)
        {
            Loc.Init(args);
            bool silent = false;
            for (int i = 0; i < args.Length; i++)
                if (args[i].Equals("/S", StringComparison.OrdinalIgnoreCase)) silent = true;
            if (silent) return SilentRunner.Run(args);
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new InstallerForm(args));
            return 0;
        }
    }

    internal class InstallerForm : Form
    {
        private enum Page { Welcome, License, Options, Progress, Finish, Error }

        private const int DesignW = 860;
        private const int DesignH = 560;
        private const float RailW = 286f;
        private const float ContentX = 320f;
        private const float ContentW = 508f;

        private static readonly Color CText = Color.FromArgb(246, 241, 250);
        private static readonly Color CText2 = Color.FromArgb(201, 193, 216);
        private static readonly Color CMuted = Color.FromArgb(148, 139, 170);
        private static readonly Color CFaint = Color.FromArgb(108, 100, 130);
        private static readonly Color CGold = Color.FromArgb(232, 194, 142);
        private static readonly Color CGoldSoft = Color.FromArgb(243, 216, 173);
        private static readonly Color CGoldDeep = Color.FromArgb(206, 158, 98);
        private static readonly Color CField = Color.FromArgb(17, 19, 37);
        private static readonly Color CCard = Color.FromArgb(22, 22, 42);
        private static readonly Color CCardBorder = Color.FromArgb(50, 48, 78);
        private static readonly Color CReaderBg = Color.FromArgb(15, 15, 29);
        private static readonly Color CDanger = Color.FromArgb(255, 140, 161);
        private static readonly Color CGreen = Color.FromArgb(111, 211, 176);
        private static readonly Color CTeal = Color.FromArgb(96, 208, 192);
        private static readonly Color CViolet = Color.FromArgb(150, 144, 255);
        private static readonly Color CInk = Color.FromArgb(31, 21, 28);

        private static string UiFam;
        private static string DisplayFam;
        private static string SerifFam;
        private static string MonoFam;
        private static bool FontsReady = false;

        [DllImport("user32.dll")]
        private static extern bool ReleaseCapture();
        [DllImport("user32.dll")]
        private static extern IntPtr SendMessage(IntPtr hWnd, int msg, IntPtr wParam, IntPtr lParam);
        [DllImport("dwmapi.dll")]
        private static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int attrValue, int attrSize);
        [DllImport("uxtheme.dll", CharSet = CharSet.Unicode)]
        private static extern int SetWindowTheme(IntPtr hwnd, string pszSubAppName, string pszSubIdList);
        [DllImport("user32.dll")]
        private static extern bool GetScrollInfo(IntPtr hwnd, int nBar, ref SCROLLINFO lpsi);

        [StructLayout(LayoutKind.Sequential)]
        private struct SCROLLINFO
        {
            public uint cbSize;
            public uint fMask;
            public int nMin;
            public int nMax;
            public uint nPage;
            public int nPos;
            public int nTrackPos;
        }

        private sealed class BufferedPanel : Panel
        {
            public BufferedPanel()
            {
                DoubleBuffered = true;
                SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint, true);
            }
        }

        [ComImport, Guid("DC1C5A9C-E88A-4dde-A5A1-60F82A20AEF7")]
        private class FileOpenDialogRCW { }

        [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        private interface IShellItem
        {
            void BindToHandler(IntPtr pbc, ref Guid bhid, ref Guid riid, out IntPtr ppv);
            void GetParent(out IShellItem ppsi);
            void GetDisplayName(uint sigdnName, [MarshalAs(UnmanagedType.LPWStr)] out string ppszName);
            void GetAttributes(uint sfgaoMask, out uint psfgaoAttribs);
            void Compare(IShellItem psi, uint hint, out int piOrder);
        }

        [ComImport, Guid("d57c7288-d4ad-4768-be02-9d969532d960"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        private interface IFileOpenDialog
        {
            [PreserveSig] int Show([In] IntPtr parent);
            void SetFileTypes([In] uint cFileTypes, [In] IntPtr rgFilterSpec);
            void SetFileTypeIndex([In] uint iFileType);
            void GetFileTypeIndex(out uint piFileType);
            void Advise([In] IntPtr pfde, out uint pdwCookie);
            void Unadvise([In] uint dwCookie);
            void SetOptions([In] uint fos);
            void GetOptions(out uint pfos);
            void SetDefaultFolder(IShellItem psi);
            void SetFolder(IShellItem psi);
            void GetFolder(out IShellItem ppsi);
            void GetCurrentSelection(out IShellItem ppsi);
            void SetFileName([In, MarshalAs(UnmanagedType.LPWStr)] string pszName);
            void GetFileName([MarshalAs(UnmanagedType.LPWStr)] out string pszName);
            void SetTitle([In, MarshalAs(UnmanagedType.LPWStr)] string pszTitle);
            void SetOkButtonLabel([In, MarshalAs(UnmanagedType.LPWStr)] string pszText);
            void SetFileNameLabel([In, MarshalAs(UnmanagedType.LPWStr)] string pszLabel);
            void GetResult(out IShellItem ppsi);
            void AddPlace(IShellItem psi, int fdap);
            void SetDefaultExtension([In, MarshalAs(UnmanagedType.LPWStr)] string pszDefaultExtension);
            void Close(int hr);
            void SetClientGuid([In] ref Guid guid);
            void ClearClientData();
            void SetFilter(IntPtr pFilter);
        }

        [DllImport("shell32.dll", CharSet = CharSet.Unicode)]
        private static extern int SHCreateItemFromParsingName(string path, IntPtr pbc, ref Guid riid, out IShellItem item);

        private float _scale = 1f;
        private Dictionary<string, RectangleF> _hit = new Dictionary<string, RectangleF>();
        private string _hover = null;
        private Page _page = Page.Welcome;
        private Bitmap _logo;
        private string _licenseRtf;
        private string _licenseRtfZh;
        private string _licenseRtfEn;
        private TextBox _pathBox;
        private TextBox _menuBox;
        private RichTextBox _licenseBox;
        private BufferedPanel _licScroll;
        private bool _licDragging = false;
        private bool _licHover = false;
        private float _licGrabY = 0f;
        private System.Windows.Forms.Timer _timer;
        private int _tick = 0;
        private float _spin = 0f;

        private bool _licenseAccepted = false;
        private string _defaultDir;
        private string _normDir = "";
        private string _checkedDir = "";
        private string _pathError = "";
        private long _freeBytes = -1;
        private bool _hasUserData = false;
        private bool _hasExisting = false;
        private bool _keepPrefs = true;
        private bool _optDesktop = true;
        private bool _optStartMenu = true;
        private bool _optAssoc = true;
        private bool _optContext = true;
        private string _startMenuFolder = "ChthollyTeX";
        private string _menuError = "";
        private bool _openReadme = false;
        private bool _launchAfter = true;
        private string _launchError = "";

        private bool _isBusy = false;
        private volatile bool _installDone = false;
        private volatile bool _installSuccess = false;
        private volatile string _installError = null;
        private volatile int _installPct = 0;
        private float _shownPct = 0f;
        private volatile int _installStep = 0;
        private volatile string _installStatus = "";
        private string _installDir = "";
        private PayloadInfo _payload;
        private int _overlay = 0;

        public InstallerForm(string[] args)
        {
            Loc.Init(args);
            InitFonts();
            Text = Loc.T("ChthollyTeX 安装程序", "ChthollyTeX Setup");
            FormBorderStyle = FormBorderStyle.None;
            StartPosition = FormStartPosition.CenterScreen;
            ShowInTaskbar = true;
            KeyPreview = true;
            DoubleBuffered = true;
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
            BackColor = Color.FromArgb(15, 16, 34);
            try
            {
                using (Graphics g = Graphics.FromHwnd(IntPtr.Zero))
                {
                    float dpi = g.DpiX;
                    if (dpi > 60f && dpi < 400f) _scale = dpi / 96f;
                }
            }
            catch { _scale = 1f; }
            if (_scale < 1f) _scale = 1f;
            ClientSize = new Size(Px(DesignW), Px(DesignH));
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
            byte[] logoBytes = Res.Bytes("logo.png");
            if (logoBytes != null)
            {
                try
                {
                    using (MemoryStream ms = new MemoryStream(logoBytes))
                    using (Image img = Image.FromStream(ms))
                        _logo = new Bitmap(img);
                }
                catch { _logo = null; }
            }
            _licenseRtfZh = Res.Text("license_zh.rtf");
            _licenseRtfEn = Res.Text("license_en.rtf");
            _licenseRtf = Loc.English ? _licenseRtfEn : _licenseRtfZh;
            _payload = Engine.ReadPayload();
            _defaultDir = InstallPaths.DetectExistingDir();
            _startMenuFolder = InstallPaths.DetectExistingStartMenuFolder();

            _pathBox = new TextBox();
            _pathBox.BorderStyle = BorderStyle.None;
            _pathBox.BackColor = CField;
            _pathBox.ForeColor = CText;
            _pathBox.AutoSize = false;
            _pathBox.Font = new Font(UiFam, Px(13f), FontStyle.Regular, GraphicsUnit.Pixel);
            _pathBox.Visible = false;
            _pathBox.TextChanged += delegate { UpdatePathState(); Invalidate(); };
            _pathBox.Enter += delegate { Invalidate(); };
            _pathBox.Leave += delegate { Invalidate(); };
            _pathBox.KeyDown += delegate(object s, KeyEventArgs e)
            {
                if (e.KeyCode == Keys.Enter)
                {
                    e.SuppressKeyPress = true;
                    e.Handled = true;
                    if (_page == Page.Options) TryStartInstall();
                }
                else if (e.KeyCode == Keys.Escape)
                {
                    e.SuppressKeyPress = true;
                    e.Handled = true;
                    Close();
                }
            };
            Controls.Add(_pathBox);

            _menuBox = new TextBox();
            _menuBox.BorderStyle = BorderStyle.None;
            _menuBox.BackColor = CField;
            _menuBox.ForeColor = CText;
            _menuBox.AutoSize = false;
            _menuBox.Font = new Font(UiFam, Px(12.5f), FontStyle.Regular, GraphicsUnit.Pixel);
            _menuBox.Visible = false;
            _menuBox.Text = _startMenuFolder;
            _menuBox.TextChanged += delegate { _startMenuFolder = _menuBox.Text.Trim(); UpdateMenuState(); Invalidate(); };
            _menuBox.Enter += delegate { Invalidate(); };
            _menuBox.Leave += delegate { Invalidate(); };
            _menuBox.KeyDown += delegate(object s, KeyEventArgs e)
            {
                if (e.KeyCode == Keys.Enter)
                {
                    e.SuppressKeyPress = true;
                    e.Handled = true;
                    if (_page == Page.Options) TryStartInstall();
                }
                else if (e.KeyCode == Keys.Escape)
                {
                    e.SuppressKeyPress = true;
                    e.Handled = true;
                    Close();
                }
            };
            Controls.Add(_menuBox);

            _licenseBox = new RichTextBox();
            _licenseBox.BorderStyle = BorderStyle.None;
            _licenseBox.BackColor = CReaderBg;
            _licenseBox.ForeColor = Color.FromArgb(212, 205, 226);
            _licenseBox.ReadOnly = true;
            _licenseBox.ScrollBars = RichTextBoxScrollBars.Vertical;
            _licenseBox.DetectUrls = false;
            _licenseBox.TabStop = false;
            _licenseBox.Visible = false;
            _licenseBox.Font = new Font(UiFam, Px(11.5f), FontStyle.Regular, GraphicsUnit.Pixel);
            try
            {
                if (!string.IsNullOrEmpty(_licenseRtf))
                {
                    _licenseBox.Rtf = _licenseRtf;
                    _licenseBox.SelectAll();
                    _licenseBox.SelectionColor = Color.FromArgb(208, 200, 222);
                    _licenseBox.Select(0, 0);
                }
                else
                {
                    _licenseBox.Text = Loc.T(
                        "ChthollyTeX 最终用户许可协议\n\nCopyright (c) 2026 Error Chtholly. All rights reserved.",
                        "ChthollyTeX End-User License Agreement\n\nCopyright (c) 2026 Error Chtholly. All rights reserved.");
                }
            }
            catch
            {
                _licenseBox.Text = _licenseRtf;
            }
            Controls.Add(_licenseBox);
            _licenseBox.MouseWheel += delegate { InvalidateLicenseScrollSoon(); };
            _licenseBox.VScroll += delegate { InvalidateLicenseScroll(); };
            _licenseBox.KeyUp += delegate { InvalidateLicenseScroll(); };
            _licenseBox.MouseMove += delegate { };

            _licScroll = new BufferedPanel();
            _licScroll.BackColor = CReaderBg;
            _licScroll.Visible = false;
            _licScroll.Paint += OnLicenseScrollPaint;
            _licScroll.MouseDown += OnLicenseScrollMouseDown;
            _licScroll.MouseMove += OnLicenseScrollMouseMove;
            _licScroll.MouseUp += OnLicenseScrollMouseUp;
            _licScroll.MouseEnter += delegate { _licHover = true; _licScroll.Invalidate(); };
            _licScroll.MouseLeave += delegate { _licHover = false; _licScroll.Invalidate(); };
            _licScroll.MouseWheel += OnLicenseScrollWheel;
            Controls.Add(_licScroll);

            string argDir = null;
            for (int i = 0; i < args.Length; i++)
            {
                if (args[i].StartsWith("/D=", StringComparison.OrdinalIgnoreCase))
                    argDir = args[i].Substring(3).Trim('"');
            }
            string initial = argDir;
            if (string.IsNullOrEmpty(initial))
            {
                initial = _defaultDir;
                if (InstallPaths.HasExistingExe(_defaultDir)) initial = _defaultDir;
            }
            _pathBox.Text = initial;
            UpdatePathState();
            UpdateMenuState();
            UpdateChildControls();

            _timer = new System.Windows.Forms.Timer();
            _timer.Interval = 33;
            _timer.Tick += OnTick;
            _timer.Start();
        }

        private static void InitFonts()
        {
            if (FontsReady) return;
            FontsReady = true;
            List<string> names = new List<string>();
            try
            {
                using (InstalledFontCollection fc = new InstalledFontCollection())
                {
                    for (int i = 0; i < fc.Families.Length; i++) names.Add(fc.Families[i].Name);
                }
            }
            catch { }
            UiFam = Pick(names, new string[] { "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", "SimHei" }, "Microsoft YaHei UI");
            DisplayFam = Pick(names, new string[] { "Bahnschrift", "Segoe UI Semibold", "Segoe UI", "Arial" }, "Segoe UI");
            SerifFam = Pick(names, new string[] { "Georgia", "Times New Roman", "Cambria" }, "Georgia");
            MonoFam = Pick(names, new string[] { "Cascadia Code", "Consolas", "Courier New" }, "Consolas");
        }

        private static string Pick(List<string> installed, string[] prefs, string fallback)
        {
            for (int i = 0; i < prefs.Length; i++)
                if (installed.Contains(prefs[i])) return prefs[i];
            return fallback;
        }

        protected override CreateParams CreateParams
        {
            get
            {
                CreateParams cp = base.CreateParams;
                cp.ClassStyle |= 0x20000;
                return cp;
            }
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            try
            {
                int round = 2;
                DwmSetWindowAttribute(Handle, 33, ref round, 4);
                int dark = 1;
                DwmSetWindowAttribute(Handle, 20, ref dark, 4);
                if (_licenseBox != null && _licenseBox.IsHandleCreated)
                    SetWindowTheme(_licenseBox.Handle, "DarkMode_Explorer", null);
            }
            catch { }
        }

        private int Px(float logical) { return (int)Math.Round(logical * _scale); }
        private float S(float logical) { return logical * _scale; }
        private PointF Pt(float x, float y) { return new PointF(S(x), S(y)); }
        private RectangleF R(float x, float y, float w, float h) { return new RectangleF(S(x), S(y), S(w), S(h)); }

        private Font F(string fam, float px, FontStyle style)
        {
            return new Font(fam, Px(px), style, GraphicsUnit.Pixel);
        }

        private GraphicsPath RoundRect(float x, float y, float w, float h, float r)
        {
            GraphicsPath p = new GraphicsPath();
            float sx = S(x), sy = S(y), sw = S(w), sh = S(h), sr = S(r);
            if (sr > sw / 2f) sr = sw / 2f;
            if (sr > sh / 2f) sr = sh / 2f;
            float d = sr * 2f;
            if (sr <= 0.01f)
            {
                p.AddRectangle(new RectangleF(sx, sy, sw, sh));
                return p;
            }
            p.AddArc(sx, sy, d, d, 180, 90);
            p.AddArc(sx + sw - d, sy, d, d, 270, 90);
            p.AddArc(sx + sw - d, sy + sh - d, d, d, 0, 90);
            p.AddArc(sx, sy + sh - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }

        private void FillRound(Graphics g, float x, float y, float w, float h, float r, Color color)
        {
            using (GraphicsPath p = RoundRect(x, y, w, h, r))
            using (SolidBrush b = new SolidBrush(color))
                g.FillPath(b, p);
        }

        private void FillRoundGrad(Graphics g, float x, float y, float w, float h, float r, Color c1, Color c2, float angle)
        {
            using (GraphicsPath p = RoundRect(x, y, w, h, r))
            using (LinearGradientBrush b = new LinearGradientBrush(R(x, y, w, h), c1, c2, angle))
                g.FillPath(b, p);
        }

        private void DrawRound(Graphics g, float x, float y, float w, float h, float r, Color color, float width)
        {
            using (GraphicsPath p = RoundRect(x, y, w, h, r))
            using (Pen pen = new Pen(color, S(width)))
                g.DrawPath(pen, p);
        }

        private void DrawGlow(Graphics g, float x, float y, float w, float h, Color color)
        {
            using (GraphicsPath gp = new GraphicsPath())
            {
                gp.AddEllipse(R(x, y, w, h));
                using (PathGradientBrush pb = new PathGradientBrush(gp))
                {
                    pb.CenterColor = color;
                    pb.SurroundColors = new Color[] { Color.FromArgb(0, color.R, color.G, color.B) };
                    g.FillPath(pb, gp);
                }
            }
        }

        private void Txt(Graphics g, string text, Font font, Color color, float x, float y, float w, float h)
        {
            Txt(g, text, font, color, x, y, w, h, StringAlignment.Near, StringAlignment.Near, false, false);
        }

        private void Txt(Graphics g, string text, Font font, Color color, float x, float y, float w, float h,
            StringAlignment align, StringAlignment lineAlign, bool wrap, bool ellipsis)
        {
            if (text == null) return;
            using (StringFormat sf = new StringFormat(StringFormat.GenericTypographic))
            using (SolidBrush b = new SolidBrush(color))
            {
                sf.Alignment = align;
                sf.LineAlignment = lineAlign;
                sf.FormatFlags |= StringFormatFlags.MeasureTrailingSpaces;
                if (!wrap) sf.FormatFlags |= StringFormatFlags.NoWrap;
                if (ellipsis)
                {
                    sf.Trimming = StringTrimming.EllipsisCharacter;
                    sf.FormatFlags |= StringFormatFlags.NoWrap;
                }
                g.DrawString(text, font, b, R(x, y, w, h), sf);
            }
        }

        private void TxtC(Graphics g, string text, Font font, Color color, float x, float y, float w, float h)
        {
            Txt(g, text, font, color, x, y, w, h, StringAlignment.Center, StringAlignment.Center, false, false);
        }

        private void TxtR(Graphics g, string text, Font font, Color color, float x, float y, float w, float h)
        {
            Txt(g, text, font, color, x, y, w, h, StringAlignment.Far, StringAlignment.Near, false, false);
        }

        private void DrawCheck(Graphics g, float cx, float cy, float size, Color color, float width)
        {
            using (Pen p = new Pen(color, S(width)))
            {
                p.StartCap = LineCap.Round;
                p.EndCap = LineCap.Round;
                p.LineJoin = LineJoin.Round;
                PointF[] pts = new PointF[] {
                    Pt(cx - size * 0.36f, cy + size * 0.02f),
                    Pt(cx - size * 0.08f, cy + size * 0.29f),
                    Pt(cx + size * 0.42f, cy - size * 0.26f)
                };
                g.DrawLines(p, pts);
            }
        }

        private string KeyAt(PointF p)
        {
            foreach (KeyValuePair<string, RectangleF> kv in _hit)
            {
                if (kv.Value.Contains(p)) return kv.Key;
            }
            return null;
        }

        private void Register(string key, float x, float y, float w, float h)
        {
            _hit[key] = new RectangleF(x, y, w, h);
        }

        private void DrawButton(Graphics g, string key, string label, float x, float y, float w, float h, int style, bool enabled)
        {
            bool hover = enabled && _hover == key;
            if (enabled) Register(key, x, y, w, h);
            if (style == 0)
            {
                if (enabled)
                {
                    FillRound(g, x, y + 3f, w, h, 13f, Color.FromArgb(45, 0, 0, 0));
                    Color c1 = hover ? Color.FromArgb(253, 232, 195) : Color.FromArgb(243, 214, 170);
                    Color c2 = hover ? Color.FromArgb(232, 180, 114) : Color.FromArgb(209, 156, 96);
                    FillRoundGrad(g, x, y, w, h, 12f, c1, c2, 0f);
                    DrawRound(g, x, y, w, h, 12f, Color.FromArgb(96, 255, 246, 224), 1f);
                    using (Font f = F(UiFam, 13.5f, FontStyle.Bold))
                        TxtC(g, label, f, CInk, x, y - 1f, w, h);
                }
                else
                {
                    FillRound(g, x, y, w, h, 12f, Color.FromArgb(34, 33, 54));
                    DrawRound(g, x, y, w, h, 12f, Color.FromArgb(54, 51, 82), 1f);
                    using (Font f = F(UiFam, 13.5f, FontStyle.Bold))
                        TxtC(g, label, f, Color.FromArgb(103, 97, 128), x, y - 1f, w, h);
                }
            }
            else if (style == 1)
            {
                FillRound(g, x, y, w, h, 12f, hover ? Color.FromArgb(34, 255, 255, 255) : Color.FromArgb(16, 255, 255, 255));
                DrawRound(g, x, y, w, h, 12f, hover ? Color.FromArgb(130, 243, 214, 170) : Color.FromArgb(40, 255, 255, 255), 1f);
                using (Font f = F(UiFam, 12.5f, FontStyle.Bold))
                    TxtC(g, label, f, enabled ? (hover ? Color.FromArgb(255, 247, 234) : Color.FromArgb(232, 226, 242)) : CFaint, x, y - 1f, w, h);
            }
            else
            {
                if (hover)
                    FillRound(g, x, y, w, h, 12f, Color.FromArgb(18, 255, 255, 255));
                using (Font f = F(UiFam, 12.5f, FontStyle.Regular))
                    TxtC(g, label, f, hover ? CText : Color.FromArgb(178, 171, 198), x, y - 1f, w, h);
            }
        }

        private void DrawEyebrow(Graphics g, string text)
        {
            FillRound(g, 320f, 59f, 118f, 22f, 11f, Color.FromArgb(24, 243, 214, 170));
            DrawRound(g, 320f, 59f, 118f, 22f, 11f, Color.FromArgb(58, 243, 214, 170), 1f);
            using (SolidBrush b = new SolidBrush(CGold))
                g.FillEllipse(b, R(332f, 67.5f, 5f, 5f));
            using (Font f = F(UiFam, 10f, FontStyle.Bold))
                Txt(g, text, f, Color.FromArgb(232, 205, 158), 344f, 62f, 90f, 16f);
        }

        private void DrawDivider(Graphics g)
        {
            using (LinearGradientBrush lb = new LinearGradientBrush(R(320f, 474f, 508f, 1f),
                Color.FromArgb(0, 255, 255, 255), Color.FromArgb(34, 255, 255, 255), 0f))
            using (Pen p = new Pen(lb, S(1f)))
                g.DrawLine(p, S(320f), S(474f), S(828f), S(474f));
        }

        private void DrawCard(Graphics g, float x, float y, float w, float h, Color fill, Color border)
        {
            FillRound(g, x, y + 3f, w, h, 14f, Color.FromArgb(34, 0, 0, 0));
            FillRound(g, x, y, w, h, 14f, fill);
            DrawRound(g, x, y, w, h, 14f, border, 1f);
        }

        private void DrawFeatureIcon(Graphics g, int kind, float cx, float cy, Color accent)
        {
            using (Pen pen = new Pen(accent, S(1.8f)))
            {
                pen.StartCap = LineCap.Round;
                pen.EndCap = LineCap.Round;
                pen.LineJoin = LineJoin.Round;
                if (kind == 0)
                {
                    // lightweight: three tapered bars
                    g.DrawLine(pen, S(cx - 7f), S(cy - 5f), S(cx + 7f), S(cy - 5f));
                    g.DrawLine(pen, S(cx - 5f), S(cy), S(cx + 5f), S(cy));
                    g.DrawLine(pen, S(cx - 3f), S(cy + 5f), S(cx + 3f), S(cy + 5f));
                }
                else if (kind == 1)
                {
                    // editor: code brackets and slash
                    g.DrawLines(pen, new PointF[] { Pt(cx - 1f, cy - 6f), Pt(cx - 7f, cy), Pt(cx - 1f, cy + 6f) });
                    g.DrawLines(pen, new PointF[] { Pt(cx + 1f, cy - 6f), Pt(cx + 7f, cy), Pt(cx + 1f, cy + 6f) });
                    g.DrawLine(pen, S(cx + 2.5f), S(cy - 7f), S(cx - 2.5f), S(cy + 7f));
                }
                else
                {
                    // PDF page with folded corner and a markup stroke
                    g.DrawLines(pen, new PointF[] {
                        Pt(cx - 5f, cy - 7f), Pt(cx + 2f, cy - 7f), Pt(cx + 6f, cy - 3f),
                        Pt(cx + 6f, cy + 7f), Pt(cx - 5f, cy + 7f), Pt(cx - 5f, cy - 7f) });
                    g.DrawLine(pen, S(cx - 2f), S(cy + 1f), S(cx + 3f), S(cy + 1f));
                    g.DrawLine(pen, S(cx - 2f), S(cy + 4f), S(cx + 1.5f), S(cy + 4f));
                }
            }
        }

        private void DrawStepPill(Graphics g)
        {
            int step = _page == Page.Welcome ? 1 : (_page == Page.License ? 2 : (_page == Page.Options ? 3 : 0));
            if (step <= 0) return;
            float x = 604f, y = 11f, w = 198f, h = 26f;
            FillRound(g, x, y, w, h, 13f, Color.FromArgb(15, 255, 255, 255));
            DrawRound(g, x, y, w, h, 13f, Color.FromArgb(34, 255, 255, 255), 1f);
            using (Font f = F(UiFam, 10.5f, FontStyle.Bold))
                Txt(g, Loc.T("步骤 " + step + " / 3", "Step " + step + " / 3"), f, Color.FromArgb(206, 198, 224), x + 14f, y, 76f, h, StringAlignment.Near, StringAlignment.Center, false, false);
            for (int i = 0; i < 3; i++)
            {
                float sx = x + 94f + i * 32f;
                bool done = i < step - 1;
                bool active = i == step - 1;
                Color fill = active ? CGold : (done ? Color.FromArgb(160, 232, 194, 142) : Color.FromArgb(34, 255, 255, 255));
                FillRound(g, sx, y + 11f, 26f, 4f, 2f, fill);
            }
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
            g.InterpolationMode = InterpolationMode.HighQualityBicubic;
            _hit.Clear();

            DrawBackdrop(g);
            DrawRail(g);
            DrawChrome(g);

            switch (_page)
            {
                case Page.Welcome: DrawWelcome(g); break;
                case Page.License: DrawLicense(g); break;
                case Page.Options: DrawOptions(g); break;
                case Page.Progress: DrawProgress(g); break;
                case Page.Finish: DrawFinish(g); break;
                case Page.Error: DrawError(g); break;
            }

            if (_overlay == 1) DrawOverlay(g);
            if (_pathBox.Visible)
            {
                using (Pen p = new Pen(_pathBox.Focused ? CGold : Color.FromArgb(72, 68, 108), S(_pathBox.Focused ? 1.7f : 1.1f)))
                using (GraphicsPath path = RoundRect(320f, 162f, 394f, 38f, 11f))
                    g.DrawPath(p, path);
            }
        }

        private void DrawBackdrop(Graphics g)
        {
            using (LinearGradientBrush b = new LinearGradientBrush(R(0, 0, DesignW, DesignH),
                Color.FromArgb(9, 11, 21), Color.FromArgb(18, 19, 37), 70f))
                g.FillRectangle(b, R(0, 0, DesignW, DesignH));

            DrawGlow(g, 590f, -180f, 560f, 440f, Color.FromArgb(46, 86, 148, 178));
            DrawGlow(g, 470f, 330f, 540f, 440f, Color.FromArgb(40, 124, 80, 176));
            DrawGlow(g, 760f, 200f, 380f, 380f, Color.FromArgb(26, 214, 160, 104));

            using (SolidBrush dot = new SolidBrush(Color.FromArgb(13, 255, 255, 255)))
            {
                for (int ix = 0; ix < 16; ix++)
                {
                    for (int iy = 0; iy < 18; iy++)
                        g.FillEllipse(dot, R(318f + ix * 34f, 48f + iy * 30f, 1.5f, 1.5f));
                }
            }
        }

        private void DrawRail(Graphics g)
        {
            using (LinearGradientBrush b = new LinearGradientBrush(R(0, 0, RailW, DesignH),
                Color.FromArgb(23, 26, 47), Color.FromArgb(8, 10, 20), 90f))
                g.FillRectangle(b, R(0, 0, RailW, DesignH));

            DrawGlow(g, -150f, -170f, 500f, 440f, Color.FromArgb(76, 112, 72, 148));
            DrawGlow(g, 110f, 338f, 380f, 340f, Color.FromArgb(52, 58, 146, 152));
            DrawGlow(g, -40f, 210f, 260f, 260f, Color.FromArgb(22, 226, 170, 108));

            // subtle orbit rings behind the brand tile
            using (Pen ring1 = new Pen(Color.FromArgb(18, 243, 214, 170), S(1f)))
            using (Pen ring2 = new Pen(Color.FromArgb(12, 255, 255, 255), S(1f)))
            {
                g.DrawEllipse(ring1, R(70f - 58f, 74f - 58f, 116f, 116f));
                g.DrawEllipse(ring2, R(70f - 78f, 74f - 78f, 156f, 156f));
            }

            using (LinearGradientBrush lb = new LinearGradientBrush(R(0, 0, 1, DesignH),
                Color.FromArgb(0, 243, 214, 170), Color.FromArgb(90, 243, 214, 170), 90f))
            using (Pen p = new Pen(lb, S(1f)))
                g.DrawLine(p, S(RailW), S(0), S(RailW), S(DesignH));

            // logo tile
            FillRound(g, 32f, 36f, 76f, 76f, 20f, Color.FromArgb(22, 255, 255, 255));
            DrawRound(g, 32f, 36f, 76f, 76f, 20f, Color.FromArgb(78, 243, 214, 170), 1f);
            if (_logo != null)
                g.DrawImage(_logo, R(41f, 45f, 58f, 58f));

            using (Font f = F(DisplayFam, 21f, FontStyle.Bold))
                Txt(g, "ChthollyTeX", f, CText, 34f, 126f, 226f, 32f);

            // version badge
            FillRound(g, 34f, 160f, 132f, 22f, 11f, Color.FromArgb(28, 243, 214, 170));
            DrawRound(g, 34f, 160f, 132f, 22f, 11f, Color.FromArgb(82, 243, 214, 170), 1f);
            using (Font f = F(UiFam, 9.5f, FontStyle.Bold))
                TxtC(g, "v1.4.3  ·  STABLE", f, Color.FromArgb(243, 216, 173), 34f, 159.5f, 132f, 22f);

            using (Font f = F(SerifFam, 50f, FontStyle.Italic))
            using (LinearGradientBrush gb = new LinearGradientBrush(R(32f, 184f, 210f, 60f),
                Color.FromArgb(255, 242, 214), CGoldDeep, 0f))
            using (StringFormat sf = new StringFormat(StringFormat.GenericTypographic))
            {
                sf.FormatFlags |= StringFormatFlags.NoWrap;
                g.DrawString("Volta", f, gb, R(31f, 181f, 210f, 62f), sf);
            }

            using (LinearGradientBrush hb = new LinearGradientBrush(R(36f, 250f, 216f, 1f),
                Color.FromArgb(165, 232, 194, 142), Color.FromArgb(12, 232, 194, 142), 0f))
            using (Pen p = new Pen(hb, S(1f)))
                g.DrawLine(p, S(36f), S(250f), S(252f), S(250f));

            using (Font f = F(UiFam, 10.2f, FontStyle.Regular))
                Txt(g, Loc.T("轻量一体 · 离线排版工作台", "Lightweight · offline typesetting"),
                    f, Color.FromArgb(190, 182, 210), 36f, 258f, 220f, 18f);

            string[] feats = new string[] {
                Loc.T("精简 TinyTeX · 约 1 GB", "Slim TinyTeX · ~1 GB"),
                Loc.T("40 套模板 · 9 套期刊模板", "40 templates · 9 journal suites"),
                Loc.T("PDF 阅读 · 搜索 · 标注", "PDF read · search · annotate"),
                Loc.T("补全提示 · 规则化 · 六套主题", "Completion · format · 6 themes")
            };
            using (Font f = F(UiFam, 10.8f, FontStyle.Regular))
            using (SolidBrush dot = new SolidBrush(CGold))
            using (SolidBrush tb = new SolidBrush(Color.FromArgb(220, 213, 232)))
            {
                float y = 296f;
                for (int i = 0; i < feats.Length; i++)
                {
                    using (SolidBrush halo = new SolidBrush(Color.FromArgb(46, 243, 214, 170)))
                        g.FillEllipse(halo, R(36f, y + 4f, 9f, 9f));
                    g.FillEllipse(dot, R(38.5f, y + 6.5f, 4f, 4f));
                    g.DrawString(feats[i], f, tb, R(53f, y, 204f, 18f));
                    y += 27f;
                }
            }

            using (Pen p = new Pen(Color.FromArgb(24, 255, 255, 255), S(1f)))
                g.DrawLine(p, S(36f), S(468f), S(250f), S(468f));
            using (Font f = F(UiFam, 10.5f, FontStyle.Bold))
                Txt(g, "Error Chtholly", f, Color.FromArgb(218, 210, 231), 36f, 482f, 210f, 16f);
            using (Font f = F(UiFam, 9f, FontStyle.Regular))
                Txt(g, "© 2026 · ChthollyTeX Studio", f, Color.FromArgb(126, 119, 152), 36f, 501f, 220f, 14f);
        }

        private bool ShowLangToggle()
        {
            return _page == Page.Welcome || _page == Page.License || _page == Page.Options || _page == Page.Finish;
        }

        private void DrawLangToggle(Graphics g)
        {
            if (!ShowLangToggle()) return;
            float x = 520f, y = 11f, w = 72f, h = 26f;
            FillRound(g, x, y, w, h, 13f, Color.FromArgb(15, 255, 255, 255));
            DrawRound(g, x, y, w, h, 13f, Color.FromArgb(40, 255, 255, 255), 1f);
            float hw = w / 2f;
            float sx = Loc.English ? x + hw : x;
            string activeKey = Loc.English ? "lang_en" : "lang_zh";
            FillRound(g, sx + 2f, y + 2f, hw - 4f, h - 4f, 11f,
                _hover == activeKey ? Color.FromArgb(42, 243, 214, 170) : Color.FromArgb(28, 243, 214, 170));
            Color zhCol = Loc.English ? Color.FromArgb(156, 148, 180) : Color.FromArgb(243, 216, 173);
            Color enCol = Loc.English ? Color.FromArgb(243, 216, 173) : Color.FromArgb(156, 148, 180);
            if (_hover == "lang_zh") zhCol = Loc.English ? CText : Color.FromArgb(255, 242, 214);
            if (_hover == "lang_en") enCol = Loc.English ? Color.FromArgb(255, 242, 214) : CText;
            using (Font f = F(UiFam, 10f, FontStyle.Bold))
            {
                TxtC(g, "中", f, zhCol, x, y - 1f, hw, h);
                TxtC(g, "EN", f, enCol, x + hw, y - 1f, hw, h);
            }
            Register("lang_zh", x, y, hw, h);
            Register("lang_en", x + hw, y, hw, h);
        }

        private void LoadLicenseText()
        {
            if (_licenseBox == null) return;
            _licenseRtf = Loc.English ? _licenseRtfEn : _licenseRtfZh;
            bool applied = false;
            if (!string.IsNullOrEmpty(_licenseRtf))
            {
                try
                {
                    _licenseBox.Rtf = _licenseRtf;
                    applied = true;
                }
                catch { applied = false; }
            }
            if (!applied)
            {
                _licenseBox.Text = Loc.T(
                    "ChthollyTeX 最终用户许可协议\n\nCopyright (c) 2026 Error Chtholly. All rights reserved.",
                    "ChthollyTeX End-User License Agreement\n\nCopyright (c) 2026 Error Chtholly. All rights reserved.");
            }
            try
            {
                _licenseBox.SelectAll();
                _licenseBox.SelectionColor = Color.FromArgb(208, 200, 222);
                _licenseBox.Select(0, 0);
            }
            catch { }
        }

        private void ApplyLanguage(bool english)
        {
            if (Loc.English == english) return;
            Loc.English = english;
            Text = Loc.T("ChthollyTeX 安装程序", "ChthollyTeX Setup");
            _launchError = "";
            LoadLicenseText();
            UpdatePathState();
            _hover = null;
            Invalidate();
        }

        private void DrawChrome(Graphics g)
        {
            using (Font f = F(UiFam, 11f, FontStyle.Regular))
                Txt(g, Loc.T("ChthollyTeX 安装程序", "ChthollyTeX Setup"), f, Color.FromArgb(148, 141, 172), 320f, 16f, 196f, 18f);

            DrawLangToggle(g);
            DrawStepPill(g);

            bool allowClose = !(_page == Page.Progress && _isBusy && _overlay == 0);
            if (allowClose)
            {
                Register("chrome_close", 812f, 10f, 32f, 32f);
                bool hov = _hover == "chrome_close";
                if (hov)
                    FillRound(g, 813f, 11f, 30f, 30f, 15f, Color.FromArgb(26, 255, 255, 255));
                Color cc = hov ? CText : Color.FromArgb(156, 148, 180);
                using (Pen p = new Pen(cc, S(1.6f)))
                {
                    p.StartCap = LineCap.Round;
                    p.EndCap = LineCap.Round;
                    g.DrawLine(p, S(824f), S(22f), S(832f), S(30f));
                    g.DrawLine(p, S(832f), S(22f), S(824f), S(30f));
                }
            }
        }

        private void DrawWelcome(Graphics g)
        {
            DrawEyebrow(g, Loc.T("安装向导", "Setup Wizard"));
            using (Font f = F(UiFam, 27f, FontStyle.Bold))
                Txt(g, Loc.T("欢迎使用 ChthollyTeX", "Welcome to ChthollyTeX"), f, CText, 320f, 82f, ContentW, 40f);
            using (Font f = F(UiFam, 11.5f, FontStyle.Regular))
                Txt(g, Loc.T("v1.4.3 · Volta 稳定版    |    轻量一体 · 本地离线 · 免配置",
                    "v1.4.3 · Volta Stable    |    All-in-one · Offline · Zero setup"),
                    f, Color.FromArgb(214, 194, 160), 320f, 124f, ContentW, 20f);
            using (Font f = F(UiFam, 11.8f, FontStyle.Regular))
                Txt(g, Loc.T(
                    "约 1 GB 集成精简 TinyTeX 离线引擎、40 套模板与可标注 PDF 工作区，\n相较数 GB 级完整 TeX Live 更轻便，安装后即可离线排版。",
                    "About 1 GB bundles a slim TinyTeX engine, 40 templates\nand an annotatable PDF workspace — far lighter than a multi-GB TeX Live\ninstall, with everything ready to typeset offline."), f,
                    Color.FromArgb(200, 193, 218), 320f, 153f, 508f, 58f, StringAlignment.Near, StringAlignment.Near, true, false);

            string[] titles = new string[] {
                Loc.T("轻量一体", "Lightweight"),
                Loc.T("编辑顺手", "Smart editing"),
                Loc.T("PDF 可标注", "PDF markup")
            };
            string[] descs = new string[] {
                Loc.T("约 1 GB\n精简 TinyTeX 引擎，\n离线即可排版。",
                    "Slim ~1 GB\nTinyTeX engine.\nTypeset offline."),
                Loc.T("补全提示、环境\n高亮与结构一键\n规则化。",
                    "Completion, syntax\nhighlight and one-\nclick formatting."),
                Loc.T("阅读、搜索、圈画\n批注 PDF，支持\n扁平化导出。",
                    "Read, search and\nannotate PDFs.\nFlatten on export.")
            };
            Color[] accents = new Color[] { CGold, CViolet, CTeal };
            float cy = 232f, ch = 146f, cw = 162f, gap = 11f;
            using (Font nf = F(MonoFam, 9f, FontStyle.Bold))
            using (Font tf = F(UiFam, 13.5f, FontStyle.Bold))
            using (Font df = F(UiFam, 10.4f, FontStyle.Regular))
            {
                for (int i = 0; i < 3; i++)
                {
                    float x = 320f + i * (cw + gap);
                    Color ac = accents[i];
                    DrawCard(g, x, cy, cw, ch, Color.FromArgb(20, 22, 42), Color.FromArgb(50, 49, 80));
                    FillRound(g, x + 14f, cy + 14f, 30f, 30f, 10f, Color.FromArgb(30, ac.R, ac.G, ac.B));
                    DrawRound(g, x + 14f, cy + 14f, 30f, 30f, 10f, Color.FromArgb(84, ac.R, ac.G, ac.B), 1f);
                    DrawFeatureIcon(g, i, x + 29f, cy + 29f, ac);
                    TxtR(g, "0" + (i + 1), nf, Color.FromArgb(112, 106, 140), x + cw - 42f, cy + 21f, 28f, 14f);
                    using (SolidBrush tb = new SolidBrush(CText))
                        g.DrawString(titles[i], tf, tb, R(x + 14f, cy + 54f, cw - 28f, 22f));
                    using (SolidBrush db = new SolidBrush(Color.FromArgb(172, 165, 196)))
                        g.DrawString(descs[i], df, db, R(x + 14f, cy + 82f, cw - 28f, 54f));
                }
            }

            using (SolidBrush dot = new SolidBrush(CGold))
                g.FillEllipse(dot, R(321f, 400f, 4f, 4f));
            using (Font f = F(UiFam, 10.2f, FontStyle.Regular))
                Txt(g, Loc.T(
                    "安装包已内置 40 套模板（含 9 套期刊）· 全程离线 · 数据只保存在本机",
                    "40 templates incl. 9 journal suites · Offline · Data stays on this device"),
                    f, Color.FromArgb(152, 145, 176), 334f, 392f, 490f, 20f);

            DrawDivider(g);
            DrawButton(g, "welcome_cancel", Loc.T("退出", "Exit"), 560f, 490f, 86f, 42f, 2, true);
            DrawButton(g, "welcome_next", Loc.T("继续  →", "Continue  →"), 658f, 490f, 170f, 42f, 0, true);
            using (Font f = F(UiFam, 10f, FontStyle.Regular))
                Txt(g, Loc.T("按 Enter 键继续", "Press Enter to continue"), f, Color.FromArgb(124, 117, 148), 320f, 502f, 200f, 18f);
        }

        private void DrawLicense(Graphics g)
        {
            DrawEyebrow(g, Loc.T("许可协议", "License"));
            using (Font f = F(UiFam, 24f, FontStyle.Bold))
                Txt(g, Loc.T("请阅读并同意许可条款", "Read and accept the license"), f, CText, 320f, 82f, ContentW, 34f);
            using (Font f = F(UiFam, 11.5f, FontStyle.Regular))
                Txt(g, Loc.T("ChthollyTeX 最终用户许可协议与第三方组件声明",
                    "ChthollyTeX End-User License and Third-Party Notices"), f, Color.FromArgb(160, 152, 182), 320f, 121f, ContentW, 18f);

            DrawCard(g, 320f, 148f, 508f, 286f, CReaderBg, Color.FromArgb(52, 50, 82));

            Register("lic_check", 320f, 440f, 470f, 34f);
            float bx = 320f, by = 447f, bs = 20f;
            bool ch = _licenseAccepted;
            if (ch)
            {
                using (GraphicsPath p = RoundRect(bx, by, bs, bs, 6f))
                using (LinearGradientBrush b = new LinearGradientBrush(R(bx, by, bs, bs),
                    Color.FromArgb(243, 214, 170), Color.FromArgb(214, 166, 108), 45f))
                    g.FillPath(b, p);
                DrawCheck(g, bx + bs / 2f, by + bs / 2f, bs * 0.72f, Color.FromArgb(30, 18, 32), 2f);
            }
            else
            {
                FillRound(g, bx, by, bs, bs, 6f, Color.FromArgb(18, 17, 34));
                DrawRound(g, bx, by, bs, bs, 6f, _hover == "lic_check" ? CGold : Color.FromArgb(95, 84, 128), 1.3f);
            }
            using (Font f = F(UiFam, 12f, FontStyle.Regular))
                Txt(g, Loc.T("我已阅读并同意最终用户许可协议",
                    "I have read and accept the End-User License Agreement"),
                    f, Color.FromArgb(232, 226, 242), 350f, 445f, 450f, 26f);

            DrawDivider(g);
            DrawButton(g, "lic_back", Loc.T("上一步", "Back"), 320f, 490f, 102f, 42f, 1, true);
            DrawButton(g, "lic_next", Loc.T("下一步  →", "Next  →"), 690f, 490f, 138f, 42f, 0, _licenseAccepted);
        }

        private void DrawOptions(Graphics g)
        {
            DrawEyebrow(g, Loc.T("安装选项", "Setup options"));
            using (Font f = F(UiFam, 24f, FontStyle.Bold))
                Txt(g, Loc.T("选择安装位置与组件", "Choose install location & components"), f, CText, 320f, 82f, ContentW, 34f);
            using (Font f = F(UiFam, 11.5f, FontStyle.Regular))
                Txt(g, Loc.T("内置精简 TinyTeX 与 40 套模板（含 9 套期刊），约需 1.0 GB。",
                    "Slim TinyTeX and 40 templates (9 journal suites). About 1.0 GB disk space."),
                    f, Color.FromArgb(170, 163, 194), 320f, 120f, ContentW, 20f);

            using (Font f = F(UiFam, 10.5f, FontStyle.Regular))
                Txt(g, Loc.T("安装文件夹", "Install folder"), f, CMuted, 320f, 143f, 220f, 16f);

            FillRound(g, 320f, 162f, 394f, 38f, 11f, CField);
            DrawRound(g, 320f, 162f, 394f, 38f, 11f, Color.FromArgb(72, 68, 108), 1f);
            DrawButton(g, "opt_browse", Loc.T("浏览…", "Browse…"), 724f, 162f, 104f, 38f, 1, true);

            bool pathOk = string.IsNullOrEmpty(_pathError);
            if (!pathOk)
            {
                using (Font f = F(UiFam, 10.2f, FontStyle.Regular))
                    Txt(g, _pathError, f, CDanger, 320f, 204f, 508f, 18f, StringAlignment.Near, StringAlignment.Near, false, true);
            }
            else
            {
                string freeText = _freeBytes >= 0
                    ? Loc.T("可用空间 " + InstallPaths.FmtBytes(_freeBytes) + "   ·   所需约 1.0 GB",
                        "Free " + InstallPaths.FmtBytes(_freeBytes) + "   ·   About 1.0 GB required")
                    : Loc.T("所需空间约 1.0 GB", "About 1.0 GB required");
                using (Font f = F(UiFam, 10.2f, FontStyle.Regular))
                    Txt(g, freeText, f, Color.FromArgb(158, 151, 182), 320f, 204f, 410f, 18f);
                bool differs = false;
                try { differs = !string.Equals(_normDir, InstallPaths.Normalize(_defaultDir), StringComparison.OrdinalIgnoreCase); } catch { }
                if (differs)
                {
                    Register("opt_reset", 736f, 201f, 92f, 22f);
                    using (Font f = F(UiFam, 10.2f, FontStyle.Regular))
                        TxtR(g, Loc.T("恢复默认", "Reset default"), f, _hover == "opt_reset" ? CGold : CMuted, 736f, 204f, 92f, 18f);
                }
            }

            using (Font f = F(UiFam, 11.2f, FontStyle.Bold))
                Txt(g, Loc.T("安装组件", "Components"), f, Color.FromArgb(220, 213, 232), 320f, 229f, 150f, 16f);
            using (Font f = F(UiFam, 9.6f, FontStyle.Regular))
                TxtR(g, Loc.T("主程序与离线排版引擎为必需组件", "Core app and offline engine are always installed"),
                    f, Color.FromArgb(140, 133, 164), 520f, 230f, 308f, 15f);

            DrawOptionCard(g, "opt_desktop", 320f, 248f, 250f, 47f, _optDesktop,
                Loc.T("桌面快捷方式", "Desktop shortcut"),
                Loc.T("创建桌面启动图标", "Create a desktop shortcut"));
            DrawOptionCard(g, "opt_startmenu", 578f, 248f, 250f, 47f, _optStartMenu,
                Loc.T("开始菜单快捷方式", "Start menu shortcuts"),
                Loc.T("快捷方式、说明与卸载入口", "Shortcuts, guide & uninstall entry"));
            DrawOptionCard(g, "opt_assoc", 320f, 301f, 250f, 47f, _optAssoc,
                Loc.T("关联 .tex 文件", "Associate .tex files"),
                Loc.T("默认用 ChthollyTeX 打开 .tex", "Open .tex files with ChthollyTeX"));
            DrawOptionCard(g, "opt_context", 578f, 301f, 250f, 47f, _optContext,
                Loc.T("文件夹右键菜单", "Folder context menu"),
                Loc.T("右键「用 ChthollyTeX 打开」", "Open with ChthollyTeX from folders"));

            using (Font f = F(UiFam, 10.5f, FontStyle.Regular))
                Txt(g, Loc.T("开始菜单文件夹名称", "Start Menu folder name"), f, CMuted, 320f, 356f, 260f, 16f);
            FillRound(g, 320f, 375f, 250f, 34f, 10f, CField);
            Color menuBorder = !_optStartMenu ? Color.FromArgb(48, 45, 74)
                : (_menuBox != null && _menuBox.Focused ? CGold : Color.FromArgb(72, 68, 108));
            DrawRound(g, 320f, 375f, 250f, 34f, 10f, menuBorder, (_menuBox != null && _menuBox.Focused && _optStartMenu) ? 1.7f : 1f);
            string menuHint;
            Color menuHintColor;
            if (_optStartMenu && !string.IsNullOrEmpty(_menuError))
            {
                menuHint = _menuError;
                menuHintColor = CDanger;
            }
            else if (_optStartMenu)
            {
                menuHint = Loc.T("快捷方式创建在此名称下，卸载时自动清理。", "Shortcuts are created under this name and removed on uninstall.");
                menuHintColor = Color.FromArgb(146, 139, 168);
            }
            else
            {
                menuHint = Loc.T("未启用开始菜单快捷方式，此项不生效。", "Start Menu shortcuts are disabled; this name is not used.");
                menuHintColor = Color.FromArgb(126, 119, 150);
            }
            using (Font f = F(UiFam, 9.5f, FontStyle.Regular))
                Txt(g, menuHint, f, menuHintColor, 584f, 375f, 244f, 32f, StringAlignment.Near, StringAlignment.Near, true, false);

            bool valid = pathOk && string.IsNullOrEmpty(_menuError);
            float cardY = 417f;
            if (valid && _hasUserData)
            {
                DrawCard(g, 320f, cardY, 508f, 44f, Color.FromArgb(24, 236, 203, 150), Color.FromArgb(70, 243, 214, 170));
                Register("opt_prefs", 320f, cardY, 508f, 44f);
                using (Font f = F(UiFam, 12.2f, FontStyle.Bold))
                    Txt(g, Loc.T("保留已有偏好设置", "Keep existing preferences"), f, CText, 336f, cardY + 5f, 360f, 18f);
                string desc = _keepPrefs
                    ? Loc.T("保留主题、编辑器设置、学习记录与历史偏好（userdata）。",
                        "Keep themes, editor settings, learning records and preferences (userdata).")
                    : Loc.T("安装时清除该目录下的 userdata，不影响论文工程。",
                        "Delete userdata in this folder; paper projects are not affected.");
                using (Font f = F(UiFam, 9.4f, FontStyle.Regular))
                    Txt(g, desc, f, _keepPrefs ? Color.FromArgb(178, 171, 200) : Color.FromArgb(255, 184, 150), 336f, cardY + 23f, 410f, 16f, StringAlignment.Near, StringAlignment.Near, false, true);
                DrawToggle(g, 764f, cardY + 10f, 44f, 24f, _keepPrefs);
            }
            else if (valid)
            {
                DrawCard(g, 320f, cardY, 508f, 44f, Color.FromArgb(13, 255, 255, 255), Color.FromArgb(34, 255, 255, 255));
                using (Font f = F(UiFam, 10.1f, FontStyle.Regular))
                    Txt(g, Loc.T("全新安装：不会修改任何已有论文工程，偏好与日志保存在程序目录中。",
                        "Fresh install: paper projects stay untouched; preferences and logs stay in this folder."),
                        f, Color.FromArgb(164, 157, 188), 336f, cardY + 14f, 476f, 18f, StringAlignment.Near, StringAlignment.Near, false, true);
            }

            DrawDivider(g);
            DrawButton(g, "opt_back", Loc.T("上一步", "Back"), 320f, 490f, 102f, 42f, 1, true);
            DrawButton(g, "opt_install", Loc.T("立即安装  →", "Install now  →"), 678f, 490f, 150f, 42f, 0, valid);
        }

        private void DrawCheckSquare(Graphics g, float x, float y, float size, bool on, bool hot)
        {
            if (on)
            {
                using (GraphicsPath p = RoundRect(x, y, size, size, 5f))
                using (LinearGradientBrush b = new LinearGradientBrush(R(x, y, size, size),
                    Color.FromArgb(243, 214, 170), Color.FromArgb(214, 166, 108), 45f))
                    g.FillPath(b, p);
                DrawCheck(g, x + size / 2f, y + size / 2f, size * 0.7f, Color.FromArgb(30, 18, 32), 1.9f);
            }
            else
            {
                FillRound(g, x, y, size, size, 5f, Color.FromArgb(18, 17, 34));
                DrawRound(g, x, y, size, size, 5f, hot ? CGold : Color.FromArgb(95, 84, 128), 1.3f);
            }
        }

        private void DrawOptionCard(Graphics g, string key, float x, float y, float w, float h, bool on, string title, string desc)
        {
            Register(key, x, y, w, h);
            bool hot = _hover == key;
            Color fill = on ? Color.FromArgb(22, 243, 214, 170) : Color.FromArgb(12, 255, 255, 255);
            Color border = on ? Color.FromArgb(hot ? 100 : 58, 243, 214, 170)
                              : Color.FromArgb(hot ? 80 : 32, 255, 255, 255);
            DrawCard(g, x, y, w, h, fill, border);
            DrawCheckSquare(g, x + 13f, y + (h - 20f) / 2f, 20f, on, hot);
            using (Font f = F(UiFam, 11.8f, FontStyle.Bold))
                Txt(g, title, f, on ? CText : Color.FromArgb(196, 189, 216), x + 42f, y + 5f, w - 54f, 18f);
            using (Font f = F(UiFam, 9.2f, FontStyle.Regular))
                Txt(g, desc, f, on ? Color.FromArgb(172, 165, 196) : Color.FromArgb(128, 121, 152), x + 42f, y + 23f, w - 52f, 16f, StringAlignment.Near, StringAlignment.Near, false, true);
        }

        private void DrawToggle(Graphics g, float x, float y, float w, float h, bool on)
        {
            FillRound(g, x, y, w, h, h / 2f, on ? Color.FromArgb(232, 194, 142) : Color.FromArgb(46, 42, 68));
            DrawRound(g, x, y, w, h, h / 2f, on ? Color.FromArgb(255, 233, 205) : Color.FromArgb(84, 75, 114), 1f);
            float ks = h - 6f;
            float kx = on ? x + w - ks - 3f : x + 3f;
            using (SolidBrush kb = new SolidBrush(on ? Color.FromArgb(32, 22, 34) : Color.FromArgb(184, 175, 201)))
                g.FillEllipse(kb, R(kx, y + 3f, ks, ks));
        }

        private void DrawProgress(Graphics g)
        {
            DrawEyebrow(g, Loc.T("正在安装", "Installing"));
            using (Font f = F(UiFam, 26f, FontStyle.Bold))
                Txt(g, Loc.T("正在部署 ChthollyTeX", "Deploying ChthollyTeX"), f, CText, 320f, 82f, ContentW, 38f);
            using (Font f = F(UiFam, 11f, FontStyle.Regular))
                Txt(g, Loc.T("安装到：", "Installing to: ") + _installDir, f, Color.FromArgb(158, 151, 182), 320f, 124f, ContentW, 18f, StringAlignment.Near, StringAlignment.Near, false, true);

            int pct = (int)Math.Round(_shownPct);
            if (pct < 0) pct = 0;
            if (pct > 100) pct = 100;
            using (Font f = F(DisplayFam, 46f, FontStyle.Bold))
                Txt(g, pct + "%", f, Color.FromArgb(246, 220, 176), 320f, 156f, 190f, 58f);
            using (Font f = F(UiFam, 11.5f, FontStyle.Regular))
                TxtR(g, _installStatus ?? "", f, Color.FromArgb(196, 188, 214), 480f, 184f, 348f, 20f);

            float tx = 320f, ty = 234f, tw = 508f, th = 10f;
            FillRound(g, tx, ty, tw, th, 5f, Color.FromArgb(26, 255, 255, 255));
            if (pct > 0)
            {
                float fw = Math.Max(10f, tw * pct / 100f);
                FillRoundGrad(g, tx, ty, fw, th, 5f, Color.FromArgb(248, 224, 182), Color.FromArgb(209, 156, 96), 0f);
                using (SolidBrush glow = new SolidBrush(Color.FromArgb(64, 255, 238, 214)))
                    g.FillEllipse(glow, R(tx + fw - 10f, ty - 6f, 22f, 22f));
                using (SolidBrush core = new SolidBrush(Color.FromArgb(255, 247, 232)))
                    g.FillEllipse(core, R(tx + fw - 5f, ty - 1f, 12f, 12f));
            }

            DrawCard(g, 320f, 268f, 508f, 152f, Color.FromArgb(14, 255, 255, 255), Color.FromArgb(30, 255, 255, 255));
            string[] steps = new string[] {
                Loc.T("准备安装引擎", "Prepare setup engine"),
                Loc.T("写入主程序与 Qt 运行时", "Write app and Qt runtime"),
                Loc.T("部署精简 TinyTeX 离线引擎", "Deploy slim TinyTeX engine"),
                Loc.T("创建快捷方式与系统集成", "Create shortcuts and integration")
            };
            float sy = 282f;
            int cur = _installStep;
            for (int i = 0; i < steps.Length; i++)
            {
                float rowY = sy + i * 32f;
                float cx = 344f, cy = rowY + 12f;
                bool done = cur >= 4 || i < cur;
                bool active = !done && i == cur;
                if (done)
                {
                    using (SolidBrush b = new SolidBrush(CGold))
                        g.FillEllipse(b, R(cx - 8f, cy - 8f, 16f, 16f));
                    DrawCheck(g, cx, cy, 12f, CInk, 1.8f);
                }
                else if (active)
                {
                    using (Pen ring = new Pen(Color.FromArgb(74, 243, 214, 170), S(1.7f)))
                        g.DrawEllipse(ring, R(cx - 8f, cy - 8f, 16f, 16f));
                    using (Pen arc = new Pen(CGold, S(2.1f)))
                    {
                        arc.StartCap = LineCap.Round;
                        arc.EndCap = LineCap.Round;
                        g.DrawArc(arc, R(cx - 8f, cy - 8f, 16f, 16f), _spin, 100f);
                    }
                    using (SolidBrush b = new SolidBrush(CGold))
                        g.FillEllipse(b, R(cx - 2f, cy - 2f, 4f, 4f));
                }
                else
                {
                    using (Pen ring = new Pen(Color.FromArgb(72, 66, 102), S(1.5f)))
                        g.DrawEllipse(ring, R(cx - 8f, cy - 8f, 16f, 16f));
                }
                using (Font f = F(UiFam, 12f, active ? FontStyle.Bold : FontStyle.Regular))
                    Txt(g, steps[i], f, done ? Color.FromArgb(220, 213, 232) : (active ? CText : Color.FromArgb(126, 119, 150)), 370f, rowY + 1f, 440f, 24f);
            }

            using (Font f = F(UiFam, 10.4f, FontStyle.Regular))
                Txt(g, Loc.T("安装过程通常需要 30–60 秒，期间请保持窗口开启。",
                    "Installation usually takes 30–60 seconds. Keep this window open."),
                    f, Color.FromArgb(138, 131, 162), 320f, 436f, ContentW, 18f);
        }

        private void DrawFinish(Graphics g)
        {
            DrawEyebrow(g, Loc.T("安装完成", "Installed"));
            float cx = 350f, cy = 114f, rr = 30f;
            using (SolidBrush bg = new SolidBrush(Color.FromArgb(20, 111, 211, 176)))
                g.FillEllipse(bg, R(cx - rr, cy - rr, rr * 2f, rr * 2f));
            using (Pen ring = new Pen(Color.FromArgb(111, 211, 176), S(1.6f)))
                g.DrawEllipse(ring, R(cx - rr, cy - rr, rr * 2f, rr * 2f));
            DrawCheck(g, cx, cy, 28f, Color.FromArgb(128, 228, 193), 3f);

            using (Font f = F(UiFam, 28f, FontStyle.Bold))
                Txt(g, Loc.T("安装完成", "Installation complete"), f, CText, 398f, 88f, 430f, 38f);
            using (Font f = F(UiFam, 12f, FontStyle.Regular))
                Txt(g, Loc.T("ChthollyTeX 1.4.3 · Volta · Stable 已成功安装。",
                    "ChthollyTeX 1.4.3 · Volta · Stable was installed successfully."),
                    f, Color.FromArgb(213, 205, 226), 400f, 128f, 430f, 20f);
            using (Font f = F(MonoFam, 10.5f, FontStyle.Regular))
                Txt(g, _installDir, f, Color.FromArgb(158, 149, 180), 400f, 152f, 428f, 18f, StringAlignment.Near, StringAlignment.Near, false, true);

            DrawCard(g, 320f, 208f, 508f, 98f, Color.FromArgb(15, 255, 255, 255), Color.FromArgb(44, 46, 78));
            using (SolidBrush dot = new SolidBrush(CGold))
            {
                g.FillEllipse(dot, R(336f, 229f, 4f, 4f));
                g.FillEllipse(dot, R(336f, 258f, 4f, 4f));
            }
            using (Font f = F(UiFam, 11f, FontStyle.Regular))
            {
                Txt(g, Loc.T("双击桌面快捷方式或开始菜单中的 ChthollyTeX 即可启动。",
                    "Launch ChthollyTeX from the desktop shortcut or the Start menu."),
                    f, Color.FromArgb(220, 213, 234), 350f, 217f, 464f, 22f);
                Txt(g, Loc.T("偏好设置保存在程序目录的 userdata 文件夹，更新时默认保留。",
                    "Preferences live in the userdata folder beside the app and are kept during updates."),
                    f, Color.FromArgb(220, 213, 234), 350f, 247f, 464f, 22f);
            }

            Register("finish_launch", 320f, 322f, 320f, 31f);
            float bx = 320f, by = 327f, bs = 20f;
            if (_launchAfter)
            {
                using (GraphicsPath p = RoundRect(bx, by, bs, bs, 6f))
                using (LinearGradientBrush b = new LinearGradientBrush(R(bx, by, bs, bs),
                    Color.FromArgb(243, 214, 170), Color.FromArgb(214, 166, 108), 45f))
                    g.FillPath(b, p);
                DrawCheck(g, bx + bs / 2f, by + bs / 2f, bs * 0.72f, Color.FromArgb(30, 18, 32), 2f);
            }
            else
            {
                FillRound(g, bx, by, bs, bs, 6f, Color.FromArgb(18, 17, 34));
                DrawRound(g, bx, by, bs, bs, 6f, _hover == "finish_launch" ? CGold : Color.FromArgb(95, 84, 128), 1.3f);
            }
            using (Font f = F(UiFam, 12.2f, FontStyle.Regular))
                Txt(g, Loc.T("立即启动 ChthollyTeX", "Launch ChthollyTeX now"), f, Color.FromArgb(232, 226, 242), 350f, 324f, 360f, 25f);

            Register("finish_readme", 320f, 358f, 380f, 31f);
            float rx = 320f, ry = 363f, rbs = 20f;
            if (_openReadme)
            {
                using (GraphicsPath p = RoundRect(rx, ry, rbs, rbs, 6f))
                using (LinearGradientBrush b = new LinearGradientBrush(R(rx, ry, rbs, rbs),
                    Color.FromArgb(243, 214, 170), Color.FromArgb(214, 166, 108), 45f))
                    g.FillPath(b, p);
                DrawCheck(g, rx + rbs / 2f, ry + rbs / 2f, rbs * 0.72f, Color.FromArgb(30, 18, 32), 2f);
            }
            else
            {
                FillRound(g, rx, ry, rbs, rbs, 6f, Color.FromArgb(18, 17, 34));
                DrawRound(g, rx, ry, rbs, rbs, 6f, _hover == "finish_readme" ? CGold : Color.FromArgb(95, 84, 128), 1.3f);
            }
            using (Font f = F(UiFam, 12.2f, FontStyle.Regular))
                Txt(g, Loc.T("查看使用说明（README.md）", "View the user guide (README.md)"), f, Color.FromArgb(232, 226, 242), 350f, 360f, 420f, 25f);

            if (!string.IsNullOrEmpty(_launchError))
            {
                using (Font f = F(UiFam, 10.5f, FontStyle.Regular))
                    Txt(g, _launchError, f, CDanger, 320f, 402f, ContentW, 20f);
            }

            DrawDivider(g);
            DrawButton(g, "finish_open", Loc.T("打开安装目录", "Open install folder"), 320f, 490f, 146f, 42f, 1, true);
            DrawButton(g, "finish_done", Loc.T("完成", "Finish"), 708f, 490f, 120f, 42f, 0, true);
        }

        private void DrawError(Graphics g)
        {
            DrawEyebrow(g, Loc.T("安装未完成", "Setup failed"));
            using (Font f = F(UiFam, 26f, FontStyle.Bold))
                Txt(g, Loc.T("安装过程中遇到问题", "Setup could not be completed"), f, CText, 320f, 82f, ContentW, 38f);
            using (Font f = F(UiFam, 11.5f, FontStyle.Regular))
                Txt(g, Loc.T("安装没有完成。您可以查看下方信息后重试，或关闭后重新运行安装程序。",
                    "Installation did not finish. Check the details below, then retry or restart setup."),
                    f, Color.FromArgb(164, 156, 186), 320f, 122f, ContentW, 20f);

            DrawCard(g, 320f, 164f, 508f, 204f, Color.FromArgb(16, 255, 124, 147), Color.FromArgb(70, 255, 124, 147));
            using (Font f = F(UiFam, 11.5f, FontStyle.Regular))
                Txt(g, string.IsNullOrEmpty(_installError) ? Loc.T("未知错误", "Unknown error") : _installError, f, Color.FromArgb(244, 216, 222), 338f, 184f, 472f, 164f, StringAlignment.Near, StringAlignment.Near, true, false);
            using (Font f = F(UiFam, 10f, FontStyle.Regular))
                Txt(g, Loc.T("安装目录：", "Install folder: ") + _installDir, f, Color.FromArgb(150, 142, 172), 338f, 334f, 472f, 18f, StringAlignment.Near, StringAlignment.Near, false, true);

            DrawDivider(g);
            DrawButton(g, "err_close", Loc.T("关闭", "Close"), 320f, 490f, 100f, 42f, 1, true);
            DrawButton(g, "err_retry", Loc.T("重试", "Retry"), 698f, 490f, 130f, 42f, 0, true);
        }

        private void DrawOverlay(Graphics g)
        {
            using (SolidBrush scrim = new SolidBrush(Color.FromArgb(176, 6, 7, 14)))
                g.FillRectangle(scrim, R(0, 0, DesignW, DesignH));
            _hit.Clear();

            float x = 210f, y = 178f, w = 440f, h = 204f;
            FillRound(g, x + 4f, y + 10f, w, h, 20f, Color.FromArgb(96, 0, 0, 0));
            DrawCard(g, x, y, w, h, Color.FromArgb(25, 24, 48), Color.FromArgb(96, 80, 128));
            using (Font f = F(UiFam, 17f, FontStyle.Bold))
                TxtC(g, Loc.T("ChthollyTeX 正在运行", "ChthollyTeX is running"), f, CText, x + 30f, y + 26f, w - 60f, 28f);
            using (Font f = F(UiFam, 12f, FontStyle.Regular))
                TxtC(g, Loc.T("安装前需要先关闭正在运行的 ChthollyTeX。\r\n是否立即关闭并继续安装？",
                    "ChthollyTeX is running and must be closed first.\r\nClose it now and continue?"),
                    f, Color.FromArgb(206, 198, 224), x + 30f, y + 74f, w - 60f, 52f);
            DrawButton(g, "overlay_cancel", Loc.T("取消", "Cancel"), x + 56f, y + 146f, 150f, 40f, 1, true);
            DrawButton(g, "overlay_confirm", Loc.T("关闭并继续", "Close and continue"), x + 216f, y + 146f, 170f, 40f, 0, true);
        }

        private const float LicTrackH = 256f;
        private const float LicThumbX = 8f;
        private const float LicThumbW = 4f;

        private bool LicenseScrollMetrics(out float top, out float height, out int min, out int max, out int pos)
        {
            top = 0f; height = LicTrackH; min = 0; max = 0; pos = 0;
            if (_licenseBox == null || !_licenseBox.IsHandleCreated) return false;
            SCROLLINFO si = new SCROLLINFO();
            si.cbSize = (uint)Marshal.SizeOf(typeof(SCROLLINFO));
            si.fMask = 0x17;
            if (!GetScrollInfo(_licenseBox.Handle, 1, ref si)) return false;
            int span = si.nMax - si.nMin + 1;
            if (span <= 0) return false;
            int page = (int)si.nPage;
            if (page <= 0) page = 1;
            height = LicTrackH * (float)page / (float)span;
            if (height < 30f) height = 30f;
            if (height > LicTrackH) height = LicTrackH;
            min = si.nMin;
            max = si.nMax - page + 1;
            if (max < min) max = min;
            pos = si.nPos;
            if (pos < min) pos = min;
            if (pos > max) pos = max;
            float avail = LicTrackH - height;
            float t = max > min ? (float)(pos - min) / (float)(max - min) : 0f;
            top = t * avail;
            return true;
        }

        private void InvalidateLicenseScroll()
        {
            try { if (_licScroll != null && _licScroll.Visible) _licScroll.Invalidate(); }
            catch { }
        }

        private void InvalidateLicenseScrollSoon()
        {
            try
            {
                if (_licScroll != null && _licScroll.IsHandleCreated)
                    BeginInvoke(new Action(delegate() { InvalidateLicenseScroll(); }));
            }
            catch { }
        }

        private void OnLicenseScrollPaint(object sender, PaintEventArgs e)
        {
            float top, h;
            int min, max, pos;
            if (!LicenseScrollMetrics(out top, out h, out min, out max, out pos)) return;
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            bool scrollable = max > min;
            Color col = _licDragging ? CGold : (_licHover ? Color.FromArgb(190, 232, 194, 142) : Color.FromArgb(120, 148, 138, 174));
            float drawTop = scrollable ? top : 0f;
            float drawH = scrollable ? h : LicTrackH;
            using (GraphicsPath p = RoundRect(LicThumbX, drawTop, LicThumbW, drawH, 2f))
            using (SolidBrush b = new SolidBrush(col))
                g.FillPath(b, p);
        }

        private void SetLicenseThumbTop(float desiredTop)
        {
            float top, h;
            int min, max, pos;
            if (!LicenseScrollMetrics(out top, out h, out min, out max, out pos)) return;
            if (max <= min) return;
            float avail = LicTrackH - h;
            if (avail < 1f) return;
            float t = desiredTop / avail;
            if (t < 0f) t = 0f;
            if (t > 1f) t = 1f;
            int target = min + (int)Math.Round(t * (max - min));
            if (target == pos) return;
            SendMessage(_licenseBox.Handle, 0x0115, (IntPtr)((target << 16) | 5), IntPtr.Zero);
            SendMessage(_licenseBox.Handle, 0x0115, (IntPtr)((target << 16) | 8), IntPtr.Zero);
            InvalidateLicenseScroll();
        }

        private void OnLicenseScrollMouseDown(object sender, MouseEventArgs e)
        {
            if (e.Button != MouseButtons.Left) return;
            float top, h;
            int min, max, pos;
            if (!LicenseScrollMetrics(out top, out h, out min, out max, out pos)) return;
            float my = e.Y / _scale;
            _licDragging = true;
            try { _licScroll.Capture = true; } catch { }
            if (my >= top && my <= top + h)
            {
                _licGrabY = my - top;
            }
            else
            {
                _licGrabY = h / 2f;
                SetLicenseThumbTop(my - _licGrabY);
            }
            _licScroll.Invalidate();
        }

        private void OnLicenseScrollMouseMove(object sender, MouseEventArgs e)
        {
            if (!_licDragging) return;
            SetLicenseThumbTop(e.Y / _scale - _licGrabY);
        }

        private void OnLicenseScrollMouseUp(object sender, MouseEventArgs e)
        {
            if (!_licDragging) return;
            _licDragging = false;
            try { _licScroll.Capture = false; } catch { }
            _licScroll.Invalidate();
        }

        private void OnLicenseScrollWheel(object sender, MouseEventArgs e)
        {
            int lines = e.Delta > 0 ? -3 : 3;
            SendMessage(_licenseBox.Handle, 0x00B6, IntPtr.Zero, (IntPtr)lines);
            InvalidateLicenseScrollSoon();
        }

        private void UpdateChildControls()
        {
            bool showPath = _page == Page.Options && _overlay == 0;
            bool showLic = _page == Page.License && _overlay == 0;
            _pathBox.Visible = showPath;
            _menuBox.Visible = showPath;
            _licenseBox.Visible = showLic;
            _licScroll.Visible = showLic;
            if (showLic)
            {
                _licenseBox.Bounds = new Rectangle(Px(336f), Px(162f), Px(476f), Px(256f));
                _licenseBox.Font = new Font(UiFam, Px(11.5f), FontStyle.Regular, GraphicsUnit.Pixel);
                _licenseBox.BackColor = CReaderBg;
                _licenseBox.ForeColor = Color.FromArgb(212, 205, 226);
                _licScroll.Bounds = new Rectangle(Px(792f), Px(162f), Px(20f), Px(256f));
                _licScroll.BackColor = CReaderBg;
                _licScroll.BringToFront();
                InvalidateLicenseScrollSoon();
            }
            if (showPath)
            {
                _pathBox.Bounds = new Rectangle(Px(334f), Px(171f), Px(366f), Px(22f));
                _pathBox.Font = new Font(UiFam, Px(12.5f), FontStyle.Regular, GraphicsUnit.Pixel);
                _pathBox.BackColor = CField;
                _pathBox.ForeColor = CText;
                _menuBox.Bounds = new Rectangle(Px(332f), Px(382f), Px(226f), Px(20f));
                _menuBox.Font = new Font(UiFam, Px(12.2f), FontStyle.Regular, GraphicsUnit.Pixel);
                _menuBox.Enabled = _optStartMenu;
                _menuBox.BackColor = CField;
                _menuBox.ForeColor = _optStartMenu ? CText : Color.FromArgb(126, 119, 150);
            }
        }

        private void UpdatePathState()
        {
            string raw = _pathBox == null ? "" : _pathBox.Text;
            string err = InstallPaths.Validate(raw, out _freeBytes);
            _pathError = err ?? "";
            string norm = "";
            if (!string.IsNullOrEmpty(raw))
            {
                try { norm = InstallPaths.Normalize(raw); } catch { norm = raw.Trim(); }
            }
            if (norm != _checkedDir)
            {
                _checkedDir = norm;
                _keepPrefs = true;
            }
            _normDir = norm;
            bool valid = string.IsNullOrEmpty(_pathError);
            _hasUserData = valid && InstallPaths.HasUserData(norm);
            _hasExisting = valid && InstallPaths.HasExistingExe(norm);
            _installDir = norm;
        }

        private void UpdateMenuState()
        {
            string name = _menuBox != null ? _menuBox.Text.Trim() : (_startMenuFolder ?? "").Trim();
            _startMenuFolder = name;
            if (!_optStartMenu)
            {
                _menuError = "";
                return;
            }
            if (name.Length == 0)
            {
                _menuError = Loc.T("开始菜单文件夹名称不能为空。", "Start Menu folder name cannot be empty.");
                return;
            }
            if (name.Length > 64)
            {
                _menuError = Loc.T("名称不能超过 64 个字符。", "Folder name cannot exceed 64 characters.");
                return;
            }
            if (name == "." || name == ".." || name.EndsWith(".") || name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0)
            {
                _menuError = Loc.T("名称包含无效字符，请修改。", "Name contains invalid characters.");
                return;
            }
            string stem = name;
            int dotPos = stem.IndexOf('.');
            if (dotPos >= 0) stem = stem.Substring(0, dotPos);
            string upper = stem.Trim().ToUpperInvariant();
            bool reserved = upper == "CON" || upper == "PRN" || upper == "AUX" || upper == "NUL"
                || (upper.Length == 4 && (upper.StartsWith("COM") || upper.StartsWith("LPT"))
                    && upper[3] >= '1' && upper[3] <= '9');
            if (reserved)
            {
                _menuError = Loc.T("该名称为系统保留名称，请更换。", "This name is reserved by Windows. Choose another.");
                return;
            }
            _menuError = "";
        }

        private void Go(Page p)
        {
            _page = p;
            _hover = null;
            Cursor = Cursors.Default;
            UpdateChildControls();
            Invalidate();
            if (p == Page.Options && _pathBox.Visible)
            {
                try { _pathBox.Focus(); _pathBox.SelectionStart = 0; _pathBox.SelectionLength = 0; } catch { }
            }
            else if (p == Page.License && _licenseBox.Visible)
            {
                try { ActiveControl = null; _licenseBox.SelectionStart = 0; _licenseBox.SelectionLength = 0; Focus(); } catch { }
            }
        }

        protected override void OnMouseWheel(MouseEventArgs e)
        {
            base.OnMouseWheel(e);
            if (_page == Page.License && _overlay == 0 && _licenseBox != null && _licenseBox.IsHandleCreated)
            {
                int lines = e.Delta > 0 ? -3 : 3;
                SendMessage(_licenseBox.Handle, 0x00B6, IntPtr.Zero, (IntPtr)lines);
                InvalidateLicenseScrollSoon();
            }
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            PointF p = new PointF(e.X / _scale, e.Y / _scale);
            string key = KeyAt(p);
            if (key != _hover)
            {
                _hover = key;
                Cursor = key != null ? Cursors.Hand : Cursors.Default;
                Invalidate();
            }
        }

        protected override void OnMouseLeave(EventArgs e)
        {
            base.OnMouseLeave(e);
            if (_hover != null) { _hover = null; Cursor = Cursors.Default; Invalidate(); }
        }

        protected override void OnMouseDown(MouseEventArgs e)
        {
            if (e.Button == MouseButtons.Left)
            {
                PointF p = new PointF(e.X / _scale, e.Y / _scale);
                if (p.Y < 44f && KeyAt(p) == null)
                {
                    ReleaseCapture();
                    SendMessage(Handle, 0xA1, new IntPtr(2), IntPtr.Zero);
                    return;
                }
            }
            base.OnMouseDown(e);
        }

        protected override void OnMouseClick(MouseEventArgs e)
        {
            base.OnMouseClick(e);
            if (e.Button != MouseButtons.Left) return;
            PointF p = new PointF(e.X / _scale, e.Y / _scale);
            string key = KeyAt(p);
            if (key == null) return;
            HandleClick(key);
        }

        private void HandleClick(string key)
        {
            if (key == "lang_zh" || key == "lang_en")
            {
                if (_overlay != 0 || !ShowLangToggle()) return;
                ApplyLanguage(key == "lang_en");
                return;
            }
            if (key == "chrome_close")
            {
                if (_isBusy) return;
                Close();
                return;
            }
            if (key == "overlay_cancel")
            {
                _overlay = 0;
                UpdateChildControls();
                Invalidate();
                return;
            }
            if (key == "overlay_confirm")
            {
                _overlay = 0;
                UpdateChildControls();
                KillRunningApps();
                StartInstall();
                return;
            }
            if (_overlay != 0) return;

            if (key == "welcome_cancel") { Close(); return; }
            if (key == "welcome_next") { Go(Page.License); return; }
            if (key == "lic_back") { Go(Page.Welcome); return; }
            if (key == "lic_check") { _licenseAccepted = !_licenseAccepted; Invalidate(); return; }
            if (key == "lic_next") { if (_licenseAccepted) Go(Page.Options); return; }
            if (key == "opt_back") { Go(Page.License); return; }
            if (key == "opt_browse") { BrowseFolder(); return; }
            if (key == "opt_prefs") { _keepPrefs = !_keepPrefs; Invalidate(); return; }
            if (key == "opt_desktop") { _optDesktop = !_optDesktop; Invalidate(); return; }
            if (key == "opt_startmenu") { _optStartMenu = !_optStartMenu; UpdateMenuState(); UpdateChildControls(); Invalidate(); return; }
            if (key == "opt_assoc") { _optAssoc = !_optAssoc; Invalidate(); return; }
            if (key == "opt_context") { _optContext = !_optContext; Invalidate(); return; }
            if (key == "opt_reset")
            {
                _pathBox.Text = _defaultDir;
                UpdatePathState();
                Invalidate();
                return;
            }
            if (key == "opt_install") { TryStartInstall(); return; }
            if (key == "finish_launch") { _launchAfter = !_launchAfter; Invalidate(); return; }
            if (key == "finish_readme") { _openReadme = !_openReadme; Invalidate(); return; }
            if (key == "finish_open") { OpenInstallDir(); return; }
            if (key == "finish_done") { FinishAndClose(); return; }
            if (key == "err_close") { Close(); return; }
            if (key == "err_retry") { TryStartInstall(); return; }
        }

        private void TryStartInstall()
        {
            UpdatePathState();
            UpdateMenuState();
            if (!string.IsNullOrEmpty(_pathError) || !string.IsNullOrEmpty(_menuError))
            {
                Invalidate();
                return;
            }
            if (!_payload.Valid)
            {
                _installDir = _normDir;
                _payload = Engine.ReadPayload();
                string pe = (_payload != null && !string.IsNullOrEmpty(_payload.Error))
                    ? _payload.Error
                    : Loc.T("安装数据无效", "Invalid installer data");
                bool hasHint = pe.IndexOf("请重新下载", StringComparison.Ordinal) >= 0
                    || pe.IndexOf("download", StringComparison.OrdinalIgnoreCase) >= 0;
                if (hasHint)
                    _installError = pe + (Loc.English ? "." : "。");
                else
                    _installError = pe + Loc.T("，请重新下载完整的安装包后重试。", ". Download the complete installer and try again.");
                _page = Page.Error;
                UpdateChildControls();
                Invalidate();
                return;
            }
            Process[] procs = Process.GetProcessesByName("ChthollyTeX");
            if (procs.Length > 0)
            {
                _overlay = 1;
                UpdateChildControls();
                Invalidate();
                return;
            }
            StartInstall();
        }

        private void KillRunningApps()
        {
            try
            {
                Process[] procs = Process.GetProcessesByName("ChthollyTeX");
                for (int i = 0; i < procs.Length; i++)
                {
                    try { procs[i].Kill(); procs[i].WaitForExit(1500); }
                    catch { }
                }
                if (procs.Length > 0) Thread.Sleep(400);
            }
            catch { }
        }

        private void StartInstall()
        {
            UpdatePathState();
            _installDir = _normDir;
            _isBusy = true;
            _page = Page.Progress;
            _installPct = 0;
            _shownPct = 0f;
            _installStep = 0;
            _installStatus = Loc.T("正在准备安装引擎…", "Preparing setup engine…");
            _installDone = false;
            _installSuccess = false;
            _installError = null;
            _hover = null;
            UpdateChildControls();
            Invalidate();
            PayloadInfo payload = _payload;
            string dir = _installDir;
            bool keep = _keepPrefs;
            InstallExtras extras = new InstallExtras();
            extras.DesktopShortcut = _optDesktop;
            extras.StartMenuShortcuts = _optStartMenu;
            extras.StartMenuFolder = string.IsNullOrEmpty(_startMenuFolder) ? "ChthollyTeX" : _startMenuFolder;
            extras.TexAssociation = _optAssoc;
            extras.FolderContextMenu = _optContext;
            Thread t = new Thread(delegate()
            {
                string tmp;
                InstallResult r = Engine.Execute(payload, dir, keep, extras, delegate(int pct, int step, string st)
                {
                    _installPct = pct;
                    _installStep = step;
                    _installStatus = st;
                }, out tmp);
                _installSuccess = r.Success;
                _installError = r.Error;
                _installDone = true;
            });
            t.IsBackground = true;
            t.Name = "ChthollyInstallWorker";
            t.Start();
        }

        private void OnTick(object sender, EventArgs e)
        {
            _tick++;
            if (_page == Page.Progress)
            {
                _spin = (_spin + 9f) % 360f;
                int targetPct = _installPct;
                if (targetPct > 100) targetPct = 100;
                float diff = targetPct - _shownPct;
                if (diff > 0.2f)
                    _shownPct += diff * 0.18f;
                else if (targetPct > _shownPct)
                    _shownPct = targetPct;
                if (_installDone)
                {
                    _installDone = false;
                    _isBusy = false;
                    if (_installSuccess)
                    {
                        _launchError = "";
                        _launchAfter = true;
                        _page = Page.Finish;
                    }
                    else
                    {
                        if (string.IsNullOrEmpty(_installError)) _installError = Loc.T("未知错误", "Unknown error");
                        _page = Page.Error;
                    }
                    _hover = null;
                    Cursor = Cursors.Default;
                    UpdateChildControls();
                }
                Invalidate();
            }
        }

        private void BrowseFolder()
        {
            string start = "";
            try
            {
                if (string.IsNullOrEmpty(_pathError) && _normDir.Length > 0) start = _normDir;
            }
            catch { }
            string picked = ShowModernFolderPicker(start);
            if (!string.IsNullOrEmpty(picked))
            {
                _pathBox.Text = picked;
                UpdatePathState();
                Invalidate();
            }
        }

        private string ShowModernFolderPicker(string start)
        {
            try
            {
                IFileOpenDialog dlg = (IFileOpenDialog)new FileOpenDialogRCW();
                uint opts;
                dlg.GetOptions(out opts);
                opts |= 0x20u | 0x40u | 0x800u | 0x8u;
                dlg.SetOptions(opts);
                dlg.SetTitle(Loc.T("选择 ChthollyTeX 安装文件夹", "Choose ChthollyTeX install folder"));
                dlg.SetOkButtonLabel(Loc.T("选择此文件夹", "Select this folder"));
                if (!string.IsNullOrEmpty(start))
                {
                    try
                    {
                        Guid riid = new Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE");
                        IShellItem item;
                        if (SHCreateItemFromParsingName(start, IntPtr.Zero, ref riid, out item) == 0 && item != null)
                        {
                            dlg.SetFolder(item);
                            Marshal.ReleaseComObject(item);
                        }
                    }
                    catch { }
                }
                int hr = dlg.Show(Handle);
                if (hr != 0) return null;
                IShellItem res;
                dlg.GetResult(out res);
                if (res == null) return null;
                string path;
                res.GetDisplayName(0x80058000u, out path);
                Marshal.ReleaseComObject(res);
                return path;
            }
            catch
            {
                try
                {
                    using (FolderBrowserDialog fb = new FolderBrowserDialog())
                    {
                        fb.Description = Loc.T("选择 ChthollyTeX 安装文件夹", "Choose ChthollyTeX install folder");
                        fb.ShowNewFolderButton = true;
                        if (!string.IsNullOrEmpty(start)) fb.SelectedPath = start;
                        if (fb.ShowDialog(this) == DialogResult.OK) return fb.SelectedPath;
                    }
                }
                catch { }
                return null;
            }
        }

        private void OpenInstallDir()
        {
            try
            {
                if (Directory.Exists(_installDir))
                    Process.Start("explorer.exe", "\"" + _installDir + "\"");
            }
            catch { }
        }

        private void FinishAndClose()
        {
            if (_openReadme)
            {
                string readme = Path.Combine(_installDir, "README.md");
                try
                {
                    if (!File.Exists(readme))
                    {
                        _launchError = Loc.T("未找到使用说明 README.md，请从安装目录手动打开。",
                            "README.md was not found. Open it manually from the install folder.");
                        Invalidate();
                        return;
                    }
                    ProcessStartInfo psiDoc = new ProcessStartInfo();
                    psiDoc.FileName = readme;
                    psiDoc.WorkingDirectory = _installDir;
                    psiDoc.UseShellExecute = true;
                    Process.Start(psiDoc);
                }
                catch (Exception ex)
                {
                    _launchError = Loc.T("打开使用说明失败：", "Could not open the user guide: ") + ex.Message
                        + Loc.T("，请从安装目录手动打开。", ". Open it manually from the install folder.");
                    Invalidate();
                    return;
                }
            }
            if (_launchAfter)
            {
                string exe = Path.Combine(_installDir, InstallPaths.ExecutableName);
                try
                {
                    if (!File.Exists(exe))
                    {
                        _launchError = Loc.T("未找到 ChthollyTeX.exe，请从安装目录手动启动。",
                            "ChthollyTeX.exe was not found. Start it manually from the install folder.");
                        Invalidate();
                        return;
                    }
                    ProcessStartInfo psi = new ProcessStartInfo();
                    psi.FileName = exe;
                    psi.WorkingDirectory = _installDir;
                    psi.UseShellExecute = true;
                    Process.Start(psi);
                }
                catch (Exception ex)
                {
                    _launchError = Loc.T("启动失败：", "Launch failed: ") + ex.Message
                        + Loc.T("，请从安装目录手动启动。", ". Start it manually from the install folder.");
                    Invalidate();
                    return;
                }
            }
            Close();
        }

        protected override void OnKeyDown(KeyEventArgs e)
        {
            base.OnKeyDown(e);
            if (e.KeyCode == Keys.Escape)
            {
                e.Handled = true;
                e.SuppressKeyPress = true;
                if (_overlay == 1)
                {
                    _overlay = 0;
                    UpdateChildControls();
                    Invalidate();
                    return;
                }
                if (_page == Page.Progress && _isBusy) return;
                Close();
                return;
            }
            if (e.KeyCode == Keys.Enter)
            {
                e.Handled = true;
                e.SuppressKeyPress = true;
                if (_overlay == 1)
                {
                    _overlay = 0;
                    UpdateChildControls();
                    KillRunningApps();
                    StartInstall();
                    return;
                }
                switch (_page)
                {
                    case Page.Welcome: Go(Page.License); break;
                    case Page.License: if (_licenseAccepted) Go(Page.Options); break;
                    case Page.Options: TryStartInstall(); break;
                    case Page.Finish: FinishAndClose(); break;
                    case Page.Error: TryStartInstall(); break;
                }
                return;
            }
        }

        protected override void OnFormClosing(FormClosingEventArgs e)
        {
            if (_isBusy && _page == Page.Progress)
            {
                e.Cancel = true;
                return;
            }
            base.OnFormClosing(e);
        }

        protected override void OnFormClosed(FormClosedEventArgs e)
        {
            try { if (_timer != null) { _timer.Stop(); _timer.Dispose(); } } catch { }
            try { if (_logo != null) _logo.Dispose(); } catch { }
            base.OnFormClosed(e);
        }
    }
}