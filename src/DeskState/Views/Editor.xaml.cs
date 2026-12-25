using DeskState.Models;
using Microsoft.UI.Xaml.Controls;
using System.Text.RegularExpressions;

namespace DeskState.Views;

public sealed partial class Editor : UserControl
{
    public Editor(Workspace d, Action<Workspace> save, Action restore, Action update, Func<bool,Task<string?>> pick)
    {
        InitializeComponent();
        TitleField.Text = d.Name;
        SymbolField.Text = d.Icon;
        ColorField.Text = d.Color;
        Preview.DataContext = d;
        var list = new WindowList(d);
        Entries.Content = list;
        list.Changed += Preview.Draw;
        Save.Click += (_, _) =>
        {
            d.Name = TitleField.Text.Trim();
            d.Icon = SymbolField.Text;
            d.Color = ColorField.Text;
            save(d);
        };
        Restore.Click += (_, _) => restore();
        Update.Click += (_, _) => update();
        AddApp.Click += async (_, _) => await Add(false);
        AddFolder.Click += async (_, _) => await Add(true);

        async Task Add(bool folder)
        {
            if (await pick(folder) is not string path) return;
            var m = d.Monitors[0];
            d.Windows.Add(new() { State="normal", Device=m.Device, Rect=[..m.Work],
                Exe=folder ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"explorer.exe") : path,
                Class=folder ? "CabinetWClass" : "*", Folder=folder ? path : null });
            list.Reload();
        }
    }
}
