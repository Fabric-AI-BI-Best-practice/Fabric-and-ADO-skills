#requires -Version 7.2
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$')]
    [string] $WorkspaceId,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string] $AccessToken,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string] $ExpectedRemoteCommit,
    [Parameter(Mandatory)][ValidatePattern('^refs/heads/\S+$')][string] $ExpectedBranch,
    [string] $ExpectedRepository,
    [switch] $Execute,
    [switch] $AllowIncomingOverride,
    [ValidateRange(30, 3600)][int] $TimeoutSeconds = 900,
    [string] $OperationIdPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$base = 'https://api.fabric.microsoft.com/v1'
$git = "workspaces/$WorkspaceId/git"
$deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)

function Get-Header($Response, [string] $Name) {
    $value = $Response.Headers[$Name]
    if ($null -ne $value) { return [string] @($value)[0] }
}

function Wait-Retry($Response) {
    $header = Get-Header $Response 'Retry-After'
    $delay = if ($header -match '^[0-9]+$') { [Math]::Max(1, [int]$header) } else { 15 }
    if ([datetime]::UtcNow.AddSeconds($delay) -ge $deadline) {
        throw 'Fabric wait exceeds the timeout. Inspect the operation before retrying.'
    }
    Start-Sleep -Seconds $delay
}

function Invoke-FabricRequest([string] $Path, [hashtable] $Body) {
    # Only locally constructed paths run with an Authorization header. Never follow redirects.
    do {
        $remaining = [int][Math]::Ceiling(($deadline - [datetime]::UtcNow).TotalSeconds)
        if ($remaining -lt 1) { throw 'Fabric sync timed out. Inspect the operation before retrying.' }
        $request = @{
            Uri = "$base/$Path"
            Method = 'GET'
            Headers = @{ Authorization = "Bearer $AccessToken"; Accept = 'application/json' }
            MaximumRedirection = 0
            SkipHttpErrorCheck = $true
            TimeoutSec = $remaining
        }
        if ($Body) {
            $request.Method = 'POST'
            $request.ContentType = 'application/json'
            $request.Body = $Body | ConvertTo-Json -Depth 8 -Compress
        }
        try { $response = Invoke-WebRequest @request }
        catch { throw 'Fabric request failed. Check the operation and connection before retrying.' }
        if ($response.StatusCode -eq 429 -and -not $Body) {
            Wait-Retry $response
            continue
        }
        if ($response.StatusCode -notin 200, 202) {
            throw "Fabric returned HTTP $($response.StatusCode). Inspect the run before retrying."
        }
        return $response
    } while ($true)
}

function Read-Response($Response) {
    if ($Response.StatusCode -ne 200) { throw 'Expected a completed Fabric response.' }
    try { $value = $Response.Content | ConvertFrom-Json -AsHashtable -NoEnumerate }
    catch { throw 'Fabric returned malformed JSON.' }
    if ($value -isnot [System.Collections.IDictionary]) { throw 'Expected a Fabric result object.' }
    return $value
}

function Get-OperationId($Response) {
    $id = Get-Header $Response 'x-ms-operation-id'
    if (-not $id) {
        $location = Get-Header $Response 'Location'
        if ($location -match '^https://api\.fabric\.microsoft\.com/(?:v1/)?operations/([a-f0-9-]{36})$') {
            $id = $Matches[1]
        }
    }
    if (-not $id -or $id -notmatch '^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$') {
        throw 'Fabric returned 202 without a valid operation ID.'
    }
    return $id
}

function Wait-Operation($Initial, [string] $Id) {
    $response = $Initial
    do {
        Wait-Retry $response
        $response = Invoke-FabricRequest "operations/$Id"
        $state = (Read-Response $response)['status']
        if ($state -eq 'Succeeded') { return }
        if ($state -in 'Failed', 'Cancelled', 'Canceled') { throw "Fabric operation $Id failed or was cancelled." }
        if ($state -notin 'NotStarted', 'Running') { throw "Unknown state for Fabric operation $Id." }
    } while ($true)
}

function Get-GitStatus {
    $response = Invoke-FabricRequest "$git/status"
    if ($response.StatusCode -eq 202) {
        $id = Get-OperationId $response
        Wait-Operation $response $id
        $response = Invoke-FabricRequest "operations/$id/result"
    }
    $status = Read-Response $response
    if ($status['remoteCommitHash'] -isnot [string] -or $status.remoteCommitHash -ne $ExpectedRemoteCommit) {
        throw 'Remote commit mismatch.'
    }
    if ($status['workspaceHead'] -isnot [string] -or $status.workspaceHead -notmatch '^[0-9a-f]{40}$') {
        throw 'Missing or invalid workspace head.'
    }
    if ($status['changes'] -isnot [array]) { throw 'Missing or invalid Git change list.' }
    foreach ($change in $status['changes']) {
        if ($change -isnot [System.Collections.IDictionary] -or $change['conflictType'] -ne 'None') {
            throw 'Conflict or unrecognized change. Reconcile the workspace and branch first.'
        }
        if ($change['workspaceChange']) { throw 'Uncommitted workspace change. Preserve it before sync.' }
        if ($change['remoteChange'] -notin 'Added', 'Modified', 'Deleted') { throw 'Unknown remote change.' }
    }
    return $status
}

if ($Execute -and -not $AllowIncomingOverride) {
    throw 'Execution requires an explicit -AllowIncomingOverride decision.'
}
$connection = Read-Response (Invoke-FabricRequest "$git/connection")
if ($connection['gitConnectionState'] -ne 'ConnectedAndInitialized') { throw 'Git connection is not initialized.' }
$provider = $connection['gitProviderDetails']
if ($provider -isnot [System.Collections.IDictionary] -or $provider['branchName'] -isnot [string] -or
    $provider['branchName'] -cne $ExpectedBranch.Substring('refs/heads/'.Length)) {
    throw 'Connected Git branch mismatch.'
}
if ($ExpectedRepository -and ($provider['repositoryName'] -isnot [string] -or
    $provider['repositoryName'] -cne $ExpectedRepository)) {
    throw 'Connected Git repository mismatch.'
}

$status = Get-GitStatus
$result = [ordered]@{
    workspaceId = $WorkspaceId
    sourceBranch = $ExpectedBranch
    expectedRemoteCommit = $ExpectedRemoteCommit
    remoteCommitHash = $status.remoteCommitHash
    workspaceHead = $status.workspaceHead
    changeCount = $status.changes.Count
    mode = 'planned'
    operationId = $null
    operationStatus = 'planned'
}

if ($Execute -and $PSCmdlet.ShouldProcess("Fabric workspace $WorkspaceId", "Sync $ExpectedRemoteCommit")) {
    if ($status.workspaceHead -eq $ExpectedRemoteCommit -and $status.changes.Count -eq 0) {
        $result.mode = 'unchanged'
    } else {
        $body = @{
            workspaceHead = $status.workspaceHead
            remoteCommitHash = $status.remoteCommitHash
            options = @{ allowOverrideItems = $true }
        }
        $update = Invoke-FabricRequest "$git/updateFromGit" $body
        $result.mode = 'executed'
        if ($update.StatusCode -eq 202) {
            $result.operationId = Get-OperationId $update
            if ($OperationIdPath) { Set-Content -LiteralPath $OperationIdPath -Value $result.operationId -Encoding utf8 }
            Wait-Operation $update $result.operationId
        }
        # Wait for terminal success before asking Git for status again.
        $after = Get-GitStatus
        if ($after.workspaceHead -ne $ExpectedRemoteCommit -or $after.changes.Count) {
            throw 'Post-sync Git state is not clean at the requested commit. Stop promotion.'
        }
        $result.workspaceHead = $after.workspaceHead
    }
    $result.operationStatus = 'succeeded'
}
$result | ConvertTo-Json -Depth 6
