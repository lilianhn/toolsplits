import pytest

from toolsplits import cleaner


@pytest.fixture
def client():
    cleaner.set_frequency_function(lambda word: {"hello": 5.1, "world": 5.8}.get(word, 0.0))
    from app import app
    app.config.update(TESTING=True)
    yield app.test_client()
    cleaner.set_frequency_function(None)


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Toolsplits" in response.data


def test_clean_endpoint(client):
    response = client.post("/api/clean", json={"text": "helloworld", "names": ""})
    assert response.get_json() == {"result": "Hello world", "smart": False}


def test_smart_flag_ignored_when_model_not_loaded(client):
    response = client.post("/api/clean", json={"text": "helloworld", "smart": True})
    assert response.get_json()["smart"] is False


def test_rejects_huge_input(client):
    response = client.post("/api/clean", json={"text": "a" * 20_001})
    assert response.status_code == 400
