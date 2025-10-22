import json
import pytest

from . import auto_grading as ag


@pytest.fixture
def client():
    ag.app.config['TESTING'] = True
    with ag.app.test_client() as client:
        yield client


def test_home(client):
    resp = client.get('/')
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'MCQ Auto Grading API' in data.get('message', '')


def test_get_question(client):
    resp = client.get('/api/question/1')
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['question_id'] == 1
    assert 'options' in data
