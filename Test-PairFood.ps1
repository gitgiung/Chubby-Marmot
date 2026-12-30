param([switch]$SteamBuild, [switch]$Graphics)
$ErrorActionPreference = 'Stop'
$target = if ($SteamBuild) { 'SteamPair' } else { 'LocalPair' }
$folder = Join-Path $PSScriptRoot "Builds/$target"
$game = Join-Path $folder 'Marmot.exe'
$logs = Join-Path $PSScriptRoot 'Logs'
[void](New-Item -ItemType Directory -Path $logs -Force)

function Start-FoodPeer([string]$role) {
    $log = Join-Path $logs "$target-food-$role.log"
    $options = @('-batchmode','-foodSmoke','-logFile',"`"$log`"")
    if ($role -eq 'Solo') { $options = @('-batchmode','-wheatSmoke','-logFile',"`"$log`"") }
    elseif ($role -eq 'Host') { $options += '-marmotHost' } else { $options += '-marmotGuest' }
    if ($role -eq 'Rejoin') { $options += '-foodRejoin' }
    if (!$Graphics) { $options += '-nographics' }
    else { $options += @('-screen-fullscreen','0','-screen-width','800','-screen-height','500') }
    Start-Process -FilePath $game -WorkingDirectory $folder -WindowStyle Hidden -PassThru -ArgumentList $options
}

function Wait-FoodPeer($process, [string]$role, [string]$expected) {
    if (!$process.WaitForExit(145000)) { throw "Timeout for $role" }
    $log = Join-Path $logs "$target-food-$role.log"
    $lines = Get-Content -LiteralPath $log
    $lines | Select-String '^Wheat passed|^Food (first|consumed|passed|disconnect|timeout|guest)|Exception:|Error:' | ForEach-Object Line
    if ($process.ExitCode -ne 0 -or !($lines -match $expected) -or ($lines -match 'Exception:|^Error:')) {
        throw "Food test failed for $role. See $log"
    }
    return
}

$peers = @()
try {
    if (!$SteamBuild) {
        $solo = Start-FoodPeer Solo
        try { Wait-FoodPeer $solo Solo '^Wheat passed: solo' } finally {
            if (!$solo.HasExited) { $solo.Kill() }
            $solo.Dispose()
        }
    }
    $peers += Start-FoodPeer Host
    $peers += Start-FoodPeer Guest
    Wait-FoodPeer $peers[1] Guest '^Food guest disconnect ready'
    $peers += Start-FoodPeer Rejoin
    Wait-FoodPeer $peers[0] Host '^Food passed=True'
    Wait-FoodPeer $peers[2] Rejoin '^Food passed=True'
    $hostLog = Get-Content "$logs/$target-food-Host.log"
    $guestLog = (Get-Content "$logs/$target-food-Guest.log") + (Get-Content "$logs/$target-food-Rejoin.log")
    foreach ($prefix in 'Food first','Food dropped','Food consumed') {
        $actual = @($hostLog -match "^$prefix")
        $other = @($guestLog -match "^$prefix")
        if ($actual.Count -ne 6 -or $other.Count -ne 6) { throw "Missing records for $prefix" }
        for ($i=0; $i -lt 6; $i++) {
            $expected = $actual[$i] -creplace '=True','=swap' -creplace '=False','=True' -creplace '=swap','=False'
            if ($expected -cne $other[$i]) { throw "Peer mismatch $($actual[$i]) vs $($other[$i])" }
        }
    }
    Write-Output "PASS $target - 6 foods, matching ownership, drops, transfers, meals and reconnect"
} finally {
    foreach ($peer in $peers) {
        if (!$peer.HasExited) { $peer.Kill() }
        $peer.Dispose()
    }
}
