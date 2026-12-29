param([Parameter(Mandatory = $true)][string]$Job, [Parameter(Mandatory = $true)][string[]]$Candidates,
      [string]$Prefix = 'MI_PNMageHair_', [string[]]$Plans = @('hair_back_world'), [string]$TagPrefix = 'r_col_',
      [string]$MeasureSpec = '', [string]$SkinCapture = '', [switch]$Keep, [switch]$DryRun)
# Hair colour candidates in the real game: per candidate, point the character profile's hair materials at that candidate,
# rebuild the profile asset, and capture the given plans; then put the original profile back (or -Keep the last one) and,
# with -MeasureSpec, measure every capture against the reference in Lab (PNHairColourLabV001.py).
# Why (2026-11-24): three rounds of colour candidates were run by hand-edited jobs; each swapped the profile by text and
# left it on the last candidate. Build the candidate material instances first (PNMetaHumanAdoptFaceV001.py --recipe <colour
# recipe>, e.g. Docs/Characters/CHR_002_ElementalMage/AAA/PNMageHairLightV001.json); a candidate is the name between the
# prefix and the suffix: MI_PNMageHair_<Candidate>_V001, _<Candidate>_Cards_V001, _<Candidate>_Helmet_V001.
#   & Docs\Tools\PNMageAAA\PNMageEngineLockV001.ps1 -Owner me -Purpose 'hair colour sweep' -GpuExclusive -PeerGpuLocks <...> -Command {
#       & SkillPackages\pn-character-parts\scripts\PNHairColourSweepV001.ps1 -Job Docs\Characters\CHR_002_ElementalMage\Pipeline\CostumeV002.job.json `
#           -Candidates LightWarm,LightRose -MeasureSpec Docs\Characters\CHR_002_ElementalMage\AAA\PNMageHairColourMeasureV001.json -SkinCapture r_col_Light_face }
# Wrap the call in the engine/GPU lock (never inside). Only object paths (/<Prefix><Cand>_ ... .<Prefix><Cand>_) are
# replaced, so notes that name older materials stay as they are. Captures: Saved\PNCharacterCapture\<TagPrefix><Cand>_<plan>-<time>.
# Exit: 0 ok, 2 bad input, 1 a step failed (the original profile is still restored and rebuilt).
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
function Resolve-RootPath([string]$Path) { if ([IO.Path]::IsPathRooted($Path)) { $Path } else { Join-Path $Root $Path } }
$jobPath = Resolve-RootPath $Job
if (-not (Test-Path $jobPath)) { Write-Host "Job not found: $jobPath"; exit 2 }
$spec = Get-Content $jobPath -Raw -Encoding UTF8 | ConvertFrom-Json
if (-not $spec.profile) { Write-Host 'The job has no profile'; exit 2 }
$profilePath = Resolve-RootPath $spec.profile
$originalBytes = [IO.File]::ReadAllBytes($profilePath)
$original = [Text.Encoding]::UTF8.GetString($originalBytes)
$pattern = '[/.]' + [regex]::Escape($Prefix) + '([A-Za-z0-9]+)_(?:[A-Za-z]+_)?V\d{3}\b'
$found = @([regex]::Matches($original, $pattern) | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
if ($found.Count -ne 1) { Write-Host "Expected one current candidate in the profile's object paths, found: $($found -join ', ')"; exit 2 }
$current = $found[0]
$planDir = Join-Path $Root 'SkillPackages\pn-character-animation\assets\capture'
foreach ($p in $Plans) { if (-not (Test-Path (Join-Path $planDir "$p.json"))) { Write-Host "Plan not found: $p"; exit 2 } }
$pipeline = Join-Path $PSScriptRoot 'PNCharacterPipelineRunV001.ps1'
$capture = Join-Path $Root 'SkillPackages\pn-character-animation\scripts\PNCharacterMotionCaptureV001.ps1'

function Get-Swapped([string]$Name) {
    $text = $original
    foreach ($sep in '/', '.') { $text = $text.Replace("$sep$Prefix$($current)_", "$sep$Prefix$($Name)_") }
    $text
}
function Build-Profile([string]$Label) {
    & $pipeline -Job $jobPath -Steps profile | Select-Object -Last 1 | ForEach-Object { Write-Host "  profile ($Label): $_" }
    if ($LASTEXITCODE -ne 0) { throw "profile step failed for $Label (exit $LASTEXITCODE)" }
}

Write-Host "Profile: $profilePath (current: $current)"
foreach ($c in $Candidates) {
    $n = ([regex]::Matches((Get-Swapped $c), '[/.]' + [regex]::Escape("$Prefix$($c)_"))).Count
    Write-Host ("  {0}: {1} object path(s) -> captures {2}" -f $c, $n, (($Plans | ForEach-Object { "$TagPrefix$($c)_$_" }) -join ', '))
    if ($n -eq 0) { Write-Host "  no object path to swap for $c"; exit 2 }
    # The candidate's material instances must exist (build them from the colour recipe first).
    $missing = @([regex]::Matches((Get-Swapped $c), '"/Game/([^".]*' + [regex]::Escape("$Prefix$($c)_") + '[^".]*)\.') |
        ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique | Where-Object { -not (Test-Path (Join-Path $Root "Content\$_.uasset")) })
    if ($missing.Count) { Write-Host "  missing assets for ${c}: $($missing -join ', ')"; exit 2 }
}
if ($DryRun) { Write-Host "Dry run: nothing written. End state: $(if ($Keep) { $Candidates[-1] } else { $current })"; exit 0 }

$tags = @()
$failed = $null
$changed = $false
try {
    foreach ($c in $Candidates) {
        Write-Host "== $c"
        [IO.File]::WriteAllText($profilePath, (Get-Swapped $c), (New-Object Text.UTF8Encoding($false)))
        $changed = $true
        Build-Profile $c
        foreach ($p in $Plans) {
            $tag = "$TagPrefix$($c)_$p"
            & $capture -Plan (Join-Path $planDir "$p.json") -Tag $tag -NoVideo | Select-Object -Last 2 | ForEach-Object { Write-Host "  $_" }
            if ($LASTEXITCODE -ne 0) { throw "capture $tag failed (exit $LASTEXITCODE)" }
            $tags += $tag
        }
    }
} catch {
    $failed = $_.Exception.Message
    Write-Host "Failed: $failed"
} finally {
    if ($changed -and -not ($Keep -and -not $failed)) {
        [IO.File]::WriteAllBytes($profilePath, $originalBytes)
        Write-Host "Restored the original profile ($current)"
        try { Build-Profile $current } catch { Write-Host "Restore rebuild failed: $($_.Exception.Message). Run the profile step by hand."; $failed = 'restore' }
    }
}
if ($MeasureSpec -and $tags.Count) {
    $lab = Join-Path $PSScriptRoot 'PNHairColourLabV001.py'
    $out = "Saved\PNCharacterReview\hair_colour_sweep-$(Get-Date -Format 'yyyyMMdd-HHmmss').json"
    $labArgs = @('-W', 'ignore', $lab, 'spec', $MeasureSpec) + ($tags | ForEach-Object { '--hair', $_ }) + $(if ($SkinCapture) { @('--skin', $SkinCapture) } else { @() }) + @('--out', $out)
    Push-Location $Root
    try { & python @labArgs } finally { Pop-Location }
}
if ($failed) { exit 1 }
exit 0
