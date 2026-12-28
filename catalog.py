"""Shared immutable exercise and installation policy."""

import hashlib

PACKAGES = {
    "pandas": "2.2.3",
    "numpy": "2.2.6",
    "requests": "2.32.5",
    "matplotlib": "3.10.3",
    "openpyxl": "3.1.5",
}
TITLES = {
    "python": "Basic Python",
    "pandas": "Python Data Analysis",
    "sqlite": "SQLite Database",
    "c": "C Programming",
    "java": "Java Programming",
}
NEEDS = {
    "python": ["Python", "marks.csv"],
    "pandas": ["Python", "numpy", "pandas", "marks.csv"],
    "sqlite": ["Python", "sqlite3"],
    "c": ["C compiler"],
    "java": ["java", "javac"],
}
DATA = b"marks\n12\n18\n20\n"
STARTER = "marks = [12, 18, 20]\nprint(sum(marks))"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()
