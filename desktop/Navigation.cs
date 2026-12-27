namespace Toolify;

internal static class Navigation
{
    internal const string Home = "https://toolify.elion7721.workers.dev/";
    internal static readonly Uri Origin = new(Home);

    // Reparse the destination supplied by the browser. Never use a host prefix.
    public static Uri? Https(string? raw)
    {
        if (string.IsNullOrWhiteSpace(raw) || raw.Any(char.IsControl) || raw.Contains('\\')
            || !raw.StartsWith("https://", StringComparison.OrdinalIgnoreCase)
            || !Uri.TryCreate(raw, UriKind.Absolute, out var u)
            || !u.IsDefaultPort || u.UserInfo.Length != 0 || u.HostNameType != UriHostNameType.Dns)
            return null;
        return u;
    }

    public static bool Internal(string? url) =>
        Https(url) is { } u && string.Equals(u.IdnHost, Origin.IdnHost, StringComparison.OrdinalIgnoreCase);

    public static bool Download(string? url) => Internal(url) ||
        (url?.StartsWith("blob:", StringComparison.Ordinal) == true && Internal(url[5..]));
}
