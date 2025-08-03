"""
Database management module for FaceMate application.
This module provides centralized database connection and query management.
"""

import mysql.connector
from mysql.connector import Error
import logging
from contextlib import contextmanager
from typing import Dict, List, Tuple, Any, Optional
from config import Config, DatabaseError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseManager:
    """Centralized database connection and query manager."""
    
    def __init__(self):
        """Initialize the database manager."""
        self.config = Config.DATABASE_CONFIG
        self._connection = None
    
    def get_connection(self):
        """Get a database connection with proper error handling."""
        try:
            if self._connection is None or not self._connection.is_connected():
                self._connection = mysql.connector.connect(**self.config)
                logger.info("Database connection established successfully")
            return self._connection
        except Error as e:
            logger.error(f"Database connection error: {e}")
            raise DatabaseError(f"Failed to connect to database: {e}")
    
    def close_connection(self):
        """Close the database connection."""
        if self._connection and self._connection.is_connected():
            self._connection.close()
            logger.info("Database connection closed")
    
    @contextmanager
    def get_cursor(self, dictionary=False):
        """Context manager for database cursor operations."""
        connection = None
        cursor = None
        try:
            connection = self.get_connection()
            cursor = connection.cursor(dictionary=dictionary)
            yield cursor
            connection.commit()
        except Error as e:
            if connection:
                connection.rollback()
            logger.error(f"Database operation error: {e}")
            raise DatabaseError(f"Database operation failed: {e}")
        finally:
            if cursor:
                cursor.close()
    
    def execute_query(self, query: str, params: Tuple = None, fetch_one: bool = False, 
                     fetch_all: bool = True, dictionary: bool = False) -> Optional[Any]:
        """
        Execute a database query with proper error handling.
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            fetch_one: Whether to fetch only one result
            fetch_all: Whether to fetch all results
            dictionary: Whether to return results as dictionaries
            
        Returns:
            Query results or None
        """
        try:
            with self.get_cursor(dictionary=dictionary) as cursor:
                cursor.execute(query, params or ())
                
                if fetch_one:
                    return cursor.fetchone()
                elif fetch_all:
                    return cursor.fetchall()
                else:
                    return cursor.rowcount
        except Error as e:
            logger.error(f"Query execution error: {e}")
            logger.error(f"Query: {query}")
            logger.error(f"Params: {params}")
            raise DatabaseError(f"Query execution failed: {e}")
    
    def execute_many(self, query: str, params_list: List[Tuple]) -> int:
        """
        Execute a query multiple times with different parameters.
        
        Args:
            query: SQL query string
            params_list: List of parameter tuples
            
        Returns:
            Number of affected rows
        """
        try:
            with self.get_cursor() as cursor:
                cursor.executemany(query, params_list)
                return cursor.rowcount
        except Error as e:
            logger.error(f"Batch execution error: {e}")
            raise DatabaseError(f"Batch execution failed: {e}")
    
    def test_connection(self) -> bool:
        """Test database connection."""
        try:
            connection = self.get_connection()
            return connection.is_connected()
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    # Student-related queries
    def get_all_students(self) -> List[Dict]:
        """Get all students from the database."""
        query = """
        SELECT id, name, roll_no, course, year, division, subdivision 
        FROM student 
        ORDER BY name
        """
        return self.execute_query(query, dictionary=True)
    
    def get_student_by_id(self, student_id: int) -> Optional[Dict]:
        """Get a student by ID."""
        query = "SELECT * FROM student WHERE id = %s"
        return self.execute_query(query, (student_id,), fetch_one=True, dictionary=True)
    
    def get_student_by_roll(self, roll_no: str) -> Optional[Dict]:
        """Get a student by roll number."""
        query = "SELECT * FROM student WHERE roll_no = %s"
        return self.execute_query(query, (roll_no,), fetch_one=True, dictionary=True)
    
    def insert_student(self, name: str, roll_no: str, course: str, year: str, 
                      division: str, subdivision: str) -> int:
        """Insert a new student."""
        query = """
        INSERT INTO student (name, roll_no, course, year, division, subdivision) 
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        params = (name, roll_no, course, year, division, subdivision)
        return self.execute_query(query, params, fetch_all=False)
    
    def update_student(self, student_id: int, name: str, roll_no: str, course: str, 
                      year: str, division: str, subdivision: str) -> int:
        """Update a student record."""
        query = """
        UPDATE student 
        SET name = %s, roll_no = %s, course = %s, year = %s, division = %s, subdivision = %s 
        WHERE id = %s
        """
        params = (name, roll_no, course, year, division, subdivision, student_id)
        return self.execute_query(query, params, fetch_all=False)
    
    def delete_student(self, student_id: int) -> int:
        """Delete a student record."""
        query = "DELETE FROM student WHERE id = %s"
        return self.execute_query(query, (student_id,), fetch_all=False)
    
    # Teacher-related queries
    def get_teacher_by_id(self, teacher_id: int) -> Optional[Dict]:
        """Get a teacher by ID."""
        query = "SELECT * FROM teachers WHERE teacher_id = %s"
        return self.execute_query(query, (teacher_id,), fetch_one=True, dictionary=True)
    
    def verify_teacher_exists(self, teacher_id: int) -> bool:
        """Check if a teacher exists."""
        query = "SELECT 1 FROM teachers WHERE teacher_id = %s"
        result = self.execute_query(query, (teacher_id,), fetch_one=True)
        return result is not None
    
    # Authentication queries
    def authenticate_user(self, username: str, table: str) -> Optional[Dict]:
        """Authenticate a user from the specified table."""
        query = f"SELECT * FROM {table} WHERE username = %s"
        return self.execute_query(query, (username,), fetch_one=True, dictionary=True)
    
    # Division and subdivision queries
    def get_all_divisions(self) -> List[str]:
        """Get all divisions."""
        query = "SELECT DISTINCT division FROM divisions ORDER BY division"
        results = self.execute_query(query)
        return [row[0] for row in results] if results else []
    
    def get_subdivisions_by_division(self, division: str) -> List[str]:
        """Get subdivisions for a specific division."""
        query = "SELECT subdivision FROM divisions WHERE division = %s ORDER BY subdivision"
        results = self.execute_query(query, (division,))
        return [row[0] for row in results] if results else []
    
    # Attendance queries
    def get_attendance_records(self, date_filter: str = None) -> List[Dict]:
        """Get attendance records with optional date filter."""
        base_query = """
        SELECT a.id, s.name, s.roll_no, a.date, a.time, a.status, a.subject
        FROM attendance a
        JOIN student s ON a.student_id = s.id
        """
        
        if date_filter:
            query = base_query + " WHERE DATE(a.date) = %s ORDER BY a.date DESC"
            params = (date_filter,)
        else:
            query = base_query + " ORDER BY a.date DESC LIMIT 100"
            params = None
            
        return self.execute_query(query, params, dictionary=True)
    
    def insert_attendance(self, student_id: int, status: str, subject: str = None) -> int:
        """Insert an attendance record."""
        query = """
        INSERT INTO attendance (student_id, date, time, status, subject) 
        VALUES (%s, CURDATE(), CURTIME(), %s, %s)
        """
        params = (student_id, status, subject)
        return self.execute_query(query, params, fetch_all=False)


# Global database manager instance
db_manager = DatabaseManager()


# Convenience functions for backward compatibility
def get_db_connection():
    """Get database connection (backward compatibility)."""
    return db_manager.get_connection()


def execute_query(query: str, params: Tuple = None, fetch_one: bool = False, 
                 fetch_all: bool = True, dictionary: bool = False):
    """Execute database query (backward compatibility)."""
    return db_manager.execute_query(query, params, fetch_one, fetch_all, dictionary)


def test_database_connection() -> bool:
    """Test database connection."""
    return db_manager.test_connection()
