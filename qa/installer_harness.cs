using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

namespace InstallerHarness
{
    internal static class Program
    {
        private static object Fld(object o, string name)
        {
            return o.GetType().GetField(name, BindingFlags.NonPublic | BindingFlags.Instance).GetValue(o);
        }

        private static void SetFld(object o, string name, object val)
        {
            o.GetType().GetField(name, BindingFlags.NonPublic | BindingFlags.Instance).SetValue(o, val);
        }

        private static void Go(object form, string page)
        {
            Type pt = form.GetType().GetNestedType("Page", BindingFlags.NonPublic);
            object val = Enum.Parse(pt, page);
            form.GetType().GetMethod("Go", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(form, new object[] { val });
        }

        private static void Snap(Form form, string name, string dir)
        {
            Application.DoEvents();
            form.Refresh();
            Application.DoEvents();
            Bitmap bmp = new Bitmap(form.Width, form.Height);
            using (Graphics g = Graphics.FromImage(bmp))
            {
                g.CopyFromScreen(form.Location, Point.Empty, form.Size);
            }
            bmp.Save(Path.Combine(dir, name + ".png"), ImageFormat.Png);
            bmp.Dispose();
        }

        [STAThread]
        private static void Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            string dir = args.Length > 0 ? args[0] : Path.GetTempPath();
            Directory.CreateDirectory(dir);
            if (Environment.GetEnvironmentVariable("HARNESS_E2E") == "1")
            {
                ChthollySetup.PayloadInfo payload = ChthollySetup.Engine.ReadPayload();
                Console.WriteLine("E2E_PAYLOAD=" + payload.Valid + " len=" + payload.Length + " off=" + payload.Offset);
                ChthollySetup.InstallExtras extras = new ChthollySetup.InstallExtras();
                extras.DesktopShortcut = false;
                extras.StartMenuShortcuts = true;
                extras.StartMenuFolder = "My Custom Menu";
                extras.TexAssociation = false;
                extras.FolderContextMenu = true;
                string tmp;
                ChthollySetup.InstallResult r = ChthollySetup.Engine.Execute(payload, dir, true, extras,
                    delegate(int p, int s, string st) { }, out tmp);
                Console.WriteLine("E2E_RESULT=" + r.Success + " err=" + r.Error);
                string log = Path.Combine(dir, "envlog.txt");
                Console.WriteLine(File.Exists(log) ? File.ReadAllText(log).Replace("\r\n", " | ") : "NO_ENVLOG");
                return;
            }
            string uiLang = Environment.GetEnvironmentVariable("HARNESS_UI_LANG");
            string[] formArgs = string.IsNullOrEmpty(uiLang) ? new string[0] : new string[] { "/LANG=" + uiLang };
            ChthollySetup.InstallerForm form = new ChthollySetup.InstallerForm(formArgs);
            Console.WriteLine("HARNESS_LANG=" + ChthollySetup.Loc.English);
            form.StartPosition = FormStartPosition.Manual;
            form.Location = new Point(40, 40);
            form.TopMost = true;
            form.Show();
            Application.DoEvents();
            Snap(form, "01_welcome", dir);
            Go(form, "License");
            Application.DoEvents();
            object lic = form.GetType().GetField("_licenseBox", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(form);
            Console.WriteLine("LICENSE_TEXT_LEN=" + ((RichTextBox)lic).TextLength);
            Console.WriteLine("LICENSE_HEAD=" + ((RichTextBox)lic).Text.Substring(0, Math.Min(120, ((RichTextBox)lic).TextLength)).Replace("\n", " | "));
            Snap(form, "02_license", dir);
            Go(form, "Options");
            SetFld(form, "_hasExisting", true);
            SetFld(form, "_hasUserData", false);
            Snap(form, "03_options_upgrade", dir);
            SetFld(form, "_hasUserData", true);
            SetFld(form, "_keepPrefs", true);
            Snap(form, "04_options_prefs", dir);
            SetFld(form, "_keepPrefs", false);
            Snap(form, "05_options_clear", dir);
            SetFld(form, "_keepPrefs", true);
            MethodInfo click = form.GetType().GetMethod("HandleClick", BindingFlags.NonPublic | BindingFlags.Instance);
            click.Invoke(form, new object[] { "opt_desktop" });
            click.Invoke(form, new object[] { "opt_startmenu" });
            click.Invoke(form, new object[] { "opt_assoc" });
            click.Invoke(form, new object[] { "opt_context" });
            Application.DoEvents();
            Console.WriteLine("OPTS_OFF=" + Fld(form, "_optDesktop") + "," + Fld(form, "_optStartMenu") + "," + Fld(form, "_optAssoc") + "," + Fld(form, "_optContext"));
            Snap(form, "04b_options_unchecked", dir);
            object mbox = form.GetType().GetField("_menuBox", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(form);
            click.Invoke(form, new object[] { "opt_startmenu" });
            ((TextBox)mbox).Text = "bad/name";
            Application.DoEvents();
            Console.WriteLine("MENU_ERROR=" + Fld(form, "_menuError"));
            Snap(form, "04c_options_menu_error", dir);
            ((TextBox)mbox).Text = "CON";
            Application.DoEvents();
            Console.WriteLine("MENU_RESERVED=" + Fld(form, "_menuError"));
            ((TextBox)mbox).Text = "ChthollyTeX";
            Application.DoEvents();
            Console.WriteLine("MENU_ERROR_CLEAR=" + Fld(form, "_menuError"));
            click.Invoke(form, new object[] { "opt_desktop" });
            click.Invoke(form, new object[] { "opt_assoc" });
            click.Invoke(form, new object[] { "opt_context" });
            Application.DoEvents();
            SetFld(form, "_pathError", "磁盘空间不足：需要约 1.0 GB，当前可用 420 MB。");
            Snap(form, "06_options_error", dir);
            SetFld(form, "_pathError", "");
            Go(form, "Progress");
            SetFld(form, "_installDir", @"C:\Program Files\ChthollyTeX");
            SetFld(form, "_installPct", 64);
            SetFld(form, "_shownPct", 64f);
            SetFld(form, "_installStep", 2);
            SetFld(form, "_installStatus", "正在部署精简 TinyTeX 离线引擎…");
            Snap(form, "07_progress", dir);
            Go(form, "Finish");
            Snap(form, "08_finish", dir);
            SetFld(form, "_openReadme", true);
            Snap(form, "08b_finish_readme", dir);
            SetFld(form, "_openReadme", false);
            Go(form, "Error");
            SetFld(form, "_installError", "无法写入文件 C:\\Program Files\\ChthollyTeX\\_internal\\python312.dll。请关闭占用该文件的程序后点击「重试」，或重新运行安装程序；若问题持续存在，请检查磁盘空间与安全软件拦截记录。");
            Snap(form, "09_error", dir);
            Go(form, "Welcome");
            SetFld(form, "_overlay", 1);
            Snap(form, "10_overlay", dir);
            SetFld(form, "_overlay", 0);
            form.GetType().GetMethod("HandleClick", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(form, new object[] { "lang_en" });
            Application.DoEvents();
            Console.WriteLine("TOGGLE_EN=" + ChthollySetup.Loc.English);
            Snap(form, "11_toggle_en_welcome", dir);
            Go(form, "License");
            Application.DoEvents();
            object lic2 = form.GetType().GetField("_licenseBox", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(form);
            string licText = ((RichTextBox)lic2).Text;
            Console.WriteLine("TOGGLE_LICENSE_EN=" + (licText.Contains("License Scope") && !licText.Contains("许可范围")));
            Snap(form, "12_toggle_en_license", dir);
            Go(form, "Options");
            object box = form.GetType().GetField("_pathBox", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(form);
            ((TextBox)box).Text = "relative\\path";
            form.GetType().GetMethod("UpdatePathState", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(form, null);
            object perr = form.GetType().GetField("_pathError", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(form);
            Console.WriteLine("TOGGLE_PATH_ERROR_EN=" + perr);
            Snap(form, "13_toggle_en_options_error", dir);
            form.Close();
        }
    }
}