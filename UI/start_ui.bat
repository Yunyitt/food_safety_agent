@echo off
chcp 65001 >nul
title 食安小厨 - 高校食堂膳食智能助手
cd /d "D:\yunyi\A-ruan_zhu\UI"
"D:\yunyi\student\Anconda\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --theme.base light --theme.primaryColor "#2E7D32" --theme.backgroundColor "#FAFAFA" --theme.secondaryBackgroundColor "#FFFFFF" --theme.textColor "#1a1a1a"
pause
