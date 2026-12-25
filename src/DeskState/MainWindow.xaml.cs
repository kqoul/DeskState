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


    public MainWindow()
    {
        InitializeComponent();
        ExtendsContentIntoTitleBar = true;
        SetTitleBar(Bar);
        if (Microsoft.UI.Composition.SystemBackdrops.MicaController.IsSupported())
            SystemBackdrop = new MicaBackdrop();
        double workWidth = (double)Microsoft.UI.Windowing.DisplayArea.GetFromWindowId(AppWindow.Id,
            Microsoft.UI.Windowing.DisplayAreaFallback.Primary).WorkArea.Width;
        AppWindow.Resize(new((int)Math.Min(1060, workWidth), 760));
        Root.SizeChanged += (_, e) =>
        {
            bool narrow = e.NewSize.Width < 740;
            Commands.DefaultLabelPosition = narrow ? CommandBarDefaultLabelPosition.Bottom : CommandBarDefaultLabelPosition.Right;
            Sort.Width = narrow ? 100 : 150;
        };
        Nav.SelectedItem = Home;
        Nav.SelectionChanged += (_, _) => Navigate();
        Nav.ItemInvoked += (_, args) => { if (args.InvokedItemContainer == Home) Navigate(); };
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
            if (e.OriginalSource is FrameworkElement { DataContext: Workspace d } item)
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
}
