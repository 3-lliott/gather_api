
def test_ministry_leader_can_create_poll(
    client,
    leader_token,
    ministry,
    membership,
):
    response = client.post(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "question": "Which day should we meet?",
            "options": ["Saturday", "Sunday"],
        },
    )

    assert response.status_code == 201
    assert response.json()["question"] == "Which day should we meet?"
    assert response.json()["status"] == "open"
    assert len(response.json()["options"]) == 2


def test_admin_can_create_poll(
    client,
    admin_token,
    ministry,
    membership,
):
    response = client.post(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "question": "Which activity should we organize?",
            "options": ["Sports", "Games"],
        },
    )

    assert response.status_code == 201


def test_create_poll_requires_authentication(client, ministry):
    response = client.post(
        f"/ministries/{ministry.id}/polls",
        json={
            "question": "Which day should we meet?",
            "options": ["Saturday", "Sunday"],
        },
    )

    assert response.status_code == 401


def test_leader_cannot_create_poll_for_another_ministry(
    client,
    leader_token,
    other_ministry,
):
    response = client.post(
        f"/ministries/{other_ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "question": "Which day should we meet?",
            "options": ["Saturday", "Sunday"],
        },
    )

    assert response.status_code == 403


def test_create_poll_rejects_short_question(
    client,
    leader_token,
    ministry,
):
    response = client.post(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "question": "Hey",
            "options": ["Saturday", "Sunday"],
        },
    )

    assert response.status_code == 422


def test_create_poll_requires_at_least_two_options(
    client,
    leader_token,
    ministry,
):
    response = client.post(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "question": "Which day should we meet?",
            "options": ["Saturday"],
        },
    )

    assert response.status_code == 422


def test_create_poll_rejects_more_than_five_options(
    client,
    leader_token,
    ministry,
):
    response = client.post(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "question": "Which day should we meet?",
            "options": [
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
            ],
        },
    )

    assert response.status_code == 422


def test_create_poll_rejects_duplicate_options(
    client,
    leader_token,
    ministry,
):
    response = client.post(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "question": "Which day should we meet?",
            "options": ["Saturday", "saturday"],
        },
    )

    assert response.status_code == 422


def test_create_poll_rejects_blank_option(
    client,
    leader_token,
    ministry,
):
    response = client.post(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "question": "Which day should we meet?",
            "options": ["Saturday", "   "],
        },
    )

    assert response.status_code == 422


def test_create_poll_snapshots_active_members_as_recipients(
    client,
    leader_token,
    ministry,
    membership,
    db_session,
):
    from gather_api.models import PollRecipient

    response = client.post(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "question": "Which day should we meet?",
            "options": ["Saturday", "Sunday"],
        },
    )

    assert response.status_code == 201

    recipients = (
        db_session.query(PollRecipient)
        .filter(PollRecipient.poll_id == response.json()["id"])
        .all()
    )

    assert len(recipients) == 1
    assert recipients[0].person_id == membership.person_id


def test_list_ministry_polls(
    client,
    leader_token,
    ministry,
    poll,
):
    response = client.get(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == poll.id


def test_admin_can_list_ministry_polls(
    client,
    admin_token,
    ministry,
    poll,
):
    response = client.get(
        f"/ministries/{ministry.id}/polls",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_leader_cannot_list_another_ministrys_polls(
    client,
    leader_token,
    other_ministry,
):
    response = client.get(
        f"/ministries/{other_ministry.id}/polls",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 403


def test_get_poll_details(
    client,
    leader_token,
    poll,
):
    response = client.get(
        f"/polls/{poll.id}",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == poll.id
    assert response.json()["question"] == poll.question
    assert len(response.json()["options"]) == 2


def test_admin_can_get_poll_details(
    client,
    admin_token,
    poll,
):
    response = client.get(
        f"/polls/{poll.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200


def test_leader_cannot_get_another_ministrys_poll(
    client,
    leader_token,
    other_ministry,
    db_session,
):
    from gather_api.models import Poll, PollOption

    other_poll = Poll(
        ministry_id=other_ministry.id,
        question="Which activity should we organize?",
        status="open",
        created_by=other_ministry.leader_user_id,
    )

    db_session.add(other_poll)
    db_session.flush()

    db_session.add_all([
        PollOption(
            poll_id=other_poll.id,
            label="Sports",
            sort_order=1,
        ),
        PollOption(
            poll_id=other_poll.id,
            label="Games",
            sort_order=2,
        ),
    ])

    db_session.commit()

    response = client.get(
        f"/polls/{other_poll.id}",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 403


def test_get_nonexistent_poll(client, leader_token):
    response = client.get(
        "/polls/9999",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 404


def test_leader_can_close_poll(
    client,
    leader_token,
    poll,
):
    response = client.patch(
        f"/polls/{poll.id}/close",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "closed"


def test_admin_can_close_poll(
    client,
    admin_token,
    poll,
):
    response = client.patch(
        f"/polls/{poll.id}/close",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "closed"


def test_leader_cannot_close_another_ministrys_poll(
    client,
    leader_token,
    other_ministry,
    db_session,
):
    from gather_api.models import Poll

    other_poll = Poll(
        ministry_id=other_ministry.id,
        question="Which activity should we organize?",
        status="open",
        created_by=other_ministry.leader_user_id,
    )

    db_session.add(other_poll)
    db_session.commit()
    db_session.refresh(other_poll)

    response = client.patch(
        f"/polls/{other_poll.id}/close",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 403


def test_closing_already_closed_poll(
    client,
    leader_token,
    poll,
):
    poll.status = "closed"

    response = client.patch(
        f"/polls/{poll.id}/close",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 400


def test_close_poll_requires_authentication(client, poll):
    response = client.patch(f"/polls/{poll.id}/close")

    assert response.status_code == 401
