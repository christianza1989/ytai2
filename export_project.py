#!/usr/bin/env python3
"""
Project Exporter - Exports all project files to a single text file
for documentation, backup, or analysis purposes.

Usage: python export_project.py [output_file.txt]
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# Files and directories to exclude from export
EXCLUDE_PATTERNS = [
    '__pycache__',
    '.git',
    '.vscode',
    'node_modules',
    'venv/',
    '*.pyc',
    '*.pyo',
    '*.log',
    'logs/',
    'instance/',
    '.env',
    'database.db',
    'export_project.py'  # Don't include this script itself
]

# File extensions to include (empty list means include all)
INCLUDE_EXTENSIONS = []

def should_exclude_path(path):
    """Check if a path should be excluded from export."""
    path_str = str(path)
    path_parts = path.parts

    # Check exclude patterns
    for pattern in EXCLUDE_PATTERNS:
        # Check if pattern is in path string
        if pattern in path_str:
            return True
        # Check if any path component matches the pattern
        if any(pattern.rstrip('/') in part for part in path_parts):
            return True

    # Check file extensions if specified
    if INCLUDE_EXTENSIONS:
        if path.is_file() and path.suffix not in INCLUDE_EXTENSIONS:
            return True

    return False

def get_file_info(file_path):
    """Get file information for header."""
    stat = file_path.stat()
    size = stat.st_size
    modified = datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')

    return f"Size: {size} bytes | Modified: {modified}"

def read_file_content(file_path):
    """Read file content with error handling."""
    try:
        # Try to read as text first
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()
    except Exception as e:
        return f"[Error reading file: {str(e)}]"

def export_project(output_file="project_export.txt"):
    """Export all project files to a single text file."""
    project_root = Path.cwd()

    print(f"🔍 Starting project export from: {project_root}")
    print(f"📁 Output file: {output_file}")

    exported_files = 0
    total_size = 0

    with open(output_file, 'w', encoding='utf-8') as outfile:
        # Write header
        outfile.write("=" * 80 + "\n")
        outfile.write("PROJECT EXPORT\n")
        outfile.write("=" * 80 + "\n\n")

        outfile.write(f"Project: {project_root.name}\n")
        outfile.write(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        outfile.write(f"Export Path: {project_root.absolute()}\n\n")

        outfile.write("EXPORT CONFIGURATION:\n")
        outfile.write("- Excluded patterns: " + ", ".join(EXCLUDE_PATTERNS) + "\n")
        if INCLUDE_EXTENSIONS:
            outfile.write("- Included extensions: " + ", ".join(INCLUDE_EXTENSIONS) + "\n")
        else:
            outfile.write("- All file types included\n")
        outfile.write("\n")

        # Walk through all files
        for file_path in sorted(project_root.rglob('*')):
            if should_exclude_path(file_path):
                continue

            if file_path.is_file():
                relative_path = file_path.relative_to(project_root)
                file_info = get_file_info(file_path)

                # Write file header
                outfile.write("=" * 80 + "\n")
                outfile.write(f"FILE: {relative_path}\n")
                outfile.write(f"INFO: {file_info}\n")
                outfile.write("=" * 80 + "\n\n")

                # Write file content
                content = read_file_content(file_path)
                outfile.write(content)
                outfile.write("\n\n")

                exported_files += 1
                total_size += file_path.stat().st_size

                print(f"✅ Exported: {relative_path}")

        # Write summary
        outfile.write("=" * 80 + "\n")
        outfile.write("EXPORT SUMMARY\n")
        outfile.write("=" * 80 + "\n\n")
        outfile.write(f"Total files exported: {exported_files}\n")
        outfile.write(f"Total size: {total_size:,} bytes ({total_size/1024/1024:.2f} MB)\n")
        outfile.write(f"Export completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    print("\n🎉 Export completed!")
    print(f"📊 Summary: {exported_files} files exported")
    print(f"📊 Total size: {total_size/1024/1024:.2f} MB")
    print(f"📄 Output saved to: {output_file}")

def main():
    """Main function."""
    output_file = sys.argv[1] if len(sys.argv) > 1 else "project_export.txt"

    try:
        export_project(output_file)
        print(f"\n✅ Project successfully exported to '{output_file}'")
    except Exception as e:
        print(f"❌ Export failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
