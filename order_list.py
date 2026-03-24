import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from order_form import OrderFormWindow

class OrderListWindow:
    def __init__(self, parent, user, db):
        self.parent = parent
        self.user = user
        self.db = db
        self.orders = []
        self.filtered_orders = []
        self.current_sort = None
        self.current_filter_status = "Все статусы"
        self.search_text = ""

        self.window = tk.Toplevel(parent)
        self.window.title("Управление заказами")
        self.window.geometry("1200x600")
        self.window.grab_set()

        # Заголовок
        tk.Label(self.window, text="Список заказов", font=("Arial", 16, "bold")).pack(pady=10)

        # Панель поиска и фильтров
        self.create_search_filter_panel()

        # Таблица заказов
        self.create_treeview()

        # Кнопки действий (только для администратора)
        if user.role_name == "администратор":
            btn_frame = tk.Frame(self.window)
            btn_frame.pack(pady=10)
            tk.Button(btn_frame, text="Добавить заказ", command=self.add_order).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="Редактировать заказ", command=self.edit_order).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="Удалить заказ", command=self.delete_order).pack(side=tk.LEFT, padx=5)

        # Кнопка закрытия
        tk.Button(self.window, text="Закрыть", command=self.window.destroy).pack(pady=10)

        self.load_orders()

    def create_search_filter_panel(self):
        panel = tk.Frame(self.window)
        panel.pack(fill=tk.X, padx=10, pady=5)

        # Поиск
        tk.Label(panel, text="Поиск (ФИО, артикулы, адрес):").grid(row=0, column=0, sticky="e")
        self.search_entry = tk.Entry(panel, width=30)
        self.search_entry.grid(row=0, column=1, padx=5)
        self.search_entry.bind("<KeyRelease>", self.on_search_change)

        # Фильтр по статусу
        tk.Label(panel, text="Статус заказа:").grid(row=0, column=2, padx=(20, 0), sticky="e")
        self.status_combo = ttk.Combobox(panel, values=["Все статусы"], state="readonly", width=15)
        self.status_combo.grid(row=0, column=3, padx=5)
        self.status_combo.bind("<<ComboboxSelected>>", self.on_filter_change)

        # Сортировка
        tk.Label(panel, text="Сортировка по дате:").grid(row=0, column=4, padx=(20, 0), sticky="e")
        self.sort_combo = ttk.Combobox(panel, values=["Нет", "По возрастанию", "По убыванию"], 
                                       state="readonly", width=15)
        self.sort_combo.grid(row=0, column=5, padx=5)
        self.sort_combo.bind("<<ComboboxSelected>>", self.on_sort_change)

        # Загрузка статусов
        self.load_statuses()

    def load_statuses(self):
        cursor = self.db.get_cursor()
        cursor.execute("SELECT StatusName FROM OrderStatuses")
        statuses = [row[0] for row in cursor.fetchall()]
        self.status_combo['values'] = ["Все статусы"] + statuses

    def on_search_change(self, event):
        self.search_text = self.search_entry.get()
        self.apply_filters()

    def on_filter_change(self, event):
        self.current_filter_status = self.status_combo.get()
        self.apply_filters()

    def on_sort_change(self, event):
        self.current_sort = self.sort_combo.get()
        self.apply_filters()

    def apply_filters(self):
        filtered = self.orders.copy()

        # Поиск по текстовым полям
        if self.search_text:
            search_lower = self.search_text.lower()
            filtered = [o for o in filtered if
                        search_lower in o.client_name.lower() or
                        search_lower in str(o.order_number).lower() or
                        search_lower in o.pickup_address.lower() or
                        any(search_lower in article.lower() for article in o.articles)]

        # Фильтр по статусу
        if self.current_filter_status != "Все статусы":
            filtered = [o for o in filtered if o.status == self.current_filter_status]

        # Сортировка по дате заказа
        if self.current_sort == "По возрастанию":
            filtered.sort(key=lambda x: x.order_date)
        elif self.current_sort == "По убыванию":
            filtered.sort(key=lambda x: x.order_date, reverse=True)

        self.filtered_orders = filtered
        self.update_treeview()

    def load_orders(self):
        cursor = self.db.get_cursor()
        cursor.execute("""
            SELECT o.OrderID, o.OrderNumber, o.OrderDate, o.DeliveryDate,
                   pp.Address, u.FullName, os.StatusName, o.PickupCode
            FROM Orders o
            JOIN PickupPoints pp ON o.PickupPointID = pp.PickupPointID
            JOIN Users u ON o.UserID = u.UserID
            JOIN OrderStatuses os ON o.StatusID = os.StatusID
            ORDER BY o.OrderDate DESC
        """)
        rows = cursor.fetchall()

        self.orders = []
        for row in rows:
            # Получаем артикулы товаров в заказе
            cursor.execute("""
                SELECT p.Article
                FROM OrderDetails od
                JOIN Products p ON od.ProductID = p.ProductID
                WHERE od.OrderID = ?
            """, (row[0],))
            articles = [r[0] for r in cursor.fetchall()]

            order_obj = OrderViewModel(
                order_id=row[0],
                order_number=row[1],
                order_date=row[2],
                delivery_date=row[3],
                pickup_address=row[4],
                client_name=row[5],
                status=row[6],
                pickup_code=row[7],
                articles=articles
            )
            self.orders.append(order_obj)

        self.filtered_orders = self.orders.copy()
        self.update_treeview()

    def create_treeview(self):
        columns = ("Номер заказа", "Дата заказа", "Дата выдачи", 
                   "Адрес выдачи", "Клиент", "Статус", "Код получения", "Артикулы")
        self.tree = ttk.Treeview(self.window, columns=columns, show="headings", height=15)

        # Настройка колонок
        col_widths = [100, 120, 120, 200, 150, 100, 100, 200]
        for i, col in enumerate(columns):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=col_widths[i])

        # Скроллбар
        scrollbar = ttk.Scrollbar(self.window, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Двойной клик для редактирования (админ)
        if self.user.role_name == "администратор":
            self.tree.bind("<Double-1>", lambda e: self.edit_order())

    def update_treeview(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        for order in self.filtered_orders:
            # Форматирование дат
            order_date = order.order_date.strftime("%d.%m.%Y") if order.order_date else ""
            delivery_date = order.delivery_date.strftime("%d.%m.%Y") if order.delivery_date else ""
            
            articles_str = ", ".join(order.articles[:3])
            if len(order.articles) > 3:
                articles_str += f" и ещё {len(order.articles) - 3}"

            self.tree.insert("", tk.END, values=(
                order.order_number,
                order_date,
                delivery_date,
                order.pickup_address,
                order.client_name,
                order.status,
                order.pickup_code,
                articles_str
            ))

    def add_order(self):
        OrderFormWindow(self.window, self.db, self.user, self.load_orders)

    def edit_order(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите заказ для редактирования")
            return
        item = self.tree.item(selected[0])
        order_number = item['values'][0]
        cursor = self.db.get_cursor()
        cursor.execute("SELECT OrderID FROM Orders WHERE OrderNumber = ?", (order_number,))
        order_id = cursor.fetchone()[0]
        OrderFormWindow(self.window, self.db, self.user, self.load_orders, order_id)

    def delete_order(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите заказ для удаления")
            return

        item = self.tree.item(selected[0])
        order_number = item['values'][0]
        status = item['values'][5]

        # Проверка статуса (завершенные заказы нельзя удалять)
        if status == "Завершен":
            messagebox.showerror("Ошибка", "Нельзя удалить завершенный заказ")
            return

        if messagebox.askyesno("Подтверждение", 
                              f"Вы действительно хотите удалить заказ №{order_number}?\n"
                              "Это действие необратимо!"):
            cursor = self.db.get_cursor()
            try:
                # Удаляем состав заказа
                cursor.execute("""
                    DELETE FROM OrderDetails 
                    WHERE OrderID = (SELECT OrderID FROM Orders WHERE OrderNumber = ?)
                """, (order_number,))
                # Удаляем сам заказ
                cursor.execute("DELETE FROM Orders WHERE OrderNumber = ?", (order_number,))
                self.db.conn.commit()
                messagebox.showinfo("Успех", "Заказ успешно удален")
                self.load_orders()
            except Exception as e:
                self.db.conn.rollback()
                messagebox.showerror("Ошибка", f"Не удалось удалить заказ: {str(e)}")


class OrderViewModel:
    """Класс для представления данных заказа"""
    def __init__(self, order_id, order_number, order_date, delivery_date, 
                 pickup_address, client_name, status, pickup_code, articles):
        self.order_id = order_id
        self.order_number = order_number
        self.order_date = order_date
        self.delivery_date = delivery_date
        self.pickup_address = pickup_address
        self.client_name = client_name
        self.status = status
        self.pickup_code = pickup_code
        self.articles = articles
