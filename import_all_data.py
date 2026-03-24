import pyodbc
import pandas as pd
from datetime import datetime
import os

# Параметры подключения к базе данных
SERVER = 'localhost'
DATABASE = 'ShoeStore'

# Строка подключения с использованием Windows аутентификации
conn_str = f"""
    DRIVER={{ODBC Driver 17 for SQL Server}};
    SERVER={SERVER};
    DATABASE={DATABASE};
    Trusted_Connection=yes;
"""

def connect_to_db():
    """Подключение к базе данных"""
    try:
        conn = pyodbc.connect(conn_str)
        print("✓ Подключение к базе данных успешно")
        return conn
    except Exception as e:
        print(f"✗ Ошибка подключения: {e}")
        return None

def import_roles(cursor):
    """Импорт ролей пользователей"""
    print("\n1. Импорт ролей...")
    roles = [
        ('администратор',),
        ('менеджер',),
        ('авторизованный клиент',),
        ('гость',)
    ]
    
    for role in roles:
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM Roles WHERE RoleName = ?)
            INSERT INTO Roles (RoleName) VALUES (?)
        """, (role[0], role[0]))
    
    print(f"  ✓ Добавлено {len(roles)} ролей")

def import_users(cursor):
    """Импорт пользователей из Excel"""
    print("\n2. Импорт пользователей...")
    
    try:
        # Чтение Excel файла
        df = pd.read_excel('user_import.xlsx')
        print(f"  Найдено {len(df)} пользователей")
        
        # Получаем ID ролей
        role_ids = {}
        cursor.execute("SELECT RoleID, RoleName FROM Roles")
        for row in cursor.fetchall():
            role_ids[row[1]] = row[0]
        
        count = 0
        for _, row in df.iterrows():
            role_name = row['Роль сотрудника'].lower().strip()
            role_id = role_ids.get(role_name)
            
            if role_id:
                cursor.execute("""
                    IF NOT EXISTS (SELECT 1 FROM Users WHERE Login = ?)
                    INSERT INTO Users (FullName, Login, Password, RoleID)
                    VALUES (?, ?, ?, ?)
                """, (row['Логин'], row['ФИО'], row['Логин'], row['Пароль'], role_id))
                count += 1
        
        print(f"  ✓ Добавлено {count} пользователей")
    except Exception as e:
        print(f"  ✗ Ошибка при импорте пользователей: {e}")

def import_categories(cursor):
    """Импорт категорий товаров"""
    print("\n3. Импорт категорий...")
    
    try:
        df = pd.read_excel('Tovar.xlsx')
        categories = df['Категория товара'].unique()
        
        count = 0
        for category in categories:
            if pd.notna(category):
                cursor.execute("""
                    IF NOT EXISTS (SELECT 1 FROM Categories WHERE CategoryName = ?)
                    INSERT INTO Categories (CategoryName) VALUES (?)
                """, (category, category))
                count += 1
        
        print(f"  ✓ Добавлено {count} категорий")
    except Exception as e:
        print(f"  ✗ Ошибка при импорте категорий: {e}")

def import_manufacturers(cursor):
    """Импорт производителей"""
    print("\n4. Импорт производителей...")
    
    try:
        df = pd.read_excel('Tovar.xlsx')
        manufacturers = df['Производитель'].unique()
        
        count = 0
        for manufacturer in manufacturers:
            if pd.notna(manufacturer):
                cursor.execute("""
                    IF NOT EXISTS (SELECT 1 FROM Manufacturers WHERE ManufacturerName = ?)
                    INSERT INTO Manufacturers (ManufacturerName) VALUES (?)
                """, (manufacturer, manufacturer))
                count += 1
        
        print(f"  ✓ Добавлено {count} производителей")
    except Exception as e:
        print(f"  ✗ Ошибка при импорте производителей: {e}")

def import_suppliers(cursor):
    """Импорт поставщиков"""
    print("\n5. Импорт поставщиков...")
    
    try:
        df = pd.read_excel('Tovar.xlsx')
        suppliers = df['Поставщик'].unique()
        
        count = 0
        for supplier in suppliers:
            if pd.notna(supplier):
                cursor.execute("""
                    IF NOT EXISTS (SELECT 1 FROM Suppliers WHERE SupplierName = ?)
                    INSERT INTO Suppliers (SupplierName) VALUES (?)
                """, (supplier, supplier))
                count += 1
        
        print(f"  ✓ Добавлено {count} поставщиков")
    except Exception as e:
        print(f"  ✗ Ошибка при импорте поставщиков: {e}")

def import_products(cursor):
    """Импорт товаров"""
    print("\n6. Импорт товаров...")
    
    try:
        df = pd.read_excel('Tovar.xlsx')
        print(f"  Найдено {len(df)} товаров")
        
        # Получаем справочные данные
        categories = {}
        cursor.execute("SELECT CategoryID, CategoryName FROM Categories")
        for row in cursor.fetchall():
            categories[row[1]] = row[0]
        
        manufacturers = {}
        cursor.execute("SELECT ManufacturerID, ManufacturerName FROM Manufacturers")
        for row in cursor.fetchall():
            manufacturers[row[1]] = row[0]
        
        suppliers = {}
        cursor.execute("SELECT SupplierID, SupplierName FROM Suppliers")
        for row in cursor.fetchall():
            suppliers[row[1]] = row[0]
        
        count = 0
        for _, row in df.iterrows():
            category_id = categories.get(row['Категория товара'])
            manufacturer_id = manufacturers.get(row['Производитель'])
            supplier_id = suppliers.get(row['Поставщик'])
            
            # Обработка фото
            image_path = None
            if pd.notna(row['Фото']):
                image_path = f"images/{row['Фото']}"
            
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM Products WHERE Article = ?)
                INSERT INTO Products (
                    Article, ProductName, Unit, Price, SupplierID,
                    ManufacturerID, CategoryID, Discount, QuantityOnStock,
                    Description, ImagePath
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                row['Артикул'],
                row['Артикул'], row['Наименование товара'], row['Единица измерения'],
                float(row['Цена']), supplier_id, manufacturer_id, category_id,
                float(row['Действующая скидка']), int(row['Кол-во на складе']),
                row['Описание товара'] if pd.notna(row['Описание товара']) else '',
                image_path
            ))
            count += 1
        
        print(f"  ✓ Добавлено {count} товаров")
    except Exception as e:
        print(f"  ✗ Ошибка при импорте товаров: {e}")

def import_pickup_points(cursor):
    """Импорт пунктов выдачи"""
    print("\n7. Импорт пунктов выдачи...")
    
    try:
        df = pd.read_excel('Пункты выдачи_import.xlsx')
        print(f"  Найдено {len(df)} пунктов выдачи")
        
        count = 0
        for _, row in df.iterrows():
            address = row.iloc[0]
            if pd.notna(address):
                cursor.execute("""
                    IF NOT EXISTS (SELECT 1 FROM PickupPoints WHERE Address = ?)
                    INSERT INTO PickupPoints (Address) VALUES (?)
                """, (address, address))
                count += 1
        
        print(f"  ✓ Добавлено {count} пунктов выдачи")
    except Exception as e:
        print(f"  ✗ Ошибка при импорте пунктов выдачи: {e}")

def import_order_statuses(cursor):
    """Импорт статусов заказов"""
    print("\n8. Импорт статусов заказов...")
    
    statuses = ['Новый', 'Завершен']
    count = 0
    
    for status in statuses:
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM OrderStatuses WHERE StatusName = ?)
            INSERT INTO OrderStatuses (StatusName) VALUES (?)
        """, (status, status))
        count += 1
    
    print(f"  ✓ Добавлено {count} статусов")

def import_orders(cursor):
    """Импорт заказов"""
    print("\n9. Импорт заказов...")
    
    try:
        df = pd.read_excel('Заказ_import.xlsx')
        print(f"  Найдено {len(df)} заказов")
        
        # Получаем справочные данные
        statuses = {}
        cursor.execute("SELECT StatusID, StatusName FROM OrderStatuses")
        for row in cursor.fetchall():
            statuses[row[1]] = row[0]
        
        pickup_points = {}
        cursor.execute("SELECT PickupPointID, Address FROM PickupPoints")
        for row in cursor.fetchall():
            pickup_points[row[1]] = row[0]
        
        users = {}
        cursor.execute("SELECT UserID, FullName FROM Users WHERE RoleID = (SELECT RoleID FROM Roles WHERE RoleName = 'авторизованный клиент')")
        for row in cursor.fetchall():
            users[row[1]] = row[0]
        
        products = {}
        cursor.execute("SELECT ProductID, Article FROM Products")
        for row in cursor.fetchall():
            products[row[1]] = row[0]
        
        count_orders = 0
        for _, row in df.iterrows():
            # Получаем ID адреса
            address_id = None
            if pd.notna(row['Адрес пункта выдачи']):
                address = f"{row['Адрес пункта выдачи']}"
                address_id = pickup_points.get(address)
            
            # Получаем ID пользователя
            user_id = users.get(row['ФИО авторизированного клиента'])
            
            # Получаем ID статуса
            status_id = statuses.get(row['Статус заказа'])
            
            # Обработка дат
            order_date = None
            if pd.notna(row['Дата заказа']):
                try:
                    order_date = pd.to_datetime(row['Дата заказа'])
                except:
                    continue
            
            delivery_date = None
            if pd.notna(row['Дата доставки']):
                try:
                    delivery_date = pd.to_datetime(row['Дата доставки'])
                except:
                    pass
            
            # Вставляем заказ
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM Orders WHERE OrderNumber = ?)
                INSERT INTO Orders (
                    OrderNumber, OrderDate, DeliveryDate, PickupPointID,
                    UserID, StatusID, PickupCode
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                str(row['Номер заказа']),
                str(row['Номер заказа']), order_date, delivery_date,
                address_id, user_id, status_id, str(row['Код для получения'])
            ))
            
            # Получаем ID заказа
            cursor.execute("SELECT SCOPE_IDENTITY()")
            order_id = cursor.fetchone()[0]
            
            # Разбираем артикулы заказа
            if pd.notna(row['Артикул заказа']):
                items = str(row['Артикул заказа']).split(', ')
                for i in range(0, len(items), 2):
                    if i+1 < len(items):
                        article = items[i].strip()
                        quantity = int(items[i+1].strip())
                        
                        product_id = products.get(article)
                        if product_id:
                            cursor.execute("""
                                INSERT INTO OrderDetails (OrderID, ProductID, Quantity)
                                VALUES (?, ?, ?)
                            """, (order_id, product_id, quantity))
            
            count_orders += 1
        
        print(f"  ✓ Добавлено {count_orders} заказов")
    except Exception as e:
        print(f"  ✗ Ошибка при импорте заказов: {e}")
        import traceback
        traceback.print_exc()

def verify_data(cursor):
    """Проверка загруженных данных"""
    print("\n" + "="*50)
    print("ПРОВЕРКА ЗАГРУЖЕННЫХ ДАННЫХ")
    print("="*50)
    
    # Проверка пользователей
    cursor.execute("SELECT COUNT(*) FROM Users")
    users_count = cursor.fetchone()[0]
    print(f"Пользователей: {users_count}")
    
    cursor.execute("SELECT RoleName, COUNT(*) FROM Users u JOIN Roles r ON u.RoleID = r.RoleID GROUP BY RoleName")
    for row in cursor.fetchall():
        print(f"  - {row[0]}: {row[1]}")
    
    # Проверка товаров
    cursor.execute("SELECT COUNT(*) FROM Products")
    products_count = cursor.fetchone()[0]
    print(f"\nТоваров: {products_count}")
    
    cursor.execute("SELECT COUNT(DISTINCT CategoryName) FROM Categories")
    categories_count = cursor.fetchone()[0]
    print(f"Категорий: {categories_count}")
    
    cursor.execute("SELECT COUNT(DISTINCT ManufacturerName) FROM Manufacturers")
    manufacturers_count = cursor.fetchone()[0]
    print(f"Производителей: {manufacturers_count}")
    
    cursor.execute("SELECT COUNT(DISTINCT SupplierName) FROM Suppliers")
    suppliers_count = cursor.fetchone()[0]
    print(f"Поставщиков: {suppliers_count}")
    
    # Проверка заказов
    cursor.execute("SELECT COUNT(*) FROM Orders")
    orders_count = cursor.fetchone()[0]
    print(f"\nЗаказов: {orders_count}")
    
    cursor.execute("SELECT COUNT(*) FROM OrderDetails")
    details_count = cursor.fetchone()[0]
    print(f"Позиций в заказах: {details_count}")
    
    cursor.execute("SELECT COUNT(*) FROM PickupPoints")
    points_count = cursor.fetchone()[0]
    print(f"Пунктов выдачи: {points_count}")

def main():
    """Основная функция"""
    print("="*50)
    print("ИМПОРТ ДАННЫХ В БАЗУ ДАННЫХ ShoeStore")
    print("="*50)
    
    # Подключаемся к базе данных
    conn = connect_to_db()
    if not conn:
        return
    
    cursor = conn.cursor()
    
    try:
        # Последовательный импорт данных
        import_roles(cursor)
        import_users(cursor)
        import_categories(cursor)
        import_manufacturers(cursor)
        import_suppliers(cursor)
        import_products(cursor)
        import_pickup_points(cursor)
        import_order_statuses(cursor)
        import_orders(cursor)
        
        # Сохраняем изменения
        conn.commit()
        
        # Проверяем результат
        verify_data(cursor)
        
        print("\n" + "="*50)
        print("ИМПОРТ УСПЕШНО ЗАВЕРШЕН!")
        print("="*50)
        
    except Exception as e:
        print(f"\n✗ Ошибка при импорте данных: {e}")
        conn.rollback()
        import traceback
        traceback.print_exc()
    
    finally:
        cursor.close()
        conn.close()
        print("\nПодключение к базе данных закрыто")

if __name__ == "__main__":
    main()