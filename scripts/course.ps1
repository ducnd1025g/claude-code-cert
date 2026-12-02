# Hàm dùng chung để chọn khóa học. Dot-source: . (Join-Path $PSScriptRoot 'course.ps1')
#   Get-StudyRoot                 : thư mục gốc dự án
#   Get-Registry                  : courses.json (danh mục) ghép learner.json (cá nhân) → .learner, .courses (có status, ngày)
#   Get-Courses [-All]            : các khóa (mặc định chỉ status = active), sắp theo order
#   Resolve-Course <id|alias>     : một khóa theo id hoặc alias (vd p, f, ccdv-p)
#   Read-CourseCsv <course> <rel> : đọc CSV trong thư mục khóa, vd 'plan\schedule.csv'
#   Test-LearnerProfile           : $true nếu đã có learner.md (hồ sơ người học, tạo bằng /hoso)
# learner.json / learner.md không đưa lên git; thiếu learner.json thì mọi khóa là draft, quỹ phút lấy learner_defaults.

function Get-StudyRoot { Split-Path -Parent $PSScriptRoot }

function Read-JsonFile([string]$path) {
    if (Test-Path $path) { Get-Content -Path $path -Raw -Encoding UTF8 | ConvertFrom-Json } else { $null }
}

function Merge-Props($target, $source) {
    if ($source) { foreach ($p in $source.PSObject.Properties) { $target[$p.Name] = $p.Value } }
}

function Get-Registry {
    $root = Get-StudyRoot
    $cat  = Read-JsonFile (Join-Path $root 'courses.json')
    $st   = Read-JsonFile (Join-Path $root 'learner.json')

    $learner = [ordered]@{
        timezone = 'Asia/Tokyo'; weekday_minutes = 45; weekend_minutes = 90; weekday_cap = 75; weekend_cap = 135
        reminder_time = '21:00'; constraints = @()
    }
    Merge-Props $learner $cat.learner_defaults
    Merge-Props $learner $cat.learner            # courses.json kiểu cũ
    if ($st) { Merge-Props $learner $st.learner }
    $langs = [ordered]@{ lesson = 'vi'; quiz = 'en'; flashcard = 'vi' }
    if ($cat.learner_defaults) { Merge-Props $langs $cat.learner_defaults.languages }
    if ($st -and $st.learner) { Merge-Props $langs $st.learner.languages }
    $learner['languages'] = [pscustomobject]$langs

    $courses = @(foreach ($e in @($cat.courses)) {
        $s = $null
        if ($st -and $st.courses) { $s = $st.courses.($e.id) }
        $h = [ordered]@{}
        Merge-Props $h $e
        Merge-Props $h $s
        if (-not $h['status']) { $h['status'] = 'draft' }
        [pscustomobject]$h
    })
    [pscustomobject]@{ learner = [pscustomobject]$learner; courses = $courses }
}

function Test-LearnerProfile { Test-Path (Join-Path (Get-StudyRoot) 'learner.md') }

function New-CourseObject($entry, $learner) {
    $dir = Join-Path (Get-StudyRoot) $entry.dir
    $cfgPath = Join-Path $dir 'course.json'
    if (-not (Test-Path $cfgPath)) { return $null }
    $cfg = Get-Content -Path $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json
    # Phần cá nhân (learner.json) đè lên course.json
    foreach ($k in 'start_date', 'exam_date', 'exam_date_tentative') {
        if ($entry.PSObject.Properties[$k]) { $cfg | Add-Member -NotePropertyName $k -NotePropertyValue $entry.$k -Force }
    }
    $langs = [ordered]@{}
    Merge-Props $langs $learner.languages
    Merge-Props $langs $entry.languages
    $cfg | Add-Member -NotePropertyName languages -NotePropertyValue ([pscustomobject]$langs) -Force
    [pscustomobject]@{
        Id     = $entry.id
        Dir    = $dir
        RelDir = $entry.dir
        Status = $entry.status
        Order  = [int]$entry.order
        Cfg    = $cfg
        Short  = $cfg.exam_short
    }
}

function Get-Courses([switch]$All) {
    $reg = Get-Registry
    @($reg.courses | Where-Object { $All -or $_.status -eq 'active' } |
        Sort-Object { [int]$_.order } |
        ForEach-Object { New-CourseObject $_ $reg.learner } | Where-Object { $_ })
}

function Resolve-Course([string]$Id) {
    $key = $Id.Trim().ToLower()
    foreach ($c in (Get-Courses -All)) {
        $aliases = @($c.Cfg.aliases | ForEach-Object { "$_".ToLower() })
        if ($c.Id -eq $key -or $aliases -contains $key) { return $c }
    }
    throw "Không tìm thấy khóa '$Id'. Các khóa: " + ((Get-Courses -All | ForEach-Object { $_.Id }) -join ', ')
}

function Read-CourseCsv($course, [string]$rel) {
    $p = Join-Path $course.Dir $rel
    if (Test-Path $p) { @(Import-Csv -Path $p -Encoding UTF8) } else { @() }
}
