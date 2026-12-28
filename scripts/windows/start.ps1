param(
    [Parameter(Position = 0)]
    [ValidateSet("run", "setup", "doctor", "test", "seed")]
    [string]$Command = "run",
    [switch]$NoBrowser,
    [switch]$Reload,
    [switch]$BackendOnly,
    [switch]$FrontendOnly,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"
$LocalDir = Join-Path $RepoRoot ".local"
$LogDir = Join-Path $LocalDir "logs"
$TelisikHome = Join-Path ([Environment]::GetFolderPath("LocalApplicationData")) "Telisik"
$ToolsDir = Join-Path $TelisikHome "tools"
$CacheDir = Join-Path $TelisikHome "cache"
$DownloadsDir = Join-Path $CacheDir "downloads"

$script:BackendOutLog = Join-Path $LogDir "backend.out.log"
$script:BackendErrLog = Join-Path $LogDir "backend.err.log"
$script:FrontendOutLog = Join-Path $LogDir "frontend.out.log"
$script:FrontendErrLog = Join-Path $LogDir "frontend.err.log"
$script:UvExe = $null
$script:NodeExe = $null
$script:NpmCmd = $null
$script:NodeVersion = $null

$env:UV_CACHE_DIR = Join-Path $CacheDir "uv"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $TelisikHome "python"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"
$env:NODE_ENV = "development"

function Write-Step([string]$Message) {
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-Info([string]$Message) {
    Write-Host "    $Message" -ForegroundColor Gray
}

function Write-Ok([string]$Message) {
    Write-Host "    OK: $Message" -ForegroundColor Green
}

function Write-Warn([string]$Message) {
    Write-Host "    PERINGATAN: $Message" -ForegroundColor Yellow
}

function Get-Architecture {
    $raw = $env:PROCESSOR_ARCHITEW6432
    if (-not $raw) {
        $raw = $env:PROCESSOR_ARCHITECTURE
    }
    switch ($raw.ToUpperInvariant()) {
        "AMD64" { return "x64" }
        "ARM64" { return "arm64" }
        default { throw "Arsitektur Windows '$raw' belum didukung. Gunakan Windows x64 atau ARM64." }
    }
}

function Add-PathEntry([string]$Directory) {
    $entries = $env:Path -split ";"
    if ($entries -notcontains $Directory) {
        $env:Path = "$Directory;$env:Path"
    }
}

function ConvertTo-Version([string]$Text) {
    if ($Text -match "(\d+)\.(\d+)\.(\d+)") {
        return [version]("{0}.{1}.{2}" -f $Matches[1], $Matches[2], $Matches[3])
    }
    return $null
}

function Get-NativeOutput {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [string]$WorkingDirectory
    )
    $previousLocation = Get-Location
    $previousErrorAction = $ErrorActionPreference
    $output = @()
    $code = 1
    try {
        Set-Location -LiteralPath $WorkingDirectory
        $ErrorActionPreference = "Continue"
        $output = @(& $FilePath @Arguments 2>$null)
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previousErrorAction
        Set-Location $previousLocation
    }
    return [pscustomobject]@{
        Output = ($output -join "`n").Trim()
        Code = $code
    }
}

function Invoke-Native {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [string]$WorkingDirectory,
        [string]$FailureMessage
    )
    if (-not (Test-Path -LiteralPath $FilePath)) {
        throw "Berkas tidak ditemukan: $FilePath"
    }
    Push-Location -LiteralPath $WorkingDirectory
    $previousErrorAction = $ErrorActionPreference
    $code = 1
    try {
        $ErrorActionPreference = "Continue"
        & $FilePath @Arguments
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previousErrorAction
        Pop-Location
    }
    if ($code -ne 0) {
        throw "$FailureMessage (kode keluar $code)."
    }
}

function Download-File {
    param(
        [string]$Url,
        [string]$Destination
    )
    $parent = Split-Path -Parent $Destination
    if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    if (Test-Path -LiteralPath $Destination) {
        Remove-Item -LiteralPath $Destination -Force -ErrorAction SilentlyContinue
    }
    try {
        $headers = @{ "User-Agent" = "Telisik-Windows-Setup" }
        Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Destination -TimeoutSec 300 -Headers $headers
    } catch {
        Remove-Item -LiteralPath $Destination -Force -ErrorAction SilentlyContinue
        throw "Gagal mengunduh $Url. Periksa koneksi internet lalu ulangi. Detail: $($_.Exception.Message)"
    }
}

function Expand-Zip {
    param(
        [string]$ZipPath,
        [string]$Destination
    )
    if (-not (Test-Path -LiteralPath $Destination)) {
        New-Item -ItemType Directory -Force -Path $Destination | Out-Null
    }
    try {
        Expand-Archive -Path $ZipPath -DestinationPath $Destination -Force
    } catch {
        throw "Gagal mengekstrak $ZipPath. Hapus folder tujuan lalu ulangi. Detail: $($_.Exception.Message)"
    }
}

function Remove-Directory([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }
    try {
        Remove-Item -LiteralPath $Path -Recurse -Force -ErrorAction Stop
    } catch {
        $previousErrorAction = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        & cmd.exe /d /s /c "rmdir /s /q `"$Path`"" | Out-Null
        $ErrorActionPreference = $previousErrorAction
    }
    if (Test-Path -LiteralPath $Path) {
        throw "Gagal menghapus folder $Path. Tutup program yang memakainya lalu ulangi."
    }
}

function Get-UvCandidate {
    $tool = Join-Path $ToolsDir "uv\uv.exe"
    if (Test-Path -LiteralPath $tool) {
        return $tool
    }
    $found = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) {
        return $found.Source
    }
    return $null
}

function Ensure-Uv {
    if ($script:UvExe -and (Test-Path -LiteralPath $script:UvExe)) {
        return $script:UvExe
    }
    $candidate = Get-UvCandidate
    if ($candidate) {
        $check = Get-NativeOutput $candidate @("--version") $RepoRoot
        if ($check.Code -eq 0) {
            $script:UvExe = $candidate
            Add-PathEntry (Split-Path -Parent $candidate)
            return $script:UvExe
        }
    }
    Write-Step "Memasang uv (portable, tanpa admin)..."
    $arch = Get-Architecture
    $asset = if ($arch -eq "arm64") { "uv-aarch64-pc-windows-msvc.zip" } else { "uv-x86_64-pc-windows-msvc.zip" }
    $url = "https://github.com/astral-sh/uv/releases/latest/download/$asset"
    $zipPath = Join-Path $DownloadsDir $asset
    $destDir = Join-Path $ToolsDir "uv"
    Download-File -Url $url -Destination $zipPath
    Expand-Zip -ZipPath $zipPath -Destination $destDir
    $exe = Join-Path $destDir "uv.exe"
    if (-not (Test-Path -LiteralPath $exe)) {
        throw "Paket uv tidak memuat uv.exe setelah diekstrak."
    }
    $check = Get-NativeOutput $exe @("--version") $RepoRoot
    if ($check.Code -ne 0) {
        throw "uv terpasang tetapi tidak dapat dijalankan."
    }
    $script:UvExe = $exe
    Add-PathEntry $destDir
    Write-Ok "uv siap ($($check.Output))."
    return $script:UvExe
}

function Get-NodeCandidate {
    if (Test-Path -LiteralPath $ToolsDir) {
        $folders = Get-ChildItem -LiteralPath $ToolsDir -Directory -Filter "node-*" -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending
        foreach ($folder in $folders) {
            $exe = Join-Path $folder.FullName "node.exe"
            if (Test-Path -LiteralPath $exe) {
                return $exe
            }
        }
    }
    $found = Get-Command node -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) {
        return $found.Source
    }
    return $null
}

function Ensure-Node {
    if ($script:NodeExe -and (Test-Path -LiteralPath $script:NodeExe)) {
        return $script:NodeExe
    }
    $candidate = Get-NodeCandidate
    if ($candidate) {
        $check = Get-NativeOutput $candidate @("--version") $RepoRoot
        $version = ConvertTo-Version $check.Output
        $npm = Join-Path (Split-Path -Parent $candidate) "npm.cmd"
        if ($check.Code -eq 0 -and $version -and $version -ge [version]"20.9.0" -and (Test-Path -LiteralPath $npm)) {
            $script:NodeExe = $candidate
            $script:NpmCmd = $npm
            $script:NodeVersion = $version.ToString()
            Add-PathEntry (Split-Path -Parent $candidate)
            return $script:NodeExe
        }
    }
    Write-Step "Memasang Node.js LTS (portable, tanpa admin)..."
    $arch = Get-Architecture
    $indexUrl = "https://nodejs.org/dist/index.json"
    try {
        $indexResponse = Invoke-WebRequest -UseBasicParsing -Uri $indexUrl -TimeoutSec 60
        $index = $indexResponse.Content | ConvertFrom-Json
    } catch {
        throw "Gagal mengambil daftar rilis Node.js. Periksa koneksi internet lalu ulangi."
    }
    $selected = $null
    foreach ($entry in $index) {
        if (-not $entry.lts) {
            continue
        }
        $version = ConvertTo-Version $entry.version
        if ($version -and $version -ge [version]"20.9.0") {
            $selected = $entry
            break
        }
    }
    if (-not $selected) {
        throw "Rilis Node.js LTS yang kompatibel tidak ditemukan."
    }
    $release = $selected.version
    $folderName = "node-$release-win-$arch"
    $url = "https://nodejs.org/dist/$release/$folderName.zip"
    $zipPath = Join-Path $DownloadsDir "$folderName.zip"
    Download-File -Url $url -Destination $zipPath
    Expand-Zip -ZipPath $zipPath -Destination $ToolsDir
    $dir = Join-Path $ToolsDir $folderName
    $exe = Join-Path $dir "node.exe"
    $npm = Join-Path $dir "npm.cmd"
    if (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $npm)) {
        throw "Paket Node.js tidak lengkap setelah diekstrak."
    }
    $check = Get-NativeOutput $exe @("--version") $RepoRoot
    $version = ConvertTo-Version $check.Output
    if ($check.Code -ne 0 -or -not $version) {
        throw "Node.js terpasang tetapi tidak dapat dijalankan."
    }
    $script:NodeExe = $exe
    $script:NpmCmd = $npm
    $script:NodeVersion = $version.ToString()
    Add-PathEntry $dir
    Write-Ok "Node.js siap ($($check.Output))."
    return $script:NodeExe
}

function Ensure-Python312([string]$UvExe) {
    $check = Get-NativeOutput $UvExe @("python", "find", "3.12") $BackendDir
    if ($check.Code -eq 0) {
        return
    }
    Write-Step "Memasang Python 3.12..."
    Invoke-Native $UvExe @("python", "install", "3.12") $BackendDir "Pemasangan Python 3.12 gagal."
    Write-Ok "Python 3.12 siap."
}

function Sync-Backend {
    $uv = Ensure-Uv
    Ensure-Python312 $uv
    $venvDir = Join-Path $BackendDir ".venv"
    $venvPython = Join-Path $venvDir "Scripts\python.exe"
    $recreate = $false
    if (-not (Test-Path -LiteralPath $venvPython)) {
        $recreate = $true
    } else {
        $check = Get-NativeOutput $venvPython @("-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])") $BackendDir
        $version = ConvertTo-Version $check.Output
        if ($check.Code -ne 0 -or -not $version -or $version.Major -ne 3 -or $version.Minor -ne 12) {
            $recreate = $true
        }
    }
    if ($recreate) {
        if (Test-Path -LiteralPath $venvDir) {
            Write-Warn "Membuat ulang backend/.venv agar cocok dengan Windows dan Python 3.12."
            Remove-Directory $venvDir
        }
    }
    Write-Step "Menyinkronkan dependensi backend (uv sync)..."
    Invoke-Native $uv @("sync", "--frozen", "--python", "3.12") $BackendDir "Sinkronisasi dependensi backend gagal."
    if (-not (Test-Path -LiteralPath $venvPython)) {
        throw "backend/.venv/Scripts/python.exe tidak ditemukan setelah uv sync."
    }
    Write-Ok "Dependensi backend siap."
}

function Sync-Frontend {
    $null = Ensure-Node
    $npm = $script:NpmCmd
    $nodeModules = Join-Path $FrontendDir "node_modules"
    $lockPath = Join-Path $FrontendDir "package-lock.json"
    if (-not (Test-Path -LiteralPath $lockPath)) {
        throw "frontend/package-lock.json tidak ditemukan."
    }
    $lockHash = (Get-FileHash -LiteralPath $lockPath -Algorithm SHA256).Hash
    $arch = Get-Architecture
    $swcPackage = if ($arch -eq "arm64") { "swc-win32-arm64-msvc" } else { "swc-win32-x64-msvc" }
    $swcDir = Join-Path (Join-Path $nodeModules "@next") $swcPackage
    $marker = Join-Path $nodeModules ".telisik-windows-install.json"
    $needInstall = $false
    if (-not (Test-Path -LiteralPath $nodeModules)) {
        $needInstall = $true
    } elseif (-not (Test-Path -LiteralPath $swcDir)) {
        $needInstall = $true
    } elseif (-not (Test-Path -LiteralPath (Join-Path $nodeModules "next\package.json"))) {
        $needInstall = $true
    } elseif (Test-Path -LiteralPath $marker) {
        $info = $null
        try {
            $info = Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
        } catch {
            $info = $null
        }
        if ($null -eq $info -or [string]$info.lock_hash -ne $lockHash -or [string]$info.node_version -ne $script:NodeVersion) {
            $needInstall = $true
        }
    } else {
        $installedLock = Join-Path $nodeModules ".package-lock.json"
        if (-not (Test-Path -LiteralPath $installedLock)) {
            $needInstall = $true
        } else {
            $lockTime = (Get-Item -LiteralPath $lockPath).LastWriteTimeUtc
            $installedTime = (Get-Item -LiteralPath $installedLock).LastWriteTimeUtc
            if ($lockTime -gt $installedTime) {
                $needInstall = $true
            }
        }
    }
    if (-not $needInstall) {
        Write-Info "Dependensi frontend sudah siap."
        return
    }
    Write-Step "Memasang dependensi frontend (npm ci)..."
    if (Test-Path -LiteralPath $nodeModules) {
        Write-Info "Membersihkan node_modules lama agar cocok dengan Windows."
        Remove-Directory $nodeModules
    }
    $env:NODE_ENV = "development"
    Invoke-Native $npm @("ci", "--include=dev", "--no-audit", "--no-fund") $FrontendDir "Pemasangan dependensi frontend gagal."
    if (-not (Test-Path -LiteralPath $swcDir)) {
        throw "Paket native Next.js untuk Windows tidak ditemukan setelah npm ci."
    }
    $info = [ordered]@{
        lock_hash = $lockHash
        node_version = $script:NodeVersion
        arch = $arch
    }
    $json = $info | ConvertTo-Json
    [System.IO.File]::WriteAllText($marker, $json, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    Write-Ok "Dependensi frontend siap."
}

function Get-EnvMap([string]$Path) {
    $map = @{}
    if (-not (Test-Path -LiteralPath $Path)) {
        return $map
    }
    $lines = [System.IO.File]::ReadAllLines($Path, [System.Text.Encoding]::UTF8)
    foreach ($line in $lines) {
        $trimmed = $line.Trim()
        if ($trimmed.Length -eq 0 -or $trimmed.StartsWith("#")) {
            continue
        }
        $index = $trimmed.IndexOf("=")
        if ($index -lt 1) {
            continue
        }
        $key = $trimmed.Substring(0, $index).Trim()
        $value = $trimmed.Substring($index + 1).Trim()
        if ($value.Length -ge 2) {
            $first = $value.Substring(0, 1)
            $last = $value.Substring($value.Length - 1, 1)
            if (($first -eq '"' -and $last -eq '"') -or ($first -eq "'" -and $last -eq "'")) {
                $value = $value.Substring(1, $value.Length - 2)
            }
        }
        $map[$key] = $value
    }
    return $map
}

function Set-EnvValues([string]$Path, [hashtable]$Updates) {
    $lines = New-Object System.Collections.Generic.List[string]
    if (Test-Path -LiteralPath $Path) {
        $existing = [System.IO.File]::ReadAllLines($Path, [System.Text.Encoding]::UTF8)
        foreach ($line in $existing) {
            $lines.Add($line)
        }
    }
    $seen = @{}
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $line = $lines[$i]
        if ($line -match "^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=") {
            $key = $Matches[1]
            if ($Updates.ContainsKey($key)) {
                $lines[$i] = "$key=$($Updates[$key])"
                $seen[$key] = $true
            }
        }
    }
    foreach ($key in $Updates.Keys) {
        if (-not $seen.ContainsKey($key)) {
            $lines.Add("$key=$($Updates[$key])")
        }
    }
    $text = ($lines -join "`r`n") + "`r`n"
    $encoding = New-Object System.Text.UTF8Encoding -ArgumentList $false
    [System.IO.File]::WriteAllText($Path, $text, $encoding)
}

function New-RandomSecret([int]$Length) {
    $chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"
    $bytes = New-Object byte[] $Length
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    } finally {
        $rng.Dispose()
    }
    $builder = New-Object System.Text.StringBuilder
    foreach ($byte in $bytes) {
        [void]$builder.Append($chars[$byte % $chars.Length])
    }
    return $builder.ToString()
}

function New-RandomHex([int]$ByteCount) {
    $bytes = New-Object byte[] $ByteCount
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    } finally {
        $rng.Dispose()
    }
    return -join ($bytes | ForEach-Object { $_.ToString("x2") })
}

function Initialize-Environment {
    Write-Step "Menyiapkan berkas .env"
    $backendExample = Join-Path $BackendDir ".env.example"
    $backendEnv = Join-Path $BackendDir ".env"
    if (-not (Test-Path -LiteralPath $backendExample)) {
        throw "backend/.env.example tidak ditemukan."
    }
    if (-not (Test-Path -LiteralPath $backendEnv)) {
        Copy-Item -LiteralPath $backendExample -Destination $backendEnv
        Write-Info "backend/.env dibuat dari backend/.env.example."
    }
    $map = Get-EnvMap $backendEnv
    $updates = @{}
    if (-not $map.ContainsKey("DATABASE_URL") -or [string]::IsNullOrWhiteSpace([string]$map["DATABASE_URL"])) {
        $updates["DATABASE_URL"] = "sqlite+aiosqlite:///./.local/telisik.db"
    }
    $demoPassword = ""
    if ($map.ContainsKey("DEMO_PASSWORD")) {
        $demoPassword = [string]$map["DEMO_PASSWORD"]
    }
    if ([string]::IsNullOrWhiteSpace($demoPassword) -or $demoPassword.Length -lt 8) {
        $updates["DEMO_PASSWORD"] = New-RandomSecret 16
    }
    $jwtSecret = ""
    if ($map.ContainsKey("JWT_SECRET")) {
        $jwtSecret = [string]$map["JWT_SECRET"]
    }
    if ([string]::IsNullOrWhiteSpace($jwtSecret) -or $jwtSecret -eq "ganti-dengan-rangkaian-acak-panjang") {
        $updates["JWT_SECRET"] = New-RandomHex 32
    }
    if ($updates.Count -gt 0) {
        Set-EnvValues -Path $backendEnv -Updates $updates
        Write-Info "Nilai kosong di backend/.env diisi otomatis."
    }

    $frontendExample = Join-Path $FrontendDir ".env.example"
    $frontendEnv = Join-Path $FrontendDir ".env"
    if (-not (Test-Path -LiteralPath $frontendExample)) {
        throw "frontend/.env.example tidak ditemukan."
    }
    if (-not (Test-Path -LiteralPath $frontendEnv)) {
        Copy-Item -LiteralPath $frontendExample -Destination $frontendEnv
        Write-Info "frontend/.env dibuat dari frontend/.env.example."
    }
    $frontendMap = Get-EnvMap $frontendEnv
    $frontendUpdates = @{}
    if (-not $frontendMap.ContainsKey("NEXT_PUBLIC_API_URL") -or [string]::IsNullOrWhiteSpace([string]$frontendMap["NEXT_PUBLIC_API_URL"])) {
        $frontendUpdates["NEXT_PUBLIC_API_URL"] = "http://localhost:8000"
    }
    if (-not $frontendMap.ContainsKey("NEXT_PUBLIC_TRACKING_DEMO") -or [string]::IsNullOrWhiteSpace([string]$frontendMap["NEXT_PUBLIC_TRACKING_DEMO"])) {
        $frontendUpdates["NEXT_PUBLIC_TRACKING_DEMO"] = "0"
    }
    if ($frontendUpdates.Count -gt 0) {
        Set-EnvValues -Path $frontendEnv -Updates $frontendUpdates
        Write-Info "Nilai kosong di frontend/.env diisi otomatis."
    }
    Write-Ok "Berkas .env siap. Kata sandi demo ada di backend/.env (DEMO_PASSWORD)."
}

function Get-DatabaseUrl {
    $venvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
    $code = "from app.config import load_settings; print(load_settings().database_url)"
    $result = Get-NativeOutput $venvPython @("-c", $code) $BackendDir
    if ($result.Code -ne 0) {
        throw "Gagal membaca konfigurasi backend. Periksa backend/.env."
    }
    return $result.Output.Trim()
}

function Get-SqlitePath([string]$DatabaseUrl) {
    $prefixes = @("sqlite+aiosqlite:///", "sqlite:///")
    foreach ($prefix in $prefixes) {
        if ($DatabaseUrl.StartsWith($prefix)) {
            $raw = $DatabaseUrl.Substring($prefix.Length)
            if ([string]::IsNullOrWhiteSpace($raw) -or $raw -eq ":memory:" -or $raw.StartsWith("file:")) {
                return $null
            }
            try {
                return [System.IO.Path]::GetFullPath($raw)
            } catch {
                return $raw
            }
        }
    }
    return $null
}

function Test-PostgresUrl([string]$DatabaseUrl) {
    return ($DatabaseUrl.StartsWith("postgresql") -or $DatabaseUrl.StartsWith("postgres"))
}

function Test-DemoDataExists([string]$SqlitePath) {
    $venvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
    $code = "import sqlite3, sys; c = sqlite3.connect(sys.argv[1]); row = c.execute('SELECT 1 FROM users WHERE email = ? LIMIT 1', ('peneliti@telisik.example',)).fetchone(); sys.exit(0 if row else 1)"
    $result = Get-NativeOutput $venvPython @("-c", $code, $SqlitePath) $BackendDir
    return $result.Code -eq 0
}

function Initialize-Database {
    $dbUrl = Get-DatabaseUrl
    if (Test-PostgresUrl $dbUrl) {
        Write-Warn "DATABASE_URL mengarah ke PostgreSQL/Supabase. Migrasi dan seed demo tidak dijalankan otomatis."
        return
    }
    $sqlitePath = Get-SqlitePath $dbUrl
    if (-not $sqlitePath) {
        Write-Info "Database bukan SQLite berbasis berkas; migrasi otomatis dilewati."
        return
    }
    $parent = Split-Path -Parent $sqlitePath
    if ($parent -and -not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    $databaseExists = (Test-Path -LiteralPath $sqlitePath) -and ((Get-Item -LiteralPath $sqlitePath).Length -gt 0)
    $hasDemoData = $false
    if ($databaseExists) {
        $hasDemoData = Test-DemoDataExists $sqlitePath
    }
    $venvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
    if (-not $hasDemoData) {
        Write-Step "Menyiapkan database SQLite dan memuat data demo..."
        Invoke-Native $venvPython @("..\scripts\seed_demo_run.py") $BackendDir "Penyiapan database dan seed demo gagal."
        Write-Ok "Database lokal dan data demo siap."
        return
    }
    Write-Step "Menjalankan migrasi database..."
    Invoke-Native $venvPython @("-m", "alembic", "upgrade", "head") $BackendDir "Migrasi database gagal."
    Write-Ok "Migrasi database selesai."
}

function Get-PortOwner([int]$Port) {
    try {
        $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop
        $connection = $connections | Select-Object -First 1
        if ($connection) {
            $process = Get-Process -Id $connection.OwningProcess -ErrorAction SilentlyContinue
            if ($process) {
                return "$($process.ProcessName) (PID $($process.Id))"
            }
            return "PID $($connection.OwningProcess)"
        }
        return $null
    } catch {
        # Fallback bila cmdlet NetTCPIP tidak tersedia.
    }
    try {
        $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $Port)
        $listener.Start()
        $listener.Stop()
        return $null
    } catch {
        return "proses lain"
    }
}

function Assert-PortsFree([int[]]$Ports) {
    foreach ($port in $Ports) {
        $owner = Get-PortOwner $port
        if ($owner) {
            throw "Port $port sudah dipakai oleh $owner. Hentikan proses itu lalu ulangi."
        }
    }
}

function Start-BackendProcess {
    param([switch]$Reload)
    $venvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
    $launcher = Join-Path $PSScriptRoot "run_backend.py"
    if (-not (Test-Path -LiteralPath $LogDir)) {
        New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
    }
    foreach ($path in @($script:BackendOutLog, $script:BackendErrLog)) {
        Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    }
    $cmdArgs = @("`"$launcher`"", "--host", "127.0.0.1", "--port", "8000")
    if ($Reload) {
        $cmdArgs += "--reload"
    }
    return Start-Process -FilePath $venvPython -ArgumentList $cmdArgs -WorkingDirectory $BackendDir -PassThru -WindowStyle Hidden -RedirectStandardOutput $script:BackendOutLog -RedirectStandardError $script:BackendErrLog
}

function Start-FrontendProcess {
    if (-not (Test-Path -LiteralPath $LogDir)) {
        New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
    }
    foreach ($path in @($script:FrontendOutLog, $script:FrontendErrLog)) {
        Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    }
    $cmdLine = "`"$($script:NpmCmd)`" run dev -- -H 127.0.0.1 -p 3000"
    $cmdArgs = @("/d", "/s", "/c", "`"$cmdLine`"")
    return Start-Process -FilePath $env:ComSpec -ArgumentList $cmdArgs -WorkingDirectory $FrontendDir -PassThru -WindowStyle Hidden -RedirectStandardOutput $script:FrontendOutLog -RedirectStandardError $script:FrontendErrLog
}

function Wait-BackendReady {
    param(
        [System.Diagnostics.Process]$Process,
        [int]$TimeoutSeconds = 120
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $uri = "http://127.0.0.1:8000/health"
    while ((Get-Date) -lt $deadline) {
        if ($Process.HasExited) {
            throw "Backend berhenti sebelum siap (kode $($Process.ExitCode))."
        }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $uri -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                $health = $response.Content | ConvertFrom-Json
                if ($health.database -eq "ok") {
                    return
                }
            }
        } catch {
            # Server belum siap; coba lagi.
        }
        Start-Sleep -Milliseconds 700
    }
    throw "Backend belum siap setelah $TimeoutSeconds detik."
}

function Wait-FrontendReady {
    param(
        [System.Diagnostics.Process]$Process,
        [int]$TimeoutSeconds = 240
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $uri = "http://127.0.0.1:3000/login"
    while ((Get-Date) -lt $deadline) {
        if ($Process.HasExited) {
            throw "Frontend berhenti sebelum siap (kode $($Process.ExitCode))."
        }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $uri -TimeoutSec 15
            if ($response.StatusCode -eq 200) {
                return
            }
        } catch {
            # Next.js masih kompilasi; coba lagi.
        }
        Start-Sleep -Milliseconds 1000
    }
    throw "Frontend belum siap setelah $TimeoutSeconds detik."
}

function Stop-ProcessTree([int]$ProcessId) {
    if (-not $ProcessId) {
        return
    }
    $previousErrorAction = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & taskkill.exe /PID $ProcessId /T /F 2>$null | Out-Null
    $ErrorActionPreference = $previousErrorAction
}

function Show-ProcessLogs {
    foreach ($path in @($script:BackendOutLog, $script:BackendErrLog, $script:FrontendOutLog, $script:FrontendErrLog)) {
        if (Test-Path -LiteralPath $path) {
            $lines = Get-Content -LiteralPath $path -Tail 25 -ErrorAction SilentlyContinue
            if ($lines) {
                Write-Host ""
                Write-Host "--- $(Split-Path -Leaf $path) ---" -ForegroundColor DarkGray
                foreach ($line in $lines) {
                    Write-Host $line
                }
            }
        }
    }
}

function Invoke-Setup {
    Initialize-Environment
    Sync-Backend
    Sync-Frontend
    Initialize-Database
    Write-Ok "Persiapan selesai. Jalankan start-windows.cmd untuk membuka aplikasi."
}

function Invoke-SeedDemo {
    Initialize-Environment
    Sync-Backend
    $dbUrl = Get-DatabaseUrl
    if (Test-PostgresUrl $dbUrl) {
        if (-not $Force) {
            throw "DATABASE_URL mengarah ke PostgreSQL/Supabase. Gunakan -Force hanya bila yakin ingin seed ke database itu."
        }
    }
    $sqlitePath = Get-SqlitePath $dbUrl
    if ($sqlitePath) {
        $parent = Split-Path -Parent $sqlitePath
        if ($parent -and -not (Test-Path -LiteralPath $parent)) {
            New-Item -ItemType Directory -Force -Path $parent | Out-Null
        }
    }
    $venvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
    Write-Step "Memuat ulang data demo..."
    Invoke-Native $venvPython @("..\scripts\seed_demo_run.py") $BackendDir "Seed data demo gagal."
    Write-Ok "Data demo siap. Kata sandi ada di backend/.env (DEMO_PASSWORD)."
}

function Invoke-Tests {
    Initialize-Environment
    Sync-Backend
    Sync-Frontend
    $venvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
    Write-Step "Menjalankan uji backend..."
    Invoke-Native $venvPython @("-m", "pytest", "-q") $BackendDir "Uji backend gagal."
    Write-Step "Menjalankan uji frontend..."
    Invoke-Native $script:NpmCmd @("test") $FrontendDir "Uji frontend gagal."
    Write-Ok "Semua uji lulus."
}

function Write-Check([string]$Label, [bool]$Ok, [string]$Detail) {
    $status = if ($Ok) { "OK" } else { "BELUM" }
    $color = if ($Ok) { "Green" } else { "Yellow" }
    Write-Host ("{0,-14}: [{1,-5}] {2}" -f $Label, $status, $Detail) -ForegroundColor $color
}

function Show-Doctor {
    Write-Host "Telisik - diagnosa Windows"
    Write-Host "Repo          : $RepoRoot"
    Write-Host "PowerShell    : $($PSVersionTable.PSVersion)"
    Write-Host "Arsitektur    : $(Get-Architecture)"
    Write-Host "Folder alat   : $ToolsDir"
    Write-Host ""

    $uv = Get-UvCandidate
    if ($uv) {
        $check = Get-NativeOutput $uv @("--version") $RepoRoot
        Write-Check "uv" ($check.Code -eq 0) "$uv ($($check.Output))"
    } else {
        Write-Check "uv" $false "belum ada; akan dipasang otomatis"
    }

    $python312 = $false
    if ($uv) {
        $checkPython = Get-NativeOutput $uv @("python", "find", "3.12") $BackendDir
        $python312 = $checkPython.Code -eq 0
    }
    Write-Check "Python 3.12" $python312 $(if ($python312) { "tersedia untuk uv" } else { "belum ada; akan dipasang otomatis" })

    $node = Get-NodeCandidate
    if ($node) {
        $check = Get-NativeOutput $node @("--version") $RepoRoot
        $version = ConvertTo-Version $check.Output
        $npm = Join-Path (Split-Path -Parent $node) "npm.cmd"
        $ok = $check.Code -eq 0 -and $version -and $version -ge [version]"20.9.0" -and (Test-Path -LiteralPath $npm)
        Write-Check "Node.js" $ok "$node ($($check.Output))"
    } else {
        Write-Check "Node.js" $false "belum ada; akan dipasang otomatis"
    }

    $venvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $venvPython) {
        $check = Get-NativeOutput $venvPython @("--version") $BackendDir
        Write-Check "Venv backend" ($check.Code -eq 0) "$venvPython ($($check.Output))"
    } else {
        Write-Check "Venv backend" $false "belum ada; akan dibuat otomatis"
    }

    $backendEnv = Join-Path $BackendDir ".env"
    if (Test-Path -LiteralPath $backendEnv) {
        $map = Get-EnvMap $backendEnv
        $hasPassword = $map.ContainsKey("DEMO_PASSWORD") -and ([string]$map["DEMO_PASSWORD"]).Length -ge 8
        $jwt = if ($map.ContainsKey("JWT_SECRET")) { [string]$map["JWT_SECRET"] } else { "" }
        $hasJwt = -not [string]::IsNullOrWhiteSpace($jwt) -and $jwt -ne "ganti-dengan-rangkaian-acak-panjang"
        Write-Check "backend/.env" ($hasPassword -and $hasJwt) "DEMO_PASSWORD=$hasPassword, JWT_SECRET=$hasJwt"
    } else {
        Write-Check "backend/.env" $false "belum ada; akan dibuat otomatis"
    }

    $frontendEnv = Join-Path $FrontendDir ".env"
    if (Test-Path -LiteralPath $frontendEnv) {
        $map = Get-EnvMap $frontendEnv
        $apiUrl = if ($map.ContainsKey("NEXT_PUBLIC_API_URL")) { [string]$map["NEXT_PUBLIC_API_URL"] } else { "" }
        Write-Check "frontend/.env" (-not [string]::IsNullOrWhiteSpace($apiUrl)) "NEXT_PUBLIC_API_URL=$apiUrl"
    } else {
        Write-Check "frontend/.env" $false "belum ada; akan dibuat otomatis"
    }

    $nodeModules = Join-Path $FrontendDir "node_modules"
    $arch = Get-Architecture
    $swcPackage = if ($arch -eq "arm64") { "swc-win32-arm64-msvc" } else { "swc-win32-x64-msvc" }
    $swcDir = Join-Path (Join-Path $nodeModules "@next") $swcPackage
    Write-Check "Next.js SWC" (Test-Path -LiteralPath $swcDir) $swcDir

    foreach ($port in @(8000, 3000)) {
        $owner = Get-PortOwner $port
        if ($owner) {
            Write-Check "Port $port" $false "dipakai oleh $owner"
        } else {
            Write-Check "Port $port" $true "bebas"
        }
    }

    Write-Host ""
    Write-Host "Perbaiki item BELUM dengan: start-windows.cmd setup"
    Write-Host "Bila port terpakai, hentikan proses pemakai port lalu ulangi."
}

function Start-Telisik {
    if ($BackendOnly -and $FrontendOnly) {
        throw "Pilih salah satu saja: -BackendOnly atau -FrontendOnly."
    }
    $ports = @()
    if (-not $FrontendOnly) {
        $ports += 8000
    }
    if (-not $BackendOnly) {
        $ports += 3000
    }
    Assert-PortsFree $ports
    Initialize-Environment
    if (-not $FrontendOnly) {
        Sync-Backend
    }
    if (-not $BackendOnly) {
        Sync-Frontend
    }
    if (-not $FrontendOnly) {
        Initialize-Database
    }

    $useReload = [bool]$Reload
    if ($useReload -and -not $FrontendOnly) {
        $dbUrl = Get-DatabaseUrl
        if (Test-PostgresUrl $dbUrl) {
            Write-Warn "Opsi -Reload dinonaktifkan untuk PostgreSQL agar event loop Selector Windows tetap berlaku."
            $useReload = $false
        }
    }

    $backendProcess = $null
    $frontendProcess = $null
    try {
        if (-not $FrontendOnly) {
            Write-Step "Menjalankan backend di http://127.0.0.1:8000 ..."
            $backendProcess = Start-BackendProcess -Reload:$useReload
            Wait-BackendReady -Process $backendProcess
            Write-Ok "Backend siap."
        }
        if (-not $BackendOnly) {
            Write-Step "Menjalankan frontend di http://localhost:3000 ..."
            $frontendProcess = Start-FrontendProcess
            Wait-FrontendReady -Process $frontendProcess
            Write-Ok "Frontend siap."
        }
        Write-Host ""
        Write-Host "Telisik berjalan." -ForegroundColor Green
        if (-not $BackendOnly) {
            Write-Host "Buka       : http://localhost:3000"
            Write-Host "Login demo : peneliti@telisik.example"
            Write-Host "Kata sandi : lihat DEMO_PASSWORD di backend/.env"
        }
        Write-Host "Tekan Ctrl+C untuk menghentikan server."
        if (-not $NoBrowser -and -not $BackendOnly) {
            Start-Process "http://localhost:3000" | Out-Null
        }
        while ($true) {
            Start-Sleep -Seconds 1
            if ($backendProcess -and $backendProcess.HasExited) {
                throw "Backend berhenti tak terduga (kode $($backendProcess.ExitCode))."
            }
            if ($frontendProcess -and $frontendProcess.HasExited) {
                throw "Frontend berhenti tak terduga (kode $($frontendProcess.ExitCode))."
            }
        }
    } finally {
        if ($frontendProcess -and -not $frontendProcess.HasExited) {
            Stop-ProcessTree $frontendProcess.Id
        }
        if ($backendProcess -and -not $backendProcess.HasExited) {
            Stop-ProcessTree $backendProcess.Id
        }
        Write-Host ""
        Write-Info "Server dihentikan."
    }
}

$exitCode = 0
try {
    switch ($Command) {
        "doctor" { Show-Doctor }
        "setup" { Invoke-Setup }
        "seed" { Invoke-SeedDemo }
        "test" { Invoke-Tests }
        "run" { Start-Telisik }
    }
} catch {
    Write-Host ""
    Write-Host "GAGAL: $($_.Exception.Message)" -ForegroundColor Red
    if ($Command -eq "run") {
        Show-ProcessLogs
    }
    Write-Host "Jalankan 'start-windows.cmd doctor' untuk diagnosa." -ForegroundColor Yellow
    $exitCode = 1
}
exit $exitCode
