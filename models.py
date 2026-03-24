class User:
    def __init__(self, user_id, full_name, login, password, role_id, role_name):
        self.id = user_id
        self.full_name = full_name
        self.login = login
        self.password = password
        self.role_id = role_id
        self.role_name = role_name

class Product:
    def __init__(self, product_id, article, name, unit, price, supplier, manufacturer,
                 category, discount, quantity, description, image_path):
        self.id = product_id
        self.article = article
        self.name = name
        self.unit = unit
        self.price = price
        self.supplier = supplier
        self.manufacturer = manufacturer
        self.category = category
        self.discount = discount
        self.quantity = quantity
        self.description = description
        self.image_path = image_path

    def final_price(self):
        return self.price * (1 - self.discount / 100)
