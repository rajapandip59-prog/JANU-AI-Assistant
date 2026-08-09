"""
excel_search.py — JANU AI Database Q&A Search Wrapper
Aliases DBSearch (SQLite database janu_qa.db) to ExcelSearch for complete backward compatibility.
"""

from actions.db_search import DBSearch


class ExcelSearch(DBSearch):
    """
    Backward-compatible wrapper for DBSearch.
    Searches the SQLite database database/janu_qa.db.
    """
    pass
