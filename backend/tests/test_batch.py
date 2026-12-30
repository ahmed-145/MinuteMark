import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import grading, models, ocr, routes
from app.database import Base, get_db
from app.main import app


@pytest.fixture
def batch(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/batch.db")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    owner = models.User(id="owner")
    with sessions() as db:
        db.add(models.User(id=owner.id, email="owner@example.com", hashed_password="unused"))
        db.add(models.Exam(
            id="exam", owner_id=owner.id, title="Quiz", subject="Science", total_marks=10,
            grading_mode="answer_key", questions=[
                models.Question(question_text="First?", max_marks=5, order_index=1, answer_key="A"),
                models.Question(question_text="Second?", max_marks=5, order_index=2, answer_key="B"),
            ],
        ))
        db.commit()

    def database():
        with sessions() as db:
            yield db

    monkeypatch.setitem(app.dependency_overrides, get_db, database)
    monkeypatch.setitem(app.dependency_overrides, routes.get_current_user, lambda: owner)
    monkeypatch.setattr(routes, "SessionLocal", sessions)
    monkeypatch.setattr(ocr, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(grading.settings, "groq_api_key", "test-only")
    groq = AsyncMock()
    monkeypatch.setattr(grading, "_call_groq", groq)
    with TestClient(app) as client:
        yield client, groq, owner
    engine.dispose()


def upload(client, expected_status=202):
    pdf = Path(__file__).resolve().parents[1] / "biology_batch_audit.pdf"
    response = client.post("/exams/exam/submit/batch",
                           files={"file": ("batch.pdf", pdf.read_bytes(), "application/pdf")})
    assert response.status_code == expected_status
    data = response.json()
    assert data["total_pages"] == 10
    status = client.get(f"/exams/exam/batches/{data['batch_id']}")
    assert status.status_code == 200
    return data, status.json()


def responses(first_score=3):
    # Use the real ten-page PDF for extraction, modeling two multi-page students.
    yield {"groups": [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]}
    for name, score in [("Ali", first_score), ("Sam", 5)]:
        yield {"student_name": name, "answers": {"2": "B", "1": name + " answer"}}
        yield {"score": 2, "confidence": 0.9, "feedback": "Partial"}
        if isinstance(score, Exception):
            yield score
        else:
            yield {"score": score, "confidence": 1, "feedback": "Reviewed"}


def test_batch_splits_two_students(batch):
    client, groq, _ = batch
    groq.side_effect = responses()
    data, status = upload(client)
    assert data["students_detected"] == 2
    assert status["status"] == "completed"
    docs = [json.loads(groq.await_args_list[i].args[1])["document"] for i in (1, 4)]
    assert "Student_557" in docs[0] and "Student_561" in docs[0]
    assert "Student_562" not in docs[0] and "Student_562" in docs[1]
    rows = client.get("/exams/exam/submissions").json()
    assert sorted(row["student_name"] for row in rows) == ["Ali", "Sam"]
    assert len({row["id"] for row in rows}) == 2


def test_batch_grades_each_student(batch):
    client, groq, _ = batch
    groq.side_effect = responses()
    _, status = upload(client)
    assert [row["total_score"] for row in status["submissions"]] == [5, 7]
    for row in status["submissions"]:
        saved = client.get(f"/submissions/{row['submission_id']}").json()
        assert saved["total_score"] == row["total_score"]
        answers = {answer["answer_text"]: answer for answer in saved["answers"]}
        assert answers[row["student_name"] + " answer"]["ai_score"] == 2
        assert answers["B"]["ai_feedback"] == "Reviewed"
        assert answers["B"]["final_score"] == row["total_score"] - 2


def test_batch_failure_does_not_abort_remaining_students(batch):
    client, groq, _ = batch
    groq.side_effect = responses(RuntimeError("private provider details"))
    upload(client)
    rows = client.get("/exams/exam/submissions").json()
    assert [(row["student_name"], row["total_score"]) for row in rows] == [("Sam", 7)]


def test_batch_status_partial_success(batch):
    client, groq, owner = batch
    groq.side_effect = responses(RuntimeError("private provider details"))
    data, status = upload(client)
    assert status["status"] == "partial_success"
    assert (status["total"], status["completed"], status["failed"]) == (2, 1, 1)
    failed, completed = status["submissions"]
    assert failed["status"] == "failed" and failed["error"] == "Grading failed"
    assert failed["submission_id"] is None and failed["total_score"] is None
    assert completed["status"] == "completed" and completed["total_score"] == 7
    owner.id = "other"
    assert client.get(f"/exams/exam/batches/{data['batch_id']}").status_code == 404


@pytest.mark.parametrize("result", [
    RuntimeError("private provider details"), {}, {"groups": None}, {"groups": []},
    {"groups": [[0, 1]]}, {"groups": [list(range(10)), [0]]},
    {"groups": [list(range(11))]}, {"groups": [list(range(10)), []]},
    {"groups": [[False, *range(1, 10)]]}, {"groups": ["invalid"]},
])
def test_grouping_failure_grades_nothing(batch, result):
    client, groq, _ = batch
    groq.side_effect = [result]
    data, status = upload(client, expected_status=502)
    assert data["status"] == status["status"] == "failed"
    assert data["detail"] == status["error"]
    assert "group" in status["error"] and "private" not in status["error"]
    assert data["students_detected"] == status["total"] == 0
    assert status["submissions"] == []
    assert client.get("/exams/exam/submissions").json() == []
    groq.assert_awaited_once()
