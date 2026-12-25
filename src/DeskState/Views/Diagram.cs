using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using Microsoft.UI.Xaml.Shapes;
using DeskState.Models;

namespace DeskState.Views;

public sealed class Diagram : Canvas
{
    public Diagram()
    {
        SizeChanged += (_, _) => Draw();
        DataContextChanged += (_, _) => Draw();
        ActualThemeChanged += (_, _) => Draw();
    }

    public void Draw()
    {
        Children.Clear();
        if (DataContext is not Workspace d || ActualWidth < 1 || ActualHeight < 1) return;
        var screens = d.Monitors.Select(m => m.Bounds).ToList();
        int x = screens.Min(b => b[0]), y = screens.Min(b => b[1]);
        int width = screens.Max(b => b[0]+b[2])-x, height = screens.Max(b => b[1]+b[3])-y;
        double k = Math.Min(ActualWidth/width, ActualHeight/height);
        Clip = new RectangleGeometry { Rect = new(0, 0, ActualWidth, ActualHeight) };
        var resources = Application.Current.Resources;
        var accent = (Brush)resources["AccentFillColorDefaultBrush"];
        var line = (Brush)resources["TextFillColorSecondaryBrush"];
        if (d.Color != "#3266DE" && !new Windows.UI.ViewManagement.AccessibilitySettings().HighContrast)
        {
            var rgb = Convert.FromHexString(d.Color[1..]);
            accent = new SolidColorBrush(Windows.UI.Color.FromArgb(255, rgb[0], rgb[1], rgb[2]));
        }
        void Place(FrameworkElement element, int[] b, double pad)
        {
            SetLeft(element, (ActualWidth-width*k)/2 + (b[0]-x)*k + pad);
            SetTop(element, (ActualHeight-height*k)/2 + (b[1]-y)*k + pad);
            Children.Add(element);
        }
        foreach (var b in screens)
            Place(new Rectangle { Stroke=line, RadiusX=3, RadiusY=3,
                Width=Math.Max(0,b[2]*k-1), Height=Math.Max(0,b[3]*k-1) }, b, 0);
        foreach (var w in d.Windows.AsEnumerable().Reverse().Where(w => w.Included))
        {
            var b = w.Rect;
            double rw = Math.Max(0,b[2]*k-6), rh = Math.Max(0,b[3]*k-6);
            Place(new Rectangle { Width=rw, Height=rh, Fill=accent, Opacity=w.State=="minimized" ? .08 : .22 }, b, 3);
            Place(new Rectangle { Width=rw, Height=rh, Stroke=accent, RadiusX=2, RadiusY=2 }, b, 3);
            if (ActualWidth > 300 && rw > 80 && rh > 36)
                Place(new TextBlock { Text=w.Name, FontSize=12, Width=rw-12, TextTrimming=TextTrimming.CharacterEllipsis }, b, 9);
        }
    }
}
