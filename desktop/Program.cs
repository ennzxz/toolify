using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Diagnostics;
using System.Text;

namespace Toolify;

internal static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        bool smoke = args is ["--smoke"];
        if (!smoke && args.Length != 0) return 2;
        ApplicationConfiguration.Initialize();
        using var form = new Shell(smoke);
        Application.Run(form);
        return smoke && !form.Verified ? 1 : 0;
    }
}

internal sealed class Shell : Form
{
    readonly WebView2 view = new() { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.FromArgb(9, 9, 11) };
    readonly ToolStripButton back = new("Retour") { Enabled = false };
    readonly ToolStripButton home = new("Accueil");
    readonly ToolStripButton refresh = new("Actualiser");
    readonly ToolStripButton browser = new("Ouvrir dans le navigateur");
    readonly ToolStripButton about = new("À propos");
    readonly Label message = new() { Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter,
        Text = "Ouverture de Toolify…", ForeColor = Color.White, Padding = new Padding(30) };
    readonly bool smoke;
    readonly System.Windows.Forms.Timer deadline = new() { Interval = 30_000 };
    bool starting, redirected;
    public bool Verified { get; private set; }

    public Shell(bool smoke)
    {
        this.smoke = smoke;
        Text = "Toolify";
        BackColor = Color.FromArgb(16, 16, 20);
        ClientSize = new Size(1220, 800);
        MinimumSize = new Size(640, 450);
        StartPosition = FormStartPosition.CenterScreen;
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        var bar = new ToolStrip { GripStyle = ToolStripGripStyle.Hidden, Padding = new Padding(8, 5, 8, 5) };
        about.Alignment = browser.Alignment = ToolStripItemAlignment.Right;
        bar.Items.AddRange(new ToolStripItem[] { back, home, refresh, new ToolStripSeparator(),
            new ToolStripLabel(Navigation.Origin.IdnHost), about, browser });
        Controls.Add(view);
        Controls.Add(message);
        Controls.Add(bar);
        message.BringToFront();
        bar.BringToFront();
        back.Click += (_, _) => { if (view.CoreWebView2?.CanGoBack == true) view.CoreWebView2.GoBack(); };
        home.Click += (_, _) => Open(true);
        refresh.Click += (_, _) => Open(false);
        browser.Click += (_, _) => Launch(Navigation.Origin);
        about.Click += (_, _) => ShowNotices();
        deadline.Tick += (_, _) => Close();
        Shown += (_, _) => { if (smoke) deadline.Start(); Open(true); };
        FormClosed += (_, _) => deadline.Dispose();
    }

    async void Open(bool fromHome)
    {
        if (starting || IsDisposed) return;
        starting = true;
        try
        {
            if (view.CoreWebView2 == null)
            {
                var folder = smoke ? Path.Join(Path.GetTempPath(), "Toolify-check-" + Guid.NewGuid().ToString("N"))
                    : Path.Join(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Toolify", "WebView2");
                var environment = await CoreWebView2Environment.CreateAsync(null, folder);
                if (IsDisposed) return;
                await view.EnsureCoreWebView2Async(environment);
                if (IsDisposed) return;
                Configure(view.CoreWebView2 ?? throw new InvalidOperationException());
            }
            var core = view.CoreWebView2;
            if (fromHome || !Navigation.Internal(core.Source)) core.Navigate(Navigation.Home);
            else core.Reload();
        }
        catch (WebView2RuntimeNotFoundException)
        {
            Error("Microsoft Edge WebView2 est requis. Installe le runtime depuis Microsoft ou ouvre Toolify dans le navigateur.");
        }
        catch (Exception ex) when (ex is not OutOfMemoryException)
        {
            home.Enabled = refresh.Enabled = false;
            Error("Impossible de démarrer la vue web. Ferme puis relance Toolify, ou utilise le navigateur.");
        }
        finally { starting = false; }
    }

    void Configure(CoreWebView2 core)
    {
        core.Settings.AreHostObjectsAllowed = false;
        core.Settings.IsWebMessageEnabled = false;
        core.Settings.IsPasswordAutosaveEnabled = false;
        core.Settings.IsGeneralAutofillEnabled = false;
        core.Settings.IsBuiltInErrorPageEnabled = false;
        core.Settings.AreDevToolsEnabled = false;
        core.Settings.AreDefaultContextMenusEnabled = false;
        core.LaunchingExternalUriScheme += (_, e) => e.Cancel = true;
        core.ServerCertificateErrorDetected += (_, e) => e.Action = CoreWebView2ServerCertificateErrorAction.Cancel;
        core.PermissionRequested += (_, e) =>
        {
            e.SavesInProfile = false;
            e.State = Navigation.Internal(e.Uri) && e.IsUserInitiated
                ? CoreWebView2PermissionState.Default : CoreWebView2PermissionState.Deny;
        };
        core.NavigationStarting += (_, e) =>
        {
            if (Navigation.Internal(e.Uri)) return;
            e.Cancel = true;
            if (smoke && redirected && e.Uri == "https://outside.invalid/")
            {
                Verified = true;
                BeginInvoke(Close);
            }
            else if (e.IsUserInitiated && !e.IsRedirected) OfferExternal(e.Uri);
        };
        core.NewWindowRequested += (_, e) =>
        {
            e.Handled = true;
            if (!e.IsUserInitiated || smoke) return;
            string target = e.Uri;
            if (Navigation.Internal(target)) BeginInvoke(() => core.Navigate(target));
            else OfferExternal(target);
        };
        core.DownloadStarting += (_, e) =>
        {
            if (smoke || !Navigation.Internal(core.Source) || !Navigation.Download(e.DownloadOperation.Uri))
            {
                e.Cancel = true;
                return;
            }
            var pending = e.GetDeferral();
            BeginInvoke(() =>
            {
                try
                {
                    e.Handled = true;
                    using var chooser = new SaveFileDialog { FileName = Path.GetFileName(e.ResultFilePath),
                        Title = "Enregistrer le fichier de Toolify", OverwritePrompt = true };
                    if (chooser.ShowDialog(this) == DialogResult.OK) e.ResultFilePath = chooser.FileName;
                    else e.Cancel = true;
                }
                catch { e.Cancel = true; }
                finally { pending.Complete(); }
            });
        };
        core.HistoryChanged += (_, _) => back.Enabled = core.CanGoBack;
        core.ProcessFailed += (_, e) =>
        {
            if (e.ProcessFailedKind is CoreWebView2ProcessFailedKind.BrowserProcessExited
                or CoreWebView2ProcessFailedKind.RenderProcessExited)
                Error("La vue a été interrompue. Actualise la page ou relance Toolify.");
        };
        core.NavigationCompleted += (_, e) =>
        {
            if (e.WebErrorStatus == CoreWebView2WebErrorStatus.OperationCanceled) return;
            if (!e.IsSuccess || e.HttpStatusCode >= 400)
            {
                Error("Toolify est inaccessible. Vérifie ta connexion puis clique sur Actualiser.");
                return;
            }
            message.Visible = false;
            if (smoke)
            {
                if (core.Source != Navigation.Home || core.DocumentTitle != "Toolify smoke") { BeginInvoke(Close); return; }
                redirected = true;
                BeginInvoke(() => core.Navigate("https://outside.invalid/"));
            }
        };
        if (smoke)
        {
            // Exercise the real packaged WebView2 in CI without touching production.
            core.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All,
                CoreWebView2WebResourceRequestSourceKinds.All);
            core.WebResourceRequested += (_, e) =>
            {
                var html = "<!doctype html><title>Toolify smoke</title><p>Toolify</p>";
                e.Response = core.Environment.CreateWebResourceResponse(new MemoryStream(Encoding.UTF8.GetBytes(html)),
                    e.Request.Uri == Navigation.Home ? 200 : 404, "Test", "Content-Type: text/html");
            };
        }
    }

    void Error(string text)
    {
        if (IsDisposed) return;
        if (smoke) { BeginInvoke(Close); return; }
        message.Text = text;
        message.Visible = true;
    }

    void OfferExternal(string raw)
    {
        if (smoke || Navigation.Https(raw) is not { } target) return;
        BeginInvoke(() =>
        {
            if (MessageBox.Show(this, $"Ouvrir {target.IdnHost} dans le navigateur par défaut ?",
                "Lien externe", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2)
                == DialogResult.Yes) Launch(target);
        });
    }

    void Launch(Uri destination)
    {
        if (smoke) return;
        try { Process.Start(new ProcessStartInfo(destination.AbsoluteUri) { UseShellExecute = true }); }
        catch { MessageBox.Show(this, "Impossible d’ouvrir le navigateur par défaut.", "Toolify"); }
    }

    void ShowNotices()
    {
        using var box = new Form { Text = "Toolify pour Windows · 0.1.0 preview", StartPosition = FormStartPosition.CenterParent,
            ClientSize = new Size(680, 460) };
        var body = new StringBuilder("Toolify • Version de test pour Windows x64\r\n" +
            "Le site est chargé en ligne. Le profil de la vue web est enregistré dans %LOCALAPPDATA%\\Toolify\\WebView2.\r\n" +
            "Icône du site Toolify. Composants et licences inclus ci-dessous.\r\n");
        foreach (var name in new[] { "WebView2-license", "WebView2-notice", "Desktop-license", "Runtime-license", "Runtime-notices" })
        {
            using var reader = new StreamReader(typeof(Shell).Assembly.GetManifestResourceStream(name)!);
            body.AppendLine().AppendLine(name).AppendLine(reader.ReadToEnd().ReplaceLineEndings());
        }
        box.Controls.Add(new TextBox { Multiline = true, ScrollBars = ScrollBars.Vertical, ReadOnly = true,
            Text = body.ToString(), Dock = DockStyle.Fill });
        box.ShowDialog(this);
    }
}
