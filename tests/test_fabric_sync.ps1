#requires -Version 7.2
# Run with pwsh -NoProfile -NonInteractive -File tests/test_fabric_sync.ps1.
# The helper inherits both mocks. No modules, network, Fabric credentials or sleeps.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$helper = Join-Path $PSScriptRoot '../scripts/sync-fabric-from-git.ps1'
$workspace = '00000000-0000-0000-0000-000000000001'
$target = 'a' * 40
$old = 'b' * 40
$op = '00000000-0000-0000-0000-000000000002'
$prefix = "workspaces/$workspace/git"
$connection = @{ gitConnectionState = 'ConnectedAndInitialized'
    gitProviderDetails = @{ branchName = 'test'; repositoryName = 'sample' } }
$incoming = @{ workspaceHead = $old; remoteCommitHash = $target
    changes = @(@{ remoteChange = 'Modified'; conflictType = 'None' }) }
$clean = @{ workspaceHead = $target; remoteCommitHash = $target; changes = @() }
$argsForSync = @{ WorkspaceId = $workspace; AccessToken = 'offline'; ExpectedRemoteCommit = $target
    ExpectedBranch = 'refs/heads/test'; ExpectedRepository = 'sample' }
$accepted = @{ 'x-ms-operation-id' = @($op); 'Retry-After' = @('2') }

function Assert-Case([bool]$Ok, $Message) { if (-not $Ok) { throw $Message } }

function Step($Path, $Data, $Code = 200, $ResponseHeaders = @{}) {
    $fixture.Steps.Enqueue(@{ Path = $Path; StatusCode = $Code; Headers = $ResponseHeaders
        Content = ConvertTo-Json -InputObject $Data -Depth 8 -Compress })
}

function Invoke-WebRequest($Method, $Uri, $Headers, $MaximumRedirection, $SkipHttpErrorCheck,
                           $TimeoutSec, $Body, $ContentType) {
    $next = $fixture.Steps.Dequeue()
    $expected = "https://api.fabric.microsoft.com/v1/$($next.Path)"
    Assert-Case ($Uri -ceq $expected -and $MaximumRedirection -eq 0) "Unexpected request $Uri"
    if ($Method -eq 'POST') {
        $fixture.Posted++
        $sent = $Body | ConvertFrom-Json -AsHashtable
        Assert-Case ($Uri.EndsWith('/git/updateFromGit') -and $sent.workspaceHead -eq $old -and
            $sent.remoteCommitHash -eq $target -and $sent.options.allowOverrideItems -eq $true -and
            -not $sent.ContainsKey('conflictResolution')) 'Unexpected update body'
    } else {
        Assert-Case ($Method -eq 'GET' -and -not $Uri.EndsWith('updateFromGit')) 'Unexpected method'
    }
    return $next
}

function Start-Sleep($Seconds) { $fixture.Delays.Add([int]$Seconds) }

function Test-Case($Label, [scriptblock]$Setup, $Mode = 'execute', $Failure = '', $Posts = 0, $Delays = '') {
    $fixture = @{}
    $fixture.Steps = [Collections.Generic.Queue[object]]::new()
    $fixture.Delays = [Collections.Generic.List[int]]::new()
    $fixture.Posted = 0
    & $Setup
    $failureMessage = ''
    try {
        $options = @{ Execute = $Mode -ne 'planned'; AllowIncomingOverride = $Mode -ne 'noConsent'
            WhatIf = $Mode -eq 'whatif'; Confirm = $false }
        $result = & $helper @argsForSync @options | ConvertFrom-Json
    } catch { $failureMessage = $_.Exception.Message }

    if ($Failure) {
        Assert-Case ($failureMessage -match $Failure) "$Label expected $Failure but received '$failureMessage'"
    } else {
        Assert-Case (-not $failureMessage) "$Label failed with $failureMessage"
        $expectedStatus = if ($Mode -in 'planned', 'whatif') { 'planned' } else { 'succeeded' }
        Assert-Case ($result.operationStatus -eq $expectedStatus) "$Label incorrect operation state"
        if ($expectedStatus -eq 'succeeded') {
            Assert-Case ($result.workspaceHead -eq $target) "$Label incorrect workspace head"
        }
        if ($Mode -eq 'unchanged') { Assert-Case ($result.mode -eq 'unchanged') 'Unnecessary update' }
        Assert-Case (($result | ConvertTo-Json) -notmatch 'offline') 'Token leaked into result'
    }
    Assert-Case ($fixture.Posted -eq $Posts -and $fixture.Steps.Count -eq 0) "$Label wrong request sequence"
    Assert-Case (($fixture.Delays -join ',') -eq $Delays) "$Label wrong retry intervals"
    Write-Output "[PASS] $Label"
}

function Connected { Step "$prefix/connection" $connection }
function Ready { Connected; Step "$prefix/status" $incoming }
Test-Case 'plan only' { Ready } -Mode planned
Test-Case 'WhatIf stays read-only' { Ready } -Mode whatif
Test-Case 'missing consent' {} -Mode noConsent -Failure 'AllowIncomingOverride'
Test-Case 'wrong branch' {
    Step "$prefix/connection" @{gitConnectionState='ConnectedAndInitialized';gitProviderDetails=@{branchName='Test'}}
} -Failure 'branch mismatch'
Test-Case 'wrong repository' {
    Step "$prefix/connection" @{gitConnectionState='ConnectedAndInitialized';gitProviderDetails=@{branchName='test';repositoryName='other'}}
} -Failure 'repository mismatch'
Test-Case 'uninitialized workspace' { Step "$prefix/connection" @{gitConnectionState='Connected'} } -Failure 'initialized'
Test-Case 'stale commit' { Connected; Step "$prefix/status" @{remoteCommitHash=$old} } -Failure 'commit mismatch'
Test-Case 'missing changes' {
    Connected; Step "$prefix/status" @{remoteCommitHash=$target;workspaceHead=$old}
} -Failure 'change list'
Test-Case 'conflicting edit' {
    Connected; Step "$prefix/status" @{remoteCommitHash=$target;workspaceHead=$old;changes=@(@{conflictType='Conflict'})}
} -Failure 'Conflict'
Test-Case 'workspace edit' {
    Connected; Step "$prefix/status" @{remoteCommitHash=$target;workspaceHead=$old
        changes=@(@{workspaceChange='Modified';conflictType='None'})}
} -Failure 'workspace change'
Test-Case 'already synchronized' { Connected; Step "$prefix/status" $clean } -Mode unchanged
Test-Case 'synchronous update and verification' {
    Ready; Step "$prefix/updateFromGit" $null; Step "$prefix/status" $clean
} -Posts 1
Test-Case 'async status reads result before updating' {
    Connected
    Step "$prefix/status" $null 202 $accepted
    Step "operations/$op" @{status='Running'} 200 @{'Retry-After'='4'}
    Step "operations/$op" @{status='Succeeded'}
    Step "operations/$op/result" $incoming
    Step "$prefix/updateFromGit" $null 202 $accepted
    Step "operations/$op" @{status='Succeeded'}
    Step "$prefix/status" $clean
} -Posts 1 -Delays '2,4,2'
Test-Case 'untrusted operation location' {
    Connected; Step "$prefix/status" $null 202 @{Location="https://example.invalid/operations/$op"}
} -Failure 'valid operation ID'
Test-Case 'post-sync drift' {
    Ready; Step "$prefix/updateFromGit" $null; Step "$prefix/status" $incoming
} -Failure 'Post-sync' -Posts 1
Test-Case 'GET throttle observes retry timing' {
    Connected; Step "$prefix/status" $null 429 @{'Retry-After'='3'}; Step "$prefix/status" $clean
} -Mode unchanged -Delays '3'
Test-Case 'POST is never replayed' { Ready; Step "$prefix/updateFromGit" $null 429 } -Failure 'HTTP 429' -Posts 1
Test-Case 'failed operation stops polling' {
    Ready; Step "$prefix/updateFromGit" $null 202 $accepted; Step "operations/$op" @{status='Failed'}
} -Posts 1 -Delays '2' -Failure 'failed or was cancelled'
Test-Case 'timeout stops polling' {
    Connected; Step "$prefix/status" $null 202 @{'x-ms-operation-id'=$op; 'Retry-After'='9999'}
} -Failure 'timeout'
