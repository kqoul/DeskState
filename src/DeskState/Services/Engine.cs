using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using DeskState.Models;

namespace DeskState.Services;

internal static class Journal
{
    public static readonly string Root = Path.Combine(Environment.GetFolderPath(
        Environment.SpecialFolder.LocalApplicationData), "DeskState");

    public static void Error(string operation, Exception error)
    {
        try
        {
            Directory.CreateDirectory(Root);
            string file = Path.Combine(Root, "ui.log");
            if (new FileInfo(file) is { Exists:true, Length: > 256000 })
                File.Move(file, file + ".old", true);
            File.AppendAllText(file, JsonSerializer.Serialize(new {
                at = DateTimeOffset.UtcNow, operation, type = error.GetType().Name,
                error.HResult, error.StackTrace
            }) + "\n");
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            Debug.WriteLine(e.GetType().Name);
        }
    }
}

public static class Engine
{
    public static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web) {
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };

    public static async Task<Reply> Run(string op, Workspace? doc = null, string? path = null,
        bool approved = false, IProgress<Reply>? progress = null, CancellationToken token = default)
    {
        var exe = Path.Combine(AppContext.BaseDirectory, "Engine", "Engine.exe");
        using var process = new Process { StartInfo = new ProcessStartInfo(exe) {
            CreateNoWindow = true, UseShellExecute = false,
            RedirectStandardOutput = true, RedirectStandardInput = true,
            StandardInputEncoding = new UTF8Encoding(false), StandardOutputEncoding = Encoding.UTF8
        }};
        token.ThrowIfCancellationRequested();
        process.Start();
        await process.StandardInput.WriteLineAsync(JsonSerializer.Serialize(new { op, doc, path, approved }, Json));
        using var registration = token.Register(() =>
        {
            try { process.StandardInput.WriteLine("cancel"); }
            catch (IOException) { /* Worker already exited. */ }
        });
        while (await process.StandardOutput.ReadLineAsync() is string line)
        {
            var reply = JsonSerializer.Deserialize<Reply>(line, Json) ?? throw new InvalidDataException();
            if (reply.Error != null) throw new InvalidDataException(reply.Error);
            if (reply.Step != null) progress?.Report(reply);
            else return reply;
        }
        throw new IOException("The workspace engine exited without returning a result.");
    }
}
