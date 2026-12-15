from qp.eval.catalog import load_catalog
from qp.eval.tasks import TASKS, check_tasks, load_tasks


def test_all_reference_tasks():
    tasks = load_tasks(TASKS)
    assert len(tasks) == 20
    catalog = load_catalog()
    assert len(catalog) == 30
    check_tasks(tasks, catalog)
