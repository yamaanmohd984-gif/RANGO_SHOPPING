from flask import Flask, render_template, redirect, Response, abort
import sqlite3
import os

app = Flask(__name__)

# ---------------- Settings ----------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
BASE_URL = os.environ.get("SITE_URL", "https://my-shop-61q8.onrender.com").rstrip("/")

# Database: pehle root wali rango.db, phir static/database wali. Kuch na mile to root mein banegi.
_DB_CANDIDATES = [
    os.path.join(BASE_DIR, "rango.db"),
    os.path.join(BASE_DIR, "static", "database", "rango.db"),
]
DATABASE = next((p for p in _DB_CANDIDATES if os.path.exists(p)), _DB_CANDIDATES[0])


def template_exists(name):
    return os.path.exists(os.path.join(BASE_DIR, "templates", name))


def auto_init_db():
    """Database file na ho to table aur sample products bana deta hai."""
    if os.path.exists(DATABASE):
        return
    conn = sqlite3.connect(DATABASE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price TEXT,
            image TEXT,
            description TEXT,
            affiliate_link TEXT
        )""")
    samples = [
        ("Luxury Sneakers", "Men", "₹3999", "men_shoes.jpg", "Premium luxury footwear", "#"),
        ("Designer Dress", "Women", "₹4999", "women_dress.jpg", "Elegant fashion collection", "#"),
        ("Kids Premium Wear", "Kids", "₹1999", "kids_clothes.jpg", "Comfortable kids fashion", "#"),
    ]
    conn.executemany(
        "INSERT INTO products (name,category,price,image,description,affiliate_link) VALUES (?,?,?,?,?,?)",
        samples,
    )
    conn.commit()
    conn.close()


auto_init_db()


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- Database wale pages ----------------
@app.route("/")
def home():
    conn = get_db_connection()
    products = conn.execute("SELECT * FROM products LIMIT 6").fetchall()
    conn.close()
    return render_template("index.html", products=products)


def category_page(category, template):
    conn = get_db_connection()
    products = conn.execute("SELECT * FROM products WHERE category=?", (category,)).fetchall()
    conn.close()
    return render_template(template, products=products)


@app.route("/men")
def men():
    return category_page("Men", "men.html")


@app.route("/women")
def women():
    return category_page("Women", "women.html")


@app.route("/kids")
def kids():
    return category_page("Kids", "kids.html")


@app.route("/product/<int:id>")
def product(id):
    conn = get_db_connection()
    item = conn.execute("SELECT * FROM products WHERE id=?", (id,)).fetchone()
    conn.close()
    if item is None:
        abort(404)
    return render_template("product.html", product=item)


# ---------------- Simple template pages ----------------
# URL -> template file. Naya page jodna ho to bas yahan ek line add karein.
PAGES = {
    "/wishlist": "wishlist.html",
    "/offers": "offers.html",
    "/about": "about.html",
    "/contact": "contact.html",
    "/privacy": "privacy.html",
    "/terms": "terms.html",
    "/about-fabric": "about_fabric.html",
    # Men
    "/men-fashion": "Men's-fashion.html",
    "/lower-fashion": "lower-fashion.html",
    "/tshirts": "tshirts.html",
    "/shirts": "shirts.html",
    "/jackets": "jackets.html",
    "/shoes": "shoes.html",
    "/watches": "watches.html",
    "/wallet-belts": "wallet-belts.html",
    "/perfumes": "perfumes.html",
    "/sunglasses": "sunglasses.html",
    "/jewellery": "jewellery.html",
    # Women
    "/w-dresses": "w-dresses.html",
    "/w-tops": "w-tops.html",
    "/w-tshirts": "w-tshirts.html",
    "/w-shirts": "w-shirts.html",
    "/w-jeans": "w-jeans.html",
    "/w-jackets": "w-jackets.html",
    "/w-heels": "w-heels.html",
    "/w-handbags": "w-handbags.html",
    "/w-watches": "w-watches.html",
    "/w-jewellery": "w-jewellery.html",
    "/w-perfumes": "w-perfumes.html",
    "/w-sunglasses": "w-sunglasses.html",
    # Kids
    "/kids-tshirts": "kids-tshirts.html",
    "/kids-shirts": "kids-shirts.html",
    "/kids-jeans": "kids-jeans.html",
    "/kids-jackets": "kids-jackets.html",
    "/kids-shoes": "kids-shoes.html",
    "/kids-watches": "kids-watches.html",
    "/kids-backpacks": "kids-backpacks.html",
    "/kids-toys": "kids-toys.html",
    "/kids-accessories": "kids-accessories.html",
    "/kids-sunglasses": "kids-sunglasses.html",
}


def make_view(template):
    def view():
        return render_template(template)
    return view


for path, template in PAGES.items():
    if template_exists(template):
        endpoint = "page_" + path.strip("/").replace("-", "_")
        app.add_url_rule(path, endpoint=endpoint, view_func=make_view(template))
    else:
        print(f"WARNING: templates/{template} nahi mili, {path} route nahi bana")


# ---------------- Purane / galat URL ko sahi URL par bhejna (301) ----------------
@app.route("/privacy-policy")
def privacy_policy_redirect():
    return redirect("/privacy", code=301)


@app.route("/Men-fashion")
def men_fashion_redirect():
    return redirect("/men-fashion", code=301)


# ---------------- SEO: sitemap.xml aur robots.txt ----------------
SITEMAP_SKIP = {"/wishlist"}  # is page par index karne layak content nahi hai


@app.route("/sitemap.xml")
def sitemap():
    paths = ["/", "/about-fabric", "/men", "/women", "/kids"]
    paths += [p for p, t in PAGES.items() if p not in SITEMAP_SKIP and template_exists(t)]

    try:
        conn = get_db_connection()
        ids = [r["id"] for r in conn.execute("SELECT id FROM products").fetchall()]
        conn.close()
        paths += [f"/product/{i}" for i in ids]
    except sqlite3.Error:
        pass

    paths = list(dict.fromkeys(paths))  # duplicate hatao, order same rahe

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for p in paths:
        lines.append(f"  <url><loc>{BASE_URL}{p}</loc></url>")
    lines.append("</urlset>")
    return Response("\n".join(lines), mimetype="application/xml")


@app.route("/robots.txt")
def robots_txt():
    body = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /wishlist\n\n"
        f"Sitemap: {BASE_URL}/sitemap.xml\n"
    )
    return Response(body, mimetype="text/plain")


# ---------------- Errors ----------------
@app.errorhandler(404)
def page_not_found(error):
    if template_exists("404.html"):
        return render_template("404.html"), 404
    return "Page not found", 404


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
