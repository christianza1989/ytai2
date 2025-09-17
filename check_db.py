#!/usr/bin/env python3
import sqlite3

# Check database schema
conn = sqlite3.connect('instance/database.db')
cursor = conn.cursor()

print("YouTube Channels table schema:")
cursor.execute('PRAGMA table_info(youtube_channels)')
columns = cursor.fetchall()
for col in columns:
    print(f"  {col[1]} - {col[2]} {'NULL' if col[3] else 'NOT NULL'}")

conn.close()
