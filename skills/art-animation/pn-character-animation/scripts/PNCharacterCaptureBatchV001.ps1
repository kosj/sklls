param([Parameter(Mandatory = $true)][string[]]$Runs, [switch]$Build, [switch]$KeepGoing, [string]$Map = '')
# Several captures in one GPU-lock call: each run is "<tag>|<plan>[|<game arg>[|<game arg>...]]". A plan without a folder is
# taken from SkillPackages\pn-character-animation\assets\capture (name with or without .json).
#   & Docs\Tools\PNMageAAA\PNMageEngineLockV001.ps1 -Owner me -Purpose 'hair captures' -GpuExclusive -PeerGpuLocks <...> -WaitMinutes 240 -Command {
#       & SkillPackages\pn-character-animation\scripts\PNCharacterCaptureBatchV001.ps1 -Build -Runs `
#           'r_h6_turn|turntable_upper_world', 'r_h6_casts|casts_hair', 'r_h6wind_450|hair_wind_back|-PNMageHairReview=wind=-153/423/0/0.5/3.5/20' }
# Why (2026-11-26): the V005 / V006 / wind rounds each needed a hand-written loop over PNCharacterMotionCaptureV001.ps1, and
# one whole round stopped at once (exit 7) because a comment-only C++ edit made the source newer than the editor module.
# -Build first builds ProjectNEditor for this checkout (Docs\Tools\PNMageAAA\PNBuildEditorAndReviewV001.ps1 -BuildOnly; quick
# when up to date). -KeepGoing runs the rest after a failed capture (default: stop). -Map passes a map to every capture.
# Wrap the call in the engine/GPU lock (never inside). Prints one line per run (exit, seconds, output folder) and a summary.
# Exit: 0 all ok, 1 a capture failed, 2 bad input, 10 build failed.
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$capture = Join-Path $PSScriptRoot 'PNCharacterMotionCaptureV001.ps1'
$planDir = Join-Path $Root 'SkillPackages\pn-character-animation\assets\capture'
$jobs = @(foreach ($run in $Runs) {
    $parts = $run.Split('|')
    if ($parts.Count -lt 2 -or -not $parts[0] -or -not $parts[1]) { Write-Host "Bad run (want <tag>|<plan>[|<game arg>...]): $run"; exit 2 }
    $plan = $parts[1]
    if (-not ($plan -match '[\\/]')) { $plan = Join-Path $planDir ($(if ($plan -like '*.json') { $plan } else { "$plan.json" })) }
    elseif (-not [IO.Path]::IsPathRooted($plan)) { $plan = Join-Path $Root $plan }
    if (-not (Test-Path $plan)) { Write-Host "Plan not found for $($parts[0]): $plan"; exit 2 }
    [pscustomobject]@{ Tag = $parts[0]; Plan = $plan; GameArgs = @($parts | Select-Object -Skip 2 | Where-Object { $_ }) }
})   # @(): one run alone is not an array in Windows PowerShell (2026-12-01: "-1 not run")
if ($Build) {
    & (Join-Path $Root 'Docs\Tools\PNMageAAA\PNBuildEditorAndReviewV001.ps1') -BuildOnly | Select-Object -Last 2 | ForEach-Object { Write-Host "  build: $_" }
    if ($LASTEXITCODE -ne 0) { Write-Host "Build failed ($LASTEXITCODE)"; exit 10 }
}
$results = @()
foreach ($job in $jobs) {
    $t0 = Get-Date
    $a = @{ Plan = $job.Plan; Tag = $job.Tag }
    if ($job.GameArgs.Count) { $a.GameArgs = $job.GameArgs }
    if ($Map) { $a.Map = $Map }
    $last = & $capture @a | Select-Object -Last 1
    $code = $LASTEXITCODE
    $out = Get-ChildItem (Join-Path $Root 'Saved\PNCharacterCapture') -Directory -Filter "$($job.Tag)-*" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    $results += [pscustomobject]@{ Tag = $job.Tag; Exit = $code; Seconds = [int]((Get-Date) - $t0).TotalSeconds; Out = $(if ($out -and $out.LastWriteTime -ge $t0) { $out.Name } else { '-' }) }
    Write-Host ("  {0}: exit {1} in {2} s -> {3}" -f $job.Tag, $code, $results[-1].Seconds, $results[-1].Out)
    if ($code -ne 0) {
        Write-Host "    $last"
        if ($code -eq 7) { Write-Host '    The editor module is older than the source: rerun with -Build.' }
        if (-not $KeepGoing) { break }
    }
}
$bad = @($results | Where-Object Exit -ne 0)
Write-Host ("Captures: {0} ok, {1} failed, {2} not run" -f ($results.Count - $bad.Count), $bad.Count, ($jobs.Count - $results.Count))
if ($bad.Count -or $results.Count -lt $jobs.Count) { exit 1 }
exit 0
