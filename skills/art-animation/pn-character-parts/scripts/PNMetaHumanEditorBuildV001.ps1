param([Parameter(Mandatory = $true)][string]$Name, [Parameter(Mandatory = $true)][string]$Folder, [string]$Preset = '',
      [string]$Steps = 'build', [string]$Common = '', [string[]]$ExtraArgs = @(), [string]$Owner = 'PNMetaHuman',
      [string[]]$PeerGpuLocks = @(), [int]$TimeoutMinutes = 40)
# Runs PNMetaHumanFromPresetV001.py inside a full Unreal Editor (-ExecutePythonScript): the MetaHuman build bakes Texture
# Graphs, which commandlets cannot (2026-11-21, UE 5.8.3, also with -AllowCommandletRendering). GPU-exclusive through
# PNMageEngineLockV001.ps1. The editor may crash on quit after saving (exit -1073741819); judge by the [PNMetaHuman] lines.
#   & SkillPackages\pn-character-parts\scripts\PNMetaHumanEditorBuildV001.ps1 -Name MHC_Mage_Celeste -Folder /Game/Characters/ElementalMage/MetaHumanV003 `
#       -Steps skin,build -Common /Game/Characters/ElementalMage/CommonV002 -ExtraArgs '--show-top-underwear','0' -PeerGpuLocks <...>
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
Set-Location $Root
$out = Join-Path $Root 'Saved\PNMetaHuman'
New-Item -ItemType Directory -Force $out | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$runner = Join-Path $out "editor_runner_$Name-$stamp.py"
$script = (Join-Path $PSScriptRoot 'PNMetaHumanFromPresetV001.py').Replace([char]92, [char]47)
$argv = @($script, '--preset', $(if ($Preset) { $Preset } else { $Name }), '--name', $Name, '--folder', $Folder, '--steps', $Steps)
if ($Common) { $argv += @('--common', $Common) }
$argv += $ExtraArgs
$pyArgv = ($argv | ForEach-Object { "r'''$_'''" }) -join ', '
@"
import sys, runpy, unreal, traceback
sys.argv = [$pyArgv]
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
except BaseException:
    unreal.log_error('[PNMetaHuman] runner failed: ' + traceback.format_exc()[-800:])
unreal.log('[PNMetaHuman] runner done')
unreal.SystemLibrary.quit_editor()
"@ | Set-Content -Path $runner -Encoding utf8
$log = Join-Path $Root "Saved\PNMageAAA\UnrealPython\metahuman_editor_$Name-$stamp.log"
$editor = Join-Path $(if ($env:PN_UE_ROOT) { $env:PN_UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }) 'Engine\Binaries\Win64\UnrealEditor.exe'
& (Join-Path $Root 'Docs\Tools\PNMageAAA\PNMageEngineLockV001.ps1') -Owner $Owner -Purpose "MetaHuman editor $Steps $Name" -GpuExclusive -PeerGpuLocks $PeerGpuLocks -WaitMinutes 120 -Command {
    $p = Start-Process -FilePath $editor -ArgumentList @("`"$Root\ProjectN.uproject`"", "-ExecutePythonScript=`"$runner`"", '-unattended', '-nosplash', '-nop4', "-ABSLOG=`"$log`"") -PassThru
    if (-not $p.WaitForExit($TimeoutMinutes * 60000)) { Write-Host 'TIMEOUT: editor still running, not killed' } else { Write-Host "editor exit $($p.ExitCode)" }
}
Write-Host "Log: $log"
Select-String -Path $log -Pattern '\[PNMetaHuman\]|LogMetaHumanCharacter\w*: Error' | Select-Object -First 12 | ForEach-Object { $_.Line.Substring(0, [Math]::Min(260, $_.Line.Length)) }
