import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import os
from product_form import ProductFormWindow
from order_list import OrderListWindow

class ProductListWindow:
    def __init__(self, root, user, db):
        self.root = root
        self.user = user
        self.db = db
        self.products = []
        self.filtered_products = []
        self.current_sort = None
        self.current_filter_supplier = "Все поставщики"
        self.search_text = ""

        self.root.title("Список товаров")
        self.root.geometry("1200x600")

        # Верхняя панель с ФИО
        top_frame = tk.Frame(root)
        top_frame.pack(fill=tk.X, pady=5)
        tk.Label(top_frame, text=f"Пользователь: {user.full_name}", font=("Arial", 10)).pack(side=tk.RIGHT, padx=10)
        tk.Button(top_frame, text="Выйти", command=self.logout).pack(side=tk.RIGHT, padx=10)

        # Панель поиска и фильтров (для менеджера и админа)
        if user.role_name in ["менеджер", "администратор"]:
            self.create_search_filter_panel()

        # Таблица товаров
        self.create_treeview()

        # Кнопки действий (для админа)
        if user.role_name == "администратор":
            btn_frame = tk.Frame(root)
            btn_frame.pack(pady=10)
            tk.Button(btn_frame, text="Добавить товар", command=self.add_product).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="Редактировать товар", command=self.edit_product).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="Удалить товар", command=self.delete_product).pack(side=tk.LEFT, padx=5)

        # Кнопка заказов для менеджера и админа
        if user.role_name in ["менеджер", "администратор"]:
            tk.Button(root, text="Заказы", command=self.open_orders).pack(pady=5)

        self.load_products()

    def create_search_filter_panel(self):
        panel = tk.Frame(self.root)
        panel.pack(fill=tk.X, padx=10, pady=5)

        tk.Label(panel, text="Поиск:").grid(row=0, column=0)
        self.search_entry = tk.Entry(panel)
        self.search_entry.grid(row=0, column=1, padx=5)
        self.search_entry.bind("<KeyRelease>", self.on_search_change)

        tk.Label(panel, text="Поставщик:").grid(row=0, column=2, padx=(20,0))
        self.supplier_combo = ttk.Combobox(panel, values=["Все поставщики"], state="readonly")
        self.supplier_combo.grid(row=0, column=3, padx=5)
        self.supplier_combo.bind("<<ComboboxSelected>>", self.on_filter_change)

        tk.Label(panel, text="Сортировка по кол-ву:").grid(row=0, column=4, padx=(20,0))
        self.sort_combo = ttk.Combobox(panel, values=["Нет", "По возрастанию", "По убыванию"], state="readonly")
        self.sort_combo.grid(row=0, column=5, padx=5)
        self.sort_combo.bind("<<ComboboxSelected>>", self.on_sort_change)

        self.load_suppliers()

    def load_suppliers(self):
        cursor = self.db.get_cursor()
        cursor.execute("SELECT SupplierName FROM Suppliers")
        suppliers = [row[0] for row in cursor.fetchall()]
        self.supplier_combo['values'] = ["Все поставщики"] + suppliers

    def on_search_change(self, event):
        self.search_text = self.search_entry.get()
        self.apply_filters()

    def on_filter_change(self, event):
        self.current_filter_supplier = self.supplier_combo.get()
        self.apply_filters()

    def on_sort_change(self, event):
        self.current_sort = self.sort_combo.get()
        self.apply_filters()

    def apply_filters(self):
        filtered = self.products.copy()

        # Поиск по текстовым полям
        if self.search_text:
            filtered = [p for p in filtered if
                        self.search_text.lower() in p.name.lower() or
                        self.search_text.lower() in p.description.lower() or
                        self.search_text.lower() in p.supplier.lower() or
                        self.search_text.lower() in p.manufacturer.lower() or
                        self.search_text.lower() in p.category.lower()]

        # Фильтр по поставщику
        if self.current_filter_supplier != "Все поставщики":
            filtered = [p for p in filtered if p.supplier == self.current_filter_supplier]

        # Сортировка
        if self.current_sort == "По возрастанию":
            filtered.sort(key=lambda x: x.quantity)
        elif self.current_sort == "По убыванию":
            filtered.sort(key=lambda x: x.quantity, reverse=True)

        self.filtered_products = filtered
        self.update_treeview()

    def load_products(self):
        cursor = self.db.get_cursor()
        cursor.execute("""
            SELECT p.ProductID, p.Article, p.ProductName, p.Unit, p.Price,
                   s.SupplierName, m.ManufacturerName, c.CategoryName,
                   p.Discount, p.QuantityOnStock, p.Description, p.ImagePath
            FROM Products p
            LEFT JOIN Suppliers s ON p.SupplierID = s.SupplierID
            LEFT JOIN Manufacturers m ON p.ManufacturerID = m.ManufacturerID
            LEFT JOIN Categories c ON p.CategoryID = c.CategoryID
        """)
        rows = cursor.fetchall()
        from models import Product
        self.products = [Product(row[0], row[1], row[2], row[3], row[4],
                                 row[5], row[6], row[7], row[8],
                                 row[9], row[10], row[11]) for row in rows]
        self.filtered_products = self.products.copy()
        self.update_treeview()

    def create_treeview(self):
        columns = ("Артикул", "Наименование", "Категория", "Производитель",
                   "Поставщик", "Цена", "Ед.изм.", "Кол-во", "Скидка", "Цена со скидкой")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", height=20)

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)

        self.tree.pack(fill=tk.BOTH, expand=True)

        # Двойной клик для редактирования (админ)
        if self.user.role_name == "администратор":
            self.tree.bind("<Double-1>", lambda e: self.edit_product())

    def update_treeview(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        for product in self.filtered_products:
            final_price = product.final_price()
            tags = ()

            # Подсветка строки
            if product.quantity == 0:
                tags = ("out_of_stock",)
            elif product.discount > 15:
                tags = ("high_discount",)

            # Вставка строки
            item_id = self.tree.insert("", tk.END, values=(
                product.article,
                product.name,
                product.category,
                product.manufacturer,
                product.supplier,
                f"{product.price:.2f}",
                product.unit,
                product.quantity,
                f"{product.discount}%",
                f"{final_price:.2f}"
            ), tags=tags)

            # Если скидка > 0, меняем цвет цены
            if product.discount > 0:
                self.tree.set(item_id, "Цена", f"~~{product.price:.2f}~~")

        # Настройка тегов
        self.tree.tag_configure("out_of_stock", background="#ADD8E6")  # голубой
        self.tree.tag_configure("high_discount", background="#2E8B57")  # зелёный

    def add_product(self):
        ProductFormWindow(self.root, self.db, self.user, self.load_products)

    def edit_product(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите товар для редактирования")
            return
        item = self.tree.item(selected[0])
        article = item['values'][0]
        cursor = self.db.get_cursor()
        cursor.execute("SELECT ProductID FROM Products WHERE Article = ?", (article,))
        product_id = cursor.fetchone()[0]
        ProductFormWindow(self.root, self.db, self.user, self.load_products, product_id)

    def delete_product(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите товар для удаления")
            return
        if messagebox.askyesno("Подтверждение", "Удалить товар?"):
            item = self.tree.item(selected[0])
            article = item['values'][0]
            cursor = self.db.get_cursor()
            # Проверка, есть ли товар в заказах
            cursor.execute("""
                SELECT COUNT(*) FROM OrderDetails od
                JOIN Products p ON od.ProductID = p.ProductID
                WHERE p.Article = ?
            """, (article,))
            if cursor.fetchone()[0] > 0:
                messagebox.showerror("Ошибка", "Товар присутствует в заказах и не может быть удалён")
                return
            cursor.execute("DELETE FROM Products WHERE Article = ?", (article,))
            self.db.conn.commit()
            self.load_products()

    def open_orders(self):
        OrderListWindow(self.root, self.user, self.db)

    def logout(self):
        self.root.destroy()
        from auth import LoginWindow
        root = tk.Tk()
        LoginWindow(root)
        root.mainloop()
