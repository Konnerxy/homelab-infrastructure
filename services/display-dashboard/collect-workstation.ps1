# Collect local Windows hardware telemetry. No credentials or endpoint values are stored.
# Run interactively; do not schedule an unrestricted management SSH key.
param(
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9@.:-]*$')]
    [string]$SshTarget,
    [ValidateRange(0,3600)]
    [int]$IntervalSeconds = 0
)
$ErrorActionPreference = 'Stop'
if ($IntervalSeconds -gt 0 -and $IntervalSeconds -lt 15) {
    throw "Use at least 15 seconds between samples."
}
if ($IntervalSeconds -gt 0 -and -not $SshTarget) {
    throw "An SSH target is required for a repeated send."
}

function Get-WorkstationSample {
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    $os = Get-CimInstance Win32_OperatingSystem
    $gpuData = $null

    try {
        $command = Get-Command nvidia-smi.exe -ErrorAction Stop

        $raw = & $command.Source `
            "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total" `
            "--format=csv,noheader,nounits"

        $gpu = $raw |
            ConvertFrom-Csv -Header Name,Usage,Temp,VramUsed,VramTotal |
            Select-Object -First 1

        $gpuData = @{
            name = $gpu.Name.Trim()
            percent = [int]($gpu.Usage.Trim())
            temperature_c = [int]($gpu.Temp.Trim())
            vram_used_mib = [int]($gpu.VramUsed.Trim())
            vram_total_mib = [int]($gpu.VramTotal.Trim())
        }
    }
    catch {
        Write-Warning "GPU collection failed: $($_.Exception.Message)"
    }

    [ordered]@{
        schema_version = 1
        timestamp = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        cpu = @{ name = $cpu.Name.Trim(); percent = [int]$cpu.LoadPercentage }
        memory = @{
            total_bytes = [long]$os.TotalVisibleMemorySize * 1024
            used_bytes = [long]($os.TotalVisibleMemorySize - $os.FreePhysicalMemory) * 1024
        }
        gpu = $gpuData
        uptime_seconds = [long]((Get-Date) - $os.LastBootUpTime).TotalSeconds
        volumes = @(Get-Volume | Where-Object { $_.DriveLetter -and $_.Size -gt 0 } | ForEach-Object {
            @{
                drive = "$($_.DriveLetter):"
                total_bytes = [long]$_.Size
                free_bytes = [long]$_.SizeRemaining
            }
        })
    }
}

do {
    try {
        $json = Get-WorkstationSample | ConvertTo-Json -Depth 5 -Compress
        if ($SshTarget) {
            $json | & ssh -T -o BatchMode=yes -o ConnectTimeout=5 -o ServerAliveInterval=5 -o ServerAliveCountMax=1 $SshTarget 'python3 ~/homelab/homelab-infrastructure/services/display-dashboard/receive-workstation.py'
            if ($LASTEXITCODE -ne 0) { throw "SSH sample transfer failed." }
        } else {
            Write-Output $json
        }
    } catch {
        if ($IntervalSeconds -eq 0) { throw }
        Write-Warning "Workstation sample unavailable; will retry."
    }
    if ($IntervalSeconds -gt 0) { Start-Sleep -Seconds $IntervalSeconds }
} while ($IntervalSeconds -gt 0)
