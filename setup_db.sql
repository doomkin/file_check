-- Создание схемы и таблицы для проверки файлов

-- Создаём схему
CREATE SCHEMA IF NOT EXISTS LOCAL;

-- Создаём таблицу FILES
CREATE TABLE IF NOT EXISTS LOCAL.FILES (
    RN INTEGER PRIMARY KEY,
    FILENAME TEXT NOT NULL
);

-- Пример заполнения данными (раскомментируйте и измените пути)
/*
INSERT INTO LOCAL.FILES (RN, FILENAME) VALUES
    (1, 'D:\Documents\report.pdf'),
    (2, 'D:\Photos\vacation\IMG_001.jpg'),
    (3, 'D:\Projects\file_check\readme.md'),
    (4, 'D:\Backup\database.sql'),
    (5, 'D:\Config\settings.ini');
*/

-- Просмотр всех записей
-- SELECT * FROM LOCAL.FILES ORDER BY RN;
