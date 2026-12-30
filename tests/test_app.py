from fastapi.testclient import TestClient

from app.main import app, get_store


class MemoryStore:
    def __init__(self):
        self.notes = []

    def add(self, text):
        note = {"id": len(self.notes) + 1, "text": text}
        self.notes.append(note)
        return note

    def list(self):
        return self.notes


store = MemoryStore()
app.dependency_overrides[get_store] = lambda: store
client = TestClient(app)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert "message" in r.json()


def test_health():
    r = client.get("/health")
    assert r.json() == {"status": "ok"}


def test_add_and_list_notes():
    r = client.post("/notes", json={"text": "първа бележка"})
    assert r.status_code == 201
    assert r.json()["text"] == "първа бележка"
    r = client.get("/notes")
    assert len(r.json()) >= 1
