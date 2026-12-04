import csv
import importlib
import socket
from unittest.mock import MagicMock

import pytest


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    def reject_connection(*args, **kwargs):
        raise AssertionError("Network connections are disabled in tests")

    monkeypatch.setattr(socket, "create_connection", reject_connection)


@pytest.fixture(scope="session")
def app(tmp_path_factory):
    with pytest.MonkeyPatch.context() as env:
        env.setenv("LOG_DIR", str(tmp_path_factory.mktemp("app-logs")))
        env.setenv("LOG_LEVEL", "INFO")
        return importlib.import_module("src.main")


@pytest.fixture
def smtp(monkeypatch):
    for key, value in {
        "SMTP_HOST": "smtp.example.test",
        "SMTP_PORT": "587",
        "SMTP_USERNAME": "test-user",
        "SMTP_PASSWORD": "test-password",
        "SMTP_SENDER_EMAIL": "santa@example.test",
    }.items():
        monkeypatch.setenv(key, value)

    transport = MagicMock()
    monkeypatch.setattr("smtplib.SMTP", transport)
    return transport


@pytest.fixture
def write_participants(tmp_path):
    def write(participants):
        csv_path = tmp_path / "participants.csv"
        with csv_path.open("w", newline="") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(
                ["First Name", "Last Name", "Email"]
                + [f"Amazon link to Gift #{i} ($30 max)" for i in range(1, 4)]
            )
            for first, last, email in participants:
                gifts = [
                    f"https://example.test/{first.lower()}/{i}" for i in range(1, 4)
                ]
                writer.writerow([first, last, email, *gifts])
        return csv_path

    return write
