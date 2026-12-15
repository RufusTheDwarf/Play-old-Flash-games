# SPDX-License-Identifier: GPL-3.0-or-later

function Write-BuildStep([string]$Name) {
    $script:buildStep = $Name
    Write-Host ''
    Write-Host "[$(Get-Date -Format HH:mm:ss)] $Name" -ForegroundColor Cyan
}

function New-ShortBuildDirectory {
    $parents = @([IO.Path]::GetTempPath(), [Environment]::GetFolderPath('LocalApplicationData'))
    foreach ($parent in $parents) {
        $candidate = Join-Path $parent ('fa-' + [IO.Path]::GetRandomFileName())
        if ($candidate.Length -gt 95) { continue }
        try {
            # Creation must be exclusive. Never adopt or clean an existing folder.
            return (New-Item -ItemType Directory -Path $candidate -ErrorAction Stop).FullName
        } catch { Write-Warning $_.Exception.Message }
    }
    throw 'Aucun dossier temporaire court et accessible. Extrayez le projet dans un dossier plus court.'
}

function Remove-ShortBuildDirectory([string]$Directory) {
    $item = Get-Item -LiteralPath $Directory -Force
    $parents = @([IO.Path]::GetTempPath(), [Environment]::GetFolderPath('LocalApplicationData')) |
        ForEach-Object { (Get-Item -LiteralPath $_).FullName.TrimEnd('\') }
    if (-not $item.PSIsContainer -or $item.FullName -ne $Directory -or
        $item.Parent.FullName.TrimEnd('\') -notin $parents -or $item.Name -notmatch '^fa-[a-z0-9]{8}\.[a-z0-9]{3}$' -or
        ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Unexpected temporary build directory.'
    }
    Remove-Item -LiteralPath $item.FullName -Recurse -Force
}

function Invoke-BuildCommand {
    param(
        [Parameter(Mandatory)][string]$File,
        [string[]]$Arguments,
        [string]$StandardInput,
        [switch]$Capture
    )
    Write-Host ('> "{0}" {1}' -f $File, ($Arguments -join ' '))
    # Windows PowerShell can wrap stderr in an ErrorRecord even when a native tool succeeds.
    $ErrorActionPreference = 'Continue'
    $showLine = {
        $line = $_.ToString()
        Write-Host $line
        if ($Capture) { $line }
    }
    $global:LASTEXITCODE = $null
    $lines = if ($PSBoundParameters.ContainsKey('StandardInput')) {
        $StandardInput | & $File @Arguments 2>&1 | ForEach-Object $showLine
    } else {
        & $File @Arguments 2>&1 | ForEach-Object $showLine
    }
    $code = $LASTEXITCODE
    Write-Host "Code de sortie : $code"
    if ($null -eq $code) { throw "Impossible de lancer $File." }
    if ($code -ne 0) { throw "$(Split-Path -Leaf $File) a échoué (code $code)." }
    if ($Capture) { $lines }
}

function Invoke-BuildInstaller {
    param([string]$File, [string[]]$Arguments, [string]$Log, [int]$TimeoutSeconds = 600)
    Write-Host ('> "{0}" {1}' -f $File, ($Arguments -join ' '))
    Write-Host "Journal de l'installateur : $Log"
    $process = Start-Process -FilePath $File -ArgumentList $Arguments -WindowStyle Hidden -PassThru
    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
        throw "L'installateur est toujours actif (PID $($process.Id)). Consultez $Log."
    }
    Write-Host "Code de sortie : $($process.ExitCode)"
    if ($process.ExitCode -ne 0) {
        if (Test-Path -LiteralPath $Log -PathType Leaf) { Get-Content -LiteralPath $Log -Tail 35 | Write-Host }
        throw "$(Split-Path -Leaf $File) a échoué (code $($process.ExitCode)). Consultez $Log."
    }
}

function Get-VerifiedBootstrap {
    param([string]$Url, [string]$SHA256, [string]$Publisher)
    $name = [IO.Path]::GetFileName(([uri]$Url).AbsolutePath)
    $path = Join-Path $downloadCache $name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        Write-Host "Téléchargement HTTPS : $Url"
        $temporary = "$path.$runId.part"
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $temporary -TimeoutSec 120
            if ((Get-FileHash -LiteralPath $temporary -Algorithm SHA256).Hash -ne $SHA256) {
                throw "SHA-256 incorrect pour $name."
            }
            Move-Item -LiteralPath $temporary -Destination $path
        } finally {
            if (Test-Path -LiteralPath $temporary -PathType Leaf) { Remove-Item -LiteralPath $temporary }
        }
    }
    $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    $auth = Get-AuthenticodeSignature -FilePath $path
    Write-Host "SHA-256 $name : $actual"
    Write-Host "Authenticode : $($auth.Status) $($auth.SignerCertificate.Subject)"
    if ($actual -ne $SHA256) { throw "Cache invalide : $path. Retirez ce fichier et relancez le build." }
    if ($auth.Status -ne 'Valid' -or $auth.SignerCertificate.Subject -notlike "CN=$Publisher,*") {
        throw "La signature Windows de $name n'identifie pas l'éditeur attendu."
    }
    return $path
}

function Test-BuildPython([string]$File, [switch]$ViaLauncher) {
    if (-not $File -or -not (Test-Path -LiteralPath $File -PathType Leaf)) { return }
    $pythonArgs = @('-c', "import platform,sys; assert platform.python_implementation() == 'CPython' and platform.machine().upper() == 'AMD64' and sys.version_info[:2] == (3,14); print(sys.executable)")
    if ($ViaLauncher) { $pythonArgs = @('-3.14') + $pythonArgs }
    try {
        Invoke-BuildCommand -File $File -Arguments $pythonArgs -Capture | Select-Object -Last 1
    } catch {
        Write-Host "Python écarté : $File ($($_.Exception.Message))"
    }
}

function Get-BuildPython([string]$ExplicitPath) {
    if ($ExplicitPath) {
        $candidate = Test-BuildPython (Resolve-Path -LiteralPath $ExplicitPath).Path
        if (-not $candidate) { throw "Le chemin explicite ne pointe pas vers CPython 3.14 x64." }
        return $candidate
    }
    $userPython = Join-Path $userPrograms 'Python\Python314\python.exe'
    $candidate = Test-BuildPython $userPython
    if ($candidate) { return $candidate }
    $py = (Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
    if ($py -and $py -notlike '*\Microsoft\WindowsApps\*') {
        $candidate = Test-BuildPython $py -ViaLauncher
        if ($candidate) { return $candidate }
    }
    $pythonOnPath = (Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
    if ($pythonOnPath -and $pythonOnPath -notlike '*\Microsoft\WindowsApps\*') {
        $candidate = Test-BuildPython $pythonOnPath
        if ($candidate) { return $candidate }
    }

    $source = @{
        Url = 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe'
        SHA256 = '6151191bc5710e215e92edd214056313415330105e563c8028b78054539dabae'
        Publisher = 'Python Software Foundation'
    }
    $pythonSetup = Get-VerifiedBootstrap @source
    $pythonLog = Join-Path $logDir "python-$runId.log"
    $pythonDir = Split-Path -Parent $userPython
    Invoke-BuildInstaller -File $pythonSetup -Log $pythonLog -Arguments @(
        '/quiet', '/norestart', ('/log "' + $pythonLog + '"'), 'InstallAllUsers=0',
        ('TargetDir="' + $pythonDir + '"'), 'PrependPath=0', 'Include_launcher=0',
        'Include_test=0', 'Include_doc=0', 'Include_tcltk=0', 'Shortcuts=0'
    )
    $candidate = Test-BuildPython $userPython
    if (-not $candidate) { throw "Python n'est pas utilisable après installation. Consultez $pythonLog." }
    return $candidate
}


function Get-BuildCompiler([string]$ExplicitPath) {
    $toolRoot = Join-Path $userPrograms 'FlashArchive Build Tools\Inno Setup 6.7.4'
    $managedCompiler = Join-Path $toolRoot 'ISCC.exe'
    if ($ExplicitPath) {
        $candidates = @((Resolve-Path -LiteralPath $ExplicitPath).Path)
    } else {
        $candidates = @(
            $managedCompiler
            (Get-Command ISCC.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
            (Join-Path $userPrograms 'Inno Setup 6\ISCC.exe')
            ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)') + '\Inno Setup 6\ISCC.exe')
            (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
        )
    }

    $probe = @('[Setup]', 'AppName=Compiler probe', 'AppVersion=1.0',
               'DefaultDirName={localappdata}\CompilerProbe') -join [Environment]::NewLine
    foreach ($candidate in ($candidates | Where-Object { $_ } | Select-Object -Unique)) {
        if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) { continue }
        try {
            $lines = Invoke-BuildCommand -File $candidate -Arguments @('/V9', '/O-', '-') -StandardInput $probe -Capture
            $version = [regex]::Match(($lines -join ' '), 'Compiler engine version: Inno Setup (6\.7\.[0-9]+)').Groups[1].Value
            if ($version) { return @{ Path = $candidate; Version = $version } }
        } catch {
            Write-Host "Compilateur écarté : $candidate ($($_.Exception.Message))"
        }
    }
    if ($ExplicitPath) { throw "Le compilateur indiqué n'est pas un Inno Setup 6.7.x utilisable." }

    $source = @{
        Url = 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_4/innosetup-6.7.4.exe'
        SHA256 = 'a549929319f9120716677c685535ca4671e4b937b5fdc87e2585f32d8eb30e8c'
        Publisher = 'Pyrsys B.V.'
    }
    $compilerSetup = Get-VerifiedBootstrap @source
    $compilerLog = Join-Path $logDir "inno-$runId.log"
    Invoke-BuildInstaller -File $compilerSetup -Log $compilerLog -Arguments @(
        '/VERYSILENT', '/SUPPRESSMSGBOXES', '/CURRENTUSER', '/PORTABLE=1', '/NORESTART',
        ('/DIR="' + $toolRoot + '"'), ('/LOG="' + $compilerLog + '"')
    )
    return Get-BuildCompiler $managedCompiler
}

function Test-AppPackage {
    param([string]$Directory, [string]$Label)
    foreach ($relative in @('FlashArchive.exe', '_internal\python314.dll', '_internal\base_library.zip',
                            '_internal\PySide6\plugins\platforms\qwindows.dll', '_internal\flasharchive\assets\games.schema.json',
                            'runtime\ruffle.exe', 'runtime\engine.json', 'runtime\LICENSE.md', 'runtime\README.md',
                            'LICENSE.txt', 'THIRD_PARTY_NOTICES.md', 'licenses\Python-LICENSE.txt', 'licenses\LGPL-3.0.txt')) {
        $file = Join-Path $Directory $relative
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Fichier absent du paquet $Label : $file" }
    }
    $longest = Get-ChildItem -LiteralPath $Directory -Recurse -File |
        Sort-Object { $_.FullName.Length } -Descending | Select-Object -First 1
    $suffixLength = $longest.FullName.Length - $Directory.Length
    Write-Host "Longest package path: $($longest.FullName.Length) UTF-16 units (suffix $suffixLength)"
    if ($suffixLength -gt 87 -or $longest.FullName.Length -gt 259) {
        throw "Windows package path budget exceeded: $($longest.FullName)"
    }
    $exe = Join-Path $Directory 'FlashArchive.exe'
    $result = Join-Path $logDir "verification-$Label-$runId.json"
    Write-Host "Vérification du démarrage : $exe"
    $launch = @{
        FilePath = $exe
        ArgumentList = @('--build-check', ('"' + $result + '"'))
        WorkingDirectory = $Directory
        WindowStyle = 'Hidden'
        PassThru = $true
    }
    $process = Start-Process @launch
    if (-not $process.WaitForExit(35000)) {
        $process.Kill()
        $process.WaitForExit()
        throw "Le démarrage de $exe dépasse 35 secondes. Rapport attendu : $result."
    }
    Write-Host "Code de sortie : $($process.ExitCode)"
    if (Test-Path -LiteralPath $result -PathType Leaf) {
        Get-Content -LiteralPath $result -Encoding UTF8 | Write-Host
    } else {
        throw "Le lanceur n'a produit aucun rapport de démarrage ($result)."
    }
    if ($process.ExitCode -ne 0) { throw "Le démarrage a échoué. Consultez $result." }
}

function Install-BuiltApp {
    param([string]$Setup, [string]$AppDir, [string]$Version)
    $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{3DD94C25-AD7E-44FA-8B13-EF0B615D1B5D}_is1'
    $entry = Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue
    $destination = if ($entry.InstallLocation) { $entry.InstallLocation.TrimEnd('\') } else {
        Join-Path $userPrograms 'FlashArchive'
    }
    $runningPaths = @((Join-Path $destination 'FlashArchive.exe'), (Join-Path $destination 'runtime\ruffle.exe'))
    $running = Get-Process FlashArchive,ruffle -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -and $_.Path -in $runningPaths }
    if ($running) { throw "Fermez Flash Archive et ses jeux avant la mise à niveau de $destination." }
    Write-Host "Destination : $destination"
    $setupLog = Join-Path $logDir "installation-$runId.log"
    Invoke-BuildInstaller -File $Setup -Log $setupLog -Arguments @(
        '/VERYSILENT', '/SUPPRESSMSGBOXES', '/CURRENTUSER', '/NORESTART',
        '/NOCLOSEAPPLICATIONS', '/NORESTARTAPPLICATIONS', ('/LOG="' + $setupLog + '"')
    )
    $installed = Get-ItemProperty -LiteralPath $key
    $expectedExe = Join-Path $AppDir 'FlashArchive.exe'
    $installedFolder = $installed.InstallLocation.TrimEnd('\')
    $installedExe = Join-Path $installedFolder 'FlashArchive.exe'
    if ($installed.DisplayVersion -ne $Version -or
        (Get-FileHash -LiteralPath $expectedExe).Hash -ne (Get-FileHash -LiteralPath $installedExe).Hash) {
        throw "La version Windows enregistrée ou l'EXE installé diffère du build."
    }
    Test-AppPackage -Directory $installedFolder -Label 'installation'
    return $installedExe
}
