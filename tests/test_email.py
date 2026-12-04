from email import policy
from email.parser import Parser
from unittest.mock import call

import pytest


@pytest.fixture
def assignment():
    return {
        "Gifter": {"Name": "Alice Lee", "Email": "alice@example.test"},
        "Giftee": {
            "Name": "Bob Lee",
            "Gifts": [
                "https://example.test/book",
                "https://example.test/mug",
                "https://example.test/game",
            ],
        },
    }


def test_send_email_uses_tls_and_includes_giftee_and_wishlist(app, smtp, assignment):
    app.send_email(assignment, debug=False)

    smtp.assert_called_once_with("smtp.example.test", 587)
    client = smtp.return_value.__enter__.return_value
    client.sendmail.assert_called_once()
    sender, recipient, payload = client.sendmail.call_args.args
    assert client.method_calls == [
        call.starttls(),
        call.login("test-user", "test-password"),
        call.sendmail(sender, recipient, payload),
    ]
    assert (sender, recipient) == ("santa@example.test", "alice@example.test")

    message = Parser(policy=policy.default).parsestr(payload)
    assert message["From"] == sender
    assert message["To"] == recipient
    assert message["Subject"].startswith("Your Secret Santa has arrived for ")
    parts = list(message.iter_parts())
    assert [part.get_content_type() for part in parts] == ["text/plain", "text/html"]
    for part in parts:
        body = part.get_content()
        assert "Alice Lee" in body
        assert "Bob Lee" in body
        assert "Here are the gifts they requested." in body
        assert all(gift in body for gift in assignment["Giftee"]["Gifts"])


def test_send_email_dry_run_logs_assignment_without_opening_smtp(
    app, smtp, assignment, caplog
):
    app.send_email(assignment, debug=True)

    smtp.assert_not_called()
    assert "You are shopping for Bob Lee." in caplog.text
