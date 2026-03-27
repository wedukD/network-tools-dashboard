-- ============================================================
-- Network Tools Dashboard - MySQL Setup Script
-- Run this in MySQL Workbench or: mysql -u root -p < setup.sql
-- ============================================================

-- 1. Create database
CREATE DATABASE IF NOT EXISTS network_tools_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE network_tools_db;

-- 2. Create application user (replace 'YourStrongPassword123!' with your own)
CREATE USER IF NOT EXISTS 'app_user'@'localhost' IDENTIFIED BY 'YourStrongPassword123!';
CREATE USER IF NOT EXISTS 'app_user'@'%'        IDENTIFIED BY 'YourStrongPassword123!';

-- 3. Grant privileges
GRANT ALL PRIVILEGES ON network_tools_db.* TO 'app_user'@'localhost';
GRANT ALL PRIVILEGES ON network_tools_db.* TO 'app_user'@'%';
FLUSH PRIVILEGES;

-- 4. Users table
CREATE TABLE IF NOT EXISTS users (
    id            INT          NOT NULL AUTO_INCREMENT,
    username      VARCHAR(50)  NOT NULL,
    email         VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_username (username),
    UNIQUE KEY uq_email    (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. Calculations history table
CREATE TABLE IF NOT EXISTS user_calculations (
    id          INT          NOT NULL AUTO_INCREMENT,
    user_id     INT          NOT NULL,
    tool_name   VARCHAR(60)  NOT NULL,
    input_json  JSON         NOT NULL,
    result_json JSON         NOT NULL,
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT fk_calc_user FOREIGN KEY (user_id)
        REFERENCES users (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. Sample / test insert (password = "testpass" hashed via bcrypt – replace at runtime)
--    This row is just to verify the schema; the app will create real hashed passwords.
INSERT IGNORE INTO users (username, email, password_hash)
VALUES (
    'testuser',
    'test@example.com',
    '$2b$12$placeholderHashReplaceWithRealBcryptHash000000000000000'
);

-- 7. Verify
SELECT 'Tables created successfully' AS status;
SHOW TABLES;
DESCRIBE users;
DESCRIBE user_calculations;
