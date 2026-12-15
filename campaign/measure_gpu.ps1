param([int]$GameProcess,[string]$OutputPath='evidence/gpu.json',[int]$Samples=68)
$values = @()
Get-Counter "\GPU Engine(pid_${GameProcess}_*engtype_3d)\Utilization Percentage" -SampleInterval 1 -MaxSamples $Samples -ErrorAction SilentlyContinue | ForEach-Object {
    $items = $_.CounterSamples | Where-Object Status -in 0,1
    if ($items) { $values += ($items | Measure-Object CookedValue -Maximum).Maximum }
}
if ($values.Count) {
    [ordered]@{counter="Busiest process 3D engine per sample";samples=$values.Count;mean_percent=($values | Measure-Object -Average).Average;max_percent=($values | Measure-Object -Maximum).Maximum} | ConvertTo-Json | Set-Content $OutputPath
}
