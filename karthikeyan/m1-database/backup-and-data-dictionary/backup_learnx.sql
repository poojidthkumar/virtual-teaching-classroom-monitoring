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

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `virtual_ai_teacher` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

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
  `status` enum('DRAFT','PENDING','APPROVED','REJECTED') NOT NULL DEFAULT 'DRAFT',
  `feedback` text,
  `approved_at` timestamp NULL DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`approval_id`),
  UNIQUE KEY `uq_lesson_approval` (`lesson_id`),
  KEY `fk_approval_teacher` (`teacher_id`),
  KEY `idx_approval_status_status` (`status`),
  CONSTRAINT `fk_approval_lesson` FOREIGN KEY (`lesson_id`) REFERENCES `lessons` (`lesson_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_approval_teacher` FOREIGN KEY (`teacher_id`) REFERENCES `users` (`user_id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `approval_status`
--

LOCK TABLES `approval_status` WRITE;
/*!40000 ALTER TABLE `approval_status` DISABLE KEYS */;
INSERT INTO `approval_status` VALUES (1,1,2,'PENDING','Waiting for teacher review',NULL,'2026-12-10 08:49:49','2026-12-10 08:49:49'),(2,2,2,'APPROVED','Lesson approved',NULL,'2026-12-10 08:49:49','2026-12-10 08:49:49');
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
  `course_name` varchar(150) NOT NULL,
  `course_code` varchar(30) NOT NULL,
  `description` text,
  `created_by` int NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`course_id`),
  UNIQUE KEY `course_code` (`course_code`),
  KEY `fk_course_creator` (`created_by`),
  CONSTRAINT `fk_course_creator` FOREIGN KEY (`created_by`) REFERENCES `users` (`user_id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `courses`
--

LOCK TABLES `courses` WRITE;
/*!40000 ALTER TABLE `courses` DISABLE KEYS */;
INSERT INTO `courses` VALUES (1,'Python Programming','NEXUS-PY01','Introduction to Python Programming',2,'2026-12-10 08:48:00'),(2,'Database Management','NEXUS-DB01','Introduction to SQL and MySQL',2,'2026-12-10 08:48:00'),(4,'Python Programming','LX-PY01','Learn Python programming fundamentals',17,'2026-12-22 09:09:15'),(5,'Database Management System','LX-DB01','Learn SQL, MySQL and database concepts',18,'2026-12-22 09:09:15'),(6,'Web Development','LX-WEB01','Learn HTML, CSS, JavaScript and PHP',19,'2026-12-22 09:09:15'),(7,'Cloud Computing','LX-CC01','Introduction to cloud computing',17,'2026-12-22 09:09:15'),(8,'Computer Networks','LX-CN01','Learn networking fundamentals',18,'2026-12-22 09:09:15');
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
  `lesson_title` varchar(200) NOT NULL,
  `lesson_content` longtext,
  `learning_objectives` text,
  `generated_by` int DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`lesson_id`),
  KEY `fk_lesson_topic` (`topic_id`),
  KEY `fk_lesson_creator` (`generated_by`),
  CONSTRAINT `fk_lesson_creator` FOREIGN KEY (`generated_by`) REFERENCES `users` (`user_id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_lesson_topic` FOREIGN KEY (`topic_id`) REFERENCES `topics` (`topic_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `lessons`
--

LOCK TABLES `lessons` WRITE;
/*!40000 ALTER TABLE `lessons` DISABLE KEYS */;
INSERT INTO `lessons` VALUES (1,1,'Introduction to Python','Python is a high-level programming language.','Learn Python fundamentals',2,'2026-12-10 08:49:49','2026-12-10 08:49:49'),(2,2,'Introduction to SQL','SQL is used to manage relational databases.','Learn SQL fundamentals',2,'2026-12-10 08:49:49','2026-12-10 08:49:49'),(3,3,'Introduction to Python','Python is a high-level programming language.','Learn Python fundamentals',17,'2026-12-22 09:11:19','2026-12-22 09:11:19'),(4,4,'Variables in Python','A variable stores a value that the program can change.','Declare and use variables',17,'2026-12-22 09:11:19','2026-12-22 09:11:19'),(5,5,'Introduction to SQL','SQL is used to manage relational databases.','Learn SQL fundamentals',18,'2026-12-22 09:11:20','2026-12-22 09:11:20');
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
  `unit_name` varchar(150) NOT NULL,
  `topic_name` varchar(200) NOT NULL,
  `description` text,
  `learning_objectives` text,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`topic_id`),
  UNIQUE KEY `uq_course_topic` (`course_id`,`topic_name`),
  CONSTRAINT `fk_topic_course` FOREIGN KEY (`course_id`) REFERENCES `courses` (`course_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `topics`
--

LOCK TABLES `topics` WRITE;
/*!40000 ALTER TABLE `topics` DISABLE KEYS */;
INSERT INTO `topics` VALUES (1,1,'Unit 1','Python Introduction','Introduction to Python programming','Understand Python basics and syntax','2026-12-10 08:49:49'),(2,2,'Unit 1','SQL Introduction','Introduction to database management','Understand SQL commands and databases','2026-12-10 08:49:49'),(3,4,'Unit 1','Python Introduction','Introduction to Python programming','Understand Python basics and syntax','2026-12-22 09:11:19'),(4,4,'Unit 1','Python Variables','Variables and data types in Python','Use variables, numbers and strings','2026-12-22 09:11:19'),(5,5,'Unit 1','SQL Introduction','Introduction to database management','Understand SQL commands and databases','2026-12-22 09:11:19');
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
  `full_name` varchar(100) NOT NULL,
  `email` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` enum('ADMIN','TEACHER','STUDENT') NOT NULL DEFAULT 'STUDENT',
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `email` (`email`),
  KEY `idx_users_role` (`role`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'Admin User','admin@nexus.com','sample_hash_1','ADMIN',1,'2026-12-10 08:48:00'),(2,'Teacher One','teacher@nexus.com','sample_hash_2','TEACHER',1,'2026-12-10 08:48:00'),(3,'Student One','student@nexus.com','sample_hash_3','STUDENT',1,'2026-12-10 08:48:00'),(5,'NEXUS Admin','admin1@nexus.com','DEMO_HASH_ADMIN','ADMIN',1,'2026-12-10 08:51:49'),(6,'Arun Kumar','arun@nexus.com','DEMO_HASH_ARUN','TEACHER',1,'2026-12-10 08:51:49'),(7,'Priya Devi','priya@nexus.com','DEMO_HASH_PRIYA','TEACHER',1,'2026-12-10 08:51:49'),(8,'Ramesh Kumar','ramesh@nexus.com','DEMO_HASH_RAMESH','TEACHER',1,'2026-12-10 08:51:49'),(9,'Karthikeyan G','karthikeyan@nexus.com','DEMO_HASH_KARTHI','STUDENT',1,'2026-12-10 08:51:49'),(10,'Rajesh P','rajesh@nexus.com','DEMO_HASH_RAJESH','STUDENT',1,'2026-12-10 08:51:49'),(11,'Nandha Kumar','nandha@nexus.com','DEMO_HASH_NANDHA','STUDENT',1,'2026-12-10 08:51:49'),(12,'Girish Nath','girish@nexus.com','DEMO_HASH_GIRISH','STUDENT',1,'2026-12-10 08:51:49'),(13,'Student Five','student5@nexus.com','DEMO_HASH_STUDENT5','STUDENT',1,'2026-12-10 08:51:49'),(16,'LearnX Admin','admin@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','ADMIN',1,'2026-12-22 09:09:15'),(17,'Arun Kumar','arun@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','TEACHER',1,'2026-12-22 09:09:15'),(18,'Priya Devi','priya@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','TEACHER',1,'2026-12-22 09:09:15'),(19,'Ramesh Kumar','ramesh@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','TEACHER',1,'2026-12-22 09:09:15'),(20,'Karthikeyan G','karthikeyan@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 09:09:15'),(21,'Rajesh P','rajesh@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 09:09:15'),(22,'Nandha Kumar','nandha@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 09:09:15'),(23,'Girish Nath','girish@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 09:09:15'),(24,'Student Five','student5@learnx.com','$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW','STUDENT',1,'2026-12-22 09:09:15');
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

-- Dump completed on 2026-12-22 14:55:25
