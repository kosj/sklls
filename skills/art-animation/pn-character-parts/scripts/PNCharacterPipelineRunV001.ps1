param([Parameter(Mandatory = $true)][string]$Job, [string[]]$Steps = @(), [switch]$DryRun, [string]$EngineRoot = $env:PN_UE_ROOT)
# One command for a character costume/locomotion job: recipe -> garments -> textures -> cloth -> equipment variants ->
# profile -> captures (+ numeric gates). Same job JSON + same sources = same assets and the same gate numbers.
#   powershell -NoProfile -ExecutionPolicy Bypass -File SkillPackages\pn-character-parts\scripts\PNCharacterPipelineRunV001.ps1 `
#       -Job Docs\Characters\CHR_002_ElementalMage\Pipeline\CostumeV001.job.json [-Steps garments,cloth,profile] [-DryRun]
# Steps (default = every step the job defines, in this order):
#   export    PNExportCharacterReferenceV001.py --profile <job.export_profile>  (Unreal headless; new reference dir)
#   garments  garment/PNGarmentGenerateV001.py  --reference <ref> --recipe <job.garments.recipe> --out <job.garments.out>
#   textures  garment/pn_fabric_textures.py      --out <job.textures.out>
#   collision PNClothCollisionVariantV001.py     --recipe <job.collision_variant>  (Unreal; skipped when the recipe's dest exists)
#   cloth     PNBuildGarmentClothV001.py         --garments ... --folder/--body/--collision [--textures] [--only]  (Unreal)
#   variants  PNEquipmentVariantV001.py          --recipe <each job.variants[]>  (Unreal)
#   profile   PNBuildCharacterProfileV001.py     --profile <job.profile>  (Unreal)
#   capture   PNCharacterMotionCaptureV001.ps1 per job.captures[] (rendered ones inside the shared GPU lock), then
#             PNCharacterQualityGateV001.py with the capture's gate config and reference capture.
# Writes Saved\PNCharacterPipeline\<job>\<stamp>\receipt.json (each step: command, exit, seconds, outputs) and stops at
# the first failing step. Gate FAIL is recorded, not hidden: the receipt's "gates" lists every result.
# Exit: 0 all steps ok and every gate PASS, 1 a step failed, 2 bad job, 3 a gate failed.
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$Parts = Join-Path $Root 'SkillPackages\pn-character-parts\scripts'
$Anim = Join-Path $Root 'SkillPackages\pn-character-animation\scripts'
$Wrappers = Join-Path $Root 'Docs\Tools\PNMageAAA'
function Resolve-RootPath([string]$Path) { if ([IO.Path]::IsPathRooted($Path)) { $Path } else { Join-Path $Root $Path } }
$jobPath = Resolve-RootPath $Job
if (-not (Test-Path $jobPath)) { Write-Host "Job not found: $jobPath"; exit 2 }
$spec = Get-Content $jobPath -Raw -Encoding UTF8 | ConvertFrom-Json
# -File passes '-Steps a,b' as one string; accept both forms.
$Steps = @($Steps | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$order = @('export', 'garments', 'textures', 'collision', 'cloth', 'variants', 'profile', 'capture')
$defined = @{ export = [bool]$spec.export_profile; garments = [bool]$spec.garments; textures = [bool]$spec.textures; collision = [bool]$spec.collision_variant; cloth = [bool]$spec.cloth
              variants = [bool]$spec.variants; profile = [bool]$spec.profile; capture = [bool]$spec.captures }
$run = if ($Steps.Count) { @($order | Where-Object { $Steps -contains $_ }) } else { @($order | Where-Object { $defined[$_] }) }
foreach ($s in $Steps) { if ($order -notcontains $s) { Write-Host "Unknown step: $s (valid: $($order -join ', '))"; exit 2 } }
foreach ($s in $run) { if (-not $defined[$s]) { Write-Host "Step $s is not defined in the job"; exit 2 } }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$Out = Join-Path $Root "Saved\PNCharacterPipeline\$($spec.job)\$stamp"
if (-not $DryRun) { New-Item -ItemType Directory -Force -Path $Out | Out-Null }
$receipt = [ordered]@{ job = $spec.job; job_file = $jobPath.Substring($Root.Length + 1); job_sha256 = (Get-FileHash $jobPath -Algorithm SHA256).Hash.ToLower()
                       started = (Get-Date -Format s); steps = @(); gates = @() }
$blenderPython = Get-ChildItem 'C:\Program Files\Blender Foundation' -Recurse -Filter 'python.exe' -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -match '\\python\\bin\\python\.exe$' } | Sort-Object FullName -Descending | Select-Object -First 1
$reference = if ($spec.reference) { Resolve-RootPath $spec.reference } else { $null }

function Save-Receipt { if (-not $DryRun) { ($receipt | ConvertTo-Json -Depth 8) | Set-Content (Join-Path $Out 'receipt.json') -Encoding UTF8 } }
function Invoke-Step([string]$Name, [scriptblock]$Body, [string]$Display) {
    Write-Host "[$(Get-Date -Format HH:mm:ss)] $Name : $Display"
    $row = [ordered]@{ step = $Name; command = $Display; exit = 0; seconds = 0; outputs = @() }
    if ($DryRun) { $receipt.steps += $row; return }
    $start = Get-Date
    $global:LASTEXITCODE = 0
    $outputs = & $Body
    $row.exit = $global:LASTEXITCODE
    $row.seconds = [int]((Get-Date) - $start).TotalSeconds
    $row.outputs = @($outputs | Where-Object { $_ } | ForEach-Object { "$_" })
    $receipt.steps += $row
    Save-Receipt
    if ($row.exit -ne 0) { Write-Host "Step $Name failed (exit $($row.exit)). Receipt: $Out"; exit 1 }
}
function Invoke-Unreal([string]$Script, [string[]]$ScriptArgs, [string]$LogName) {
    $lines = & (Join-Path $Wrappers 'PNRunUnrealPythonV001.ps1') -Script $Script -ScriptArgs $ScriptArgs -LogName $LogName -TimeoutMinutes 40
    $lines | Select-Object -Last 3 | ForEach-Object { Write-Host "    $_" }
    ($lines | Out-String) -replace '(?s).*Log: (\S+\.log).*', '$1'
}

foreach ($step in $run) {
    switch ($step) {
        'export' {
            Invoke-Step 'export' {
                $character = (Get-Content (Resolve-RootPath $spec.export_profile) -Raw -Encoding UTF8 | ConvertFrom-Json).character
                $exportArgs = @('--profile', $spec.export_profile)
                if ($spec.export_body) { $exportArgs += @('--body', $spec.export_body) }   # reshaped body version (job.export_body)
                Invoke-Unreal (Join-Path $Parts 'PNExportCharacterReferenceV001.py') $exportArgs 'pipeline_export'
                $script:reference = (Get-ChildItem (Join-Path $Root "Saved\PNCharacterReference\$character") -Directory | Sort-Object Name | Select-Object -Last 1).FullName
                $script:reference
            } ("PNExportCharacterReferenceV001.py --profile $($spec.export_profile)" + $(if ($spec.export_body) { " --body $($spec.export_body)" } else { '' }))
        }
        'garments' {
            if (-not $reference) { Write-Host 'garments needs job.reference or the export step'; exit 2 }
            if (-not $blenderPython) { Write-Host 'Blender bundled python.exe not found (numpy is required; system Python has none)'; exit 2 }
            $gOut = Resolve-RootPath $spec.garments.out
            Invoke-Step 'garments' {
                & $blenderPython.FullName (Join-Path $Parts 'garment\PNGarmentGenerateV001.py') --reference $reference --recipe (Resolve-RootPath $spec.garments.recipe) --out $gOut | Out-Null
                $gOut
            } "PNGarmentGenerateV001.py --reference $reference --recipe $($spec.garments.recipe) --out $($spec.garments.out)"
        }
        'textures' {
            $tOut = Resolve-RootPath $spec.textures.out
            Invoke-Step 'textures' {
                & $blenderPython.FullName (Join-Path $Parts 'garment\pn_fabric_textures.py') --out $tOut | Out-Null
                $tOut
            } "pn_fabric_textures.py --out $($spec.textures.out)"
        }
        'collision' {
            $recipe = Get-Content (Resolve-RootPath $spec.collision_variant) -Raw -Encoding UTF8 | ConvertFrom-Json
            $destFile = Join-Path $Root ('Content/' + ($recipe.dest.Split('.')[0] -replace '^/Game/', '') + '.uasset')
            if (Test-Path $destFile) { Write-Host "[$(Get-Date -Format HH:mm:ss)] collision : $($recipe.dest) exists, kept (a new collision version is a new asset)"; continue }
            Invoke-Step 'collision' { Invoke-Unreal (Join-Path $Parts 'PNClothCollisionVariantV001.py') @('--recipe', $spec.collision_variant) 'pipeline_collision' } "PNClothCollisionVariantV001.py --recipe $($spec.collision_variant)"
        }
        'cloth' {
            $c = $spec.cloth
            $clothArgs = @('--garments', $spec.garments.out, '--folder', $c.folder, '--body', $c.body, '--collision', $c.collision)
            if ($c.collision_overrides) { $clothArgs += @('--collision-overrides', (($c.collision_overrides.PSObject.Properties | ForEach-Object { "$($_.Name)=$($_.Value)" }) -join ';')) }
            if ($spec.textures) { $clothArgs += @('--textures', $spec.textures.out) }
            if ($c.only) { $clothArgs += @('--only', $c.only) }
            Invoke-Step 'cloth' { Invoke-Unreal (Join-Path $Parts 'PNBuildGarmentClothV001.py') $clothArgs 'pipeline_cloth' } "PNBuildGarmentClothV001.py $($clothArgs -join ' ')"
        }
        'variants' {
            foreach ($v in @($spec.variants)) {
                Invoke-Step 'variants' { Invoke-Unreal (Join-Path $Parts 'PNEquipmentVariantV001.py') @('--recipe', $v) 'pipeline_variant' } "PNEquipmentVariantV001.py --recipe $v"
            }
        }
        'profile' {
            Invoke-Step 'profile' { Invoke-Unreal (Join-Path $Parts 'PNBuildCharacterProfileV001.py') @('--profile', $spec.profile) 'pipeline_profile' } "PNBuildCharacterProfileV001.py --profile $($spec.profile)"
        }
        'capture' {
            $runs = @{}
            foreach ($c in @($spec.captures)) {
                $tag = "$($spec.job)_$($c.tag)"
                $capArgs = @{ Plan = $c.plan; Tag = $tag; TimeoutMinutes = 20 }
                if ($c.exec_cmds) { $capArgs.ExecCmds = $c.exec_cmds }
                if ($c.game_args) { $capArgs.GameArgs = @($c.game_args) }
                if ($c.null_rhi) { $capArgs.NullRHI = $true }
                if ($c.no_video) { $capArgs.NoVideo = $true }
                $display = "PNCharacterMotionCaptureV001.ps1 -Plan $($c.plan) -Tag $tag" + $(if ($c.exec_cmds) { " -ExecCmds '$($c.exec_cmds)'" } else { '' }) + $(if ($c.null_rhi) { ' -NullRHI' } else { ' (GPU lock)' })
                Invoke-Step 'capture' {
                    $capture = Join-Path $Anim 'PNCharacterMotionCaptureV001.ps1'
                    if ($c.null_rhi) { & $capture @capArgs | Select-Object -Last 1 | ForEach-Object { Write-Host "    $_" } }
                    else {
                        $peers = @($spec.gpu_peer_locks | ForEach-Object { $_ })
                        & (Join-Path $Wrappers 'PNMageEngineLockV001.ps1') -Owner "pipeline:$($spec.job)" -Purpose "capture $tag" -GpuExclusive -PeerGpuLocks $peers -WaitMinutes 40 -Command {
                            & $capture @capArgs | Select-Object -Last 1 | ForEach-Object { Write-Host "    $_" } }
                    }
                    (Get-ChildItem (Join-Path $Root 'Saved\PNCharacterCapture') -Directory -Filter "$tag-*" | Sort-Object Name | Select-Object -Last 1).FullName
                } $display
                $runs[$c.tag] = $receipt.steps[-1].outputs | Select-Object -Last 1
            }
            foreach ($c in @($spec.captures)) {
                if (-not $c.gate) { continue }
                $gateArgs = @((Join-Path $Anim 'PNCharacterQualityGateV001.py'), '--capture', $runs[$c.tag], '--gate', (Resolve-RootPath $c.gate))
                if ($c.reference) { $gateArgs += @('--reference', $runs[$c.reference]) }
                if ($DryRun) { Write-Host "gate: python $($gateArgs -join ' ')"; continue }
                $null = & python @gateArgs
                $gate = Get-Content (Join-Path $runs[$c.tag] 'gate.json') -Raw -Encoding UTF8 | ConvertFrom-Json
                $failed = @($gate.checks | Where-Object { -not $_.ok } | ForEach-Object { "$($_.check): $($_.detail)" })
                $receipt.gates += [ordered]@{ capture = $c.tag; run = $runs[$c.tag]; passed = [bool]$gate.passed; checks = @($gate.checks).Count; failed = $failed }
                Write-Host ("    gate {0}: {1} ({2} checks, {3} failed)" -f $c.tag, $(if ($gate.passed) { 'PASS' } else { 'FAIL' }), @($gate.checks).Count, $failed.Count)
                $failed | Select-Object -First 8 | ForEach-Object { Write-Host "      - $_" }
            }
        }
    }
}
$receipt.finished = (Get-Date -Format s)
Save-Receipt
Write-Host "Receipt: $Out"
if (@($receipt.gates | Where-Object { -not $_.passed }).Count) { exit 3 }
exit 0
