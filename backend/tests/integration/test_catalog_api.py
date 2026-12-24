"""API xem sản phẩm và công thức"""


def test_list_and_search_products(client):
    page = client.get("/api/products?pageSize=5").json()
    assert page["total"] == 14 and len(page["items"]) == 5
    assert client.get("/api/products?search=nam rom").json()["items"][0]["code"] == "NR01"
    assert [p["code"] for p in client.get("/api/products?search=bn01").json()["items"]] == ["BN01"]


def test_filter_products(client):
    dry = client.get("/api/products?category=KHO").json()["items"]
    assert {p["code"] for p in dry} == {"MN01", "NT01", "LC01"}
    hotpot = client.get("/api/products?tag=nau-lau&pageSize=50").json()["items"]
    assert "KC01" in {p["code"] for p in hotpot}
    prices = [p["min_price"] for p in client.get("/api/products?sort=price_asc&pageSize=50").json()["items"]]
    assert prices == sorted(prices)


def test_product_detail(client):
    product = client.get("/api/products/BN01").json()
    assert [v["label"] for v in product["variants"]] == ["200g", "500g", "1kg"]
    assert product["mushroom"]["nutrition"] and product["mushroom"]["recipes"]
    assert client.get(f"/api/products/{product['id']}").json()["code"] == "BN01"


def test_missing_product_returns_problem_details(client):
    response = client.get("/api/products/ZZ99")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert set(response.json()) == {"type", "title", "status", "detail"}


def test_recipes_link_to_products(client):
    recipes = client.get("/api/recipes").json()
    assert len(recipes) == 11
    assert all(r["products"] for r in recipes)


def test_health_and_docs(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200
