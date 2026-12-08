Write-Host "Before continuing, open @traderantibot in Telegram and tap Start (/start)."
$sec = Read-Host "Paste @traderantibot token (hidden)" -AsSecureString
$bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
try {
    $token = ([System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)).Trim()
} finally {
    [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}
if (-not $token) { Write-Error "No token entered."; exit 1 }

$env:TELEGRAM_BOT_TOKEN = $token
[Environment]::SetEnvironmentVariable("TELEGRAM_BOT_TOKEN", $token, "User")

$out = & python3 "$PSScriptRoot\watch_telegram.py" --find-chat-id 2>&1 | Out-String
if ($LASTEXITCODE -ne 0 -or $out -notmatch 'Found chat:\s*(-?\d+)') {
    Write-Host $out
    Write-Error "Could not find your chat ID. Tap Start in @traderantibot and rerun .\trader\setup_telegram.ps1."
    exit 1
}

$chatId = $Matches[1]
$env:TELEGRAM_CHAT_ID = $chatId
[Environment]::SetEnvironmentVariable("TELEGRAM_CHAT_ID", $chatId, "User")
Write-Host "Saved TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID ($chatId) to your User environment."

& python3 "$PSScriptRoot\watch_telegram.py" --test
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Done. Start watching EGX alerts with: python3 trader/watch_telegram.py"
