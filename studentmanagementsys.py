import sqlite3
import pandas as pd

def setup_database(conn):
    """Creates the schema and inserts sample data."""
    cursor = conn.cursor()

    # 6. Design relational database schema 
    cursor.executescript("""
        CREATE TABLE Students (
            student_id INTEGER PRIMARY KEY,
            first_name TEXT,
            last_name TEXT,
            email TEXT
        );

        CREATE TABLE Courses (
            course_id INTEGER PRIMARY KEY,
            course_name TEXT,
            credits INTEGER
        );

        CREATE TABLE Enrollments (
            enrollment_id INTEGER PRIMARY KEY,
            student_id INTEGER,
            course_id INTEGER,
            grade_points REAL,
            FOREIGN KEY (student_id) REFERENCES Students(student_id),
            FOREIGN KEY (course_id) REFERENCES Courses(course_id)
        );

        CREATE TABLE Attendance (
            attendance_id INTEGER PRIMARY KEY,
            student_id INTEGER,
            course_id INTEGER,
            class_date DATE,
            status TEXT,
            FOREIGN KEY (student_id) REFERENCES Students(student_id),
            FOREIGN KEY (course_id) REFERENCES Courses(course_id)
        );
    """)

    # Insert Sample Data
    cursor.executescript("""
        INSERT INTO Students VALUES (1, 'Alice', 'Smith', 'alice@email.com'), (2, 'Bob', 'Jones', 'bob@email.com');
        INSERT INTO Courses VALUES (101, 'Python 101', 3), (102, 'Data Engineering', 4);
        INSERT INTO Enrollments VALUES (1, 1, 101, 4.0), (2, 1, 102, 3.5), (3, 2, 101, 1.5);
        INSERT INTO Attendance VALUES 
            (1, 1, 101, '2023-10-01', 'Present'), (2, 1, 101, '2023-10-02', 'Present'),
            (3, 2, 101, '2023-10-01', 'Absent'), (4, 2, 101, '2023-10-02', 'Absent');
    """)
    conn.commit()

def calculate_gpa(conn):
    """7. Calculate the GPA of each student[cite: 46]."""
    query = """
        SELECT 
            s.student_id, 
            s.first_name || ' ' || s.last_name AS student_name, 
            ROUND(SUM(e.grade_points * c.credits) / SUM(c.credits), 2) AS calculated_gpa
        FROM Students s
        JOIN Enrollments e ON s.student_id = e.student_id
        JOIN Courses c ON e.course_id = c.course_id
        GROUP BY s.student_id
    """
    return pd.read_sql_query(query, conn)

def generate_attendance_reports(conn):
    """8. Generate attendance reports[cite: 47]."""
    student_query = """
        SELECT 
            s.first_name AS student,
            c.course_name, 
            COUNT(a.attendance_id) AS total_classes,
            SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS classes_attended,
            ROUND((SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) * 100.0) / COUNT(a.attendance_id), 2) AS attendance_percentage
        FROM Attendance a
        JOIN Courses c ON a.course_id = c.course_id
        JOIN Students s ON a.student_id = s.student_id
        GROUP BY a.student_id, c.course_id
    """
    return pd.read_sql_query(student_query, conn)

def analyze_course_performance(conn):
    """9. Analyze course performance[cite: 48]."""
    query = """
        SELECT 
            c.course_name, 
            COUNT(e.student_id) AS total_enrolled, 
            ROUND(AVG(e.grade_points), 2) AS average_course_grade
        FROM Courses c
        LEFT JOIN Enrollments e ON c.course_id = e.course_id
        GROUP BY c.course_id
    """
    return pd.read_sql_query(query, conn)

def identify_at_risk_students(conn):
    """10. Identify at-risk students based on grades and attendance[cite: 49]."""
    query = """
        WITH StudentStats AS (
            SELECT 
                s.student_id,
                s.first_name || ' ' || s.last_name AS student_name,
                AVG(e.grade_points) AS avg_grade,
                (SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) * 100.0) / COUNT(a.attendance_id) AS attendance_rate
            FROM Students s
            LEFT JOIN Enrollments e ON s.student_id = e.student_id
            LEFT JOIN Attendance a ON s.student_id = a.student_id
            GROUP BY s.student_id
        )
        SELECT * FROM StudentStats
        WHERE avg_grade < 2.0 OR attendance_rate < 75.0
    """
    return pd.read_sql_query(query, conn)

def main():
    # Use an in-memory SQLite database for easy testing without creating local files
    conn = sqlite3.connect(':memory:')
    
    print("Setting up database and inserting sample data...")
    setup_database(conn)
    
    print("\n--- 7. Student GPAs ---")
    print(calculate_gpa(conn))
    
    print("\n--- 8. Attendance Reports ---")
    print(generate_attendance_reports(conn))
    
    print("\n--- 9. Course Performance ---")
    print(analyze_course_performance(conn))
    
    print("\n--- 10. At-Risk Students ---")
    print(identify_at_risk_students(conn))

    conn.close()

if __name__ == "__main__":
    main()