@echo off
chcp 936 >nul
title 口腔健康科普问答系统
cd /d D:\毕业设计
echo ==========================================
echo   基于国产 RAG 的口腔健康科普智能问答系统
echo ==========================================
echo 正在启动，约 8 秒后自动打开浏览器...
start "口腔问答服务" /min "D:\Anaconda\envs\rag_dental\python.exe" -m streamlit run app\ui.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
timeout /t 8 >nul
start "" http://127.0.0.1:8501
echo.
echo 电脑访问：http://127.0.0.1:8501
echo 手机访问：同一 Wi-Fi 下扫码（网页左侧“手机扫码使用”），或用 http://电脑IP:8501
echo 本窗口可以关闭，不影响使用。
echo 要停止服务，请关闭任务栏最小化的“口腔问答服务”窗口。
timeout /t 6 >nul
exit