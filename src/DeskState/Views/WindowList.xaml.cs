using DeskState.Models;
using DeskState.Services;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media.Imaging;
using Windows.Storage;
using Windows.Storage.FileProperties;

namespace DeskState.Views;

public sealed partial class WindowList : UserControl
{
    public bool ReviewOnly { get; set; }
    public event Action? Changed;
    public Workspace Document { get; }
    public WindowList(Workspace d)
    {
        Document = d;
        InitializeComponent();
        Reload();
    }

    public void Reload()
    {
        foreach (var w in Document.Windows) w.Trusted = !Document.Imported;
        Items.ItemsSource = null;
        Items.ItemsSource = Document.Windows;
        Changed?.Invoke();
    }

    void Toggle(object sender, RoutedEventArgs e)
    {
        var check = (CheckBox)sender;
        ((Placement)check.DataContext).Included = check.IsChecked == true;
        Changed?.Invoke();
    }

    void EditLoaded(object sender, RoutedEventArgs e) =>
        ((Button)sender).Visibility = ReviewOnly ? Visibility.Collapsed : Visibility.Visible;

    void ChangeIcon(FrameworkElement sender, DataContextChangedEventArgs args) => LoadIcon(sender, null!);

    async void LoadIcon(object sender, RoutedEventArgs e)
    {
        var image = (Image)sender;
        image.Source = null;
        if (!image.IsLoaded || image.DataContext is not Placement { Trusted:true } w) return;
        try
        {
            var file = await StorageFile.GetFileFromPathAsync(w.Exe);
            using var icon = await file.GetThumbnailAsync(ThumbnailMode.SingleItem, 32, ThumbnailOptions.UseCurrentScale);
            if (icon is null) return;
            var bitmap = new BitmapImage();
            await bitmap.SetSourceAsync(icon);
            if (image.DataContext == w) image.Source = bitmap;
        }
        catch (Exception ex) { Journal.Error("LoadIcon", ex); }
    }

    async void Position(object sender, RoutedEventArgs e)
    {
        var w = (Placement)((Button)sender).DataContext;
        var panel = new StackPanel { Spacing = 8 };
        var state = new ComboBox { Header="State", ItemsSource=new[] {"normal","maximized","minimized"}, SelectedItem=w.State };
        panel.Children.Add(state);
        string[] names = ["Screen X","Screen Y","Width","Height"];
        var fields = names.Select((name,i) => new NumberBox {
            Header=name, Value=w.Rect[i], Minimum=i<2 ? -200000 : 1, Maximum=200000,
            SpinButtonPlacementMode=NumberBoxSpinButtonPlacementMode.Compact
        }).ToArray();
        foreach (var f in fields) panel.Children.Add(f);
        var dialog = new ContentDialog { Title=w.Name, Content=panel, PrimaryButtonText="Apply", CloseButtonText="Cancel",
            XamlRoot=XamlRoot, RequestedTheme=ActualTheme };
        dialog.PrimaryButtonClick += (_, args) => args.Cancel = fields.Any(f => !double.IsFinite(f.Value));
        if (await dialog.ShowAsync() != ContentDialogResult.Primary) return;
        var r = w.Rect = fields.Select(f => (int)Math.Round(f.Value)).ToArray();
        w.State = (string)state.SelectedItem;
        long Overlap(int[] b, int i) => Math.Max(0, Math.Min(b[i]+b[i+2], r[i]+r[i+2])-Math.Max(b[i],r[i]));
        w.Device = Document.Monitors.MaxBy(m => Overlap(m.Bounds,0)*Overlap(m.Bounds,1))!.Device;
        Reload();
    }
}

