using DeskState.Interop;
using DeskState.Models;
using DeskState.Services;
using DeskState.ViewModels;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;

namespace DeskState;

public sealed partial class MainWindow
{
    Shell? shell;
    bool quitting;

    void Configure()
    {
        Theme.SelectedIndex = LibraryViewModel.Read("theme") switch { "Dark"=>2, "Light"=>1, _=>0 };
        Root.RequestedTheme = (ElementTheme)Theme.SelectedIndex;
        Theme.SelectionChanged += (_,_) =>
        {
            Root.RequestedTheme = (ElementTheme)Theme.SelectedIndex;
            LibraryViewModel.Write("theme",Theme.SelectedItem.ToString()!);
        };
        shell = new Shell(Handle);
        VM.PropertyChanged += (_,e) =>
        {
            if (e.PropertyName == nameof(VM.Visible)) shell.Names = VM.Visible.Select(d => d.Name).ToArray();
        };
        shell.Command += choice => DispatcherQueue.TryEnqueue(() =>
        {
            if (choice == 2) { quitting=true; Close(); return; }
            AppWindow.Show();
            Activate();
            if (choice >= 3 && choice-3 < VM.Visible.Length) Run(() => Restore(VM.Visible[choice-3]));
        });
        AppWindow.Closing += (_,e) =>
        {
            if (Tray.IsOn && !quitting) { e.Cancel=true; AppWindow.Hide(); }
            else restoring?.Cancel();
        };
        Closed += (_,_) => shell.Dispose();
        ConfigureOption(Tray,"tray",shell.Tray);
        ConfigureOption(Hotkey,"hotkey",shell.Hotkey);
        ConfigureOption(Startup,"startup",enabled => Shell.Shortcut(null,enabled),false);
    }

    void ConfigureOption(ToggleSwitch toggle,string key,Action<bool> change,bool register=true)
    {
        toggle.IsOn = LibraryViewModel.Enabled(key);
        bool updating = false;
        void Apply()
        {
            if (updating) return;
            updating=true;
            try
            {
                change(toggle.IsOn);
                LibraryViewModel.Write(key,toggle.IsOn.ToString());
            }
            catch (Exception ex)
            {
                Journal.Error(key,ex);
                Message(ex.Message);
                toggle.IsOn = !toggle.IsOn;
            }
            finally { updating=false; }
        }
        if (register && toggle.IsOn) Apply();
        toggle.Toggled += (_,_) => Apply();
    }

    Task CreateShortcut(Workspace d)
    {
        Shell.Shortcut(d.Id);
        Message("Desktop shortcut created.",InfoBarSeverity.Success);
        return Task.CompletedTask;
    }
}
