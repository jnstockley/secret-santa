import json

import pytest


@pytest.mark.parametrize("interactive", [False, True])
def test_draw_writes_assignments_and_routes_each_email_to_its_gifter(
    app, smtp, monkeypatch, tmp_path, write_participants, interactive
):
    csv_path = write_participants(
        [("Alice", "Lee", "alice@example.test"), ("Bob", "Lee", "bob@example.test")]
    )
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    csv_path = csv_path.rename(data_dir / csv_path.name)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("HOUSEHOLDS", raising=False)
    monkeypatch.setenv("INTERACTIVE_MODE", str(interactive))
    if interactive:
        answers = iter([str(csv_path), "no"])
        monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    else:
        monkeypatch.setenv("FILE_PATH", str(csv_path.relative_to(tmp_path)))
        monkeypatch.setenv("DRY_RUN", "false")

    app.main()

    assignments = json.loads((data_dir / "secret-santa.json").read_text())
    giftee_by_email = {
        item["Gifter"]["Email"]: item["Giftee"]["Name"] for item in assignments
    }
    assert giftee_by_email == {
        "alice@example.test": "Bob Lee",
        "bob@example.test": "Alice Lee",
    }
    client = smtp.return_value.__enter__.return_value
    assert client.sendmail.call_count == 2
    for sent in client.sendmail.call_args_list:
        _, recipient, payload = sent.args
        assert f"You are shopping for {giftee_by_email[recipient]}." in payload
    assert {sent.args[1] for sent in client.sendmail.call_args_list} == set(
        giftee_by_email
    )
