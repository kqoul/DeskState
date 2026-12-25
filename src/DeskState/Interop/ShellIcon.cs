using System.Runtime.InteropServices;

namespace DeskState.Interop;

// Extract only the application icon. This does not request a document preview.
internal static class ShellIcon
{
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    private struct FileInfo
    {
        public nint Icon;
        public int Index;
        public uint Attributes;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=260)] public string Name;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=80)] public string Type;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct Header
    {
        public uint Size;
        public int Width, Height;
        public ushort Planes, Bits;
        public uint Compression, SizeImage;
        public int XPixels, YPixels;
        public uint Colors, Important;
    }

    [DllImport("shell32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    static extern nuint SHGetFileInfoW(string path, uint attrs, out FileInfo info, uint size, uint flags);
    [DllImport("user32")] static extern bool DestroyIcon(nint icon);
    [DllImport("user32")] static extern bool DrawIconEx(nint dc, int x, int y, nint icon,
        int width, int height, uint step, nint brush, uint flags);
    [DllImport("gdi32")] static extern nint CreateCompatibleDC(nint dc);
    [DllImport("gdi32")] static extern nint CreateDIBSection(nint dc, ref Header header,
        uint usage, out nint bits, nint section, uint offset);
    [DllImport("gdi32")] static extern nint SelectObject(nint dc, nint obj);
    [DllImport("gdi32")] static extern bool DeleteObject(nint obj);
    [DllImport("gdi32")] static extern bool DeleteDC(nint dc);
    [DllImport("gdi32")] static extern bool GdiFlush();

    public const int Size = 32;

    public static byte[]? Read(string path)
    {
        // SHGFI_ICON returns an owned HICON. Use a top-down BGRA surface for WinUI.
        if (SHGetFileInfoW(path, 0, out var info, (uint)Marshal.SizeOf<FileInfo>(), 0x100) == 0)
            return null;
        nint dc = 0, surface = 0, previous = 0;
        try
        {
            dc = CreateCompatibleDC(0);
            if (dc == 0) return null;
            var header = new Header { Size=40, Width=Size, Height=-Size, Planes=1, Bits=32 };
            surface = CreateDIBSection(dc, ref header, 0, out var pixels, 0, 0);
            if (surface == 0) return null;
            previous = SelectObject(dc,surface);
            var data = new byte[Size * Size * 4];
            Marshal.Copy(data, 0, pixels, data.Length);
            if (!DrawIconEx(dc, 0, 0, info.Icon, Size, Size, 0, 0, 3)) return null;
            GdiFlush();
            Marshal.Copy(pixels, data, 0, data.Length);
            return data;
        }
        finally
        {
            if (previous != 0) SelectObject(dc, previous);
            if (surface != 0) DeleteObject(surface);
            if (dc != 0) DeleteDC(dc);
            DestroyIcon(info.Icon);
        }
    }
}
