# SPDX-License-Identifier: GPL-3.0-or-later
param(
    [Parameter(Mandatory)] [string] $Blender,
    [Parameter(Mandatory)] [string] $Root,
    [Parameter(Mandatory)] [string] $Baseline,
    [Parameter(Mandatory)] [string[]] $Cases
)
$ErrorActionPreference='Stop'
$env:SY_TEST_ROOT=$Root
$env:SY_BASELINE=$Baseline
foreach($case in $Cases) {
    $spec=$case.Split('_')
    $env:SY_SCENE=$spec[0]
    $env:SY_MODE=$spec[1]
    $env:SY_LABEL='matrix_'+$case
    $env:SY_EDITS=if($spec -contains 'edits'){'1'}else{'0'}
    $env:SY_DROP=if($spec -contains 'fix'){'0'}else{'25'}
    $env:SY_TIMEOUT='430'
    $env:SY_SAMPLES='32'
    $env:SY_DURATION='4'
    $processArgs=@('--factory-startup','--disable-autoexec','--no-window-focus','--gpu-backend','opengl','-p','-24000','-24000','1551','843','--python-exit-code','1','--python',('"' + (Join-Path $PSScriptRoot 'viewport.py') + '"'))
    $log=Join-Path $Root ('qa21\'+$env:SY_LABEL)
    Write-Output "Starting $case"
    $proc=Start-Process -FilePath $Blender -WindowStyle Hidden -WorkingDirectory $Root -ArgumentList $processArgs -RedirectStandardOutput ($log+'.log') -RedirectStandardError ($log+'.err') -PassThru
    $proc.WaitForExit()
    if($proc.ExitCode -ne 0) {Get-Content ($log+'.err') -Tail 10; continue}
    if(Test-Path -LiteralPath ($log+'.json')){
        $data=Get-Content -Raw ($log+'.json')|ConvertFrom-Json
        Write-Output "$case $($data.size) $($data.fps) FPS $($data.errors)"
    }
}
