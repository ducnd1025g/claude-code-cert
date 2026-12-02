# Gửi tin nhắc học (mọi khóa đang active) buổi sáng qua LINE Messaging API (push message).
# Xác thực: biến môi trường LINE_CHANNEL_ACCESS_TOKEN và LINE_USER_ID (GitHub Actions lấy từ secrets),
# hoặc file .line-secret.json ở thư mục gốc khi chạy trên máy (file này không được đưa lên GitHub).
#   -DryRun         : chỉ in nội dung, không gửi
#   -Date yyyy-MM-dd: ngày cần nhắc (mặc định: hôm nay theo giờ Nhật)
param(
    [switch]$DryRun,
    [string]$Date
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$root = Split-Path -Parent $PSScriptRoot

if (-not $Date) {
    $Date = [TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'Tokyo Standard Time').ToString('yyyy-MM-dd')
}
$text = (@(& (Join-Path $PSScriptRoot 'status.ps1') -Line -Date $Date) -join "`n").Trim()
if (-not $text) { 'Không gửi: đã qua ngày thi.'; return }
if ($DryRun) { $text; return }

$token  = $env:LINE_CHANNEL_ACCESS_TOKEN
$userId = $env:LINE_USER_ID
$secretFile = Join-Path $root '.line-secret.json'
if ((-not $token -or -not $userId) -and (Test-Path $secretFile)) {
    $secret = Get-Content -Path $secretFile -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $token)  { $token  = $secret.channel_access_token }
    if (-not $userId) { $userId = $secret.user_id }
}
if (-not $token -or -not $userId -or $token.StartsWith('<') -or $userId.StartsWith('<')) {
    throw 'Thiếu LINE channel access token hoặc user ID (xem HUONG-DAN.md, mục 6.2 LINE).'
}

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$body = @{ to = $userId; messages = @(@{ type = 'text'; text = $text }) } | ConvertTo-Json -Depth 4 -Compress
Invoke-RestMethod -Method Post -Uri 'https://api.line.me/v2/bot/message/push' `
    -Headers @{ Authorization = "Bearer $token" } `
    -ContentType 'application/json; charset=utf-8' `
    -Body ([Text.Encoding]::UTF8.GetBytes($body)) | Out-Null
"Đã gửi LINE ($Date): $($text.Split("`n")[0])"
