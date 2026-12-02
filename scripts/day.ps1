# Danh sách việc học của một ngày trong plan/schedule.csv của từng khóa, kèm trạng thái check-in và điểm của ngày đó.
# Dùng bởi skill /lich. In ra markdown.
#   -Date yyyy-MM-dd: ngày cần xem (mặc định hôm nay)
#   -Course <id>    : chỉ một khóa (id hoặc alias); mặc định mọi khóa đang active có lịch ngày đó
param([string]$Date, [string]$Course)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
. (Join-Path $PSScriptRoot 'course.ps1')

$todayDate = (Get-Date).Date
$day    = if ($Date) { [datetime]::ParseExact($Date, 'yyyy-MM-dd', $null) } else { $todayDate }
$key    = $day.ToString('yyyy-MM-dd')
$offset = ($day - $todayDate).Days
if ($offset -eq 0) { $rel = 'hôm nay' }
elseif ($offset -eq 1) { $rel = 'ngày mai' }
elseif ($offset -eq -1) { $rel = 'hôm qua' }
elseif ($offset -gt 0) { $rel = "$offset ngày nữa" }
else { $rel = "$(-$offset) ngày trước" }

# Tách tasks theo ';' nhưng bỏ qua ';' nằm trong ngoặc, vd "/mock full (60 câu; bấm giờ 105 phút)"
function Split-Tasks([string]$s) {
    $parts = New-Object System.Collections.Generic.List[string]
    $buf   = New-Object System.Text.StringBuilder
    $depth = 0
    foreach ($c in $s.ToCharArray()) {
        if ($c -eq '(') { $depth++ } elseif ($c -eq ')' -and $depth -gt 0) { $depth-- }
        if ($c -eq ';' -and $depth -eq 0) { $parts.Add($buf.ToString().Trim()); [void]$buf.Clear(); continue }
        [void]$buf.Append($c)
    }
    $parts.Add($buf.ToString().Trim())
    @($parts | Where-Object { $_ })
}

# Lệnh trong backtick để dễ copy: phần trước " (" là lệnh, phần sau là ghi chú
function Format-Command([string]$s) {
    $i = $s.IndexOf(' (')
    if ($i -gt 0) { "``$($s.Substring(0, $i))``$($s.Substring($i))" } else { "``$s``" }
}

function Show-CourseDay($c, $row) {
$log    = Read-CourseCsv $c 'progress\log.csv'
$scores = Read-CourseCsv $c 'progress\scores.csv'
$entry = $log | Where-Object { $_.date -eq $key } | Select-Object -First 1
$box   = if ($entry -and $entry.status -eq 'done') { '[x]' } else { '[ ]' }
$isExam = $row.type -eq 'exam'

$out = New-Object System.Collections.Generic.List[string]
$subject = if ($row.section -eq 'ALL') { $row.topic } else { "$($row.topic) ($($row.section))" }
$minutes = if ([int]$row.minutes -gt 0) { " · $($row.minutes) phút" } else { '' }
$out.Add("### [$($c.Short)] $($row.dow) $($day.ToString('dd/MM/yyyy')) ($rel) · Tuần $($row.week) · $($row.type)$minutes")
$out.Add("**$($row.title)** — $subject")
$out.Add('')

# "/hoc X phần N: a; b; c" → mục "/hoc X phần N" với các ý con a, b, c; ý không phải lệnh nằm sau đó cũng là ý con
$sub = $false
foreach ($item in Split-Tasks $row.tasks) {
    $isCmd = $item.StartsWith('/')
    $i = $item.IndexOf(': ')
    if ($isCmd -and $i -gt 0) {
        $out.Add("- $box $(Format-Command ($item.Substring(0, $i)))")
        $out.Add("  - $($item.Substring($i + 2))")
        $sub = $true
    } elseif ($sub -and -not $isCmd -and $i -lt 0) {
        $out.Add("  - $item")
    } else {
        $text = if ($isCmd) { Format-Command $item } else { $item }
        if ($isExam) { $out.Add("- $text") } else { $out.Add("- $box $text") }
        $sub = $false
    }
}
$out.Add('')

if ([int]$row.questions -gt 0) {
    $target = if ($row.target) { " · mục tiêu ≥ $($row.target)%" } else { '' }
    $out.Add("Câu hỏi: $($row.questions)$target")
}
foreach ($s in @($scores | Where-Object { $_.date -eq $key })) {
    $out.Add("Điểm: $($s.id) **$($s.score_pct)%** ($($s.correct)/$($s.total))")
}
if ([int]$row.questions -gt 0 -and $offset -lt 0 -and -not ($scores | Where-Object { $_.date -eq $key })) {
    $out.Add('⚠ Chưa có điểm quiz/mock của ngày này')
}

if (-not $isExam) {
    $checkin = if ($offset -eq 0) { "/checkin $($c.Id)" } else { "/checkin $($c.Id) $key" }
    if ($entry) {
        $line = "✅ Đã check-in: $($entry.status)"
        if ($entry.minutes) { $line += " · $($entry.minutes) phút" }
        if ($entry.confidence) { $line += " · mức hiểu $($entry.confidence)/5" }
        $out.Add($line)
        if ($entry.completed_tasks) { $out.Add("Đã làm: $($entry.completed_tasks -replace ';', ' · ')") }
        if ($entry.notes) { $out.Add("Ghi chú: $($entry.notes)") }
    } elseif ($offset -lt 0) {
        $out.Add("⚠ Chưa check-in → ``$checkin done|partial|skip [số phút]``")
    } elseif ($offset -eq 0) {
        $out.Add("Chưa check-in · học xong: ``$checkin``")
    }
}

($out -join "`n").TrimEnd()
}

$courses = if ($Course) { @(Resolve-Course $Course) } else { Get-Courses }
if ($courses.Count -eq 0) { 'Chưa có khóa học nào đang active. Thêm khóa mới: /khoa them <id>'; return }
$blocks = @()
foreach ($c in $courses) {
    $row = Read-CourseCsv $c 'plan\schedule.csv' | Where-Object { $_.date -eq $key } | Select-Object -First 1
    if ($row) { $blocks += (Show-CourseDay $c $row) }
}
if ($blocks.Count -eq 0) {
    $ranges = ($courses | ForEach-Object { "$($_.Short) $($_.Cfg.start_date) → $($_.Cfg.exam_date)" }) -join ' · '
    "Ngày $key ($rel) không có trong kế hoạch ($ranges)."
    return
}
$blocks -join "`n`n---`n`n"
