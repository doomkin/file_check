"""
Скрипт для автоматического запуска PostgreSQL и проверки файлов.
"""

import subprocess
import sys
import time
import os

PG_BIN = r"C:\Programs\PostgreSQL\19\bin"
PG_DATA = r"C:\Programs\PostgreSQL\19\data"
PG_LOG = r"C:\Programs\PostgreSQL\19\data\pg.log"


def start_postgresql():
    """Запуск PostgreSQL."""
    print("Проверка статуса PostgreSQL...")
    
    # Проверяем, запущен ли сервер
    try:
        result = subprocess.run(
            [os.path.join(PG_BIN, "pg_ctl.exe"), "status", "-D", PG_DATA],
            capture_output=True,
            text=True,
            timeout=10
        )
        if "server is running" in result.stdout:
            print("✓ PostgreSQL уже запущен")
            return True
    except Exception:
        pass
    
    print("Запуск PostgreSQL...")
    try:
        # Инициализация если нужно
        if not os.path.exists(os.path.join(PG_DATA, "PG_VERSION")):
            print("Инициализация базы данных...")
            init_result = subprocess.run(
                [os.path.join(PG_BIN, "initdb.exe"), "-D", PG_DATA, "--encoding=UTF8"],
                capture_output=True,
                text=True,
                timeout=60
            )
            if init_result.returncode != 0:
                print(f"Ошибка инициализации: {init_result.stderr}")
                return False
        
        # Запуск сервера
        start_result = subprocess.run(
            [os.path.join(PG_BIN, "pg_ctl.exe"), "start", "-D", PG_DATA, "-l", PG_LOG],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if start_result.returncode == 0:
            print("✓ PostgreSQL запущен")
            time.sleep(2)  # Ждём инициализации
            return True
        else:
            print(f"Ошибка запуска: {start_result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("Таймаут при запуске PostgreSQL")
        return False
    except Exception as e:
        print(f"Ошибка: {e}")
        return False


def check_files():
    """Запуск проверки файлов."""
    print("\nЗапуск проверки файлов...")
    result = subprocess.run(
        [sys.executable, r"C:\Users\Pavel\IdeaProjects\file_check\check_files.py"],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace'
    )
    print(result.stdout)
    if result.stderr:
        print("Ошибки:", result.stderr)
    return result.returncode


def main():
    """Точка входа."""
    print("=" * 80)
    print("File Check - Автоматический запуск PostgreSQL и проверка файлов")
    print("=" * 80)
    
    # Запуск PostgreSQL
    if not start_postgresql():
        print("\n✗ Не удалось запустить PostgreSQL")
        print("Запустите вручную:")
        print(f'  & "{PG_BIN}\\pg_ctl.exe" start -D "{PG_DATA}"')
        sys.exit(1)
    
    # Проверка файлов
    exit_code = check_files()
    
    print("\n" + "=" * 80)
    if exit_code == 0:
        print("✓ Все файлы найдены")
    elif exit_code == 2:
        print("⚠ Есть пропущенные файлы")
    elif exit_code == 3:
        print("⚠ Были ошибки при проверке")
    else:
        print(f"✗ Ошибка завершения: {exit_code}")
    print("=" * 80)
    
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
