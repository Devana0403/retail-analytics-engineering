import random
from datetime import datetime

from faker import Faker

from data_generator.generate import make_customers


def test_customers_have_duplicates_and_unique_base_ids():
    Faker.seed(1)
    rows = make_customers(Faker(), random.Random(1), 200, datetime(2026, 12, 1))
    ids = [r["customer_id"] for r in rows]
    assert len(ids) > len(set(ids)), "expected re-sent duplicate records"
    assert len(set(ids)) == 200, "expected exactly 200 distinct customers"