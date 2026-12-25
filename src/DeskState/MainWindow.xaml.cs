using DeskState.Models;
using DeskState.Services;
using DeskState.ViewModels;
using DeskState.Views;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using Microsoft.UI.Xaml.Media;
using System.Text.Json;
using Windows.System;
using Windows.Storage.Pickers;
using WinRT.Interop;

namespace DeskState;

public sealed partial class MainWindow : Window
{
    public LibraryViewModel VM { get; } = new();
    private CancellationTokenSource? restoring;
    private nint Handle => WindowNative.GetWindowHandle(this);
    private Workspace? selected;

    public MainWindow()
    {
        InitializeComponent();
        ExtendsContentIntoTitleBar = true;
        SetTitleBar(Bar);
        if (Microsoft.UI.Composition.SystemBackdrops.MicaController.IsSupported())
            SystemBackdrop = new MicaBackdrop();
        AppWindow.Resize(new(1060, 760));
        Nav.SelectedItem = Home;
        Nav.SelectionChanged += (_, _) => Navigate();
        Nav.BackRequested += (_, _) => Navigate();
        VM.PropertyChanged += (_, e) =>
        {
            if (e.PropertyName != nameof(VM.Visible)) return;
            Saved.ItemsSource = VM.Visible;
            Empty.Visibility = VM.Visible.Length == 0 ? Visibility.Visible : Visibility.Collapsed;
            Empty.Text = VM.Query.Length == 0 ? "Capture a workspace to save your current window layout." : "No matching workspaces.";
        };
        Capture.Click += (_, _) => Run(() => Review());
        Import.Click += (_, _) => Run(ImportFile);
        Search.TextChanged += (_, _) => VM.Query = Search.Text.Trim();
        Sort.SelectionChanged += (_, _) => VM.Order = Sort.SelectedIndex;
        Saved.ItemClick += (_, e) => Open((Workspace)e.ClickedItem);
        Saved.ContextRequested += (_, e) =>
        {
            if (e.OriginalSource is FrameworkElement { DataContext: Workspace d } item
                )
            {
                Menu(d).ShowAt(item);
                e.Handled = true;
            }
        };
        Cancel.Click += (_, _) => restoring?.Cancel();
        Shortcut(VirtualKey.N, () => Run(() => Review()));
        Shortcut(VirtualKey.F, () => { Nav.SelectedItem = Home; Navigate(); Search.Focus(FocusState.Keyboard); });
        Shortcut(VirtualKey.R, () => Run(Refresh));
        Configure();
        Root.Loaded += Start;
    }

    void Shortcut(VirtualKey key, Action action)
    {
        var accelerator = new KeyboardAccelerator { Key=key, Modifiers=VirtualKeyModifiers.Control };
        accelerator.Invoked += (_, args) => { if (!VM.Busy) action(); args.Handled = true; };
        Root.KeyboardAccelerators.Add(accelerator);
    }

    void Start(object sender, RoutedEventArgs e)
    {
        Root.Loaded -= Start;
        Run(async () =>
        {
            await Refresh();
            if (Environment.GetCommandLineArgs() is [_, "--workspace", var id])
                await Restore(VM.Visible.Single(d => d.Id == id));
        });
    }

    void Navigate()
    {
        selected = null;
        Details.Content = null;
        Details.Visibility = Visibility.Collapsed;
        Nav.IsBackButtonVisible = NavigationViewBackButtonVisible.Collapsed;
        Library.Visibility = Nav.SelectedItem as NavigationViewItem == Home ? Visibility.Visible : Visibility.Collapsed;
        Preferences.Visibility = Nav.SelectedItem as NavigationViewItem == Settings ? Visibility.Visible : Visibility.Collapsed;
        History.Visibility = Nav.SelectedItem as NavigationViewItem == Activity ? Visibility.Visible : Visibility.Collapsed;
        History.ItemsSource = VM.History;
        Heading.Text = Nav.SelectedItem as NavigationViewItem == Activity ? "Activity" : Nav.SelectedItem as NavigationViewItem == Settings ? "Settings" : "Workspaces";
    }

    void Message(string text, InfoBarSeverity severity = InfoBarSeverity.Error)
    {
        Notice.Severity = severity;
        Notice.Message = text;
        Notice.IsOpen = true;
    }

    async void Run(Func<Task> action)
    {
        if (VM.Busy) return;
        VM.Busy = true;
        Notice.IsOpen = false;
        Pages.IsHitTestVisible = false;
        try { await action(); }
        catch (OperationCanceledException) { Message("Cancelled", InfoBarSeverity.Informational); }
        catch (Exception ex)
        {
            Journal.Error(action.Method.Name, ex);
            Message(ex.Message);
        }
        finally
        {
            Pages.IsHitTestVisible = true;
            VM.Busy = false;
            ProgressPanel.Visibility = Visibility.Collapsed;
        }
    }

    async Task Refresh()
    {
        int invalid = await VM.Refresh();
        History.ItemsSource = VM.History;
        if (invalid > 0) Message($"Could not open {invalid} workspace file(s). Check your backups.", InfoBarSeverity.Warning);
    }

    void Open(Workspace source)
    {
        selected = source;
        var draft = JsonSerializer.Deserialize<Workspace>(JsonSerializer.Serialize(source, Engine.Json), Engine.Json)!;
        Library.Visibility = Visibility.Collapsed;
        Details.Visibility = Visibility.Visible;
        Nav.IsBackButtonVisible = NavigationViewBackButtonVisible.Visible;
        Heading.Text = source.Name;
        Details.Content = new Editor(draft, d => Run(() => Save(d)),
            () => Run(() => Restore(source)), () => Run(() => Review(source)), PickApplication);
    }

    async Task Save(Workspace draft)
    {
        if (string.IsNullOrWhiteSpace(draft.Name) || !draft.Windows.Any(w => w.Included))
            throw new ArgumentException("Enter a workspace name and include at least one window.");
        if (!System.Text.RegularExpressions.Regex.IsMatch(draft.Color, "^#[a-fA-F0-9]{6}$") ||
            string.IsNullOrWhiteSpace(draft.Icon)) throw new ArgumentException("Choose a symbol and a color such as #3266DE.");
        var copy = JsonSerializer.Deserialize<Workspace>(JsonSerializer.Serialize(draft, Engine.Json), Engine.Json)!;
        copy.Windows = copy.Windows.Where((_,i) => draft.Windows[i].Included).ToList();
        await Engine.Run("save", copy);
        Nav.SelectedItem = Home;
        Navigate();
        Search.Text = "";
        await Refresh();
    }

    ContentDialog Dialog(string title, object content, string accept) => new() {
        XamlRoot=Root.XamlRoot, Title=title, Content=content, RequestedTheme=Root.ActualTheme,
        PrimaryButtonText=accept, CloseButtonText="Cancel", DefaultButton=ContentDialogButton.Close
    };

    async Task Review(Workspace? previous = null)
    {
        var reply = await Engine.Run("capture");
        var d = reply.Doc!;
        if (d.Windows.Count == 0) { Message("No manageable windows found.", InfoBarSeverity.Informational); return; }
        for (int i=0; i<d.Windows.Count; i++) d.Windows[i].Title = reply.Titles![i];
        if (previous != null)
        {
            d.Id = previous.Id;
            d.Modified = previous.Modified;
            d.Color = previous.Color;
            d.Icon = previous.Icon;
            d.Imported = previous.Imported;
        }
        var name = new TextBox { Header="Workspace name", Text=previous?.Name ?? "", MaxLength=100 };
        var list = new WindowList(d) { ReviewOnly=true, Height=Math.Min(340, Root.ActualHeight*.44) };
        var panel = new StackPanel { Spacing=12, Children={name,list} };
        var dialog = Dialog(previous == null ? "Capture workspace" : "Update workspace",panel,"Save");
        void Check() => dialog.IsPrimaryButtonEnabled = name.Text.Trim().Length > 0 && d.Windows.Any(w => w.Included);
        name.TextChanged += (_, _) => Check();
        list.Changed += Check;
        Check();
        if (await dialog.ShowAsync() == ContentDialogResult.Primary)
        {
            d.Name = name.Text.Trim();
            await Save(d);
        }
    }

    void RestoreClicked(object sender, RoutedEventArgs e) =>
        Run(() => Restore((Workspace)((Button)sender).DataContext));

    async Task Restore(Workspace d)
    {
        if (d.Imported)
        {
            var paths = d.Windows.Select(w => w.Exe + (w.Folder is null ? "" : "\n" + w.Folder)).Distinct();
            var text = "Only continue if you trust all these paths.\n\n" + string.Join("\n\n",paths);
            var list = new ScrollViewer { MaxHeight=360, Content=new TextBlock { Text=text, TextWrapping=TextWrapping.Wrap } };
            if (await Dialog("Restore imported workspace?",list,"Restore").ShowAsync() != ContentDialogResult.Primary) return;
        }
        using var source = new CancellationTokenSource();
        restoring = source;
        ProgressPanel.Visibility = Visibility.Visible;
        Meter.Maximum = d.Windows.Count;
        Meter.Value = 0;
        Status.Text = "Restoring " + d.Name;
        var progress = new Progress<Reply>(item =>
        {
            if (restoring != source) return;
            Meter.Value = item.Step!.Value;
            Status.Text = $"{item.Step} / {d.Windows.Count}    {Path.GetFileName(item.Text)}";
        });
        try
        {
            var summary = await VM.Restore(d,progress,source.Token);
            History.ItemsSource = VM.History;
            bool issues = VM.History[0].Rows.Any(r => !r[1].StartsWith("Success"));
            Message(summary, issues ? InfoBarSeverity.Warning : InfoBarSeverity.Success);
        }
        finally { restoring = null; }
    }

    void MoreClicked(object sender, RoutedEventArgs e)
    {
        var button = (Button)sender;
        Menu((Workspace)button.DataContext).ShowAt(button);
    }

    MenuFlyout Menu(Workspace d)
    {
        var menu = new MenuFlyout();
        void Add(string text, Symbol symbol, Func<Task> action)
        {
            var item = new MenuFlyoutItem { Text=text, Icon=new SymbolIcon(symbol) };
            item.Click += (_, _) => Run(action);
            menu.Items.Add(item);
        }
        Add("Edit", Symbol.Edit, () => { Open(d); return Task.CompletedTask; });
        Add("Duplicate", Symbol.Copy, async () =>
        {
            var copy = JsonSerializer.Deserialize<Workspace>(JsonSerializer.Serialize(d,Engine.Json),Engine.Json)!;
            copy.Id = Guid.NewGuid().ToString("N");
            copy.Name = d.Name[..Math.Min(94,d.Name.Length)] + " copy";
            await Save(copy);
        });
        Add("Export", Symbol.Share, async () =>
        {
            var picker = new FolderPicker { FileTypeFilter={"*"} };
            InitializeWithWindow.Initialize(picker, Handle);
            if (await picker.PickSingleFolderAsync() is { } folder)
            {
                string path = Path.Combine(folder.Path, $"DeskState-{d.Id[..8]}-{DateTime.Now:yyyyMMddHHmmss}.json");
                await Engine.Run("export",d,path);
                Message("Exported to " + path, InfoBarSeverity.Success);
            }
        });
        Add("Desktop shortcut", Symbol.Link, () => CreateShortcut(d));
        menu.Items.Add(new MenuFlyoutSeparator());
        Add("Delete", Symbol.Delete, async () =>
        {
            if (await Dialog("Delete workspace?", $"Delete {d.Name} and its backup?", "Delete").ShowAsync() != ContentDialogResult.Primary) return;
            await Engine.Run("delete", d);
            await Refresh();
        });
        return menu;
    }

    async Task ImportFile()
    {
        var picker = new FileOpenPicker { FileTypeFilter={".json"} };
        InitializeWithWindow.Initialize(picker, Handle);
        if (await picker.PickSingleFileAsync() is not { } file) return;
        var d = (await Engine.Run("import", path:file.Path)).Doc!;
        await Save(d);
        Message("Workspace imported. You’ll be asked to review executable paths before restoring.", InfoBarSeverity.Informational);
    }

    async Task<string?> PickApplication(bool folder)
    {
        try
        {
            if (folder)
            {
                var select = new FolderPicker { FileTypeFilter={"*"} };
                InitializeWithWindow.Initialize(select, Handle);
                return (await select.PickSingleFolderAsync())?.Path;
            }
            var picker = new FileOpenPicker { FileTypeFilter={".exe"} };
            InitializeWithWindow.Initialize(picker, Handle);
            return (await picker.PickSingleFileAsync())?.Path;
        }
        catch (Exception ex) { Journal.Error("Picker",ex); Message(ex.Message); return null; }
    }
}

