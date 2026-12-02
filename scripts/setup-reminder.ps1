# Đăng ký / gỡ tác vụ Task Scheduler nhắc học hằng ngày (mọi khóa trong courses.json).
#   Đăng ký:  powershell -ExecutionPolicy Bypass -File scripts\setup-reminder.ps1            (giờ lấy từ learner.json → learner.reminder_time, đặt bằng /hoso)
#             powershell -ExecutionPolicy Bypass -File scripts\setup-reminder.ps1 -Time 22:00
#   Gỡ bỏ:    powershell -ExecutionPolicy Bypass -File scripts\setup-reminder.ps1 -Remove
param(
    [string]$Time,
    [switch]$Remove
)

$ErrorActionPreference = 'Stop'
$taskName = 'CCDVP-Study-Reminder'

if ($Remove) {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    "Đã gỡ tác vụ $taskName."
    return
}

$root = Split-Path -Parent $PSScriptRoot
if (-not $Time) {
    . (Join-Path $PSScriptRoot 'course.ps1')
    $Time = (Get-Registry).learner.reminder_time
}

$script   = Join-Path $PSScriptRoot 'reminder.ps1'
$action   = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""
$trigger  = New-ScheduledTaskTrigger -Daily -At $Time
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings `
    -Description 'Nhắc học các khóa Claude Certified nếu hôm nay chưa /checkin' -Force | Out-Null
"Đã đăng ký $taskName chạy lúc $Time mỗi ngày (chỉ nhắc khi chưa check-in)."
