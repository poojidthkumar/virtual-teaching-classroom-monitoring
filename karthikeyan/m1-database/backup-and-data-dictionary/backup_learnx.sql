-- MySQL dump 10.13  Distrib 8.0.46, for Win64 (x86_64)
--
-- Host: localhost    Database: virtual_ai_teacher
-- ------------------------------------------------------
-- Server version	8.0.46

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `virtual_ai_teacher`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `virtual_ai_teacher` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

USE `virtual_ai_teacher`;

--
-- Table structure for table `approval_status`
--

DROP TABLE IF EXISTS `approval_status`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `approval_status` (
  `approval_id` int NOT NULL AUTO_INCREMENT,
  `lesson_id` int NOT NULL,
  `teacher_id` int NOT NULL,
  `status` enum('DRAFT','PENDING','APPROVED','REJECTED') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'DRAFT',
  `feedback` text COLLATE utf8mb4_unicode_ci,
  `approved_at` timestamp NULL DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`approval_id`),
  UNIQUE KEY `uq_lesson_approval` (`lesson_id`),
  KEY `fk_approval_teacher` (`teacher_id`),
  CONSTRAINT `fk_approval_lesson` FOREIGN KEY (`lesson_id`) REFERENCES `lessons` (`lesson_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_approval_teacher` FOREIGN KEY (`teacher_id`) REFERENCES `users` (`user_id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `approval_status`
--

LOCK TABLES `approval_status` WRITE;
/*!40000 ALTER TABLE `approval_status` DISABLE KEYS */;
INSERT INTO `approval_status` VALUES (1,1,2,'APPROVED','Lesson approved','2026-12-22 10:15:39','2026-12-22 10:15:39','2026-12-22 10:15:39'),(2,2,2,'PENDING','Waiting for teacher review',NULL,'2026-12-22 10:15:39','2026-12-22 10:15:39'),(3,3,3,'DRAFT','Generated, not yet submitted',NULL,'2026-12-22 10:15:39','2026-12-22 10:15:39');
/*!40000 ALTER TABLE `approval_status` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `courses`
--

DROP TABLE IF EXISTS `courses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `courses` (
  `course_id` int NOT NULL AUTO_INCREMENT,
  `course_name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `course_code` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `created_by` int NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`course_id`),
  UNIQUE KEY `course_code` (`course_code`),
  KEY `fk_course_creator` (`created_by`),
  CONSTRAINT `fk_course_creator` FOREIGN KEY (`created_by`) REFERENCES `users` (`user_id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `courses`
--

LOCK TABLES `courses` WRITE;
/*!40000 ALTER TABLE `courses` DISABLE KEYS */;
INSERT INTO `courses` VALUES (1,'Python Programming','LX-PY01','Learn Python programming fundamentals',2,'2026-12-22 10:15:33'),(2,'Database Management System','LX-DB01','Learn SQL, MySQL and database concepts',3,'2026-12-22 10:15:33'),(3,'Web Development','LX-WEB01','Learn HTML, CSS, JavaScript and PHP',4,'2026-12-22 10:15:33'),(4,'Cloud Computing','LX-CC01','Introduction to cloud computing',2,'2026-12-22 10:15:33'),(5,'Computer Networks','LX-CN01','Learn networking fundamentals',3,'2026-12-22 10:15:33');
/*!40000 ALTER TABLE `courses` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `lessons`
--

DROP TABLE IF EXISTS `lessons`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `lessons` (
  `lesson_id` int NOT NULL AUTO_INCREMENT,
  `topic_id` int NOT NULL,
  `lesson_title` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `lesson_content` longtext COLLATE utf8mb4_unicode_ci,
  `learning_objectives` text COLLATE utf8mb4_unicode_ci,
  `generated_by` int DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`lesson_id`),
  KEY `fk_lesson_topic` (`topic_id`),
  KEY `fk_lesson_creator` (`generated_by`),
  CONSTRAINT `fk_lesson_creator` FOREIGN KEY (`generated_by`) REFERENCES `users` (`user_id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_lesson_topic` FOREIGN KEY (`topic_id`) REFERENCES `topics` (`topic_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `lessons`
--

LOCK TABLES `lessons` WRITE;
/*!40000 ALTER TABLE `lessons` DISABLE KEYS */;
INSERT INTO `lessons` VALUES (1,1,'Introduction to Python','Python is a high-level programming language.','Learn Python fundamentals',2,'2026-12-22 10:15:39','2026-12-22 10:15:39'),(2,2,'Variables in Python','A variable stores a value that the program can change.','Declare and use variables',2,'2026-12-22 10:15:39','2026-12-22 10:15:39'),(3,3,'Introduction to SQL','SQL is used to manage relational databases.','Learn SQL fundamentals',3,'2026-12-22 10:15:39','2026-12-22 10:15:39');
/*!40000 ALTER TABLE `lessons` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `topics`
--

DROP TABLE IF EXISTS `topics`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `topics` (
  `topic_id` int NOT NULL AUTO_INCREMENT,
  `course_id` int NOT NULL,
  `unit_name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `topic_name` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `learning_objectives` text COLLATE utf8mb4_unicode_ci,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`topic_id`),
  UNIQUE KEY `uq_course_topic` (`course_id`,`topic_name`),
  CONSTRAINT `fk_topic_course` FOREIGN KEY (`course_id`) REFERENCES `courses` (`course_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `topics`
--

LOCK TABLES `topics` WRITE;
/*!40000 ALTER TABLE `topics` DISABLE KEYS */;
INSERT INTO `topics` VALUES (1,1,'Unit 1','Python Introduction','Introduction to Python programming','Understand Python basics and syntax','2026-12-22 10:15:39'),(2,1,'Unit 1','Python Variables','Variables and data types in Python','Use variables, numbers and strings','2026-12-22 10:15:39'),(3,2,'Unit 1','SQL Introduction','Introduction to database management','Understand SQL commands and databases','2026-12-22 10:15:39');
/*!40000 ALTER TABLE `topics` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `user_id` int NOT NULL AUTO_INCREMENT,
  `full_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` enum('ADMIN','TEACHER','STUDENT') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'STUDENT',
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'LearnX Admin','admin@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','ADMIN',1,'2026-12-22 10:15:33'),(2,'Arun Kumar','arun@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','TEACHER',1,'2026-12-22 10:15:33'),(3,'Priya Devi','priya@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','TEACHER',1,'2026-12-22 10:15:33'),(4,'Ramesh Kumar','ramesh@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','TEACHER',1,'2026-12-22 10:15:33'),(5,'Karthikeyan G','karthikeyan@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 10:15:33'),(6,'Rajesh P','rajesh@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 10:15:33'),(7,'Nandha Kumar','nandha@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 10:15:33'),(8,'Girish Nath','girish@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 10:15:33'),(9,'Student Five','student5@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 10:15:33');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-23 13:34:52
