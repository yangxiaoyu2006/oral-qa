# -*- coding: utf-8 -*-
# 本机一键打开：确保问答服务在跑，然后用默认浏览器打开 http://127.0.0.1:8501

$ErrorActionPreference = 'Continue'

$root = 'D:\毕业设计'
$py   = 'D:\Anaconda\envs\rag_dental\python.exe'
$logs = Join-Path $root 'logs'
$home_ = 'http://127.0.0.1:8501'

if (-not (Test-Path $logs)) { New-Item -ItemType Directory -Path $logs -Force | Out-Null }

# 服务没起来就先拉起来（后台隐藏窗口）
if (-not (Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue)) {
    Start-Process -FilePath $py -ArgumentList '-m', 'streamlit', 'run', 'app/ui.py' `
        -WorkingDirectory $root `
        -RedirectStandardOutput (Join-Path $logs 'streamlit.out.log') `
        -RedirectStandardError  (Join-Path $logs 'streamlit.err.log') `
        -WindowStyle Hidden
    for ($i = 0; $i -lt 40; $i++) {
        Start-Sleep -Milliseconds 800
        if (Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue) { break }
    }
}

if (-not (Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue)) {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show(
        "服务没能启动，请查看 D:\毕业设计\logs\streamlit.err.log",
        '口腔问答系统', 'OK', 'Warning') | Out-Null
    exit 1
}

Start-Process $home_