# SPDX-License-Identifier: GPL-3.0-or-later
param([string[]]$Runs, [string]$Test='viewport.py', [int]$Width=1551, [int]$Height=843, [switch]$Startup, [string]$File, [string]$Blender)
$ErrorActionPreference='Stop'
$base=$env:SY_TEST_ROOT
$qa=Join-Path $base 'qa21'
$official='C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
if ($Blender) {$official=$Blender}
foreach($run in $Runs){
    $env:SY_LABEL=$run
    $env:SY_MODE,$env:SY_SCENE,$tail=$run -split '_',3
    if ($env:SY_SCENE -eq 'empty') {$env:SY_SCENE=$null}
    $arguments=@('--disable-autoexec','--no-window-focus','--gpu-backend','opengl','-p','-24000','-24000',[string]$Width,[string]$Height,'--python-exit-code','1','--python',('"' + (Join-Path $PSScriptRoot $Test) + '"'))
    if ($File) {
        $arguments=$arguments[0..10]+@(('"' + $File + '"'))+$arguments[11..12]
    }
    if (!$Startup) {$arguments=@('--factory-startup')+$arguments}
    $p=Start-Process -FilePath $official -WindowStyle Hidden -WorkingDirectory $base -ArgumentList $arguments -RedirectStandardOutput "$qa\$run.log" -RedirectStandardError "$qa\$run.err" -PassThru
    $p.Id | Set-Content "$qa\$run.pid"
    if (!$p.WaitForExit(360000)) {throw "timeout in $run"}
    $p.Refresh()
    Write-Output "$run exit $($p.ExitCode)"
    Get-Content "$qa\$run.log","$qa\$run.err" -Tail 6 | ForEach-Object {$_.Substring(0,[Math]::Min(220,$_.Length))}
    if ($p.ExitCode -ne 0) {throw "$run failed with exit $($p.ExitCode)"}
    if (Select-String -Path "$qa\$run.err","$qa\$run.log" -Pattern '^Traceback \(most recent call last\):' -Quiet) {
        throw "Traceback in $run, see the isolated logs"
    }
    $markers = @{
        'revisit.py'='^PASS_REVISIT_AND_EDIT'
        'interrupt.py'='^INTERRUPT_RESULT .*"pass": true'
        'restart.py'='^PASS_RESTART_F12_STOP_REOPEN_DISABLE'
        'cancel.py'='^PASS_CANCEL_AND_RENDER'
        'verify_preview.py'='^PASS_DISPLAY_CALLBACKS'
    }
    if ($markers.ContainsKey($Test) -and
        !(Select-String -LiteralPath "$qa\$run.log" -Pattern $markers[$Test] -Quiet)) {
        throw "Missing success marker for $run"
    }
    if ($Test -eq 'viewport.py') {
        $result = Get-Content -LiteralPath "$qa\$run.json" -Raw | ConvertFrom-Json
        if ($result.errors.Count -or $result.alive -or $result.count -lt 1) {
            throw "$run did not present frames cleanly"
        }
    }
}
