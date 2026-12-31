$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$out=Join-Path $root 'Saved/Validation/Offline/admin-result.json'
try {
 & (Join-Path $PSScriptRoot 'enforce_offline.ps1')
 @{passed=$true;completed_utc=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json|Set-Content -LiteralPath $out -Encoding UTF8
} catch {
 @{passed=$false;error=$_.Exception.Message}|ConvertTo-Json|Set-Content -LiteralPath $out -Encoding UTF8
 exit 1
}
