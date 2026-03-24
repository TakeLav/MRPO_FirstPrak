import pyodbc
import pandas as pd
from datetime import datetime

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

def clear_orders(cursor):
    """Очистка таблиц заказов (опционально)"""
    answer = input("\nОчистить существующие заказы? (y/n): ")
    if answer.lower() == 'y':
        cursor.execute("DELETE FROM OrderDetails")
        cursor.execute("DELETE FROM Orders")
        print("  ✓ Таблицы Orders и OrderDetails очищены")

def import_orders(cursor):
    """Импорт заказов из Excel"""
    print("\n" + "="*50)
    print("ИМПОРТ ЗАКАЗОВ")
    print("="*50)
    
    try:
        # Чтение Excel файла
        df = pd.read_excel('Заказ_import.xlsx')
        print(f"\nНайдено {len(df)} заказов в файле")
        
        # Получаем справочные данные из базы
        print("\nЗагрузка справочных данных...")
        
        # Статусы заказов
        statuses = {}
        cursor.execute("SELECT StatusID, StatusName FROM OrderStatuses")
        for row in cursor.fetchall():
            statuses[row[1]] = row[0]
        print(f"  - Статусы: {list(statuses.keys())}")
        
        # Пункты выдачи
        pickup_points = {}
        cursor.execute("SELECT PickupPointID, Address FROM PickupPoints")
        for row in cursor.fetchall():
            pickup_points[row[1]] = row[0]
        print(f"  - Пунктов выдачи: {len(pickup_points)}")
        
        # Пользователи (только авторизованные клиенты)
        users = {}
        cursor.execute("""
            SELECT UserID, FullName 
            FROM Users 
            WHERE RoleID = (SELECT RoleID FROM Roles WHERE RoleName = 'авторизованный клиент')
        """)
        for row in cursor.fetchall():
            users[row[1]] = row[0]
        print(f"  - Клиентов: {len(users)}")
        
        # Товары
        products = {}
        cursor.execute("SELECT ProductID, Article FROM Products")
        for row in cursor.fetchall():
            products[row[1]] = row[0]
        print(f"  - Товаров: {len(products)}")
        
        # Импорт заказов
        print("\nИмпорт заказов...")
        orders_added = 0
        orders_skipped = 0
        details_added = 0
        
        for index, row in df.iterrows():
            order_number = str(row['Номер заказа'])
            
            # Проверяем, существует ли уже заказ
            cursor.execute("SELECT COUNT(*) FROM Orders WHERE OrderNumber = ?", (order_number,))
            if cursor.fetchone()[0] > 0:
                print(f"  [{index+1}] Заказ №{order_number} уже существует, пропускаем")
                orders_skipped += 1
                continue
            
            # Получаем ID адреса
            address = row['Адрес пункта выдачи']
            address_id = None
            if pd.notna(address):
                # Формируем полный адрес
                if isinstance(address, (int, float)):
                    address = str(int(address))
                else:
                    address = str(address)
                address_id = pickup_points.get(address)
                
                if not address_id:
                    print(f"  ВНИМАНИЕ: Адрес '{address}' не найден в справочнике")
                    continue
            
            # Получаем ID пользователя
            client_name = row['ФИО авторизированного клиента']
            user_id = None
            if pd.notna(client_name):
                user_id = users.get(client_name)
                if not user_id:
                    print(f"  ВНИМАНИЕ: Клиент '{client_name}' не найден")
                    continue
            
            # Получаем ID статуса
            status_name = row['Статус заказа']
            status_id = None
            if pd.notna(status_name):
                status_id = statuses.get(status_name)
                if not status_id:
                    print(f"  ВНИМАНИЕ: Статус '{status_name}' не найден")
                    continue
            
            # Обработка дат
            order_date = None
            if pd.notna(row['Дата заказа']):
                try:
                    # Пробуем разные форматы даты
                    if isinstance(row['Дата заказа'], str):
                        if '.' in row['Дата заказа']:
                            order_date = datetime.strptime(row['Дата заказа'], "%d.%m.%Y")
                        else:
                            order_date = pd.to_datetime(row['Дата заказа'])
                    else:
                        order_date = pd.to_datetime(row['Дата заказа'])
                except Exception as e:
                    print(f"  ВНИМАНИЕ: Ошибка при парсинге даты заказа: {e}")
                    continue
            
            delivery_date = None
            if pd.notna(row['Дата доставки']):
                try:
                    if isinstance(row['Дата доставки'], str):
                        if '.' in row['Дата доставки']:
                            delivery_date = datetime.strptime(row['Дата доставки'], "%d.%m.%Y")
                        else:
                            delivery_date = pd.to_datetime(row['Дата доставки'])
                    else:
                        delivery_date = pd.to_datetime(row['Дата доставки'])
                except Exception as e:
                    print(f"  ВНИМАНИЕ: Ошибка при парсинге даты доставки: {e}")
            
            # Получаем код получения
            pickup_code = str(row['Код для получения']) if pd.notna(row['Код для получения']) else None
            
            # Вставляем заказ
            try:
                cursor.execute("""
                    INSERT INTO Orders (
                        OrderNumber, OrderDate, DeliveryDate, PickupPointID,
                        UserID, StatusID, PickupCode
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    order_number, order_date, delivery_date,
                    address_id, user_id, status_id, pickup_code
                ))
                
                # Получаем ID созданного заказа
                cursor.execute("SELECT SCOPE_IDENTITY()")
                order_id = cursor.fetchone()[0]
                orders_added += 1
                print(f"  [{index+1}] Заказ №{order_number} добавлен (ID: {order_id})")
                
                # Разбираем артикулы заказа
                if pd.notna(row['Артикул заказа']):
                    items_str = str(row['Артикул заказа'])
                    # Парсим строку вида "А112Т4, 2, F635R4, 2"
                    items = [x.strip() for x in items_str.split(',')]
                    
                    for i in range(0, len(items), 2):
                        if i + 1 < len(items):
                            article = items[i]
                            try:
                                quantity = int(items[i + 1])
                            except ValueError:
                                print(f"    Ошибка: неверное количество для артикула {article}")
                                continue
                            
                            product_id = products.get(article)
                            if product_id:
                                cursor.execute("""
                                    INSERT INTO OrderDetails (OrderID, ProductID, Quantity)
                                    VALUES (?, ?, ?)
                                """, (order_id, product_id, quantity))
                                details_added += 1
                                print(f"    + Товар: {article}, количество: {quantity}")
                            else:
                                print(f"    ВНИМАНИЕ: Товар с артикулом {article} не найден")
                
            except Exception as e:
                print(f"  ОШИБКА при добавлении заказа №{order_number}: {e}")
                continue
        
        print(f"\n" + "="*50)
        print(f"РЕЗУЛЬТАТЫ ИМПОРТА:")
        print(f"  - Добавлено заказов: {orders_added}")
        print(f"  - Пропущено заказов: {orders_skipped}")
        print(f"  - Добавлено позиций: {details_added}")
        print("="*50)
        
    except Exception as e:
        print(f"\n✗ Ошибка при импорте заказов: {e}")
        import traceback
        traceback.print_exc()

def verify_orders(cursor):
    """Проверка загруженных заказов"""
    print("\n" + "="*50)
    print("ПРОВЕРКА ЗАГРУЖЕННЫХ ЗАКАЗОВ")
    print("="*50)
    
    # Общая статистика
    cursor.execute("SELECT COUNT(*) FROM Orders")
    orders_count = cursor.fetchone()[0]
    print(f"\nВсего заказов: {orders_count}")
    
    cursor.execute("SELECT COUNT(*) FROM OrderDetails")
    details_count = cursor.fetchone()[0]
    print(f"Всего позиций: {details_count}")
    
    # Статистика по статусам
    print("\nСтатистика по статусам:")
    cursor.execute("""
        SELECT os.StatusName, COUNT(*) 
        FROM Orders o
        JOIN OrderStatuses os ON o.StatusID = os.StatusID
        GROUP BY os.StatusName
    """)
    for row in cursor.fetchall():
        print(f"  - {row[0]}: {row[1]}")
    
    # Последние 5 заказов
    print("\nПоследние 5 добавленных заказов:")
    cursor.execute("""
        SELECT TOP 5 o.OrderNumber, o.OrderDate, u.FullName, os.StatusName
        FROM Orders o
        JOIN Users u ON o.UserID = u.UserID
        JOIN OrderStatuses os ON o.StatusID = os.StatusID
        ORDER BY o.OrderID DESC
    """)
    for row in cursor.fetchall():
        print(f"  №{row[0]} | {row[1]} | {row[2]} | {row[3]}")
    
    # Пример состава заказа
    print("\nПример состава заказа (первый заказ):")
    cursor.execute("""
        SELECT TOP 1 o.OrderID, o.OrderNumber
        FROM Orders o
        ORDER BY o.OrderID
    """)
    first_order = cursor.fetchone()
    if first_order:
        cursor.execute("""
            SELECT o.OrderNumber, p.Article, p.ProductName, od.Quantity
            FROM Orders o
            JOIN OrderDetails od ON o.OrderID = od.OrderID
            JOIN Products p ON od.ProductID = p.ProductID
            WHERE o.OrderID = ?
        """, (first_order[0],))
        for row in cursor.fetchall():
            print(f"  Заказ №{row[0]}: {row[1]} - {row[2]} - {row[3]} шт.")

def main():
    """Основная функция"""
    print("="*50)
    print("ИМПОРТ ЗАКАЗОВ В БАЗУ ДАННЫХ ShoeStore")
    print("="*50)
    
    # Проверка наличия Excel файла
    try:
        df_test = pd.read_excel('Заказ_import.xlsx')
        print(f"\n✓ Файл Заказ_import.xlsx найден, содержит {len(df_test)} записей")
    except FileNotFoundError:
        print("\n✗ Файл Заказ_import.xlsx не найден!")
        print("  Убедитесь, что файл находится в той же папке, что и скрипт")
        return
    except Exception as e:
        print(f"\n✗ Ошибка при чтении файла: {e}")
        return
    
    # Подключаемся к базе данных
    conn = connect_to_db()
    if not conn:
        return
    
    cursor = conn.cursor()
    
    try:
        # Очистка существующих заказов (опционально)
        clear_orders(cursor)
        
        # Импорт заказов
        import_orders(cursor)
        
        # Сохраняем изменения
        conn.commit()
        
        # Проверяем результат
        verify_orders(cursor)
        
        print("\n" + "="*50)
        print("ИМПОРТ ЗАКАЗОВ УСПЕШНО ЗАВЕРШЕН!")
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