import io
import sqlite3
from datetime import datetime
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

DB_PATH = 'skincare.db'

def get_connection(db_path=DB_PATH):
    """Creates a database connection."""
    return sqlite3.connect(db_path, check_same_thread=False)

def fetch_data(query, params=()):
    """Executes a SQL query and closes the connection cleanly."""
    conn = get_connection()
    try:
        df = pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()
    return df

def get_system_counts():
    """Returns database record counts and closes the connection cleanly."""
    conn = get_connection()
    try:
        counts = {
            'products': int(pd.read_sql_query('SELECT COUNT(*) AS total FROM product', conn).iloc[0, 0]),
            'categories': int(pd.read_sql_query('SELECT COUNT(*) AS total FROM category', conn).iloc[0, 0]),
            'types': int(pd.read_sql_query('SELECT COUNT(*) AS total FROM skin_type', conn).iloc[0, 0]),
            'issues': int(pd.read_sql_query('SELECT COUNT(*) AS total FROM skin_issue', conn).iloc[0, 0]),
        }
    finally:
        conn.close()
    return counts

def get_recommendations(skin_type_id, issue_id):
    """Queries recommendations matched by skin type and issue."""
    query = '''
        SELECT
            p.product_id,
            p.product_name,
            p.brand,
            c.category_name,
            p.description,
            GROUP_CONCAT(DISTINCT i.ingredient_name) AS active_ingredients
        FROM product p
        JOIN category c ON p.category_id = c.category_id
        JOIN product_skin_type pst ON p.product_id = pst.product_id
        JOIN product_skin_issue psi ON p.product_id = psi.product_id
        LEFT JOIN product_ingredient pi ON p.product_id = pi.product_id
        LEFT JOIN ingredient i ON pi.ingredient_id = i.ingredient_id
        WHERE pst.skin_type_id = ? AND psi.issue_id = ?
        GROUP BY p.product_id, p.product_name, p.brand, c.category_name, p.description, c.category_id
        ORDER BY c.category_id ASC, p.product_name ASC
    '''
    return fetch_data(query, (skin_type_id, issue_id))

def generate_pdf(user_name, skin_type, skin_issue, selected_results_df):
    """Generates a downloadable PDF brief for selected products."""
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Header Title
    page.setFont('Helvetica-Bold', 22)
    page.setFillColorRGB(0.18, 0.35, 0.36)
    page.drawString(50, height - 60, 'Skinalyze Skincare Brief')
    page.setStrokeColorRGB(0.18, 0.35, 0.36)
    page.setLineWidth(2)
    page.line(50, height - 70, width - 50, height - 70)

    # Metadata Profile
    page.setFont('Helvetica', 10)
    page.setFillColorRGB(0.15, 0.2, 0.28)
    page.drawString(50, height - 95, f'Date generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}')
    page.drawString(50, height - 110, f'Profile name: {user_name}')
    page.drawString(50, height - 125, f'Skin type: {skin_type}')
    page.drawString(50, height - 140, f'Primary concern: {skin_issue}')

    # Products List Header
    page.setFont('Helvetica-Bold', 14)
    page.drawString(50, height - 170, 'Recommended products')
    y = height - 190

    if selected_results_df.empty:
        page.setFont('Helvetica', 11)
        page.drawString(50, y, 'No products selected for export.')
    else:
        for _, row in selected_results_df.iterrows():
            # Create a new page if reaching bottom margin
            if y < 90:
                page.showPage()
                y = height - 50

            page.setFont('Helvetica-Bold', 11)
            page.drawString(50, y, str(row['product_name']))
            y -= 14

            page.setFont('Helvetica', 9)
            brand_text = f"Brand: {row['brand']}" if pd.notna(row.get('brand')) else 'Brand: Standard formula'
            page.drawString(56, y, brand_text)
            y -= 12

            page.drawString(56, y, f"Category: {row['category_name']}")
            y -= 12

            # Truncate ingredients if too long to prevent off-screen printing
            ingredients = row['active_ingredients'] if pd.notna(row['active_ingredients']) else 'Not listed'
            if len(ingredients) > 85:
                ingredients = ingredients[:82].rstrip() + '...'
            page.drawString(56, y, f"Key ingredients: {ingredients}")
            y -= 12

            # Truncate description if too long
            description = row['description'] if pd.notna(row['description']) else 'Description unavailable.'
            if len(description) > 90:
                description = description[:87].rstrip() + '...'
            page.drawString(56, y, f"{description}")
            y -= 18

    page.showPage()
    page.save()
    buffer.seek(0)
    return buffer.getvalue()