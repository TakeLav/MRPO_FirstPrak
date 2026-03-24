import tkinter as tk
from tkinter import messagebox
from database import Database
from product_list import ProductListWindow

class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Вход в систему")
        self.root.geometry("400x300")
        self.db = Database()
        self.db.connect()

        # Логотип
        self.logo = tk.PhotoImage(file="images/logo.png")
        tk.Label(root, image=self.logo).pack(pady=10)

        tk.Label(root, text="Логин").pack()
        self.entry_login = tk.Entry(root)
        self.entry_login.pack()

        tk.Label(root, text="Пароль").pack()
        self.entry_password = tk.Entry(root, show="*")
        self.entry_password.pack()

        tk.Button(root, text="Войти", command=self.login).pack(pady=5)
        tk.Button(root, text="Продолжить как гость", command=self.guest_login).pack()

    def login(self):
        login = self.entry_login.get()
        password = self.entry_password.get()
        cursor = self.db.get_cursor()
        cursor.execute("""
            SELECT u.UserID, u.FullName, u.Login, u.Password, u.RoleID, r.RoleName
            FROM Users u
            JOIN Roles r ON u.RoleID = r.RoleID
            WHERE u.Login = ? AND u.Password = ?
        """, (login, password))
        row = cursor.fetchone()
        if row:
            from models import User
            user = User(row[0], row[1], row[2], row[3], row[4], row[5])
            self.root.destroy()
            self.open_main(user)
        else:
            messagebox.showerror("Ошибка", "Неверный логин или пароль")

    def guest_login(self):
        self.root.destroy()
        guest_user = User(0, "Гость", "", "", 0, "гость")
        self.open_main(guest_user)

    def open_main(self, user):
        root = tk.Tk()
        app = ProductListWindow(root, user, self.db)
        root.mainloop()
