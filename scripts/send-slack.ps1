# Gửi tin nhắc học (mọi khóa đang active) buổi sáng lên Slack qua Incoming Webhook (cùng nội dung với tin LINE).
# Xác thực: biến môi trường SLACK_WEBHOOK_URL (GitHub Actions lấy từ secrets),
# hoặc file .slack-secret.json ở thư mục gốc khi chạy trên máy (file này không được đưa lên GitHub).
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
$lines = @(& (Join-Path $PSScriptRoot 'status.ps1') -Line -Date $Date)
if (-not ($lines -join '').Trim()) { 'Không gửi: đã qua ngày thi.'; return }

# Slack mrkdwn: phải escape & < >; dòng tiêu đề của mỗi khóa (bắt đầu bằng 【) in đậm
$esc  = { param($s) "$s".Replace('&', '&amp;').Replace('<', '&lt;').Replace('>', '&gt;') }
$text = (@($lines | ForEach-Object { if ("$_".StartsWith('【')) { "*$(& $esc $_)*" } else { & $esc $_ } })) -join "`n"
if ($DryRun) { $text; return }

$url = $env:SLACK_WEBHOOK_URL
$secretFile = Join-Path $root '.slack-secret.json'
if (-not $url -and (Test-Path $secretFile)) {
    $url = (Get-Content -Path $secretFile -Raw -Encoding UTF8 | ConvertFrom-Json).webhook_url
}
if (-not $url -or $url.StartsWith('<')) {
    # Trên GitHub Actions chưa tạo secret → chỉ cảnh báo, không để workflow báo lỗi mỗi ngày
    if ($env:GITHUB_ACTIONS -eq 'true') { '::warning::Chưa có secret SLACK_WEBHOOK_URL — bỏ qua gửi Slack.'; return }
    throw 'Thiếu Slack Webhook URL (xem HUONG-DAN.md, mục 6.3 Slack).'
}
if (-not $url.StartsWith('https://hooks.slack.com/')) { throw 'Webhook URL phải bắt đầu bằng https://hooks.slack.com/' }

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$body = @{ text = $text } | ConvertTo-Json -Compress
Invoke-RestMethod -Method Post -Uri $url `
    -ContentType 'application/json; charset=utf-8' `
    -Body ([Text.Encoding]::UTF8.GetBytes($body)) | Out-Null
"Đã gửi Slack ($Date): $($lines[0])"
