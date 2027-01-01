"""
Программа для проверки наличия файлов на диске по данным из PostgreSQL.
Подключается к БД, считывает список файлов и проверяет их существование.
"""

import os
import sys
import logging
from datetime import datetime
from typing import List, Dict, Tuple

import psycopg2
from psycopg2 import sql, OperationalError

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class FileChecker:
    """Проверка наличия файлов на диске по данным из PostgreSQL."""

    def __init__(
        self,
        host: str = 'localhost',
        port: int = 5432,
        database: str = 'postgres',
        user: str = 'postgres',
        password: str = '12345678',
        schema: str = 'LOCAL',
        table: str = 'FILES',
        columns: List[str] = None
    ):
        """
        Инициализация проверщика.
        
        Args:
            host: адрес сервера БД
            port: порт
            database: имя базы данных
            user: пользователь
            password: пароль
            schema: имя схемы
            table: имя таблицы
            columns: список столбцов для чтения (по умолчанию ['RN', 'FILENAME'])
        """
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.schema = schema
        self.table = table
        self.columns = columns or ['RN', 'FILENAME']
        
        self.conn = None
        self.results: List[Dict] = []

    def connect(self) -> bool:
        """Подключение к PostgreSQL."""
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            logger.info(f"Подключено к {self.host}:{self.port}/{self.database}")
            return True
        except OperationalError as e:
            logger.error(f"Ошибка подключения: {e}")
            return False

    def close(self):
        """Закрытие подключения."""
        if self.conn:
            self.conn.close()
            logger.info("Подключение закрыто")

    def read_files_from_db(self) -> List[Dict]:
        """
        Чтение списка файлов из базы данных.
        
        Returns:
            Список словарей с полями из таблицы
        """
        if not self.conn:
            logger.error("Нет подключения к БД")
            return []

        # Формируем запрос для чтения данных
        columns_str = ', '.join(self.columns)
        query = sql.SQL("SELECT {} FROM {}.{}").format(
            sql.SQL(', '.join(sql.Identifier(col) for col in self.columns)),
            sql.Identifier(self.schema),
            sql.Identifier(self.table)
        )

        try:
            with self.conn.cursor() as cur:
                cur.execute(query)
                rows = cur.fetchall()
                
                # Получаем имена столбцов
                col_names = [desc[0] for desc in cur.description]
                
                # Преобразуем в список словарей
                results = []
                for row in rows:
                    record = dict(zip(col_names, row))
                    results.append(record)
                
                logger.info(f"Прочитано {len(results)} записей из {self.schema}.{self.table}")
                return results
                
        except Exception as e:
            logger.error(f"Ошибка чтения из БД: {e}")
            return []

    def check_file_exists(self, file_path: str) -> Tuple[bool, str]:
        """
        Проверка существования файла на диске.
        
        Args:
            file_path: полный путь к файлу
            
        Returns:
            Кортеж (существует, статус)
        """
        if not file_path:
            return False, "Путь пустой"
        
        # Убираем лишние пробелы и символы
        file_path = file_path.strip()
        
        if not os.path.exists(file_path):
            return False, "Файл не найден"
        
        if os.path.isfile(file_path):
            size = os.path.getsize(file_path)
            return True, f"Найден ({size} байт)"
        elif os.path.isdir(file_path):
            return True, "Найден (каталог)"
        else:
            return False, "Объект существует, но это не файл/каталог"

    def check_all_files(self, verbose: bool = True) -> Dict:
        """
        Проверка всех файлов из БД.
        
        Args:
            verbose: выводить подробный вывод
            
        Returns:
            Словарь со статистикой
        """
        if not self.conn:
            if not self.connect():
                return {}

        files = self.read_files_from_db()
        if not files:
            logger.warning("Нет файлов для проверки")
            return {}

        # Разделяем на найденные и не найденные
        found = []
        not_found = []
        errors = []

        for record in files:
            rn = record.get('RN', '')
            filename = record.get('FILENAME', '')
            
            try:
                exists, status = self.check_file_exists(filename)
                
                result = {
                    'RN': rn,
                    'FILENAME': filename,
                    'exists': exists,
                    'status': status
                }
                self.results.append(result)

                if exists:
                    found.append(result)
                    if verbose:
                        logger.info(f"[✓] RN={rn}: {filename} - {status}")
                else:
                    not_found.append(result)
                    if verbose:
                        logger.warning(f"[✗] RN={rn}: {filename} - {status}")
                    
            except Exception as e:
                errors.append({
                    'RN': rn,
                    'FILENAME': filename,
                    'error': str(e)
                })
                logger.error(f"[!] RN={rn}: {filename} - Ошибка: {e}")

        # Статистика
        total = len(files)
        stats = {
            'total': total,
            'found': len(found),
            'not_found': len(not_found),
            'errors': len(errors),
            'found_files': found,
            'missing_files': not_found,
            'errors': errors
        }

        # Итоговый отчёт
        logger.info("=" * 80)
        logger.info("ИТОГОВЫЙ ОТЧЁТ")
        logger.info("=" * 80)
        logger.info(f"Всего файлов: {total}")
        logger.info(f"Найдено:       {len(found)}")
        logger.info(f"Не найдено:    {len(not_found)}")
        logger.info(f"Ошибки:        {len(errors)}")
        logger.info("=" * 80)

        return stats

    def save_report(self, filename: str = None):
        """
        Сохранение отчёта в файл.
        
        Args:
            filename: имя файла (по умолчанию auto-generated)
        """
        if not self.results:
            logger.warning("Нет результатов для сохранения")
            return

        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"file_check_report_{timestamp}.txt"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("ОТЧЁТ ПРОВЕРКИ ФАЙЛОВ\n")
                f.write(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 80 + "\n\n")
                
                # Найденные файлы
                f.write("НАЙДЕННЫЕ ФАЙЛЫ:\n")
                f.write("-" * 80 + "\n")
                for result in self.results:
                    if result['exists']:
                        f.write(f"  RN={result['RN']:>5} | {result['status']}\n")
                        f.write(f"         {result['FILENAME']}\n\n")
                
                # Не найденные файлы
                f.write("\nНЕ НАЙДЕННЫЕ ФАЙЛЫ:\n")
                f.write("-" * 80 + "\n")
                for result in self.results:
                    if not result['exists']:
                        f.write(f"  RN={result['RN']:>5} | {result['status']}\n")
                        f.write(f"         {result['FILENAME']}\n\n")
                
                # Статистика
                total = len(self.results)
                found = sum(1 for r in self.results if r['exists'])
                not_found = total - found
                
                f.write("\n" + "=" * 80 + "\n")
                f.write(f"Всего: {total} | Найдено: {found} | Не найдено: {not_found}\n")
                f.write("=" * 80 + "\n")

            logger.info(f"Отчёт сохранён: {filename}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения отчёта: {e}")


def main():
    """Точка входа."""
    # Настройки подключения к PostgreSQL
    config = {
        'host': 'localhost',
        'port': 5432,
        'database': 'postgres',
        'user': 'postgres',
        'password': '12345678',
        'schema': 'LOCAL',
        'table': 'FILES',
        'columns': ['RN', 'FILENAME']
    }

    logger.info("Запуск проверки файлов...")
    
    checker = FileChecker(**config)
    
    try:
        # Подключение
        if not checker.connect():
            sys.exit(1)
        
        # Проверка всех файлов
        stats = checker.check_all_files(verbose=True)
        
        if stats:
            # Сохранение отчёта
            checker.save_report()
            
            # Возврат кода ошибки если есть пропущенные файлы
            if stats['not_found'] > 0:
                sys.exit(2)  # Есть пропущенные файлы
            elif stats['errors'] > 0:
                sys.exit(3)  # Были ошибки
                
    except KeyboardInterrupt:
        logger.info("\nПрервано пользователем")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {e}")
        sys.exit(1)
    finally:
        checker.close()


if __name__ == '__main__':
    main()
