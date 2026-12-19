from datetime import datetime
import pytest
from fastapi.testclient import TestClient
from main import app, manager

client = TestClient(app)

@pytest.fixture(autouse=True)
def clear_connections():
    manager.active_connections.clear
    yield
    manager.active_connections.clear


def test_emoji_and_russian():
    with client.websocket_connect("/ws/user") as ws:
        ws.send_json({"text": "Проверка кириллицы и эмодзи 🎉🎉🎉"})
        got = ws.receive_json()

    assert got["username"] == "user"
    assert got["text"] == "Проверка кириллицы и эмодзи 🎉🎉🎉"


def test_three_users():
    with client.websocket_connect("/ws/user1") as a, \
         client.websocket_connect("/ws/user2") as b:
        assert a.receive_json()["type"] == "system"

        with client.websocket_connect("/ws/User3") as c:
            a.receive_json()
            b.receive_json()

            a.send_json({"text": "Привет, мир!"})

            all_msgs = [x.receive_json() for x in (a, b, c)]
            for m in all_msgs:
                assert m["type"] == "message"
                assert m["username"] == "user1"
                assert m["text"] == "Привет, мир!"


def test_user_is_in_list():
    with client.websocket_connect("/ws/Islam") as ws:
        found = manager.active_connections.get("Islam")
        assert found is not None
        assert found is ws


def test_bad_json_is_ok():
    with client.websocket_connect("/ws/client_with_bad_json") as bad, \
         client.websocket_connect("/ws/client_with_good_json") as good:
        assert bad.receive_json()["type"] == "system"

        bad.send_text("Это вовсе не JSON")
        good.send_json({"text": "Сервис в порядке, общение продолжается"})

        msg_good = good.receive_json()
        msg_bad = bad.receive_json()

        assert msg_good["text"] == msg_bad["text"] == "Сервис в порядке, общение продолжается"


def test_user_leaves():
    with client.websocket_connect("/ws/user1") as u1:
        with client.websocket_connect("/ws/user2") as u2:
            assert u1.receive_json()["type"] == "system"

            with client.websocket_connect("/ws/user3") as u3:
                assert u1.receive_json()["type"] == "system"
                assert u2.receive_json()["type"] == "system"

            text1 = u1.receive_json()["text"]
            text2 = u2.receive_json()["text"]
            assert "user3 покинул чат" in text1
            assert "user3 покинул чат" in text2

            u1.send_json({"text": "Нас с user2 осталось двое"})
            assert u1.receive_json()["text"] == "Нас с user2 осталось двое"
            assert u2.receive_json()["text"] == "Нас с user2 осталось двое"


def test_time_has_zone():
    with client.websocket_connect("/ws/Islam") as s1, \
         client.websocket_connect("/ws/Maga") as s2:
        msg1 = s1.receive_json()
        s1.send_json({"text": "Проверяем метку времени"})
        msg2 = s2.receive_json()

    for m in (msg1, msg2):
        t = datetime.fromisoformat(m["timestamp"])
        assert t.tzinfo is not None, "timestamp must include timezone"


def test_same_name_is_bad():
    with client.websocket_connect("/ws/Islam") as old:
        with client.websocket_connect("/ws/Islam") as new:
            reply = new.receive_json()
            assert reply["type"] == "system"
            assert "Имя Islam уже занято" in reply["text"]

            old.send_json({"text": "Islam по-прежнему на связи"})
            got = old.receive_json()

            assert got["username"] == "Islam"
            assert got["text"] == "Islam по-прежнему на связи"


def test_json_fields():
    with client.websocket_connect("/ws/Islam") as s1, \
         client.websocket_connect("/ws/Maga") as s2:
        s1.receive_json()  
        s1.send_json({"text": "Тестируем структуру JSON"})
        data = s2.receive_json()

    keys = {"type", "username", "text", "timestamp"}
    assert set(data) == keys
    assert data["type"] == "message"
    assert data["username"] == "Islam"
    assert data["text"] == "Тестируем структуру JSON"


def test_name_is_free_after_exit():
    with client.websocket_connect("/ws/Islam"):
        was_here = "Islam" in manager.active_connections
    assert was_here
    assert "Islam" not in manager.active_connections