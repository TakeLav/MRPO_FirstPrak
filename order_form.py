import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

class OrderFormWindow:
    def __init__(self, parent, db, user, refresh_callback, order_id=None):
        self.parent = parent
        self.db = db
        self.user = user
        self.refresh = refresh_callback
        self.order_id = order_id
        self.order_items = []  # Список товаров в заказе [(product_id, article, quantity), ...]

        self.window = tk.Toplevel(parent)
        self.window.title("Редактирование заказа" if order_id else "Добавление заказа")
        self.window.geometry("800x600")
        self.window.grab_set()

        self.create_form()

        if order_id:
            self.load_order_data()

    def create_form(self):
        # Основные поля
        main_frame = ttk.LabelFrame(self.window, text="Основная информация", padding=10)
        main_frame.pack(fill=tk.X, padx=10, pady=5)

        row = 0
        # Номер заказа
        tk.Label(main_frame, text="Номер заказа:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.order_number_entry = tk.Entry(main_frame, width=30)
        self.order_number_entry.grid(row=row, column=1, sticky="w", padx=5, pady=5)
        if self.order_id:
            self.order_number_entry.config(state="readonly")

        row += 1
        # Статус заказа
        tk.Label(main_frame, text="Статус заказа:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.status_combo = ttk.Combobox(main_frame, state="readonly", width=28)
        self.status_combo.grid(row=row, column=1, sticky="w", padx=5, pady=5)
        self.load_statuses()

        row += 1
        # Адрес пункта выдачи
        tk.Label(main_frame, text="Адрес пункта выдачи:").grid(row=row, column=0, sticky="ne", padx=5, pady=5)
        self.address_combo = ttk.Combobox(main_frame, state="readonly", width=50)
        self.address_combo.grid(row=row, column=1, sticky="w", padx=5, pady=5)
        self.load_pickup_points()

        row += 1
        # Дата заказа
        tk.Label(main_frame, text="Дата заказа:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.order_date_entry = tk.Entry(main_frame, width=30)
        self.order_date_entry.grid(row=row, column=1, sticky="w", padx=5, pady=5)
        self.order_date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        row += 1
        # Дата выдачи
        tk.Label(main_frame, text="Дата выдачи:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.delivery_date_entry = tk.Entry(main_frame, width=30)
        self.delivery_date_entry.grid(row=row, column=1, sticky="w", padx=5, pady=5)

        row += 1
        # Клиент
        tk.Label(main_frame, text="Клиент (ФИО):").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.client_combo = ttk.Combobox(main_frame, state="readonly", width=50)
        self.client_combo.grid(row=row, column=1, sticky="w", padx=5, pady=5)
        self.load_clients()

        row += 1
        # Код получения
        tk.Label(main_frame, text="Код для получения:").grid(row=row, column=0, sticky="e", padx=5, pady=5)
        self.pickup_code_entry = tk.Entry(main_frame, width=30)
        self.pickup_code_entry.grid(row=row, column=1, sticky="w", padx=5, pady=5)

        # Секция товаров
        items_frame = ttk.LabelFrame(self.window, text="Товары в заказе", padding=10)
        items_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Таблица товаров
        columns = ("Артикул", "Наименование", "Количество", "Цена", "Сумма")
        self.items_tree = ttk.Treeview(items_frame, columns=columns, show="headings", height=6)

        col_widths = [100, 200, 100, 100, 100]
        for i, col in enumerate(columns):
            self.items_tree.heading(col, text=col)
            self.items_tree.column(col, width=col_widths[i])

        self.items_tree.pack(fill=tk.BOTH, expand=True)

        # Кнопки управления товарами
        btn_frame = tk.Frame(items_frame)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="Добавить товар", command=self.add_product).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Удалить товар", command=self.remove_product).pack(side=tk.LEFT, padx=5)

        # Кнопки сохранения и отмены
        save_frame = tk.Frame(self.window)
        save_frame.pack(pady=10)
        tk.Button(save_frame, text="Сохранить", command=self.save_order, bg="#00FA9A", width=15).pack(side=tk.LEFT, padx=5)
        tk.Button(save_frame, text="Отмена", command=self.window.destroy, width=15).pack(side=tk.LEFT, padx=5)

    def load_statuses(self):
        cursor = self.db.get_cursor()
        cursor.execute("SELECT StatusName FROM OrderStatuses")
        statuses = [row[0] for row in cursor.fetchall()]
        self.status_combo['values'] = statuses
        if statuses:
            self.status_combo.set(statuses[0])

    def load_pickup_points(self):
        cursor = self.db.get_cursor()
        cursor.execute("SELECT Address FROM PickupPoints ORDER BY Address")
        addresses = [row[0] for row in cursor.fetchall()]
        self.address_combo['values'] = addresses
        if addresses:
            self.address_combo.set(addresses[0])

    def load_clients(self):
        cursor = self.db.get_cursor()
        cursor.execute("""
            SELECT FullName 
            FROM Users 
            WHERE RoleID = (SELECT RoleID FROM Roles WHERE RoleName = 'авторизованный клиент')
            ORDER BY FullName
        """)
        clients = [row[0] for row in cursor.fetchall()]
        self.client_combo['values'] = clients
        if clients:
            self.client_combo.set(clients[0])

    def load_order_data(self):
        cursor = self.db.get_cursor()
        cursor.execute("""
            SELECT o.OrderNumber, os.StatusName, pp.Address, 
                   o.OrderDate, o.DeliveryDate, u.FullName, o.PickupCode
            FROM Orders o
            JOIN OrderStatuses os ON o.StatusID = os.StatusID
            JOIN PickupPoints pp ON o.PickupPointID = pp.PickupPointID
            JOIN Users u ON o.UserID = u.UserID
            WHERE o.OrderID = ?
        """, (self.order_id,))
        row = cursor.fetchone()
        if row:
            self.order_number_entry.insert(0, row[0])
            self.status_combo.set(row[1])
            self.address_combo.set(row[2])
            self.order_date_entry.delete(0, tk.END)
            self.order_date_entry.insert(0, row[3].strftime("%Y-%m-%d") if row[3] else "")
            if row[4]:
                self.delivery_date_entry.insert(0, row[4].strftime("%Y-%m-%d"))
            self.client_combo.set(row[5])
            if row[6]:
                self.pickup_code_entry.insert(0, row[6])

            # Загружаем товары в заказе
            cursor.execute("""
                SELECT od.ProductID, p.Article, p.ProductName, od.Quantity, p.Price
                FROM OrderDetails od
                JOIN Products p ON od.ProductID = p.ProductID
                WHERE od.OrderID = ?
            """, (self.order_id,))
            for product_row in cursor.fetchall():
                self.order_items.append({
                    'product_id': product_row[0],
                    'article': product_row[1],
                    'name': product_row[2],
                    'quantity': product_row[3],
                    'price': product_row[4]
                })
            self.update_items_tree()

    def add_product(self):
        # Диалог добавления товара
        dialog = tk.Toplevel(self.window)
        dialog.title("Добавить товар")
        dialog.geometry("500x300")
        dialog.grab_set()

        tk.Label(dialog, text="Выберите товар:").pack(pady=5)
        product_combo = ttk.Combobox(dialog, state="readonly", width=50)
        product_combo.pack(pady=5)

        tk.Label(dialog, text="Количество:").pack(pady=5)
        quantity_entry = tk.Entry(dialog)
        quantity_entry.pack(pady=5)
        quantity_entry.insert(0, "1")

        # Загрузка доступных товаров
        cursor = self.db.get_cursor()
        cursor.execute("""
            SELECT ProductID, Article, ProductName, Price, QuantityOnStock
            FROM Products
            WHERE QuantityOnStock > 0
            ORDER BY ProductName
        """)
        products = cursor.fetchall()
        product_display = [f"{row[1]} - {row[2]} (в наличии: {row[4]}, цена: {row[3]:.2f})" 
                          for row in products]
        product_combo['values'] = product_display
        if product_display:
            product_combo.set(product_display[0])

        def add_product_action():
            if not product_combo.get() or not quantity_entry.get():
                messagebox.showwarning("Предупреждение", "Заполните все поля")
                return

            try:
                quantity = int(quantity_entry.get())
                if quantity <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Ошибка", "Количество должно быть положительным целым числом")
                return

            selected_index = product_combo.current()
            if selected_index >= 0:
                product = products[selected_index]
                product_id = product[0]
                article = product[1]
                name = product[2]
                price = product[3]
                available = product[4]

                if quantity > available:
                    messagebox.showerror("Ошибка", f"Недостаточно товара на складе. Доступно: {available}")
                    return

                # Проверка на дубликаты
                for item in self.order_items:
                    if item['product_id'] == product_id:
                        messagebox.showerror("Ошибка", "Этот товар уже добавлен в заказ")
                        return

                self.order_items.append({
                    'product_id': product_id,
                    'article': article,
                    'name': name,
                    'quantity': quantity,
                    'price': price
                })
                self.update_items_tree()
                dialog.destroy()

        tk.Button(dialog, text="Добавить", command=add_product_action).pack(pady=10)

    def remove_product(self):
        selected = self.items_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите товар для удаления")
            return
        index = int(selected[0])
        del self.order_items[index]
        self.update_items_tree()

    def update_items_tree(self):
        for row in self.items_tree.get_children():
            self.items_tree.delete(row)

        for i, item in enumerate(self.order_items):
            total = item['quantity'] * item['price']
            self.items_tree.insert("", tk.END, i, values=(
                item['article'],
                item['name'],
                item['quantity'],
                f"{item['price']:.2f}",
                f"{total:.2f}"
            ))

    def save_order(self):
        # Валидация данных
        if not self.order_number_entry.get().strip():
            messagebox.showerror("Ошибка", "Введите номер заказа")
            return

        if not self.status_combo.get():
            messagebox.showerror("Ошибка", "Выберите статус заказа")
            return

        if not self.address_combo.get():
            messagebox.showerror("Ошибка", "Выберите адрес пункта выдачи")
            return

        if not self.client_combo.get():
            messagebox.showerror("Ошибка", "Выберите клиента")
            return

        if not self.order_items:
            messagebox.showerror("Ошибка", "Добавьте хотя бы один товар в заказ")
            return

        try:
            order_date = datetime.strptime(self.order_date_entry.get(), "%Y-%m-%d")
            delivery_date = None
            if self.delivery_date_entry.get():
                delivery_date = datetime.strptime(self.delivery_date_entry.get(), "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты. Используйте ГГГГ-ММ-ДД")
            return

        cursor = self.db.get_cursor()
        try:
            # Получаем ID статуса
            cursor.execute("SELECT StatusID FROM OrderStatuses WHERE StatusName = ?", 
                          (self.status_combo.get(),))
            status_id = cursor.fetchone()[0]

            # Получаем ID пункта выдачи
            cursor.execute("SELECT PickupPointID FROM PickupPoints WHERE Address = ?", 
                          (self.address_combo.get(),))
            pickup_point_id = cursor.fetchone()[0]

            # Получаем ID клиента
            cursor.execute("SELECT UserID FROM Users WHERE FullName = ?", 
                          (self.client_combo.get(),))
            user_id = cursor.fetchone()[0]

            if self.order_id:
                # Обновление заказа
                cursor.execute("""
                    UPDATE Orders SET
                        OrderNumber = ?,
                        OrderDate = ?,
                        DeliveryDate = ?,
                        PickupPointID = ?,
                        UserID = ?,
                        StatusID = ?,
                        PickupCode = ?
                    WHERE OrderID = ?
                """, (self.order_number_entry.get(), order_date, delivery_date,
                      pickup_point_id, user_id, status_id,
                      self.pickup_code_entry.get(), self.order_id))

                # Удаляем старые товары
                cursor.execute("DELETE FROM OrderDetails WHERE OrderID = ?", (self.order_id,))
            else:
                # Вставка нового заказа
                cursor.execute("""
                    INSERT INTO Orders (OrderNumber, OrderDate, DeliveryDate, 
                                       PickupPointID, UserID, StatusID, PickupCode)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (self.order_number_entry.get(), order_date, delivery_date,
                      pickup_point_id, user_id, status_id, self.pickup_code_entry.get()))
                
                # Получаем ID нового заказа
                cursor.execute("SELECT SCOPE_IDENTITY()")
                self.order_id = int(cursor.fetchone()[0])

            # Добавляем товары в заказ
            for item in self.order_items:
                cursor.execute("""
                    INSERT INTO OrderDetails (OrderID, ProductID, Quantity)
                    VALUES (?, ?, ?)
                """, (self.order_id, item['product_id'], item['quantity']))

            self.db.conn.commit()
            messagebox.showinfo("Успех", "Заказ успешно сохранен")
            self.refresh()
            self.window.destroy()

        except Exception as e:
            self.db.conn.rollback()
            messagebox.showerror("Ошибка", f"Не удалось сохранить заказ: {str(e)}")
