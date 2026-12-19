# SPDX-License-Identifier: GPL-3.0-or-later
param(
    [Parameter(Mandatory)] [string] $Blender,
    [Parameter(Mandatory)] [string] $Root,
    [Parameter(Mandatory)] [string] $Baseline,
    [Parameter(Mandatory)] [string] $Candidate
)
$ErrorActionPreference='Stop'
$env:SY_TEST_ROOT=$Root
$env:SY_BASELINE=$Baseline
$env:SY_CANDIDATE=$Candidate
foreach($name in @('portrait','glass','fire','fog')) {
    $env:SY_SCENE=$name
    $env:SY_VARIANTS=if($name -in @('glass','fog')){'new base'}else{'base new'}
    $log=Join-Path $Root ('qa21\zip_final_'+$name)
    $procArgs=@('--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',('"' + (Join-Path $PSScriptRoot 'final.py') + '"'))
    $proc=Start-Process -FilePath $Blender -WindowStyle Hidden -WorkingDirectory $Root -ArgumentList $procArgs -RedirectStandardOutput ($log+'.log') -RedirectStandardError ($log+'.err') -PassThru
    $proc.WaitForExit()
    if($proc.ExitCode -ne 0){Get-Content ($log+'.err') -Last 10; throw "Failed $name"}
    Write-Output "Complete $name"
}
