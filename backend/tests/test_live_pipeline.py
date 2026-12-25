"""A real solo worker, isolated queue and pytest-django database."""

import os
import time
from uuid import uuid4

import pytest
from celery.contrib.testing.worker import start_worker
from config.celery import app
from django.core.management import call_command
from django.test import Client


def wait_for(fetch, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if result := fetch():
            return result
        time.sleep(0.2)
    pytest.fail("Worker did not finish before deadline")


@pytest.mark.skipif(
    os.environ.get("DATACODE_TEST_PIPELINE") != "1", reason="make test-pipeline"
)
@pytest.mark.django_db(transaction=True)
def test_live(seed, settings):
    settings.CELERY_TASK_DEFAULT_QUEUE = f"datacode-test-{uuid4().hex}"
    queue = settings.CELERY_TASK_DEFAULT_QUEUE
    assert app.conf.task_default_queue == queue
    call_command("create_local_user")
    client = Client(enforce_csrf_checks=True)
    client.defaults["HTTP_X_CSRFTOKEN"] = client.get("/api/v1/csrf/").json()[
        "csrfToken"
    ]
    with start_worker(
        app,
        pool="solo",
        queues=[queue],
        perform_ping_check=False,
        loglevel="WARNING",
        shutdown_timeout=30,
    ):
        call_command("publish_problems")

        def published():
            payload = client.get("/api/v1/problems/").json()
            return payload["results"] if payload["count"] == 2 else None

        problems = wait_for(published)

        def submit(item, mode, source):
            response = client.post(
                "/api/v1/submissions/",
                {"problem_version": item["id"], "source_code": source, "mode": mode},
                content_type="application/json",
            )
            assert response.status_code == 202, response.content
            url = f"/api/v1/submissions/{response.json()['id']}/"

            def poll():
                data = client.get(url).json()
                return data if data["completed_at"] else None

            data = wait_for(poll)
            assert data["status"] == "COMPLETED", data
            return data

        assert submit(problems[0], "RUN", "print('hello')")["stdout"] == "hello\n"
        for item in problems:
            detail = client.get(f"/api/v1/problems/{item['slug']}/").json()
            result = submit(item, "SUBMIT", detail["starter_code"])
            assert result["evaluation"]["verdict"] == "BELOW_THRESHOLD"
            print(item["slug"], result["evaluation"]["score"])
        # Independent practice solution using only public features.
        housing = next(item for item in problems if item["task_type"] == "REGRESSION")
        accepted = submit(
            housing,
            "SUBMIT",
            """
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
train=pd.read_csv("data/train.csv")
test=pd.read_csv("data/test.csv")
features=["area","age","zone","bedrooms"]
model=RandomForestRegressor(n_estimators=40,random_state=10)
model.fit(pd.get_dummies(train[features]),train.sale_price)
output=test[["property_id"]].copy()
output["prediction"]=model.predict(pd.get_dummies(test[features]))
output.to_csv("output/predictions.csv",index=False)
""",
        )
        assert accepted["evaluation"]["verdict"] == "ACCEPTED"
        progress = client.get("/api/v1/progress/").json()
        assert len(progress) == 2
        solved = next(p for p in progress if p["status"] == "SOLVED")
        assert (
            solved["attempt_count"] == 2 and solved["best_submission"] == accepted["id"]
        )
        assert sum(p["attempt_count"] for p in progress) == 3
