# dat_key.ps1 - Paste an API key from the clipboard into .env without showing it, then clear the clipboard.
# Run via dat_key.bat (double-click).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$envFile = Join-Path $root ".env"
if (-not (Test-Path $envFile)) { Copy-Item (Join-Path $root ".env.example") $envFile }

Write-Host ""
Write-Host "Which key is on the clipboard?"
Write-Host "  1 = Claude (Anthropic)  sk-ant-api..."
Write-Host "  2 = OpenAI              sk-..."
$choice = Read-Host "Choose 1-2"
switch ($choice) {
  "1" { $keyName = "ANTHROPIC_API_KEY"; $provider = "anthropic"; $pattern = '^sk-ant-[A-Za-z0-9_\-]{20,}$' }
  "2" { $keyName = "OPENAI_API_KEY";    $provider = "openai";    $pattern = '^sk-[A-Za-z0-9_\-]{20,}$' }
  default { Write-Host "Invalid choice."; exit 1 }
}

$key = Get-Clipboard -Raw
if ($key) { $key = $key.Trim() }
if (-not $key -or $key -notmatch $pattern) {
  Write-Host "Clipboard does not hold a valid key. Paste it here instead (right-click or Ctrl+V, shown as *):"
  $secure = Read-Host "Key" -AsSecureString
  $key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)).Trim()
  if ($key -notmatch $pattern) { Write-Host "Still not a valid key."; exit 1 }
}

$utf8 = New-Object System.Text.UTF8Encoding($false)
$lines = [System.Collections.Generic.List[string]]([System.IO.File]::ReadAllLines($envFile, $utf8))
function Set-Line($name, $value) {
  for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match "^\s*#?\s*$name\s*=") { $lines[$i] = "$name=$value"; return }
  }
  $lines.Add("$name=$value")
}
Set-Line $keyName $key
Set-Line "LLM_PROVIDER" $provider
[System.IO.File]::WriteAllLines($envFile, $lines, $utf8)
Set-Clipboard -Value " "
$masked = $key.Substring(0, 10) + "..." + $key.Substring($key.Length - 4)
Write-Host ""
Write-Host "Saved $keyName = $masked and set LLM_PROVIDER=$provider. Clipboard cleared."
