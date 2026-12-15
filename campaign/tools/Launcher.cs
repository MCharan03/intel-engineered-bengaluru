using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using Microsoft.Win32;

internal static class Bengaluru
{
    [STAThread]
    private static int Main(string[] args)
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(root, @"runtime\python.exe");
        try
        {
            using (var preferences = Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\DirectX\UserGpuPreferences"))
                preferences.SetValue(python, "GpuPreference=1;");
            var start = new ProcessStartInfo(python, args.Length == 1 && args[0] == "--verify" ? "main.py --verify" : "main.py");
            start.WorkingDirectory = root;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.RedirectStandardError = true;
            using (var game = Process.Start(start))
            {
                string diagnostics = game.StandardError.ReadToEnd();
                game.WaitForExit();
                if (game.ExitCode != 0)
                    throw new InvalidOperationException(diagnostics.Length > 1900 ? diagnostics.Substring(diagnostics.Length - 1900) : diagnostics);
                return 0;
            }
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "INTEL Engineered BENGALURU", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
