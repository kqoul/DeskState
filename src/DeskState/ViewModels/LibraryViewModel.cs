using CommunityToolkit.Mvvm.ComponentModel;
using DeskState.Models;
using DeskState.Services;
using Microsoft.Win32;
using System.Text.Json;

namespace DeskState.ViewModels;

public sealed partial class LibraryViewModel : ObservableObject
{
    static readonly string Key = @"HKEY_CURRENT_USER\Software\DeskState\DeskState"
#if DEBUG
        + (Environment.GetEnvironmentVariable("DESKSTATE_TEST") == "1" ? @"\Tests" : "")
#endif
        ;
    public static string Read(string key, string fallback = "") =>
        Registry.GetValue(Key, key, fallback)?.ToString() ?? fallback;
    public static void Write(string key, string value) => Registry.SetValue(Key, key, value);
    public static bool Enabled(string key) => Read(key).Equals("true", StringComparison.OrdinalIgnoreCase);

    private Workspace[] all = [];
    public List<ActivityEntry> History { get; private set; } = [];
    [ObservableProperty] public partial Workspace[] Visible { get; set; } = [];
    [ObservableProperty] public partial bool Busy { get; set; }
    [ObservableProperty] public partial string Query { get; set; } = "";
    [ObservableProperty] public partial int Order { get; set; }
    partial void OnQueryChanged(string value) => Filter();
    partial void OnOrderChanged(int value) => Filter();

    public async Task<int> Refresh()
    {
        var reply = await Engine.Run("list");
        all = reply.Docs!;
        try { History = JsonSerializer.Deserialize<List<ActivityEntry>>(Read("history","[]"), Engine.Json) ?? []; }
        catch (JsonException e) { Journal.Error("history", e); }
        Filter();
        return reply.Invalid;
    }

    private void Filter()
    {
        foreach (var d in all)
        {
            d.Last = History.FirstOrDefault(e => e.Id == d.Id)?.Date;
            foreach (var w in d.Windows) w.Trusted = !d.Imported;
        }
        var matches = all.Where(d => d.Name.Contains(Query, StringComparison.CurrentCultureIgnoreCase));
        Visible = (Order switch {
            1 => matches.OrderBy(d => d.Name),
            2 => matches.OrderByDescending(d => d.Last),
            _ => matches.OrderByDescending(d => d.Modified)
        }).ToArray();
    }

    public async Task<string> Restore(Workspace doc, IProgress<Reply> progress, CancellationToken token)
    {
        var result = await Engine.Run("restore", doc, approved:true, progress:progress, token:token);
        var rows = result.Rows!;
        History.Insert(0, new(doc.Id, doc.Name, DateTime.Now.ToString("s"), rows));
        History = History.Take(50).ToList();
        Write("history", JsonSerializer.Serialize(History, Engine.Json));
        Filter();
        int Count(string prefix) => rows.Count(r => r[1].StartsWith(prefix));
        return $"{doc.Name}   ·   {Count("Success")} succeeded, {Count("Skipped")} skipped, {Count("Failed")} failed";
    }
}
