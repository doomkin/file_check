@echo off
chcp 65001 >nul
echo ========================================
echo File Check - Проверка файлов
echo ========================================
echo.

python "%~dp0check_files.py"
set EXIT_CODE=%ERRORLEVEL%

echo.
echo ========================================
if %EXIT_CODE% EQU 0 (
    echo Все файлы найдены
) else if %EXIT_CODE% EQU 2 (
    echo Есть пропущенные файлы
) else if %EXIT_CODE% EQU 3 (
    echo Были ошибки при проверке
) else (
    echo Ошибка: %EXIT_CODE%
)
echo ========================================
echo.
pause
exit /b %EXIT_CODE%
