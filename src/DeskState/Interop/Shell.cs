using System.Runtime.InteropServices;

namespace DeskState.Interop;

internal sealed class Shell : IDisposable
{
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct Notify
    {
        public int Size;
        public nint Window;
        public uint Id, Flags, Callback;
        public nint Icon;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=128)] public string Tip;
    }
    [StructLayout(LayoutKind.Sequential)] struct Point { public int X,Y; }
    delegate nint Handler(nint h, uint msg, nuint wp, nint lp, nuint id, nuint data);
    [DllImport("comctl32")] static extern bool SetWindowSubclass(nint h, Handler fn, nuint id, nuint data);
    [DllImport("comctl32")] static extern bool RemoveWindowSubclass(nint h, Handler fn, nuint id);
    [DllImport("comctl32")] static extern nint DefSubclassProc(nint h, uint msg, nuint wp, nint lp);
    [DllImport("shell32", CharSet=CharSet.Unicode)] static extern bool Shell_NotifyIcon(uint cmd, ref Notify info);
    [DllImport("user32")] static extern nint LoadIconW(nint instance, nint name);
    [DllImport("user32")] static extern bool RegisterHotKey(nint h, int id, uint mods, uint key);
    [DllImport("user32")] static extern bool UnregisterHotKey(nint h, int id);
    [DllImport("user32")] static extern nint CreatePopupMenu();
    [DllImport("user32")] static extern bool DestroyMenu(nint menu);
    [DllImport("user32", CharSet=CharSet.Unicode, ExactSpelling=true)] static extern bool AppendMenuW(nint menu, uint flags, nuint id, string text);
    [DllImport("user32")] static extern bool GetCursorPos(out Point point);
    [DllImport("user32")] static extern bool SetForegroundWindow(nint h);
    [DllImport("user32")] static extern int TrackPopupMenu(nint menu,uint flags,int x,int y,int reserved,nint h,nint rect);

    readonly Handler handler;
    Notify info;
    public event Action<int>? Command;
    public string[] Names { get; set; } = [];
    public Shell(nint hwnd)
    {
        info = new() { Size=Marshal.SizeOf<Notify>(), Window=hwnd, Id=1, Flags=7, Callback=0x8041,
                       Icon=LoadIconW(0,32512), Tip="DeskState" };
        handler = HandleMessage;
        if (!SetWindowSubclass(hwnd,handler,1,0)) throw new InvalidOperationException("Window integration failed.");
    }
    public void Tray(bool enabled)
    {
        if (!Shell_NotifyIcon(enabled ? 0u : 2u, ref info) && enabled)
            throw new InvalidOperationException("Notification area unavailable.");
    }
    public void Hotkey(bool enabled)
    {
        UnregisterHotKey(info.Window,121);
        if (enabled && !RegisterHotKey(info.Window,121,0x4003,68))
            throw new InvalidOperationException("Ctrl+Alt+D is already in use.");
    }
    nint HandleMessage(nint h,uint msg,nuint wp,nint lp,nuint id,nuint data)
    {
        if (msg == 0x312 && wp == 121 || msg == info.Callback && lp == 0x202)
            Command?.Invoke(1);
        if (msg == info.Callback && lp == 0x205)
        {
            var menu = CreatePopupMenu();
            try
            {
                AppendMenuW(menu,0,1,"Open DeskState");
                for (int i=0; i<Names.Length; i++)
                    AppendMenuW(menu,0,(nuint)(3+i),Names[i].Replace("&","&&"));
                AppendMenuW(menu,0,2,"Quit");
                GetCursorPos(out var p);
                SetForegroundWindow(h);
                int choice = TrackPopupMenu(menu,0x102,p.X,p.Y,0,h,0);
                if (choice > 0) Command?.Invoke(choice);
            }
            finally { DestroyMenu(menu); }
        }
        return DefSubclassProc(h,msg,wp,lp);
    }

    public static void Shortcut(string? id, bool enabled=true)
    {
        var folder = id == null ? Environment.SpecialFolder.Startup : Environment.SpecialFolder.DesktopDirectory;
        var link = Path.Combine(Environment.GetFolderPath(folder),id == null ? "DeskState.lnk" : $"DeskState-{id[..10]}.lnk");
        if (!enabled) { File.Delete(link); return; }
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell",true)!)!;
        dynamic shortcut = shell.CreateShortcut(link);
        shortcut.TargetPath = Environment.ProcessPath!;
        shortcut.WorkingDirectory = AppContext.BaseDirectory;
        shortcut.Arguments = id == null ? "" : "--workspace " + id;
        shortcut.Save();
    }
    public void Dispose()
    {
        Tray(false);
        Hotkey(false);
        RemoveWindowSubclass(info.Window,handler,1);
    }
}
