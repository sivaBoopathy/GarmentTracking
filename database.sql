-- =========================================================
-- Garment Bundle Operation Tracking System - MySQL Database Schema
-- Database: garment_db
-- =========================================================

CREATE DATABASE IF NOT EXISTS garment_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE garment_db;

-- ---------------------------------------------------------
-- Table Structure for `users`
-- ---------------------------------------------------------
DROP TABLE IF EXISTS `operations`;
DROP TABLE IF EXISTS `bundles`;
DROP TABLE IF EXISTS `daily_reports`;
DROP TABLE IF EXISTS `departments`;
DROP TABLE IF EXISTS `users`;

CREATE TABLE `users` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `username` VARCHAR(50) NOT NULL UNIQUE,
  `password` VARCHAR(255) NOT NULL,
  `department` VARCHAR(50) NOT NULL DEFAULT 'Admin',
  `role` VARCHAR(20) NOT NULL DEFAULT 'Supervisor',
  INDEX idx_username (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------
-- Table Structure for `departments`
-- ---------------------------------------------------------
CREATE TABLE `departments` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `name` VARCHAR(50) NOT NULL UNIQUE,
  `sequence_order` INT NOT NULL,
  `target_time_minutes` INT DEFAULT 60
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------
-- Table Structure for `bundles`
-- ---------------------------------------------------------
CREATE TABLE `bundles` (
  `bundle_id` VARCHAR(50) PRIMARY KEY,
  `style_no` VARCHAR(50) NOT NULL,
  `po_no` VARCHAR(50) NOT NULL,
  `buyer` VARCHAR(100) NOT NULL,
  `color` VARCHAR(50) NOT NULL,
  `size` VARCHAR(20) NOT NULL,
  `quantity` INT NOT NULL,
  `fabric` VARCHAR(100) NOT NULL,
  `created_date` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `supervisor_name` VARCHAR(100) NOT NULL,
  `remarks` TEXT,
  `current_department` VARCHAR(50) DEFAULT 'Cutting',
  `current_status` VARCHAR(20) DEFAULT 'Pending',
  `qr_path` VARCHAR(255),
  INDEX idx_style (`style_no`),
  INDEX idx_po (`po_no`),
  INDEX idx_buyer (`buyer`),
  INDEX idx_status (`current_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------
-- Table Structure for `operations`
-- ---------------------------------------------------------
CREATE TABLE `operations` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `bundle_id` VARCHAR(50) NOT NULL,
  `department` VARCHAR(50) NOT NULL,
  `start_time` DATETIME NOT NULL,
  `end_time` DATETIME DEFAULT NULL,
  `duration` FLOAT DEFAULT 0.0,
  `supervisor` VARCHAR(100) NOT NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'Running',
  `is_delayed` TINYINT(1) DEFAULT 0,
  CONSTRAINT fk_bundle_operations FOREIGN KEY (`bundle_id`) REFERENCES `bundles` (`bundle_id`) ON DELETE CASCADE,
  INDEX idx_bundle_dept (`bundle_id`, `department`),
  INDEX idx_start_time (`start_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------
-- Table Structure for `daily_reports`
-- ---------------------------------------------------------
CREATE TABLE `daily_reports` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `report_date` DATE NOT NULL,
  `department` VARCHAR(50) NOT NULL,
  `total_bundles_processed` INT DEFAULT 0,
  `total_pieces_processed` INT DEFAULT 0,
  `avg_duration_minutes` FLOAT DEFAULT 0.0,
  `delays_count` INT DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =========================================================
-- SEED DATA INSERTIONS
-- =========================================================

-- Insert Departments
INSERT INTO `departments` (`id`, `name`, `sequence_order`, `target_time_minutes`) VALUES
(1, 'Cutting', 1, 45),
(2, 'Sewing', 2, 90),
(3, 'Checking', 3, 30),
(4, 'Finishing', 4, 40),
(5, 'Packing', 5, 25);

-- Insert Default Passwords (pbkdf2:sha256 hash for 'admin123')
-- Default admin & department supervisors
INSERT INTO `users` (`username`, `password`, `department`, `role`) VALUES
('admin', 'scrypt:32768:8:1$y6XmY0vjV0d3x8b9$023d537fbdc9ebbc87483ef30bfae0766e4a2c53a7dd23425cb06473dfbc8e08d6d61f1816bc8d89a74936d6d45e148e2dfa9a3bfaebce0b6bc7cb0595303dfb', 'Admin', 'Admin'),
('cutting_sup', 'scrypt:32768:8:1$y6XmY0vjV0d3x8b9$023d537fbdc9ebbc87483ef30bfae0766e4a2c53a7dd23425cb06473dfbc8e08d6d61f1816bc8d89a74936d6d45e148e2dfa9a3bfaebce0b6bc7cb0595303dfb', 'Cutting', 'Supervisor'),
('sewing_sup', 'scrypt:32768:8:1$y6XmY0vjV0d3x8b9$023d537fbdc9ebbc87483ef30bfae0766e4a2c53a7dd23425cb06473dfbc8e08d6d61f1816bc8d89a74936d6d45e148e2dfa9a3bfaebce0b6bc7cb0595303dfb', 'Sewing', 'Supervisor'),
('checking_sup', 'scrypt:32768:8:1$y6XmY0vjV0d3x8b9$023d537fbdc9ebbc87483ef30bfae0766e4a2c53a7dd23425cb06473dfbc8e08d6d61f1816bc8d89a74936d6d45e148e2dfa9a3bfaebce0b6bc7cb0595303dfb', 'Checking', 'Supervisor'),
('finishing_sup', 'scrypt:32768:8:1$y6XmY0vjV0d3x8b9$023d537fbdc9ebbc87483ef30bfae0766e4a2c53a7dd23425cb06473dfbc8e08d6d61f1816bc8d89a74936d6d45e148e2dfa9a3bfaebce0b6bc7cb0595303dfb', 'Finishing', 'Supervisor'),
('packing_sup', 'scrypt:32768:8:1$y6XmY0vjV0d3x8b9$023d537fbdc9ebbc87483ef30bfae0766e4a2c53a7dd23425cb06473dfbc8e08d6d61f1816bc8d89a74936d6d45e148e2dfa9a3bfaebce0b6bc7cb0595303dfb', 'Packing', 'Supervisor');

-- Seed Sample Garment Bundle
INSERT INTO `bundles` (`bundle_id`, `style_no`, `po_no`, `buyer`, `color`, `size`, `quantity`, `fabric`, `created_date`, `supervisor_name`, `remarks`, `current_department`, `current_status`, `qr_path`) VALUES
('BND-20260728-101', 'STL-DENIM-501', 'PO-98421', 'Levi Strauss & Co', 'Navy Blue', 'L', 50, '100% Cotton Denim 14oz', NOW(), 'cutting_sup', 'Priority export order', 'Sewing', 'Running', '/static/qr_codes/BND-20260728-101.png');

-- Seed Completed Cutting Operation for BND-20260728-101
INSERT INTO `operations` (`bundle_id`, `department`, `start_time`, `end_time`, `duration`, `supervisor`, `status`, `is_delayed`) VALUES
('BND-20260728-101', 'Cutting', NOW() - INTERVAL 2 HOUR, NOW() - INTERVAL 1 HOUR, 60.0, 'cutting_sup', 'Completed', 0),
('BND-20260728-101', 'Sewing', NOW() - INTERVAL 30 MINUTE, NULL, 0.0, 'sewing_sup', 'Running', 0);
