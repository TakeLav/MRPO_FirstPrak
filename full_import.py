import pyodbc
from datetime import datetime
import pandas as pd

# Подключение к базе данных
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=ShoeStore;"
    "Trusted_Connection=yes;"
)
cursor = conn.cursor()

print("Начинаем полный импорт данных...")

# 1. Импорт ролей
print("\n1. Импорт ролей...")
roles = ['администратор', 'менеджер', 'авторизованный клиент', 'гость']
for role in roles:
    cursor.execute("IF NOT EXISTS (SELECT 1 FROM Roles WHERE RoleName = ?) INSERT INTO Roles (RoleName) VALUES (?)", (role, role))
conn.commit()

# 2. Импорт пользователей
print("\n2. Импорт пользователей...")
users_data = [
    ('Никифорова Весения Николаевна', '94d5ous@gmail.com', 'uzWC67', 'администратор'),
    ('Сазонов Руслан Германович', 'uth4iz@mail.com', '2L6KZG', 'администратор'),
    ('Одинцов Серафим Артёмович', 'yzls62@outlook.com', 'JlFRCZ', 'администратор'),
    ('Степанов Михаил Артёмович', '1diph5e@tutanota.com', '8ntwUp', 'менеджер'),
    ('Ворсин Петр Евгеньевич', 'tjde7c@yahoo.com', 'YOyhfR', 'менеджер'),
    ('Старикова Елена Павловна', 'wpmrc3do@tutanota.com', 'RSbvHv', 'менеджер'),
    ('Михайлюк Анна Вячеславовна', '5d4zbu@tutanota.com', 'rwVDh9', 'авторизованный клиент'),
    ('Ситдикова Елена Анатольевна', 'ptec8ym@yahoo.com', 'LdNyos', 'авторизованный клиент'),
    ('Ворсин Петр Евгеньевич', '1qz4kw@mail.com', 'gynQMT', 'авторизованный клиент'),
    ('Старикова Елена Павловна', '4np6se@mail.com', 'AtnDjr', 'авторизованный клиент')
]

for full_name, login, password, role_name in users_data:
    cursor.execute("SELECT RoleID FROM Roles WHERE RoleName = ?", (role_name,))
    role_id = cursor.fetchone()[0]
    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM Users WHERE Login = ?)
        INSERT INTO Users (FullName, Login, Password, RoleID) VALUES (?, ?, ?, ?)
    """, (login, full_name, login, password, role_id))
conn.commit()

# 3. Импорт категорий товаров
print("\n3. Импорт категорий...")
categories = ['Женская обувь', 'Мужская обувь']
for category in categories:
    cursor.execute("IF NOT EXISTS (SELECT 1 FROM Categories WHERE CategoryName = ?) INSERT INTO Categories (CategoryName) VALUES (?)", (category, category))

# 4. Импорт производителей
print("\n4. Импорт производителей...")
manufacturers = ['Kari', 'Marco Tozzi', 'Рос', 'Rieker', 'Alessio Nesca', 'CROSBY']
for manufacturer in manufacturers:
    cursor.execute("IF NOT EXISTS (SELECT 1 FROM Manufacturers WHERE ManufacturerName = ?) INSERT INTO Manufacturers (ManufacturerName) VALUES (?)", (manufacturer, manufacturer))

# 5. Импорт поставщиков
print("\n5. Импорт поставщиков...")
suppliers = ['Kari', 'Обувь для вас']
for supplier in suppliers:
    cursor.execute("IF NOT EXISTS (SELECT 1 FROM Suppliers WHERE SupplierName = ?) INSERT INTO Suppliers (SupplierName) VALUES (?)", (supplier, supplier))

conn.commit()

# 6. Импорт товаров
print("\n6. Импорт товаров...")

# Загрузка данных из Excel (нужно установить pandas: pip install pandas openpyxl)
try:
    df = pd.read_excel('Tovar.xlsx')
    
    for _, row in df.iterrows():
        # Получаем ID по названиям
        cursor.execute("SELECT CategoryID FROM Categories WHERE CategoryName = ?", (row['Категория товара'],))
        category_id = cursor.fetchone()[0] if cursor.rowcount > 0 else None
        
        cursor.execute("SELECT ManufacturerID FROM Manufacturers WHERE ManufacturerName = ?", (row['Производитель'],))
        manufacturer_id = cursor.fetchone()[0] if cursor.rowcount > 0 else None
        
        cursor.execute("SELECT SupplierID FROM Suppliers WHERE SupplierName = ?", (row['Поставщик'],))
        supplier_id = cursor.fetchone()[0] if cursor.rowcount > 0 else None
        
        # Вставляем товар
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM Products WHERE Article = ?)
            INSERT INTO Products (Article, ProductName, Unit, Price, SupplierID, 
                                 ManufacturerID, CategoryID, Discount, 
                                 QuantityOnStock, Description, ImagePath)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row['Артикул'],
            row['Артикул'], row['Наименование товара'], row['Единица измерения'], 
            row['Цена'], supplier_id, manufacturer_id, category_id,
            row['Действующая скидка'], row['Кол-во на складе'], 
            row['Описание товара'], f"{row['Артикул']}.jpg" if not pd.isna(row['Фото']) else None
        ))
    conn.commit()
    print("Товары успешно импортированы")
except Exception as e:
    print(f"Ошибка при импорте товаров: {e}")

# 7. Импорт пунктов выдачи
print("\n7. Импорт пунктов выдачи...")
try:
    df = pd.read_excel('Пункты выдачи_import.xlsx')
    for _, row in df.iterrows():
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM PickupPoints WHERE Address = ?)
            INSERT INTO PickupPoints (Address) VALUES (?)
        """, (row.iloc[0], row.iloc[0]))
    conn.commit()
    print("Пункты выдачи успешно импортированы")
except Exception as e:
    print(f"Ошибка при импорте пунктов выдачи: {e}")

# 8. Импорт статусов заказов
print("\n8. Импорт статусов заказов...")
statuses = ['Новый', 'Завершен']
for status in statuses:
    cursor.execute("IF NOT EXISTS (SELECT 1 FROM OrderStatuses WHERE StatusName = ?) INSERT INTO OrderStatuses (StatusName) VALUES (?)", (status, status))
conn.commit()

print("\n" + "="*50)
print("ИМПОРТ ЗАВЕРШЕН УСПЕШНО!")
print("="*50)

cursor.close()
conn.close()