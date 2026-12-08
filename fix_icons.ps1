$path = ".\frontend\index.html"
$html = Get-Content $path -Raw

$replacements = @(
    @('<div class="brand-icon">.*?</div>', '<div class="brand-icon"><i data-lucide="brain-circuit"></i></div>'),
    @('<span class="secure-icon">.*?</span>', '<span class="secure-icon"><i data-lucide="shield-check"></i></span>'),
    @('<a href="#dashboard" class="nav-item active">.*?<span>Dashboard', '<a href="#dashboard" class="nav-item active"><i data-lucide="layout-dashboard"></i><span>Dashboard'),
    @('<a href="#documents" class="nav-item">.*?<span>Documents', '<a href="#documents" class="nav-item"><i data-lucide="files"></i><span>Documents'),
    @('<a href="#search" class="nav-item">.*?<span>Knowledge Search', '<a href="#search" class="nav-item"><i data-lucide="search"></i><span>Knowledge Search'),
    @('<a href="#chat" class="nav-item">.*?<span>AI Assistant', '<a href="#chat" class="nav-item"><i data-lucide="messages-square"></i><span>AI Assistant'),
    @('<a href="#agent" class="nav-item">.*?<span>AI Agent', '<a href="#agent" class="nav-item"><i data-lucide="bot"></i><span>AI Agent'),
    @('<div class="welcome-symbol">.*?</div>', '<div class="welcome-symbol"><i data-lucide="sparkles"></i></div>'),
    @('<span class="stat-icon purple">.*?</span>', '<span class="stat-icon purple"><i data-lucide="server"></i></span>'),
    @('<span class="stat-icon blue">.*?</span>', '<span class="stat-icon blue"><i data-lucide="database"></i></span>'),
    @('<span class="stat-icon green">.*?</span>', '<span class="stat-icon green"><i data-lucide="search-check"></i></span>'),
    @('<span class="stat-icon orange">.*?</span>', '<span class="stat-icon orange"><i data-lucide="bot"></i></span>'),
    @('<span class="section-icon">.*?</span>', '<span class="section-icon"><i data-lucide="layers"></i></span>')
)

foreach ($item in $replacements) {
    $html = [regex]::Replace($html, $item[0], $item[1], [System.Text.RegularExpressions.RegexOptions]::Singleline, [TimeSpan]::FromSeconds(2))
}

$html = $html.Replace('<div class="upload-symbol">↑</div>', '<div class="upload-symbol"><i data-lucide="cloud-upload"></i></div>')
$html = $html.Replace('<span>⌕</span>', '<i data-lucide="search"></i>')
$html = $html.Replace('Send ↗', 'Send <i data-lucide="send"></i>')
$html = $html.Replace('Submit Agent Goal ↗', 'Submit Agent Goal <i data-lucide="arrow-up-right"></i>')
$html = $html.Replace('Powered by FastAPI · PostgreSQL · RAG', 'Powered by FastAPI | PostgreSQL | RAG')

$html = $html.Replace('<script src="script.js"></script>', '<script src="https://unpkg.com/lucide@latest"></script>' + "`r`n" + '<script>lucide.createIcons();</script>' + "`r`n" + '<script src="script.js"></script>')

Set-Content $path $html -Encoding UTF8
