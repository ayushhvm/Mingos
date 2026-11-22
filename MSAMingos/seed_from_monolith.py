"""Copy the monolith Mingos database into the four service databases.

Safe to re-run: it skips a service database that already has rows.
"""
import MySQLdb

HOST = '127.0.0.1'
USER = 'root'
PASSWORD = 'VAri@1234'
SOURCE = 'Mingos'


def connect(db=None):
    return MySQLdb.connect(
        host=HOST, user=USER, passwd=PASSWORD, port=3306,
        db=db, charset='utf8mb4',
    )


def count(cur, table):
    cur.execute(f'SELECT COUNT(*) FROM {table}')
    return cur.fetchone()[0]


def main():
    src = connect(SOURCE)
    scur = src.cursor()

    scur.execute('SELECT category_id, name, description FROM mingos_menucategory')
    categories = scur.fetchall()
    scur.execute(
        'SELECT menu_item_id, name, price, is_available, spice_level, is_vegetarian, category_id '
        'FROM mingos_menuitem'
    )
    items = scur.fetchall()
    scur.execute(
        'SELECT ingredient_id, name, unit_of_measure, current_stock_qty, safety_stock_qty, '
        'reorder_level, is_perishable, status FROM mingos_ingredient'
    )
    ingredients = scur.fetchall()
    scur.execute('SELECT quantity_required, ingredient_id, menu_item_id FROM mingos_recipe')
    recipes = scur.fetchall()
    scur.execute(
        'SELECT order_id, order_datetime, order_type, order_status, payment_mode, total_amount '
        'FROM mingos_customerorder'
    )
    orders = scur.fetchall()
    scur.execute(
        'SELECT quantity, unit_price, line_amount, customer_order_id, menu_item_id FROM mingos_orderitem'
    )
    order_items = scur.fetchall()
    src.close()

    item_by_id = {row[0]: row for row in items}
    category_by_id = {row[0]: row[1] for row in categories}
    ingredient_by_id = {row[0]: row for row in ingredients}

    menu = connect('mingos_menu')
    mcur = menu.cursor()
    if count(mcur, 'menu_category') == 0:
        mcur.executemany(
            'INSERT INTO menu_category (category_id, name, description) VALUES (%s, %s, %s)',
            categories,
        )
        mcur.executemany(
            'INSERT INTO menu_item (menu_item_id, name, price, is_available, spice_level, '
            'is_vegetarian, category_id) VALUES (%s, %s, %s, %s, %s, %s, %s)',
            items,
        )
        menu.commit()
        print(f'menu: {len(categories)} categories, {len(items)} items')
    else:
        print('menu: already seeded')
    menu.close()

    inv = connect('mingos_inventory')
    icur = inv.cursor()
    if count(icur, 'ingredient') == 0:
        icur.executemany(
            'INSERT INTO ingredient (ingredient_id, name, unit_of_measure, current_stock_qty, '
            'safety_stock_qty, reorder_level, is_perishable, status) '
            'VALUES (%s, %s, %s, %s, %s, %s, %s, %s)',
            ingredients,
        )
        inv.commit()
        print(f'inventory: {len(ingredients)} ingredients')
    else:
        print('inventory: already seeded')
    inv.close()

    rec = connect('mingos_recipe')
    rcur = rec.cursor()
    if count(rcur, 'recipe_recipe') == 0:
        rows = []
        for qty, ingredient_id, menu_item_id in recipes:
            ingredient = ingredient_by_id.get(ingredient_id)
            name = ingredient[1] if ingredient else f'Ingredient {ingredient_id}'
            unit = ingredient[2] if ingredient else ''
            rows.append((menu_item_id, ingredient_id, name, unit, qty))
        rcur.executemany(
            'INSERT INTO recipe_recipe (menu_item_id, ingredient_id, ingredient_name, '
            'unit_of_measure, quantity_required) VALUES (%s, %s, %s, %s, %s)',
            rows,
        )
        rec.commit()
        print(f'recipe: {len(rows)} rows')
    else:
        print('recipe: already seeded')
    rec.close()

    orders_db = connect('mingos_orders')
    ocur = orders_db.cursor()
    if count(ocur, 'orders_customerorder') == 0:
        ocur.executemany(
            'INSERT INTO orders_customerorder (order_id, order_datetime, order_type, order_status, '
            'payment_mode, total_amount) VALUES (%s, %s, %s, %s, %s, %s)',
            orders,
        )
        item_rows = []
        for qty, unit_price, line_amount, order_id, menu_item_id in order_items:
            item = item_by_id.get(menu_item_id)
            name = item[1] if item else f'Item {menu_item_id}'
            category = category_by_id.get(item[6], 'Uncategorized') if item else 'Uncategorized'
            item_rows.append((menu_item_id, name, category, qty, unit_price, line_amount, order_id))
        ocur.executemany(
            'INSERT INTO orders_orderitem (menu_item_id, menu_item_name, category_name, quantity, '
            'unit_price, line_amount, customer_order_id) VALUES (%s, %s, %s, %s, %s, %s, %s)',
            item_rows,
        )
        orders_db.commit()
        print(f'orders: {len(orders)} orders, {len(item_rows)} lines')
    else:
        print('orders: already seeded')
    orders_db.close()


if __name__ == '__main__':
    main()
