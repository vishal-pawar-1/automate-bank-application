-- ==========================================================
-- Banking Management System - Database Schema
-- MySQL 8.0
-- ==========================================================

CREATE DATABASE IF NOT EXISTS banking_system
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE banking_system;

-- ----------------------------------------------------------
-- Table: users  (customers)
-- ----------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    full_name       VARCHAR(150)  NOT NULL,
    email           VARCHAR(150)  NOT NULL UNIQUE,
    mobile          VARCHAR(15)   NOT NULL UNIQUE,
    username        VARCHAR(50)   NOT NULL UNIQUE,
    password_hash   VARCHAR(255)  NOT NULL,
    address         TEXT          NOT NULL,
    dob             DATE          NOT NULL,
    pan_number      VARCHAR(10)   NOT NULL UNIQUE,
    aadhaar_number  VARCHAR(12)   NOT NULL UNIQUE,
    status          ENUM('ACTIVE','BLOCKED') NOT NULL DEFAULT 'ACTIVE',
    last_login      DATETIME NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_users_username (username),
    INDEX idx_users_email (email),
    INDEX idx_users_status (status)
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- Table: accounts
-- ----------------------------------------------------------
CREATE TABLE IF NOT EXISTS accounts (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL UNIQUE,
    account_number  VARCHAR(12) NOT NULL UNIQUE,
    balance         DECIMAL(15,2) NOT NULL DEFAULT 10000.00,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_accounts_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE ON UPDATE CASCADE,

    CONSTRAINT chk_balance_non_negative CHECK (balance >= 0),

    INDEX idx_accounts_number (account_number)
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- Table: admins
-- ----------------------------------------------------------
CREATE TABLE IF NOT EXISTS admins (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    username        VARCHAR(50) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    full_name       VARCHAR(150) NOT NULL DEFAULT 'Administrator',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- Table: transactions
-- ----------------------------------------------------------
CREATE TABLE IF NOT EXISTS transactions (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    transaction_type    ENUM('DEPOSIT','WITHDRAW','TRANSFER') NOT NULL,
    sender_account      VARCHAR(12) NULL,
    receiver_account    VARCHAR(12) NULL,
    amount              DECIMAL(15,2) NOT NULL,
    opening_balance     DECIMAL(15,2) NOT NULL,
    closing_balance     DECIMAL(15,2) NOT NULL,
    description         VARCHAR(255) NULL,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_amount_positive CHECK (amount > 0),

    INDEX idx_txn_sender (sender_account),
    INDEX idx_txn_receiver (receiver_account),
    INDEX idx_txn_created (created_at),
    INDEX idx_txn_type (transaction_type)
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- Table: login_logs
-- ----------------------------------------------------------
CREATE TABLE IF NOT EXISTS login_logs (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_type       ENUM('CUSTOMER','ADMIN') NOT NULL,
    username        VARCHAR(50) NOT NULL,
    user_id         INT NULL,
    status          ENUM('SUCCESS','FAILED') NOT NULL,
    ip_address      VARCHAR(45) NULL,
    login_time      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_login_logs_username (username),
    INDEX idx_login_logs_time (login_time)
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- NOTE: No default admin is seeded here with a hardcoded hash
-- (bcrypt hashes are salted/random, so one can't be safely
-- hardcoded in version control). After the containers are up,
-- run:
--     docker-compose exec web python seed_admin.py
-- to interactively create the first admin account (see README).
-- ----------------------------------------------------------
