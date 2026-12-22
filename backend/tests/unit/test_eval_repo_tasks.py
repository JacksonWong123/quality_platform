from qp.eval.catalog import load_catalog
from qp.eval.tasks import TASKS, check_tasks, load_tasks


def test_all_reference_tasks():
    tasks = load_tasks(TASKS)
    assert len(tasks) == 20
    catalog = load_catalog()
    assert len(catalog) == 30
    check_tasks(tasks, catalog)


def test_equivalent_and_non_triggering_inputs():
    from qp.eval.tasks import matches_value

    tasks = {t.id: {p.id: p.request.body for p in t.points} for t in load_tasks(TASKS)}
    qty = tasks["order-qty-invalid"]
    assert matches_value(qty["negative"], {"quantity": -1})
    for value in ("1", "99", "005"):
        assert matches_value(qty["string"], {"quantity": value})
    for value in ("0", "100", "abc"):
        assert not matches_value(qty["string"], {"quantity": value})
    status = tasks["order-status"]
    assert matches_value(status["status-deleted"], {"status": "shipped"})
    for value in ("created", "CANCELLED", " "):
        assert not matches_value(status["status-deleted"], {"status": value})
    for value in (1, 2, 3, 0, -1, 2**64):
        assert matches_value(status["status-2"], {"status": value})
    for value in (True, False, "2", 2.0):
        assert not matches_value(status["status-2"], {"status": value})
    assert not matches_value(tasks["account-email"]["no-at"], {"email": " "})
