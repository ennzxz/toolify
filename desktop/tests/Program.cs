using Toolify;
int checks = 0;
void Check(bool ok, string detail)
{
    if (!ok) throw new InvalidOperationException(detail);
    checks++;
}
const string home = Navigation.Home;
foreach (var s in new[] { home, home + "outils?q=test#favoris", "https://TOOLIFY.elion7721.workers.dev:443/" })
{
    Check(Navigation.Internal(s), "Navigation interne");
    Check(Navigation.Download(s), "Téléchargement interne");
}
foreach (var s in new string?[] { null, "", "http://toolify.elion7721.workers.dev/", "toolify:open", "file:///C:/",
    "javascript:void(0)", "//toolify.elion7721.workers.dev/", "https://toolify.elion7721.workers.dev:444/",
    "https://toolify.elion7721.workers.dev@external.invalid/", "https://name@toolify.elion7721.workers.dev/",
    "https://toolify.elion7721.workers.dev\\@example.org/", "ms-settings:", home + "\n", "data:text/html,test" })
{
    Check(Navigation.Https(s) == null, "URL refusée");
    Check(!Navigation.Internal(s) && !Navigation.Download(s), "Origine refusée");
}
foreach (var s in new[] { "https://toolify.elion7721.workers.dev.example.org/", "https://example.org/#" + home,
    "https://toolify.elion7721.workers.dev./", "https://example.org/", "https://other.elion7721.workers.dev/" })
    Check(!Navigation.Internal(s) && !Navigation.Download(s), "Sites externes");
Check(Navigation.Https("https://example.org/")?.IdnHost == "example.org", "Confirmation du domaine externe");
Check(Navigation.Download("blob:" + home + "result"), "Export du site");
Check(!Navigation.Internal("blob:" + home + "result"), "Aucune navigation blob");
Check(!Navigation.Download("blob:https://example.org/1"), "Aucun export externe");
Console.WriteLine($"{checks} contrôles de navigation et de téléchargement réussis.");
