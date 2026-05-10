using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;

internal static class ClaudeGatewayWrapper
{
    private static int Main(string[] args)
    {
        if (args.Length < 1)
        {
            Console.Error.WriteLine("Usage: ClaudeGatewayWrapper.exe <claude-executable> [claude args...]");
            return 64;
        }

        try
        {
            EnsureGateway();
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("Failed to start Claude provider gateway: " + ex.Message);
            return 70;
        }

        return RunClaude(args);
    }

    private static void EnsureGateway()
    {
        string host = GetEnv("CLAUDE_GATEWAY_HOST", "127.0.0.1");
        string port = GetEnv("CLAUDE_GATEWAY_PORT", "18787");
        if (IsHealthy(host, port))
        {
            return;
        }

        string script = GetEnv("CLAUDE_GATEWAY_SCRIPT", "");
        if (String.IsNullOrWhiteSpace(script) || !File.Exists(script))
        {
            throw new FileNotFoundException("Set CLAUDE_GATEWAY_SCRIPT to scripts\\claude_provider_gateway.py");
        }

        string cwd = GetEnv("CLAUDE_GATEWAY_CWD", Path.GetDirectoryName(script) ?? Environment.CurrentDirectory);
        string startScript = GetEnv("CLAUDE_GATEWAY_START_SCRIPT", "");
        if (!String.IsNullOrWhiteSpace(startScript) && File.Exists(startScript))
        {
            RunGatewayStartScript(startScript, cwd, port);
        }
        else
        {
            StartGatewayDirectly(script, cwd);
        }

        for (int i = 0; i < 100; i++)
        {
            if (IsHealthy(host, port))
            {
                return;
            }
            Thread.Sleep(100);
        }

        throw new TimeoutException("Gateway did not become healthy within 10 seconds");
    }

    private static void RunGatewayStartScript(string startScript, string cwd, string port)
    {
        var startInfo = new ProcessStartInfo
        {
            FileName = "powershell.exe",
            Arguments = "-NoProfile -ExecutionPolicy Bypass -File " + QuoteArg(startScript) +
                " -BridgeRoot " + QuoteArg(cwd) + " -Port " + QuoteArg(port),
            WorkingDirectory = cwd,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true
        };

        using (var starter = Process.Start(startInfo))
        {
            if (starter == null)
            {
                throw new InvalidOperationException("Process.Start returned null for gateway start script");
            }
            string stdout = starter.StandardOutput.ReadToEnd();
            string stderr = starter.StandardError.ReadToEnd();
            starter.WaitForExit();
            if (starter.ExitCode != 0)
            {
                throw new InvalidOperationException(
                    "Gateway start script failed: " + (stderr.Length > 0 ? stderr : stdout)
                );
            }
        }
    }

    private static void StartGatewayDirectly(string script, string cwd)
    {
        string python = GetEnv("CLAUDE_GATEWAY_PYTHON", "python");
        string logDir = GetEnv("CLAUDE_GATEWAY_LOG_DIR", Path.Combine(cwd, ".bridge-reports"));
        Directory.CreateDirectory(logDir);

        var startInfo = new ProcessStartInfo
        {
            FileName = python,
            Arguments = QuoteArg("-u") + " " + QuoteArg(script),
            WorkingDirectory = cwd,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true
        };

        var gateway = Process.Start(startInfo);
        if (gateway == null)
        {
            throw new InvalidOperationException("Process.Start returned null for gateway");
        }

        StartLogPump(gateway.StandardOutput.BaseStream, Path.Combine(logDir, "claude-gateway.stdout.log"));
        StartLogPump(gateway.StandardError.BaseStream, Path.Combine(logDir, "claude-gateway.stderr.log"));
    }

    private static int RunClaude(string[] args)
    {
        string claudeExecutable = args[0];
        var startInfo = new ProcessStartInfo
        {
            FileName = claudeExecutable,
            Arguments = JoinArgs(args, 1),
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true
        };

        using (var process = Process.Start(startInfo))
        {
            if (process == null)
            {
                Console.Error.WriteLine("Failed to start Claude executable.");
                return 70;
            }

            Thread stdin = StartPipe(Console.OpenStandardInput(), process.StandardInput.BaseStream, true);
            Thread stdout = StartPipe(process.StandardOutput.BaseStream, Console.OpenStandardOutput(), false);
            Thread stderr = StartPipe(process.StandardError.BaseStream, Console.OpenStandardError(), false);

            process.WaitForExit();
            stdout.Join(2000);
            stderr.Join(2000);
            try
            {
                process.StandardInput.Close();
            }
            catch
            {
            }
            return process.ExitCode;
        }
    }

    private static Thread StartPipe(Stream input, Stream output, bool closeOutput)
    {
        var thread = new Thread(() =>
        {
            try
            {
                input.CopyTo(output);
                output.Flush();
            }
            catch
            {
            }
            finally
            {
                if (closeOutput)
                {
                    try
                    {
                        output.Close();
                    }
                    catch
                    {
                    }
                }
            }
        });
        thread.IsBackground = true;
        thread.Start();
        return thread;
    }

    private static void StartLogPump(Stream input, string path)
    {
        var thread = new Thread(() =>
        {
            try
            {
                using (var file = new FileStream(path, FileMode.Append, FileAccess.Write, FileShare.ReadWrite))
                {
                    input.CopyTo(file);
                    file.Flush();
                }
            }
            catch
            {
            }
        });
        thread.IsBackground = true;
        thread.Start();
    }

    private static bool IsHealthy(string host, string port)
    {
        try
        {
            var request = (HttpWebRequest)WebRequest.Create("http://" + host + ":" + port + "/health");
            request.Method = "GET";
            request.Timeout = 500;
            request.ReadWriteTimeout = 500;
            using (var response = (HttpWebResponse)request.GetResponse())
            {
                return (int)response.StatusCode >= 200 && (int)response.StatusCode < 300;
            }
        }
        catch
        {
            return false;
        }
    }

    private static string GetEnv(string name, string fallback)
    {
        string value = Environment.GetEnvironmentVariable(name);
        return String.IsNullOrWhiteSpace(value) ? fallback : value;
    }

    private static string JoinArgs(string[] args, int startIndex)
    {
        var builder = new StringBuilder();
        for (int i = startIndex; i < args.Length; i++)
        {
            if (builder.Length > 0)
            {
                builder.Append(' ');
            }
            builder.Append(QuoteArg(args[i]));
        }
        return builder.ToString();
    }

    private static string QuoteArg(string arg)
    {
        if (arg.Length == 0)
        {
            return "\"\"";
        }

        bool needsQuotes = arg.IndexOfAny(new[] { ' ', '\t', '\n', '\v', '"' }) >= 0;
        if (!needsQuotes)
        {
            return arg;
        }

        var builder = new StringBuilder();
        builder.Append('"');
        int backslashes = 0;
        foreach (char c in arg)
        {
            if (c == '\\')
            {
                backslashes++;
            }
            else if (c == '"')
            {
                builder.Append('\\', backslashes * 2 + 1);
                builder.Append('"');
                backslashes = 0;
            }
            else
            {
                builder.Append('\\', backslashes);
                backslashes = 0;
                builder.Append(c);
            }
        }
        builder.Append('\\', backslashes * 2);
        builder.Append('"');
        return builder.ToString();
    }
}
