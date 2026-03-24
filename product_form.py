import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import os
import shutil

class ProductFormWindow:
    def __init__(self, parent, db, user, refresh_callback, product_id=None):
        self.parent = parent
        self.db = db
        self.user = user
        self.refresh = refresh_callback
        self.product_id = product_id
        self.image_path_var = tk.StringVar()

        self.window = tk.Toplevel(parent)
        self.window.title("Редактирование товара" if product_id else "Добавление товара")
        self.window.geometry("600x700")
        self.window.grab_set()

        self.create_form()

        if product_id:
            self.load_product_data()

    def create_form(self):
        row = 0

        # Фото
        tk.Label(self.window, text="Фото:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.image_label = tk.Label(self.window, text="Нет фото")
        self.image_label.grid(row=row, column=1, sticky="w", padx=5, pady=5)
        tk.Button(self.window, text="Загрузить", command=self.load_image).grid(row=row, column=2, padx=5, pady=5)

        row += 1
        tk.Label(self.window, text="Артикул:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.article_entry = tk.Entry(self.window)
        self.article_entry.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
        if self.product_id:
            self.article_entry.config(state="readonly")

        row += 1
        tk.Label(self.window, text="Наименование:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.name_entry = tk.Entry(self.window)
        self.name_entry.grid(row=row, column=1, sticky="ew", padx=5, pady=5)

        row += 1
        tk.Label(self.window, text="Категория:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.category_combo = ttk.Combobox(self.window, state="readonly")
        self.category_combo.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
        self.load_categories()

        row += 1
        tk.Label(self.window, text="Производитель:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.manufacturer_combo = ttk.Combobox(self.window, state="readonly")
        self.manufacturer_combo.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
        self.load_manufacturers()

        row += 1
        tk.Label(self.window, text="Поставщик:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.supplier_combo = ttk.Combobox(self.window, state="readonly")
        self.supplier_combo.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
        self.load_suppliers()

        row += 1
        tk.Label(self.window, text="Цена:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.price_entry = tk.Entry(self.window)
        self.price_entry.grid(row=row, column=1, sticky="ew", padx=5, pady=5)

        row += 1
        tk.Label(self.window, text="Единица измерения:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.unit_entry = tk.Entry(self.window)
        self.unit_entry.grid(row=row, column=1, sticky="ew", padx=5, pady=5)

        row += 1
        tk.Label(self.window, text="Количество:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.quantity_entry = tk.Entry(self.window)
        self.quantity_entry.grid(row=row, column=1, sticky="ew", padx=5, pady=5)

        row += 1
        tk.Label(self.window, text="Скидка (%):").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.discount_entry = tk.Entry(self.window)
        self.discount_entry.grid(row=row, column=1, sticky="ew", padx=5, pady=5)

        row += 1
        tk.Label(self.window, text="Описание:").grid(row=row, column=0, sticky="ne", padx=5, pady=5)
        self.description_text = tk.Text(self.window, height=5, width=40)
        self.description_text.grid(row=row, column=1, sticky="ew", padx=5, pady=5)

        row += 1
        tk.Button(self.window, text="Сохранить", command=self.save_product).grid(row=row, column=1, pady=10)

        self.window.columnconfigure(1, weight=1)

    def load_categories(self):
        cursor = self.db.get_cursor()
        cursor.execute("SELECT CategoryName FROM Categories")
        self.category_combo['values'] = [row[0] for row in cursor.fetchall()]

    def load_manufacturers(self):
        cursor = self.db.get_cursor()
        cursor.execute("SELECT ManufacturerName FROM Manufacturers")
        self.manufacturer_combo['values'] = [row[0] for row in cursor.fetchall()]

    def load_suppliers(self):
        cursor = self.db.get_cursor()
        cursor.execute("SELECT SupplierName FROM Suppliers")
        self.supplier_combo['values'] = [row[0] for row in cursor.fetchall()]

    def load_image(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg *.jpeg *.png")])
        if file_path:
            # Копируем в папку images
            dest_path = os.path.join("images", os.path.basename(file_path))
            shutil.copy(file_path, dest_path)
            self.image_path_var.set(dest_path)
            self.image_label.config(text=os.path.basename(file_path))

    def load_product_data(self):
        cursor = self.db.get_cursor()
        cursor.execute("""
            SELECT Article, ProductName, CategoryName, ManufacturerName, SupplierName,
                   Price, Unit, QuantityOnStock, Discount, Description, ImagePath
            FROM Products p
            LEFT JOIN Categories c ON p.CategoryID = c.CategoryID
            LEFT JOIN Manufacturers m ON p.ManufacturerID = m.ManufacturerID
            LEFT JOIN Suppliers s ON p.SupplierID = s.SupplierID
            WHERE p.ProductID = ?
        """, (self.product_id,))
        row = cursor.fetchone()
        if row:
            self.article_entry.insert(0, row[0])
            self.name_entry.insert(0, row[1])
            self.category_combo.set(row[2])
            self.manufacturer_combo.set(row[3])
            self.supplier_combo.set(row[4])
            self.price_entry.insert(0, str(row[5]))
            self.unit_entry.insert(0, row[6])
            self.quantity_entry.insert(0, str(row[7]))
            self.discount_entry.insert(0, str(row[8]))
            self.description_text.insert("1.0", row[9])
            if row[10]:
                self.image_path_var.set(row[10])
                self.image_label.config(text=os.path.basename(row[10]))

    def save_product(self):
        try:
            price = float(self.price_entry.get())
            quantity = int(self.quantity_entry.get())
            discount = float(self.discount_entry.get())
            if price < 0 or quantity < 0 or discount < 0 or discount > 100:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Проверьте корректность числовых полей")
            return

        cursor = self.db.get_cursor()

        # Получаем ID по названиям
        category_id = self.get_id_by_name("Categories", "CategoryName", self.category_combo.get())
        manufacturer_id = self.get_id_by_name("Manufacturers", "ManufacturerName", self.manufacturer_combo.get())
        supplier_id = self.get_id_by_name("Suppliers", "SupplierName", self.supplier_combo.get())

        if self.product_id:
            # Обновление
            cursor.execute("""
                UPDATE Products SET
                    ProductName=?, Unit=?, Price=?, SupplierID=?, ManufacturerID=?,
                    CategoryID=?, Discount=?, QuantityOnStock=?, Description=?, ImagePath=?
                WHERE ProductID=?
            """, (self.name_entry.get(), self.unit_entry.get(), price,
                  supplier_id, manufacturer_id, category_id, discount,
                  quantity, self.description_text.get("1.0", tk.END).strip(),
                  self.image_path_var.get(), self.product_id))
        else:
            # Вставка
            cursor.execute("""
                INSERT INTO Products (Article, ProductName, Unit, Price, SupplierID,
                                      ManufacturerID, CategoryID, Discount, QuantityOnStock,
                                      Description, ImagePath)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (self.article_entry.get(), self.name_entry.get(), self.unit_entry.get(),
                  price, supplier_id, manufacturer_id, category_id, discount,
                  quantity, self.description_text.get("1.0", tk.END).strip(),
                  self.image_path_var.get()))

        self.db.conn.commit()
        self.refresh()
        self.window.destroy()

    def get_id_by_name(self, table, name_column, name_value):
        if not name_value:
            return None
        cursor = self.db.get_cursor()
        cursor.execute(f"SELECT {table[:-1]}ID FROM {table} WHERE {name_column} = ?", (name_value,))
        row = cursor.fetchone()
        if row:
            return row[0]
        return None
