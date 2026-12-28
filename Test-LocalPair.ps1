param([switch]$Graphics)
$ErrorActionPreference = 'Stop'
$folder = Join-Path $PSScriptRoot 'Builds/LocalPair'
$game = Join-Path $folder 'Marmot.exe'
if (!(Test-Path -LiteralPath $game)) { throw 'Build with Tools / Marmot / Build Local Pair (Windows) first.' }

function Start-MarmotPeer([string]$role) {
    $log = Join-Path $folder "smoke-$role.log"
    $options = @('-batchmode', "-marmot$role", '-marmotSmoke', '-logFile', "`"$log`"")
    if ($Graphics) {
        $options += @('-screen-fullscreen', '0', '-screen-width', '800', '-screen-height', '500')
    } else {
        $options += '-nographics'
    }
    Start-Process -FilePath $game -WorkingDirectory $folder -WindowStyle Hidden -PassThru -ArgumentList $options
}

$peers = @()
try {
    $peers += Start-MarmotPeer Host
    $peers += Start-MarmotPeer Guest
    foreach ($peer in $peers) {
        if (!$peer.WaitForExit(90000)) { throw 'Timed out waiting for the local pair.' }
    }
    foreach ($role in 'Host','Guest') {
        $log = Join-Path $folder "smoke-$role.log"
        Write-Output "$role ($log)"
        Select-String -LiteralPath $log -Pattern '^Observed |^Smoke passed|Exception:|Error:' | ForEach-Object Line
        if (!(Select-String -LiteralPath $log -SimpleMatch 'Smoke passed=True' -Quiet)) {
            throw "Missing successful movement check for $role"
        }
    }
    if ($peers.ExitCode -ne 0) { throw 'A player returned a non-zero exit code.' }
} finally {
    foreach ($peer in $peers) {
        if (!$peer.HasExited) { $peer.Kill() }
        $peer.Dispose()
    }
}
