import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend.routers.recommendations import (
    _behavioral_scores,
    _cap_product_name_repeats,
    get_recommendations,
)
from backend.schemas import InteractionCreate


class FakeCursor(list):
    def sort(self, field, direction):
        self[:] = sorted(self, key=lambda row: row.get(field), reverse=direction < 0)
        return self

    def limit(self, count):
        return FakeCursor(self[:count])


class FakeCollection:
    def __init__(self, rows=None):
        self.rows = rows or []

    def find_one(self, *_args, **_kwargs):
        return None

    def find(self, *_args, **_kwargs):
        return FakeCursor(self.rows)


class FakeDatabase:
    def __init__(self, interactions):
        self.collections = {
            "users": FakeCollection(),
            "interactions": FakeCollection(interactions),
        }

    def __getitem__(self, name):
        return self.collections[name]


class BehavioralRecommendationTests(unittest.TestCase):
    def setUp(self):
        self.products = {
            1: {"category": "Books", "brand": "Northstar"},
            2: {"category": "Books", "brand": "Morrow"},
            3: {"category": "Electronics", "brand": "Kite"},
        }
        self.similar = {1: [(2, 0.8), (3, 0.6)]}

    def test_strong_recent_actions_rank_similar_products_and_exclude_seen_items(self):
        scores, seen = _behavioral_scores(
            [{"product_id": 1, "event_type": "add_to_cart"}],
            self.products,
            self.similar,
        )

        self.assertIn(1, seen)
        self.assertNotIn(1, scores)
        self.assertGreater(scores[2], scores[3])

    def test_unsaving_or_low_rating_reduces_related_product_scores(self):
        unsaved_scores, _ = _behavioral_scores(
            [{"product_id": 1, "event_type": "unsave"}],
            self.products,
            self.similar,
        )
        low_rating_scores, _ = _behavioral_scores(
            [{"product_id": 1, "event_type": "rating", "rating": 1}],
            self.products,
            self.similar,
        )

        self.assertLess(unsaved_scores[2], 0)
        self.assertLess(low_rating_scores[2], 0)

    def test_interaction_schema_accepts_behavior_events(self):
        for event_type in ("save", "unsave", "add_to_cart"):
            with self.subTest(event_type=event_type):
                interaction = InteractionCreate(
                    user_id=100000,
                    product_id=1,
                    event_type=event_type,
                )
                self.assertEqual(interaction.event_type, event_type)

    def test_new_user_feed_uses_behavior_after_first_interaction(self):
        products = {
            product_id: {
                "product_id": product_id,
                "product_name": f"Product {product_id}",
                "category": category,
                "description": "",
                "price": 20,
                "brand": f"Brand {product_id}",
                "rating": 4,
                "review_count": 10,
                "quantity": 5,
                "image_url": "",
            }
            for product_id, category in ((1, "Books"), (2, "Books"), (3, "Electronics"))
        }
        state = SimpleNamespace(
            collab_recommendations={},
            trending_products=[(3, 5.0)],
            products_lookup=products,
            similar_products={1: [(2, 0.9)]},
        )
        request = SimpleNamespace(app=SimpleNamespace(state=state))
        database = FakeDatabase([{"product_id": 1, "event_type": "add_to_cart"}])

        with patch("backend.routers.recommendations.get_db", return_value=database):
            response = get_recommendations(
                user_id=100000,
                n=3,
                request=request,
                category=None,
                brand=None,
                min_price=None,
                max_price=None,
                sort="match",
            )

        self.assertEqual(response.source, "behavioral_personalized")
        self.assertEqual(response.recommendations[0].product_id, 2)
        self.assertNotIn(1, [item.product_id for item in response.recommendations])

    def test_user_without_history_still_gets_trending_products(self):
        state = SimpleNamespace(
            collab_recommendations={},
            trending_products=[(3, 5.0)],
            products_lookup={3: {
                "product_id": 3,
                "product_name": "Trending",
                "category": "Electronics",
                "description": "",
                "price": 20,
            }},
            similar_products={},
        )
        request = SimpleNamespace(app=SimpleNamespace(state=state))

        with patch(
            "backend.routers.recommendations.get_db",
            return_value=FakeDatabase([]),
        ):
            response = get_recommendations(
                user_id=100001,
                n=1,
                request=request,
                category=None,
                brand=None,
                min_price=None,
                max_price=None,
                sort="match",
            )

        self.assertEqual(response.source, "trending")
        self.assertEqual(response.recommendations[0].product_id, 3)

    def test_recommendations_limit_same_product_name_to_two_and_fill_remaining_slots(self):
        products = {
            1: {"product_name": "Same Item"},
            2: {"product_name": " same   item "},
            3: {"product_name": "Same Item Studio Edition"},
            4: {"product_name": "Different Item"},
        }
        candidates = [(1, 4.0), (2, 3.0), (3, 2.0), (4, 1.0)]

        result = _cap_product_name_repeats(candidates, products, limit=3)

        self.assertEqual(result, [(1, 4.0), (2, 3.0), (4, 1.0)])


if __name__ == "__main__":
    unittest.main()
