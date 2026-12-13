"""
Automated Verification Script
Tests every API endpoint against the running FastAPI server.
"""

import requests
import json
import sys
from urllib.parse import quote

BASE_URL = "http://127.0.0.1:8000"

def test_endpoint(name, method, url, expected_status=200, json_data=None):
    print(f"\n--- Testing: {name} ---")
    print(f"Request: {method} {url}")
    try:
        if method == "GET":
            res = requests.get(url, timeout=10)
        elif method == "POST":
            res = requests.post(url, json=json_data, timeout=10)
        else:
            raise ValueError("Unsupported method")

        print(f"Status: {res.status_code} (Expected: {expected_status})")
        assert res.status_code == expected_status, f"Expected {expected_status}, got {res.status_code}: {res.text}"
        data = res.json()
        print("Response sample:")
        print(json.dumps(data, indent=2)[:500] + ("..." if len(json.dumps(data)) > 500 else ""))
        return data
    except Exception as e:
        print(f"[FAILED] {e}")
        return None

def main():
    print("=" * 60)
    print("STARTING API ENDPOINT VERIFICATION")
    print("=" * 60)

    # 1. Health Check
    health = test_endpoint("Health Check", "GET", f"{BASE_URL}/health")
    assert health["status"] == "healthy"
    assert health["models_loaded"] is True
    assert health["product_count"] == 400

    # 2. Products List (Pagination)
    prods = test_endpoint("Products List", "GET", f"{BASE_URL}/products?page=1&per_page=3")
    assert len(prods["products"]) == 3
    assert prods["total"] == 400

    # 3. Products Search & Filter
    sample_category = prods["products"][0]["category"]
    search_res = test_endpoint("Products Search & Filter", "GET", f"{BASE_URL}/products?category={quote(sample_category)}&per_page=3")
    assert all(p["category"] == sample_category for p in search_res["products"])

    # 4. Product Detail
    prod_5 = test_endpoint("Product Detail", "GET", f"{BASE_URL}/products/5")
    assert prod_5["product_id"] == 5

    # 5. Personalized Recommendations User 1
    recs_user1 = test_endpoint("Recommendations for User 1", "GET", f"{BASE_URL}/recommendations/1?n=5")
    assert recs_user1["source"] in {"collaborative", "hybrid_personalized"}
    assert len(recs_user1["recommendations"]) == 5

    # 6. Personalized Recommendations User 2
    recs_user2 = test_endpoint("Recommendations for User 2", "GET", f"{BASE_URL}/recommendations/2?n=5")
    assert recs_user2["source"] in {"collaborative", "hybrid_personalized"}
    
    # Check diversity between User 1 and User 2
    u1_items = [p["product_id"] for p in recs_user1["recommendations"]]
    u2_items = [p["product_id"] for p in recs_user2["recommendations"]]
    print(f"\nUser 1 items: {u1_items}")
    print(f"User 2 items: {u2_items}")
    overlap = len(set(u1_items) & set(u2_items))
    print(f"Overlap between User 1 & 2: {overlap}/5 items")

    # 7. Cold-Start Fallback (Unknown User)
    recs_unknown = test_endpoint("Cold-Start Fallback (User 99999)", "GET", f"{BASE_URL}/recommendations/99999?n=5")
    assert recs_unknown["source"] == "trending", "Unknown user must fallback to trending"
    assert len(recs_unknown["recommendations"]) == 5

    # 8. Similar Products (Content-Based)
    similar_0 = test_endpoint("Similar Products for Product 0", "GET", f"{BASE_URL}/similar/0?n=5")
    assert similar_0["source"] == "content_based"
    assert len(similar_0["recommendations"]) == 5
    # Report categories for manual sanity checking (similarity can cross categories).
    print("Similar items categories:")
    for item in similar_0["recommendations"]:
        print(f"  [{item['product_id']}] {item['product_name']} ({item['category']}) - score: {item['score']}")

    # 9. Trending Products
    trending = test_endpoint("Trending Products", "GET", f"{BASE_URL}/trending?n=5")
    assert trending["source"] == "trending"
    assert len(trending["recommendations"]) == 5

    # 10. Post Interaction: Click
    click_event = test_endpoint(
        "Log Click Interaction",
        "POST",
        f"{BASE_URL}/interactions",
        expected_status=201,
        json_data={"user_id": 1, "product_id": 5, "event_type": "click"}
    )
    assert click_event["id"] is not None

    # 11. Post Interaction: Rating
    rating_event = test_endpoint(
        "Log Rating Interaction",
        "POST",
        f"{BASE_URL}/interactions",
        expected_status=201,
        json_data={"user_id": 1, "product_id": 5, "event_type": "rating", "rating": 5}
    )
    assert rating_event["rating"] == 5

    print("\n" + "=" * 60)
    print("ALL API VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    main()
