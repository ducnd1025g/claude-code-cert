# Nhắc học bằng thông báo Windows cho mọi khóa đang active (courses.json). Chạy bởi Task Scheduler (xem setup-reminder.ps1).
# Không làm gì nếu mọi khóa có lịch hôm nay đều đã check-in, trừ khi có -Force.
#   -DryRun: chỉ in nội dung, không hiện thông báo
param(
    [switch]$Force,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'course.ps1')
$today = (Get-Date).ToString('yyyy-MM-dd')

# Còn khóa nào có buổi học hôm nay mà chưa check-in?
$pending = @(Get-Courses | Where-Object {
    $c = $_
    $row = Read-CourseCsv $c 'plan\schedule.csv' | Where-Object { $_.date -eq $today -and $_.type -ne 'rest' -and $_.type -ne 'exam' } | Select-Object -First 1
    $row -and -not (Read-CourseCsv $c 'progress\log.csv' | Where-Object { $_.date -eq $today })
})
if ($pending.Count -eq 0 -and -not $Force) { return }

$lines = @(& (Join-Path $PSScriptRoot 'status.ps1') -Short)
$title = $lines[0]
$body  = (@($lines | Select-Object -Skip 1) + 'Trong Claude Code: /hoc → /quiz → /checkin') -join "`n"

if ($DryRun) { $title; $body; return }

try {
    [void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
    [void][Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime]
    $esc = { param($s) [System.Security.SecurityElement]::Escape($s) }
    $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
    $xml.LoadXml("<toast><visual><binding template='ToastGeneric'><text>$(& $esc $title)</text><text>$(& $esc $body)</text></binding></visual></toast>")
    $appId = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($appId).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
} catch {
    # Dự phòng khi toast không khả dụng: hộp thoại tự đóng sau 120 giây
    [void](New-Object -ComObject WScript.Shell).Popup("$title`n$body", 120, 'Study Reminder', 64)
}
