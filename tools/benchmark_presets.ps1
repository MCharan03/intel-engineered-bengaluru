param(
  [string]$OutputDirectory = 'evidence/renaissance/performance',
  [int]$Seconds = 30,
  [int]$ExtendedSeconds = 120
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root 'runtime/python.exe'
$bench = Join-Path $PSScriptRoot 'visible_benchmark.py'
$dest = [IO.Path]::GetFullPath((Join-Path $root $OutputDirectory))
New-Item -ItemType Directory -Force $dest | Out-Null
function Invoke-Sample([int]$preset,[string]$label,[int]$duration,[bool]$extended) {
    $path = Join-Path $dest "$label.json"
    if (Test-Path $path) { throw "Report already exists at $path. Supply a fresh output directory." }
    $params = @('-B',$bench,'--source',$root,'--preset',$preset,'--label',$label,'--out',$path,'--seconds',$duration)
    if ($extended) { $params += '--extended' }
    & $python @params
    if ($LASTEXITCODE -ne 0 -and -not (Test-Path $path)) {
        @{status='failed';label=$label;exit_code=$LASTEXITCODE} | ConvertTo-Json | Set-Content $path
    }
}
# Interleave the preset order so temperature drift does not always favour one preset.
for ($repeat=0; $repeat -lt 3; $repeat++) {
    for ($index=0; $index -lt 3; $index++) {
        $preset = ($index + $repeat) % 3
        Invoke-Sample $preset "final-$preset-$($repeat+1)" $Seconds $false
    }
}
Invoke-Sample 1 'extended-balanced' $ExtendedSeconds $true
