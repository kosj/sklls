param([Parameter(Mandatory = $true)][string]$Plan, [string]$Tag = 'capture',
      [string]$Map = '/Game/Characters/ElementalMage/Pilot/PNEM_MageCombatReview_V026',
      [string[]]$GameArgs = @(), [string]$ExecCmds = 'r.MotionBlurQuality 0', [int]$ResX = 1280, [int]$ResY = 720, [int]$TimeoutMinutes = 20, [switch]$NoVideo,
      [switch]$NullRHI, [switch]$Audio, [string]$EngineRoot = $env:PN_UE_ROOT)
# -Audio: keep the audio device (no -nosound) and record the game's master mix to frames\audio.wav (plan record_audio),
# with au.LinearGainScalarForFinalOutut 0 so nothing reaches the speakers. Exec notes then carry "@audio <s>" (real time).
# An offscreen game never has focus, and Windows then applies [Audio] UnfocusedVolumeMultiplier (engine default 0.0) to
# every sound, so -Audio sets it to 1.0; au.NeverDisableSubmixes 1 keeps silent stretches in the recording (submixes
# auto-disable when silent, which shortened the first recording to 2.9 s of 35 s, 2026-11-21).
# -NullRHI: metrics only (posture, cloth, speed per frame), no images and no GPU, so it needs no GPU lock and can run
# while another session's editor holds the GPU. Plan "screenshots" is forced to false.
# Character-agnostic motion capture (UPNMotionCaptureSubsystem): -game -RenderOffscreen with -PNMotionCapture=<plan>.
# Fixed time step inside the capture -> one PNG per game frame, then MP4 via Blender (PNMageMotionVideoV001.py).
#   & Docs\Tools\PNMageAAA\PNMageEngineLockV001.ps1 -Owner me -Purpose capture -GpuExclusive -PeerGpuLocks <...> -Command {
#       powershell -NoProfile -ExecutionPolicy Bypass -File SkillPackages\pn-character-animation\scripts\PNCharacterMotionCaptureV001.ps1 `
#           -Plan SkillPackages\pn-character-animation\assets\capture\locomotion_side.json -Tag mage_v001 -GameArgs '-PNMageProfile=/Game/...' }
# Wrap the call in the engine/GPU lock (never inside). Output: Saved\PNCharacterCapture\<Tag>-<time>\
#   frames\f0000.png..., capture.json (per frame t/segment/location/speed/yaw), <Tag>_realtime.mp4, run.json
# Exit: 0 ok, 2 bad input, 5 no frames, 7 module older than source, 124 timeout.
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
if (-not $EngineRoot) { $EngineRoot = 'C:\Program Files\Epic Games\UE_5.9' }
$Editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor.exe'
$planIn = if ([IO.Path]::IsPathRooted($Plan)) { $Plan } else { Join-Path $Root $Plan }
if (-not (Test-Path $planIn)) { Write-Host "Plan not found: $planIn"; exit 2 }
$dll = Get-ChildItem (Join-Path $Root 'Binaries\Win64') -Filter 'UnrealEditor-ProjectN*.dll' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$src = Get-ChildItem (Join-Path $Root 'Source\ProjectN') -Recurse -Include *.cpp,*.h | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $dll -or ($src -and $src.LastWriteTime -gt $dll.LastWriteTime)) { Write-Host "Editor module older than source ($($src.Name)). Build first."; exit 7 }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$Out = Join-Path $Root "Saved\PNCharacterCapture\$Tag-$stamp"
$Frames = Join-Path $Out 'frames'
New-Item -ItemType Directory -Force -Path $Frames | Out-Null
$planObj = Get-Content $planIn -Raw | ConvertFrom-Json
$planObj | Add-Member -NotePropertyName out_dir -NotePropertyValue $Frames -Force
if ($NullRHI) { $planObj | Add-Member -NotePropertyName screenshots -NotePropertyValue $false -Force; $NoVideo = $true }
if ($Audio) {
    $planObj | Add-Member -NotePropertyName record_audio -NotePropertyValue $true -Force
    $ExecCmds = "au.LinearGainScalarForFinalOutut 0,au.NeverDisableSubmixes 1,$ExecCmds"
    $GameArgs = @('-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0') + $GameArgs
}
$planPath = Join-Path $Out 'plan.json'
[IO.File]::WriteAllText($planPath, ($planObj | ConvertTo-Json -Depth 8), (New-Object Text.UTF8Encoding($false)))
$log = Join-Path $Out 'game.log'
$render = if ($NullRHI) { @('-nullrhi') } else { @('-RenderOffscreen', "-ResX=$ResX", "-ResY=$ResY", '-ForceRes', '-windowed') }
$argList = @("`"$(Join-Path $Root 'ProjectN.uproject')`"", $Map, '-game') + $render + @(
             '-unattended', '-NoSplash', '-NoLiveCoding', "-ABSLOG=`"$log`"", "-PNMotionCapture=`"$planPath`"", "-ExecCmds=`"$ExecCmds`"") + $GameArgs
if (-not $Audio) { $argList += '-nosound' }
$start = Get-Date
$p = Start-Process -FilePath $Editor -ArgumentList $argList -PassThru
$null = $p.Handle
Write-Host "[$(Get-Date -Format HH:mm:ss)] PID $($p.Id) -> $Out"
if (-not $p.WaitForExit($TimeoutMinutes * 60 * 1000)) { Stop-Process -Id $p.Id -Force; Write-Host "Timeout. Log: $log"; exit 124 }
$pngs = @(Get-ChildItem $Frames -Filter '*.png' | Sort-Object Name)
$rows = 0
$captureJson = Join-Path $Frames 'capture.json'
if (Test-Path $captureJson) { $rows = @((Get-Content $captureJson -Raw | ConvertFrom-Json).frames).Count }
$run = [ordered]@{ tag = $Tag; plan = $planIn; map = $Map; game_args = $GameArgs; exec_cmds = $ExecCmds; null_rhi = [bool]$NullRHI; exit = $p.ExitCode;
                   seconds = [int]((Get-Date) - $start).TotalSeconds; frames = $pngs.Count; rows = $rows; out = $Out }
Select-String -Path $log -Pattern '\[PNMotionCapture\]|\[PNMageVisual\]' | Select-Object -Last 8 | ForEach-Object { Write-Host $_.Line }
if ($NullRHI) {
    ($run | ConvertTo-Json) | Set-Content (Join-Path $Out 'run.json') -Encoding UTF8
    Write-Host "Rows: $rows (NullRHI, no images). Out: $Out"
    exit $(if ($rows -gt 0) { 0 } else { 5 })
}
if ($pngs.Count -eq 0) { $run.error = 'no frames'; ($run | ConvertTo-Json) | Set-Content (Join-Path $Out 'run.json') -Encoding UTF8; Write-Host 'No frames.'; exit 5 }
if (-not $NoVideo) {
    $blender = Get-ChildItem 'C:\Program Files\Blender Foundation' -Recurse -Filter 'blender.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($blender) {
        $env:TBB_MALLOC_DISABLE_REPLACEMENT = '1'
        $fps = if ($planObj.fps) { $planObj.fps } else { 30 }
        $mp4 = Join-Path $Out "$Tag`_realtime.mp4"
        & $blender.FullName -b --factory-startup --python (Join-Path $Root 'Docs\Tools\PNMageAAA\PNMageMotionVideoV001.py') -- `
            --frames $Frames --out $mp4 --fps $fps 2>&1 | Select-String 'PNMotionVideo' | ForEach-Object { Write-Host $_.Line }
        $run.video = $mp4
    }
}
($run | ConvertTo-Json) | Set-Content (Join-Path $Out 'run.json') -Encoding UTF8
Write-Host "Frames: $($pngs.Count). Out: $Out"
exit 0
