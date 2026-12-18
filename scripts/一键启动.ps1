# -*- coding: utf-8 -*-
# 一键启动：起问答服务 → 起 cpolar 隧道 → 生成可扫码的二维码图片并打开
# 双击桌面快捷方式即可，无需任何操作

$ErrorActionPreference = 'Continue'

$root    = 'D:\毕业设计'
$py      = 'D:\Anaconda\envs\rag_dental\python.exe'
$cpolar  = Join-Path $root 'tools\cpolar_files\cpolar\cpolar.exe'
$logs    = Join-Path $root 'logs'
$logFile = Join-Path $logs 'cpolar.log'
$qrPath  = Join-Path $root 'data\扫码使用.png'
$urlFile = Join-Path $root 'data\访问地址.txt'

function Show-Error($msg) {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show($msg, '口腔问答系统', 'OK', 'Warning') | Out-Null
}

if (-not (Test-Path $logs)) { New-Item -ItemType Directory -Path $logs -Force | Out-Null }

# ---------- 1. 确认问答服务在跑 ----------
$up = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
if (-not $up) {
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
    Show-Error "问答服务没能启动成功，请检查 D:\毕业设计\logs\streamlit.err.log"
    exit 1
}

# ---------- 2. 起隧道 ----------
$public = $null
if (Test-Path $cpolar) {
    Get-Process cpolar -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 500
    Remove-Item $logFile, ($logFile + '.err') -ErrorAction SilentlyContinue
    Start-Process -FilePath $cpolar -ArgumentList 'http', '8501', '-log', 'stdout' `
        -RedirectStandardOutput $logFile -RedirectStandardError ($logFile + '.err') -WindowStyle Hidden

    for ($i = 0; $i -lt 45; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Path $logFile) {
            $txt = Get-Content $logFile -Raw -ErrorAction SilentlyContinue
            if ($txt -match 'PublicUrl":"(https://[^"]+)"') { $public = $Matches[1] }
            elseif ($txt -match 'Tunnel established at (https://[^\s"]+)') { $public = $Matches[1] }
            if ($public) { break }
        }
    }
}

# 隧道没起来就让手机走同一个 Wi-Fi 的局域网地址
if (-not $public) {
    $ip = (Get-NetIPAddress -AddressFamily IPv4 |
        Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and $_.InterfaceAlias -notlike '*Loopback*' } |
        Select-Object -First 1).IPAddress
    if ($ip) { $public = "http://${ip}:8501" }
}

if (-not $public) {
    Show-Error "服务和隧道都没启动成功，请检查网络后重试。"
    exit 1
}

Set-Content -Path $urlFile -Value $public -Encoding UTF8

# ---------- 3. 生成带地址的二维码 ----------
@'
import sys, qrcode
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

url, out = sys.argv[1], sys.argv[2]
qr = qrcode.QRCode(border=3, box_size=11)
qr.add_data(url)
qr.make(fit=True)
img = qr.make_image(fill_color='#0F6B7A', back_color='white').convert('RGB')

font = None
for f in ['C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/msyh.ttc']:
    if Path(f).exists():
        try:
            font = ImageFont.truetype(f, 16); break
        except Exception:
            pass

pad_top, text_h = 18, 34
canvas = Image.new('RGB', (img.width, img.height + pad_top + text_h), 'white')
canvas.paste(img, (0, pad_top))
d = ImageDraw.Draw(canvas)
if font:
    w = d.textlength(url, font=font)
    d.text(((img.width - w) / 2, pad_top + img.height + 6), url, fill='#4a6b75', font=font)
canvas.save(out)
print('ok')
'@ | Set-Content -Path (Join-Path $env:TEMP 'qr_render.py') -Encoding UTF8

& $py (Join-Path $env:TEMP 'qr_render.py') $public $qrPath | Out-Null

# ---------- 4. 生成宣传海报并打开 ----------
$poster = Join-Path $root 'data\扫码海报.png'
$posterScript = Join-Path $root 'scripts\make_poster.py'
if (Test-Path $posterScript) { & $py $posterScript | Out-Null }

$target = if (Test-Path $poster) { $poster } elseif (Test-Path $qrPath) { $qrPath } else { $null }
if ($target) { Start-Process $target } else { Show-Error "二维码生成失败，可手动访问：$public" }