import mysql.connector
from mysql.connector import errorcode
import os
import sys

# Try to get creds from env or use defaults
USER = os.environ.get('DB_USER', 'root')
PASSWORD = os.environ.get('DB_PASSWORD', '') # No password for local root
HOST = os.environ.get('DB_HOST', 'localhost')
DB_NAME = 'quiz_generator_db'

print(f"Attempting to connect to MySQL as {USER}...")

try:
    cnx = mysql.connector.connect(user=USER, password=PASSWORD, host=HOST)
    cursor = cnx.cursor()
    
    print(f"Connected! Checking for database {DB_NAME}...")
    
    try:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        print(f"Database {DB_NAME} created (or already exists).")
    except mysql.connector.Error as err:
        print(f"Failed creating database: {err}")
        sys.exit(1)
        
    cnx.close()
    print("Database setup complete.")
    
except mysql.connector.Error as err:
    if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
        print("Something is wrong with your user name or password")
    elif err.errno == errorcode.ER_BAD_DB_ERROR:
        print("Database does not exist")
    else:
        print(err)
    sys.exit(1)
