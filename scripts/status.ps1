# Trạng thái tiến độ của các khóa học (courses.json): so plan/schedule.csv với progress/log.csv và progress/scores.csv của từng khóa.
# Dùng bởi hook SessionStart, skill /checkin, reminder.ps1, send-line.ps1, send-slack.ps1.
# Chưa có learner.md (hồ sơ người học) → thêm dòng nhắc onboarding /hoso vào output hook / mặc định.
#   -Course <id>    : chỉ một khóa (id hoặc alias, vd ccdv-p, p, f); mặc định mọi khóa đang active
#   -Short          : 2 dòng, dùng cho thông báo Windows
#   -Hook           : JSON cho hook SessionStart (systemMessage hiện cho người học, additionalContext cho Claude)
#   -Line           : tin nhắn buổi sáng gửi qua LINE / Slack; rỗng nếu mọi khóa đã qua ngày thi
#   -Date yyyy-MM-dd: giả lập ngày khác (để kiểm thử)
param(
    [switch]$Short,
    [switch]$Hook,
    [switch]$Line,
    [string]$Date,
    [string]$Course
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
. (Join-Path $PSScriptRoot 'course.ps1')

$courses   = if ($Course) { @(Resolve-Course $Course) } else { Get-Courses }
$learner   = (Get-Registry).learner
$todayDate = if ($Date) { [datetime]::ParseExact($Date, 'yyyy-MM-dd', $null) } else { (Get-Date).Date }
$today     = $todayDate.ToString('yyyy-MM-dd')
$dowNames  = @('CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7')

function Is-Studied($entry) { $entry -and ($entry.status -eq 'done' -or $entry.status -eq 'partial') }

function Get-CourseStatus($c) {
    $cfg    = $c.Cfg
    $plan   = Read-CourseCsv $c 'plan\schedule.csv'
    $log    = Read-CourseCsv $c 'progress\log.csv'
    $scores = Read-CourseCsv $c 'progress\scores.csv'
    $stats  = Read-CourseCsv $c 'progress\topic-stats.csv'

    $examDate = [datetime]::ParseExact($cfg.exam_date, 'yyyy-MM-dd', $null)
    $start    = [datetime]::ParseExact($cfg.start_date, 'yyyy-MM-dd', $null)

    $logByDate = @{}
    foreach ($r in $log) { $logByDate[$r.date] = $r }

    # Ngày nghỉ theo kế hoạch (type = rest, vd ngày thi PDI): không tính nợ, không làm gãy streak
    $restDays = @{}
    foreach ($r in $plan) { if ($r.type -eq 'rest') { $restDays[$r.date] = $true } }

    # Buổi đến hạn = trước hôm nay, không tính ngày thi và ngày nghỉ
    $due     = @($plan | Where-Object { $_.date -lt $today -and $_.type -ne 'exam' -and $_.type -ne 'rest' })
    $credit  = 0.0
    $backlog = @()
    $partial = @()
    foreach ($row in $due) {
        $entry = $logByDate[$row.date]
        if ($entry -and $entry.status -eq 'done') { $credit += 1 }
        elseif ($entry -and $entry.status -eq 'partial') { $credit += 0.5; $partial += $row }
        else { $backlog += $row }
    }
    $adherence = if ($due.Count -gt 0) { '{0}%' -f [math]::Round(100 * $credit / $due.Count) } else { '—' }

    # Streak: số ngày học liên tiếp của khóa này tính đến hôm nay (hoặc hôm qua nếu hôm nay chưa check-in)
    $streak = 0
    $d = if (Is-Studied $logByDate[$today]) { $todayDate } else { $todayDate.AddDays(-1) }
    while ($d -ge $start) {
        $k = $d.ToString('yyyy-MM-dd')
        if (Is-Studied $logByDate[$k]) { $streak++ }
        elseif (-not $restDays[$k] -and @($plan | Where-Object { $_.date -eq $k }).Count -gt 0) { break }
        $d = $d.AddDays(-1)
    }

    # Số ngày liền không học (tính từ hôm qua, chỉ những ngày khóa này có lịch học)
    $idle = 0
    $d = $todayDate.AddDays(-1)
    while ($d -ge $start) {
        $k = $d.ToString('yyyy-MM-dd')
        if (Is-Studied $logByDate[$k]) { break }
        $row = $plan | Where-Object { $_.date -eq $k } | Select-Object -First 1
        if ($row -and $row.type -ne 'rest' -and $row.type -ne 'exam') { $idle++ }
        $d = $d.AddDays(-1)
    }

    $mockTarget = {
        param([string]$id)
        $r = $null
        if ($id -match '^mock-(\d)') {
            $n = $Matches[1]
            $r = $plan | Where-Object { $_.type -eq 'mock' -and $_.tasks -match "/mock (\S+ )?$n(\D|$)" } | Select-Object -First 1
        } elseif ($id -match '^full-(\d+)') {
            $r = @($plan | Where-Object { $_.tasks -match '/mock (\S+ )?full' })[[int]$Matches[1] - 1]
        }
        if ($r) { $r.target } else { '' }
    }
    $lastMock   = $scores | Where-Object { $_.type -eq 'mock' -or $_.type -eq 'full' } | Select-Object -Last 1
    $mockBehind = $false
    if ($lastMock) {
        $t = & $mockTarget $lastMock.id
        if ($t -and [double]$lastMock.score_pct -lt [double]$t) { $mockBehind = $true }
    }

    if ($backlog.Count -ge 3 -or $idle -ge 3) { $badge = 'CẢNH BÁO'; $level = 'CẢNH BÁO — chậm nghiêm trọng, nên chạy /tiendo replan' }
    elseif ($backlog.Count -ge 1 -or $mockBehind) { $badge = 'CHẬM'; $level = 'CHẬM — cần bù trong tuần này' }
    else { $badge = 'ĐÚNG TIẾN ĐỘ'; $level = $badge }

    [pscustomobject]@{
        Course     = $c
        Short      = $c.Short
        Cfg        = $cfg
        Plan       = $plan
        LogByDate  = $logByDate
        Scores     = $scores
        Stats      = $stats
        ExamDate   = $examDate
        Start      = $start
        DaysLeft   = ($examDate - $todayDate).Days
        Started    = ($todayDate -ge $start)
        Due        = $due
        Credit     = $credit
        Adherence  = $adherence
        Backlog    = $backlog
        Partial    = $partial
        Streak     = $streak
        Idle       = $idle
        Badge      = $badge
        Level      = $level
        TodayRow   = $plan | Where-Object { $_.date -eq $today } | Select-Object -First 1
        TodayEntry = $logByDate[$today]
        NextMock   = $plan | Where-Object { $_.date -ge $today -and ($_.type -eq 'mock' -or $_.tasks -match '/mock (\S+ )?full') } | Select-Object -First 1
    }
}

# Quỹ phút của một ngày theo courses.json (cuối tuần / ngày thường, có ràng buộc riêng như nước rút PDI)
function Get-DailyBudget([datetime]$day) {
    $k = $day.ToString('yyyy-MM-dd')
    foreach ($r in @($learner.constraints)) {
        if ($r -and $k -ge $r.from -and $k -le $r.to) { return [int]$r.max_minutes }
    }
    if ($day.DayOfWeek -eq 'Saturday' -or $day.DayOfWeek -eq 'Sunday') { [int]$learner.weekend_minutes } else { [int]$learner.weekday_minutes }
}

# Trần phút khi replan (cảnh báo chỉ khi vượt trần); ngày có ràng buộc riêng thì trần = ràng buộc
function Get-DailyCap([datetime]$day) {
    $k = $day.ToString('yyyy-MM-dd')
    foreach ($r in @($learner.constraints)) {
        if ($r -and $k -ge $r.from -and $k -le $r.to) { return [int]$r.max_minutes }
    }
    if ($day.DayOfWeek -eq 'Saturday' -or $day.DayOfWeek -eq 'Sunday') { [int]$learner.weekend_cap } else { [int]$learner.weekday_cap }
}

$langs   = $learner.languages
$langTxt = "Ngôn ngữ: bài học $($langs.lesson) · đề $($langs.quiz) · flashcard $($langs.flashcard) (đổi: /hoso ngonngu)"
$noBackup = if ((Test-LearnerProfile) -and -not (Test-Path (Join-Path (Get-StudyRoot) '.data-git'))) {
    '⚠ CHƯA SAO LƯU: chưa kết nối repo dữ liệu private — dữ liệu học chỉ nằm trên máy này. Kết nối ở cổng web (khung ☁ Sao lưu dữ liệu) hoặc: python scripts/data_sync.py init <url-repo-private>'
} else { $null }
$onboard = if (Test-LearnerProfile) { $null } else {
    'CHƯA KHỞI TẠO HỒ SƠ NGƯỜI HỌC (learner.md). Câu trả lời đầu tiên: mời người học khởi tạo hồ sơ — chạy /hoso trong chat, hoặc mở cổng web (python scripts/notes_server.py --url f → trang index.html, khung "Bước 1 · Khởi tạo hồ sơ") — để mô tả bản thân, quỹ thời gian và chọn ngôn ngữ bài học / đề / flashcard.'
}

$all    = @($courses | ForEach-Object { Get-CourseStatus $_ })
if ($all.Count -eq 0) {
    # Chưa có khóa nào active (cài mới, hoặc mọi khóa đã done/paused)
    if ($Line -or $Short) { return }
    $msg = 'Chưa có khóa học nào đang active. Xem các khóa có sẵn: /khoa · khởi động: /khoa batdau <id> · thêm khóa mới: /khoa them <id>'
    if ($onboard) { $msg = "$onboard`n$msg" } else { $msg = "$msg`n$langTxt" }
    if ($noBackup) { $msg = "$msg`n$noBackup" }
    if ($Hook) {
        [ordered]@{ systemMessage = $msg; hookSpecificOutput = [ordered]@{ hookEventName = 'SessionStart'; additionalContext = $msg } } | ConvertTo-Json -Depth 3 -Compress
    } else { $msg }
    return
}
$live   = @($all | Where-Object { $_.DaysLeft -ge 0 })
$worst  = if (@($live | Where-Object { $_.Badge -eq 'CẢNH BÁO' }).Count) { 'CẢNH BÁO' } elseif (@($live | Where-Object { $_.Badge -eq 'CHẬM' }).Count) { 'CHẬM' } else { 'ĐÚNG TIẾN ĐỘ' }
$todayRows    = @($live | Where-Object { $_.TodayRow -and $_.TodayRow.type -ne 'exam' -and $_.TodayRow.type -ne 'rest' })
$todayMinutes = ($todayRows | ForEach-Object { [int]$_.TodayRow.minutes } | Measure-Object -Sum).Sum
if (-not $todayMinutes) { $todayMinutes = 0 }
$budget = Get-DailyBudget $todayDate
$cap    = Get-DailyCap $todayDate
$tag    = ($live | ForEach-Object { $_.Short }) -join ' + '
if (-not $tag) { $tag = ($all | ForEach-Object { $_.Short }) -join ' + ' }

if ($Line) {
    if ($live.Count -eq 0) { return }
    foreach ($s in $live) {
        $r = $s.TodayRow
        if ($r -and $r.type -eq 'exam') {
            "【$($s.Short)】HÔM NAY THI — chúc bạn đậu!"
            $r.tasks
            ''
            continue
        }
        if (-not $s.Started) {
            "【$($s.Short)】bắt đầu $($s.Start.ToString('dd/MM')) · thi $($s.ExamDate.ToString('dd/MM'))"
            ''
            continue
        }
        "【$($s.Short)】còn $($s.DaysLeft) ngày · $($s.Badge)"
        if ($r) {
            "Hôm nay $($r.dow) $($todayDate.ToString('dd/MM')) · $($r.minutes) phút"
            "▶ $($r.title)"
            $tasks = $r.tasks
            if ($tasks.Length -gt 160) { $tasks = $tasks.Substring(0, 157) + '...' }
            $tasks
        }
        $yDate = $todayDate.AddDays(-1).ToString('yyyy-MM-dd')
        $yRow  = $s.Plan | Where-Object { $_.date -eq $yDate -and $_.type -ne 'exam' -and $_.type -ne 'rest' } | Select-Object -First 1
        if ($yRow -and -not $s.LogByDate[$yDate]) { "⚠ Hôm qua ($($yDate.Substring(5))) chưa check-in → /checkin $($s.Course.Id) $yDate" }
        if ($s.Backlog.Count -gt 0) {
            $recentDebt = @($s.Backlog | Select-Object -Last 5 | ForEach-Object { $_.date.Substring(5) }) -join ', '
            $more = if ($s.Backlog.Count -gt 5) { " và $($s.Backlog.Count - 5) buổi trước đó" } else { '' }
            "⚠ Nợ $($s.Backlog.Count) buổi: $recentDebt$more"
        }
        if ($s.Badge -eq 'CẢNH BÁO') { "⚠ Nên chạy /tiendo $($s.Course.Id) replan" }
        $n = $s.Plan | Where-Object { $_.date -gt $today -and ($_.type -eq 'mock' -or $_.tasks -match '/mock (\S+ )?full') } | Select-Object -First 1
        if ($n) { "Mock kế tiếp: $($n.dow) $($n.date.Substring(8,2))/$($n.date.Substring(5,2)) · $($n.title) · ≥ $($n.target)%" }
        if ($r -and $r.type -eq 'rest') { 'Hôm nay nghỉ theo kế hoạch.' }
        ''
    }
    if ($todayRows.Count -gt 0) { "Tổng hôm nay: $todayMinutes phút · Tối nay: /hoc → /quiz → /checkin" }
    return
}

if ($Short) {
    if ($live.Count -eq 0) { "$tag · các kỳ thi đã qua"; 'Cập nhật kết quả thi trong Claude Code.'; return }
    ($live | ForEach-Object { if ($_.Started) { "$($_.Short) còn $($_.DaysLeft) ngày" } else { "$($_.Short) từ $($_.Start.ToString('dd/MM'))" } }) -join ' · ' | ForEach-Object { "$_ · $worst" }
    $parts = @()
    foreach ($s in $todayRows) {
        $p = "$($s.Short): $($s.TodayRow.title) ($($s.TodayRow.minutes)′)"
        if (-not $s.TodayEntry) { $p += ' chưa check-in' }
        if ($s.Backlog.Count -gt 0) { $p += " · nợ $($s.Backlog.Count)" }
        $parts += $p
    }
    if ($parts.Count -eq 0) { 'Hôm nay: không có lịch' } else { 'Hôm nay: ' + ($parts -join ' | ') }
    return
}

function Emit($lines) {
    if (-not $Hook) { return $lines }
    $notice = New-Object System.Collections.Generic.List[string]
    foreach ($s in $all) {
        if ($s.DaysLeft -lt 0) { $notice.Add("$($s.Short) · ngày thi $($s.Cfg.exam_date) đã qua — hãy ghi lại kết quả thi."); continue }
        if (-not $s.Started) { $notice.Add("$($s.Short) · bắt đầu $($s.Cfg.start_date) · thi $($s.Cfg.exam_date)"); continue }
        $notice.Add("$($s.Short) · còn $($s.DaysLeft) ngày · $($s.Badge)")
        if ($s.TodayRow) { $notice.Add("  Hôm nay ($($s.TodayRow.minutes) phút): $($s.TodayRow.title)") }
        if ($s.TodayEntry) { $notice.Add("  Đã check-in: $($s.TodayEntry.status), $($s.TodayEntry.minutes) phút") }
        elseif ($s.TodayRow -and $s.TodayRow.type -ne 'exam' -and $s.TodayRow.type -ne 'rest') { $notice.Add("  Chưa check-in → /checkin $($s.Course.Id)") }
        if ($s.Backlog.Count -gt 0) { $notice.Add("  Nợ $($s.Backlog.Count) buổi: " + (($s.Backlog | ForEach-Object { $_.date.Substring(5) }) -join ', ')) }
        if ($s.Badge -eq 'CẢNH BÁO') { $notice.Add("  Nên chạy /tiendo $($s.Course.Id) replan") }
    }
    if ($todayMinutes -gt $cap) { $notice.Add("⚠ Tổng lịch hôm nay $todayMinutes phút > trần $cap phút") }
    if ($noBackup) { $notice.Add('⚠ Chưa sao lưu dữ liệu học (chưa kết nối repo private)') }
    if ($onboard) { $notice.Add('Chưa có hồ sơ người học → /hoso hoặc cổng web (Bước 1 · Khởi tạo hồ sơ)') }
    [ordered]@{
        systemMessage      = $notice -join "`n"
        hookSpecificOutput = [ordered]@{
            hookEventName     = 'SessionStart'
            additionalContext = $lines -join "`n"
        }
    } | ConvertTo-Json -Depth 3 -Compress
}

$out = New-Object System.Collections.Generic.List[string]
$out.Add("=== STUDY MONITOR · $today ($($dowNames[[int]$todayDate.DayOfWeek])) · $tag ===")
if ($onboard) { $out.Add($onboard) }
$out.Add($langTxt)
if ($noBackup) { $out.Add($noBackup) }
foreach ($s in $all) {
    $c = $s.Course
    $out.Add("--- $($s.Short) · $($s.Cfg.exam_name) · thư mục $($c.RelDir) ---")
    if ($s.DaysLeft -lt 0) { $out.Add("Ngày thi $($s.Cfg.exam_date) đã qua. Hãy ghi lại kết quả thi."); continue }
    if (-not $s.Started) {
        $out.Add("Chưa bắt đầu: kế hoạch từ $($s.Cfg.start_date), thi $($s.Cfg.exam_date) (còn $($s.DaysLeft) ngày).")
        continue
    }
    $r = $s.TodayRow
    $week = if ($r) { " · Tuần $($r.week)" } else { '' }
    $out.Add("Ngày thi: $($s.Cfg.exam_date) · còn $($s.DaysLeft) ngày$week")
    $out.Add("Trạng thái: $($s.Level)")
    $out.Add("Bám kế hoạch: $($s.Credit)/$($s.Due.Count) buổi ($($s.Adherence)) · Streak: $($s.Streak) ngày · Nghỉ liền: $($s.Idle) ngày")
    if ($r) {
        $out.Add("HÔM NAY · $($r.type) · $($r.minutes) phút · $($r.title)")
        $out.Add("  Nhiệm vụ: $($r.tasks)")
        if ($s.TodayEntry) { $out.Add("  → Đã check-in: $($s.TodayEntry.status), $($s.TodayEntry.minutes) phút") }
        elseif ($r.type -eq 'rest') { $out.Add('  → Ngày nghỉ theo kế hoạch, không cần check-in.') }
        elseif ($r.type -ne 'exam') { $out.Add("  → Chưa check-in hôm nay. Học xong chạy /checkin $($c.Id).") }
    } else {
        $out.Add('HÔM NAY: không có lịch cho khóa này.')
    }
    if ($s.Backlog.Count -gt 0) {
        $items = $s.Backlog | ForEach-Object { "$($_.date.Substring(5)) $($_.title)" }
        $out.Add("NỢ BÀI ($($s.Backlog.Count)): " + ($items -join ' | '))
    }
    if ($s.Partial.Count -gt 0) {
        $items = $s.Partial | ForEach-Object { "$($_.date.Substring(5)) $($_.title)" }
        $out.Add("LÀM DỞ ($($s.Partial.Count)): " + ($items -join ' | '))
    }
    if ($s.NextMock) { $out.Add("MOCK KẾ TIẾP: $($s.NextMock.date) ($($s.NextMock.dow)) $($s.NextMock.title) · mục tiêu ≥ $($s.NextMock.target)%") }
    $recent = @($s.Scores | Select-Object -Last 3)
    if ($recent.Count -gt 0) { $out.Add('ĐIỂM GẦN NHẤT: ' + (($recent | ForEach-Object { "$($_.id) $($_.score_pct)%" }) -join ' · ')) }
    $weak = @($s.Stats | Where-Object { [int]$_.attempted -ge 3 } | Sort-Object { [int]$_.accuracy_pct } | Select-Object -First 3)
    if ($weak.Count -gt 0) {
        $out.Add('CHỦ ĐỀ YẾU: ' + (($weak | ForEach-Object { "$($_.topic) $($_.accuracy_pct)% ($($_.correct)/$($_.attempted))" }) -join ' · '))
    }
    if (-not $s.Cfg.exam_format.verified -and $todayDate -gt $s.Start.AddDays(2)) {
        $out.Add("LƯU Ý: chưa xác minh Exam Guide chính thức ($($c.RelDir)/course.json → exam_format.verified = false).")
    }
}
if ($todayRows.Count -gt 0) {
    $warn = if ($todayMinutes -gt $cap) { " ⚠ vượt trần $cap phút, cân nhắc /tiendo replan" } elseif ($todayMinutes -gt $budget) { " (trên quỹ thường lệ, trong trần $cap)" } else { '' }
    $out.Add("=== TỔNG HÔM NAY: $todayMinutes phút / quỹ $budget phút$warn ===")
}

Emit $out
