using System.Runtime.InteropServices.WindowsRuntime;
using DeskState.Models;
using DeskState.Services;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media.Imaging;
using DeskState.Interop;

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
        Items.ContainerContentChanging += Realize;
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

    async void Realize(ListViewBase sender, ContainerContentChangingEventArgs e)
    {
        if (e.InRecycleQueue || e.Item is not Placement { Trusted:true, Image:null } w) return;
        try
        {
            var data = await Task.Run(() => ShellIcon.Read(w.Exe));
            if (data == null) return;
            var bitmap = new WriteableBitmap(ShellIcon.Size, ShellIcon.Size);
            using (var stream = bitmap.PixelBuffer.AsStream()) stream.Write(data);
            bitmap.Invalidate();
            w.Image = bitmap;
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
