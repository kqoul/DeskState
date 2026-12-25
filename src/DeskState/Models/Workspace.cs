using CommunityToolkit.Mvvm.ComponentModel;
using System.Text.Json.Serialization;

namespace DeskState.Models;

public sealed record Display(string Device, int[] Bounds, int[] Work, bool Primary);

public sealed partial class Placement : ObservableObject
{
    [JsonRequired] public string Exe { get; init; } = null!;
    [JsonRequired] public string Class { get; init; } = null!;
    [JsonRequired] public string Device { get; set; } = null!;
    [JsonRequired] public string State { get; set; } = null!;
    [JsonRequired] public int[] Rect { get; set; } = null!;
    public string? Folder { get; init; }
    [JsonIgnore] public string Name => Path.GetFileNameWithoutExtension(Exe);
    [JsonIgnore] public string? Title { get; set; }
    [JsonIgnore] public string Caption => string.IsNullOrEmpty(Title) ? Folder ?? Exe : Title;
    [JsonIgnore] public string Monitor => Device.Split('\\').Last().Replace("DISPLAY", "Display ");
    [JsonIgnore] public string Summary => $"{Monitor}   ·   {Rect[2]} × {Rect[3]}   ·   {State}";
    [JsonIgnore] public bool Included { get; set; } = true;
    private Microsoft.UI.Xaml.Media.ImageSource? icon;
    [JsonIgnore] public Microsoft.UI.Xaml.Media.ImageSource? Image
    {
        get => icon;
        set => SetProperty(ref icon, value);
    }
    [JsonIgnore] public bool Trusted { get; set; }
    public override string ToString() => $"{Name}, {Caption}, {Summary}";
}

public sealed class Workspace
{
    public int Version { get; init; }
    [JsonRequired] public string Id { get; set; } = null!;
    [JsonRequired] public string Name { get; set; } = null!;
    [JsonRequired] public string Modified { get; set; } = null!;
    [JsonRequired] public string Captured { get; init; } = null!;
    [JsonRequired] public string Color { get; set; } = null!;
    [JsonRequired] public string Icon { get; set; } = null!;
    public bool Imported { get; set; }
    [JsonRequired] public List<Display> Monitors { get; init; } = null!;
    [JsonRequired] public List<Placement> Windows { get; set; } = null!;
    [JsonIgnore] public string? Last { get; set; }
    [JsonIgnore] public string LastLabel => Last is null ? "Never restored" :
        "Restored " + DateTime.Parse(Last).ToString("g");
    [JsonIgnore] public string Summary
    {
        get
        {
            int count = Windows.Select(w => w.Exe).Distinct(StringComparer.OrdinalIgnoreCase).Count();
            return $"{count} {(count == 1 ? "app" : "apps")}  ·  {Windows.Count} {(Windows.Count == 1 ? "window" : "windows")}";
        }
    }
    public override string ToString() => $"{Name}, {Summary}, {LastLabel}";
}

public sealed record ActivityEntry(string Id, string Name, string Date, string[][] Rows)
{
    public string Header => $"{Name}   ·   {DateTime.Parse(Date):g}";
    public string Details => string.Join("\n", Rows.Select(r => $"{Path.GetFileNameWithoutExtension(r[0])}    {r[1]}"));
}

public sealed record Reply(Workspace? Doc, Workspace[]? Docs, int Invalid, string[]? Titles,
                           string[][]? Rows, string? Error, int? Step, string? Text);
