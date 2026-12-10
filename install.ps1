# who-am-i installer for Windows. Run again any time to update.
#   irm https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.ps1 | iex
& {
    $ErrorActionPreference = 'Stop'
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $repo = 'z64220189988/who-am-i'
    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("who-am-i-" + [guid]::NewGuid())
    New-Item -ItemType Directory -Path $tmp | Out-Null

    try {
        Write-Host 'Downloading who-am-i...'
        $zip = Join-Path $tmp 'main.zip'
        Invoke-WebRequest -UseBasicParsing "https://github.com/$repo/archive/refs/heads/main.zip" -OutFile $zip
        Expand-Archive -Path $zip -DestinationPath $tmp -Force
        $src = Join-Path $tmp 'who-am-i-main\skills'

        function Install-To($dir) {
            New-Item -ItemType Directory -Force -Path $dir | Out-Null
            foreach ($s in 'who-am-i', 'who-am-i-sync') {
                $target = Join-Path $dir $s
                if (Test-Path $target) { Remove-Item -Recurse -Force $target }
                Copy-Item -Recurse (Join-Path $src $s) $target
            }
            Write-Host "  installed to $dir"
        }

        $userHome = $env:USERPROFILE
        # read by Codex CLI, Gemini CLI, GitHub Copilot CLI and Cursor
        Install-To (Join-Path $userHome '.agents\skills')
        # Claude Code (Cursor reads this one too)
        if (Test-Path (Join-Path $userHome '.claude')) { Install-To (Join-Path $userHome '.claude\skills') }
        # Google Antigravity
        if ((Test-Path (Join-Path $userHome '.gemini\antigravity')) -or (Test-Path (Join-Path $userHome '.gemini\antigravity-cli'))) {
            Install-To (Join-Path $userHome '.gemini\config\skills')
        }

        # "python" can be the Microsoft Store placeholder, so ask it for its version
        $hasPython = $false
        foreach ($cmd in @('python', 'py')) {
            try {
                $v = & $cmd --version 2>&1
                if ("$v" -match 'Python 3') { $hasPython = $true; break }
            } catch {}
        }
        if (-not $hasPython) {
            Write-Host ''
            Write-Host 'Python 3 was not found. Install it first:  winget install Python.Python.3.13'
        }

        Write-Host ''
        Write-Host 'Done. Open your AI assistant and type /who-am-i  (in Codex: $who-am-i)'
    }
    finally {
        Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    }
}
