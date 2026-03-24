import pyodbc

class Database:
    def __init__(self):
        self.conn_str = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            "SERVER=localhost;"
            "DATABASE=ShoeStore;"
            "Trusted_Connection=yes;"
        )
        self.conn = None

    def connect(self):
        try:
            self.conn = pyodbc.connect(self.conn_str)
            return self.conn
        except Exception as e:
            print(f"Ошибка подключения: {e}")
            return None

    def get_cursor(self):
        if not self.conn:
            self.connect()
        return self.conn.cursor()

    def close(self):
        if self.conn:
            self.conn.close()
