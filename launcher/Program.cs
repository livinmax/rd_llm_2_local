using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Program
{
    [STAThread]
    private static int Main()
    {
        string root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        string pythonDir = Path.Combine(root, "runtime", "python");
        string pythonExe = Path.Combine(pythonDir, "python.exe");
        try
        {
            if (!File.Exists(pythonExe))
            {
                MessageBox.Show(
                    "В папке нет переносного Python (runtime\\python).\nКопируйте всю папку проекта, не один exe. На новом компьютере ничего ставить не нужно.",
                    "jobless",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
                return 1;
            }
            WritePathFile(pythonDir);
            ProcessStartInfo start = new ProcessStartInfo();
            start.FileName = pythonExe;
            start.Arguments = "-m app.main";
            start.WorkingDirectory = root;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.WindowStyle = ProcessWindowStyle.Hidden;
            start.EnvironmentVariables["PATH"] = pythonDir + ";" + Environment.GetEnvironmentVariable("PATH");
            string tcl = Path.Combine(pythonDir, "tcl", "tcl8.6");
            string tk = Path.Combine(pythonDir, "tcl", "tk8.6");
            if (Directory.Exists(tcl))
            {
                start.EnvironmentVariables["TCL_LIBRARY"] = tcl;
            }
            if (Directory.Exists(tk))
            {
                start.EnvironmentVariables["TK_LIBRARY"] = tk;
            }
            Process.Start(start);
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "jobless", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    private static void WritePathFile(string pythonDir)
    {
        string[] files = Directory.GetFiles(pythonDir, "python*._pth");
        if (files.Length == 0)
        {
            throw new InvalidOperationException("В переносном Python нет файла ._pth.");
        }
        File.WriteAllText(files[0], "python310.zip\r\n.\r\nLib\r\n..\\..\r\nLib\\site-packages\r\nimport site\r\n");
    }
}
