@echo off
echo ========================================
echo 系统基本信息检查
echo ========================================
echo.

echo 计算机名：
hostname
echo.

echo 操作系统版本：
ver
echo.

echo 系统详细信息：
systeminfo | findstr /C:"OS 名称" /C:"OS 版本" /C:"系统类型"
echo.

echo ========================================
echo 检查完成
echo ========================================
pause
