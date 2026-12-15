 # SPDX-License-Identifier: GPL-3.0-or-later
param(
    [string]$RuffleTag = '',
    [string]$RuffleSha256 = '',
    [string]$IsccPath = '',
    [string]$PythonPath = '',
    [switch]$BuildOnly,
    [switch]$SkipInstaller,
    [switch]$NoPause
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$previous = Get-Location
$exitCode = 1
$setup = $null
$transcript = $false
$buildTemp = $null
$buildStep = 'Initialisation du build'
$runId = '{0}-{1}' -f (Get-Date -Format 'yyyyMMdd-HHmmss'), $PID
$logDir = Join-Path $PSScriptRoot 'logs'
$buildLog = Join-Path $logDir "build-$runId.log"

try {
    # The longest pinned onedir member adds 105 UTF-16 units below launcher.
    if ($PSScriptRoot.Length + 105 -gt 259) {
        throw 'Chemin de sortie trop long pour Windows. Extrayez le projet plus haut dans un dossier accessible en écriture (launcher de 154 caractères maximum).'
    }
    New-Item -ItemType Directory -Path $logDir -Force | Out-Null
    Start-Transcript -LiteralPath $buildLog | Out-Null
    $transcript = $true
    Set-Content -LiteralPath (Join-Path $logDir 'dernier-build.txt') -Value $buildLog -Encoding UTF8
    . (Join-Path $PSScriptRoot 'tools\build-windows.ps1')

    Write-BuildStep 'Vérifier Windows et préparer le build'
    Write-Host "Script : $PSCommandPath"
    Write-Host "Dossier de lancement : $previous"
    Write-Host "Windows : $([Environment]::OSVersion.Version) | PowerShell : $($PSVersionTable.PSVersion)"
    Write-Host "Journal complet : $buildLog"
    if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitProcess -or
        $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
        throw 'Exécutez le build depuis PowerShell x64 sous Windows.'
    }
    if ($IsccPath) { $IsccPath = (Resolve-Path -LiteralPath $IsccPath).Path }
    if ($PythonPath) { $PythonPath = (Resolve-Path -LiteralPath $PythonPath).Path }
    Set-Location -LiteralPath $PSScriptRoot
    $userPrograms = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs'
    $venv = Join-Path $PSScriptRoot '.venv'
    $cache = Join-Path $PSScriptRoot '.build-cache'
    # PySide6 QML files add up to 143 characters. Leave room for pip staging.
    if ($PSScriptRoot.Length -gt 95) {
        $buildTemp = New-ShortBuildDirectory
        Write-Host "Travail temporaire : $buildTemp"
        $venv = Join-Path $buildTemp 'v'
        $cache = Join-Path $buildTemp 'b'
    }
    $downloadCache = Join-Path $cache 'prerequisites'
    $workPath = Join-Path $cache 'pyinstaller'
    $dist = Join-Path $PSScriptRoot 'dist'
    $installerOutput = Join-Path $cache "setup-$runId"
    New-Item -ItemType Directory -Path $downloadCache, $workPath, $dist, $installerOutput -Force | Out-Null

    $legacyWork = Join-Path $PSScriptRoot 'build\FlashArchive'
    $legacyExe = Join-Path $legacyWork 'FlashArchive.exe'
    if ((Test-Path -LiteralPath $legacyExe -PathType Leaf) -and
        (Test-Path -LiteralPath (Join-Path $legacyWork 'EXE-00.toc') -PathType Leaf) -and
        -not (Test-Path -LiteralPath (Join-Path $legacyWork '_internal'))) {
        $renamed = "FlashArchive-$runId.intermediate"
        Rename-Item -LiteralPath $legacyExe -NewName $renamed
        Write-Host "Ancien fichier intermédiaire renommé : $(Join-Path $legacyWork $renamed)"
    }

    Write-BuildStep 'Vérifier ou installer Python 3.14 x64'
    $basePython = Get-BuildPython $PythonPath
    $pythonVersion = Invoke-BuildCommand -File $basePython -Arguments @('--version') -Capture | Select-Object -Last 1
    $compiler = $null
    if (-not $SkipInstaller) {
        Write-BuildStep 'Vérifier ou installer Inno Setup'
        $compiler = Get-BuildCompiler $IsccPath
        Write-Host "Compilateur Inno Setup $($compiler.Version) : $($compiler.Path)"
    }
    Write-BuildStep "Préparer l’environnement virtuel et installer les dépendances"
    Invoke-BuildCommand -File $basePython -Arguments @('-m', 'venv', $venv)
    $python = Join-Path $venv 'Scripts\python.exe'
    $pipLog = Join-Path $logDir "pip-$runId.log"
    Invoke-BuildCommand -File $python -Arguments @(
        '-m', 'pip', '--log', $pipLog, 'install', '--disable-pip-version-check', '-r', 'requirements-build.txt'
    )
    Invoke-BuildCommand -File $python -Arguments @('-m', 'pip', 'check')

    Write-BuildStep 'Exécuter les tests du launcher et du dépôt'
    Invoke-BuildCommand -File $python -Arguments @('tools/check_windows_paths.py')
    Invoke-BuildCommand -File $python -Arguments @('-m', 'unittest', 'discover', '-s', 'tests', '-v')
    Push-Location ..
    try {
        Invoke-BuildCommand -File $python -Arguments @('scripts/validate_catalog.py')
        Invoke-BuildCommand -File $python -Arguments @('-m', 'unittest', 'discover', '-s', 'tests', '-v')
    } finally { Pop-Location }

    Write-BuildStep 'Générer les ressources Windows et préparer Ruffle'
    Invoke-BuildCommand -File $python -Arguments @('tools/generate_art.py')
    $checkArt = "from PIL import Image; from pathlib import Path; r=Path('flasharchive/assets'); sizes=Image.open(r/'flasharchive.ico').ico.sizes(); assert {(16,16),(32,32),(48,48),(256,256)} <= sizes; assert all(Image.open('installer/'+name).size == (328,628) for name in ('wizard.bmp','wizard-finish.bmp')); assert Image.open('installer/wizard-banner.bmp').size == (328,88); [Image.open(p).verify() for p in r.glob('*.png')]"
    Invoke-BuildCommand -File $python -Arguments @('-c', $checkArt)
    Copy-Item ../catalog/games.schema.json flasharchive/assets/games.schema.json
    $runtimeArgs = @('tools/prepare_runtime.py', '--cache', (Join-Path $cache 'engines'))
    if ($RuffleTag) { $runtimeArgs += @('--tag', $RuffleTag) }
    if ($RuffleSha256) { $runtimeArgs += @('--sha256', $RuffleSha256) }
    Invoke-BuildCommand -File $python -Arguments $runtimeArgs
    $version = Invoke-BuildCommand -File $python -Arguments @('tools/version_resource.py') -Capture | Select-Object -Last 1

    Write-BuildStep 'Assembler et vérifier le launcher Windows'
    Invoke-BuildCommand -File $python -Arguments @(
        '-m', 'PyInstaller', '--noconfirm', '--clean', '--log-level', 'DEBUG',
        '--onedir', '--windowed', '--name', 'FlashArchive',
        '--workpath', $workPath, '--specpath', $workPath, '--distpath', $dist,
        '--icon', (Join-Path $PSScriptRoot 'flasharchive\assets\flasharchive.ico'),
        '--version-file', (Join-Path $PSScriptRoot 'installer\version.txt'),
        '--add-data', ((Join-Path $PSScriptRoot 'flasharchive\assets') + ':flasharchive/assets'),
        (Join-Path $PSScriptRoot 'main.py')
    )
    $appDir = Join-Path $dist 'FlashArchive'
    Copy-Item runtime -Destination (Join-Path $appDir 'runtime') -Recurse
    Copy-Item ../LICENSE -Destination (Join-Path $appDir 'LICENSE.txt')
    Copy-Item ../THIRD_PARTY_NOTICES.md, BUILD_FR.md -Destination $appDir
    Invoke-BuildCommand -File $python -Arguments @('tools/bundle_notices.py', $appDir)
    Test-AppPackage -Directory $appDir -Label 'paquet'
    $exe = Join-Path $appDir 'FlashArchive.exe'
    $artifacts = @($exe)

    Write-BuildStep "Créer l’archive portable du paquet vérifié"
    $portable = Join-Path $dist 'FlashArchive-Portable.zip'
    Invoke-BuildCommand -File $python -Arguments @('tools/portable_archive.py', $appDir, $portable)
    $artifacts += $portable
    if (-not $SkipInstaller) {
        Write-BuildStep 'Compiler FlashArchive-Setup.exe'
        Invoke-BuildCommand -File $compiler.Path -Arguments @(
            '/V9', "/DAppVersion=$version", "/O$installerOutput", 'installer/FlashArchive.iss'
        )
        $setup = Join-Path $dist 'FlashArchive-Setup.exe'
        Move-Item -LiteralPath (Join-Path $installerOutput 'FlashArchive-Setup.exe') -Destination $setup -Force
        $artifacts += $setup
    }

    Write-BuildStep 'Enregistrer les empreintes et versions'
    $checksums = foreach ($artifact in $artifacts) {
        $hash = (Get-FileHash -LiteralPath $artifact -Algorithm SHA256).Hash.ToLowerInvariant()
        "$hash  $($artifact.Substring($dist.Length + 1).Replace('\','/'))"
    }
    $checksums | Set-Content -LiteralPath (Join-Path $dist 'SHA256SUMS.txt') -Encoding ascii
    $checksums | Write-Host
    $engine = Get-Content -Raw runtime/engine.json | ConvertFrom-Json
    $buildReport = @(
        "Flash Archive Desktop Edition $version"
        "UTC : $([DateTime]::UtcNow.ToString('o'))"
        "Windows : $([Environment]::OSVersion.Version)"
        "Python : $pythonVersion"
        "Inno Setup : $(if ($compiler) { $compiler.Version } else { 'Ignoré' })"
        "Ruffle : $($engine.tag) / $($engine.sha256)"
        'Tests et vérification de démarrage du paquet : réussis'
        "Launcher Authenticode : $((Get-AuthenticodeSignature -FilePath $exe).Status)"
        "Journal : $buildLog"
    )
    if ($setup) {
        $buildReport += "Setup Authenticode : $((Get-AuthenticodeSignature -FilePath $setup).Status)"
    }
    $dependencies = Invoke-BuildCommand -File $python -Arguments @('-m', 'pip', 'list', '--format=freeze') -Capture
    $report = Join-Path $dist 'BUILD_REPORT.txt'
    $buildReport + '' + 'Dépendances de build :' + $dependencies |
        Set-Content -LiteralPath $report -Encoding UTF8

    if ($setup -and -not $BuildOnly) {
        Write-BuildStep 'Installer et vérifier Flash Archive pour cet utilisateur'
        $installedExe = Install-BuiltApp -Setup $setup -AppDir $appDir -Version $version
        Add-Content -LiteralPath $report -Encoding UTF8 -Value @('', "Installation vérifiée : $installedExe")
        Write-Host "Flash Archive installé : $installedExe" -ForegroundColor Green
        Write-Host 'Le raccourci Flash Archive est disponible dans le menu Démarrer.'
    } elseif ($setup) {
        Write-Host "Installateur prêt : $setup" -ForegroundColor Green
    } else {
        Write-Host "Archive prête : $portable" -ForegroundColor Green
    }
    $exitCode = 0
} catch {
    Write-Host ''
    Write-Host "ÉCHEC : $buildStep" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host $_.Exception.ToString()
    Write-Host $_.InvocationInfo.PositionMessage
    Write-Host $_.ScriptStackTrace
    Write-Host "Identifiant : $($_.FullyQualifiedErrorId)"
} finally {
    Set-Location $previous
    Write-Host ''
    Write-Host "Journal du build : $buildLog"
    if ($buildTemp) {
        try { Remove-ShortBuildDirectory $buildTemp }
        catch { Write-Warning "Nettoyage impossible pour $buildTemp. $($_.Exception.Message)" }
    }
    if ($transcript) { Stop-Transcript | Out-Null }
    if (-not $NoPause -and [Environment]::UserInteractive -and -not [Console]::IsInputRedirected) {
        try { [void](Read-Host 'Appuyez sur Entrée pour fermer cette fenêtre') } catch { }
    }
}
exit $exitCode
