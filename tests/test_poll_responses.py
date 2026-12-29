
def test_ministry_leader_can_submit_response(
    client,
    leader_token,
    poll,
    person,
    db_session,
):
    from gather_api.models import PollOption

    option = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id, label="Saturday")
        .first()
    )

    response = client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": option.id,
        },
    )

    assert response.status_code == 201
    assert response.json()["message"] == "Response recorded successfully"


def test_admin_can_submit_response(
    client,
    admin_token,
    poll,
    person,
    db_session,
):
    from gather_api.models import PollOption

    option = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id, label="Saturday")
        .first()
    )

    response = client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "person_id": person.id,
            "option_id": option.id,
        },
    )

    assert response.status_code == 201


def test_submit_response_requires_authentication(
    client,
    poll,
    person,
    db_session,
):
    from gather_api.models import PollOption

    option = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id, label="Saturday")
        .first()
    )

    response = client.post(
        f"/polls/{poll.id}/responses",
        json={
            "person_id": person.id,
            "option_id": option.id,
        },
    )

    assert response.status_code == 401


def test_cannot_respond_to_another_ministrys_poll(
    client,
    leader_token,
    other_ministry,
    person,
    db_session,
):
    from gather_api.models import Poll, PollOption, PollRecipient

    other_poll = Poll(
        ministry_id=other_ministry.id,
        question="Which activity should we organize?",
        status="open",
        created_by=other_ministry.leader_user_id,
    )

    db_session.add(other_poll)
    db_session.flush()

    option = PollOption(
        poll_id=other_poll.id,
        label="Sports",
        sort_order=1,
    )

    db_session.add(option)
    db_session.add(
        PollRecipient(
            poll_id=other_poll.id,
            person_id=person.id,
        )
    )
    db_session.commit()

    response = client.post(
        f"/polls/{other_poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": option.id,
        },
    )

    assert response.status_code == 403


def test_response_rejects_nonexistent_poll(
    client,
    leader_token,
    person,
):
    response = client.post(
        "/polls/9999/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": 1,
        },
    )

    assert response.status_code == 404


def test_response_rejects_person_not_in_recipients(
    client,
    leader_token,
    poll,
    db_session,
):
    from gather_api.models import Person, PollOption

    new_person = Person(
        name="Jane Doe",
        phone_e164="+2348098765432",
        status="active",
    )
    db_session.add(new_person)
    db_session.commit()
    db_session.refresh(new_person)

    option = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id, label="Saturday")
        .first()
    )

    response = client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": new_person.id,
            "option_id": option.id,
        },
    )

    assert response.status_code == 422


def test_response_rejects_option_from_another_poll(
    client,
    leader_token,
    poll,
    person,
    db_session,
):
    from gather_api.models import Poll, PollOption

    another_poll = Poll(
        ministry_id=poll.ministry_id,
        question="Which activity should we organize?",
        status="open",
        created_by=poll.created_by,
    )

    db_session.add(another_poll)
    db_session.flush()

    another_option = PollOption(
        poll_id=another_poll.id,
        label="Sports",
        sort_order=1,
    )

    db_session.add(another_option)
    db_session.commit()
    db_session.refresh(another_option)

    response = client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": another_option.id,
        },
    )

    assert response.status_code == 422


def test_closed_poll_rejects_response(
    client,
    leader_token,
    poll,
    person,
    db_session,
):
    from gather_api.models import PollOption

    poll.status = "closed"
    db_session.commit()

    option = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id, label="Saturday")
        .first()
    )

    response = client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": option.id,
        },
    )

    assert response.status_code == 409


def test_changing_answer_updates_existing_response(
    client,
    leader_token,
    poll,
    person,
    db_session,
):
    from gather_api.models import PollOption
    from gather_api.models import PollResponse as PollResponseModel

    options = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id)
        .order_by(PollOption.sort_order)
        .all()
    )

    first_response = client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": options[0].id,
        },
    )

    assert first_response.status_code == 201
    assert first_response.json()["message"] == "Response recorded successfully"

    second_response = client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": options[1].id,
        },
    )

    assert second_response.status_code == 201
    assert second_response.json()["message"] == "Response updated successfully"

    saved_responses = (
        db_session.query(PollResponseModel)
        .filter_by(poll_id=poll.id, person_id=person.id)
        .all()
    )

    assert len(saved_responses) == 1
    assert saved_responses[0].option_id == options[1].id


def test_get_poll_results(
    client,
    leader_token,
    poll,
):
    response = client.get(
        f"/polls/{poll.id}/results",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert response.json()["poll_id"] == poll.id
    assert response.json()["total_recipients"] == 1
    assert response.json()["responded"] == 0
    assert response.json()["awaiting"] == 1


def test_poll_results_count_submitted_response(
    client,
    leader_token,
    poll,
    person,
    db_session,
):
    from gather_api.models import PollOption

    option = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id, label="Saturday")
        .first()
    )

    client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": option.id,
        },
    )

    response = client.get(
        f"/polls/{poll.id}/results",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert response.json()["total_recipients"] == 1
    assert response.json()["responded"] == 1
    assert response.json()["awaiting"] == 0


def test_poll_results_count_changed_answer_only_once(
    client,
    leader_token,
    poll,
    person,
    db_session,
):
    from gather_api.models import PollOption

    options = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id)
        .order_by(PollOption.sort_order)
        .all()
    )

    for option in options:
        client.post(
            f"/polls/{poll.id}/responses",
            headers={"Authorization": f"Bearer {leader_token}"},
            json={
                "person_id": person.id,
                "option_id": option.id,
            },
        )

    response = client.get(
        f"/polls/{poll.id}/results",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert response.json()["responded"] == 1
    assert response.json()["awaiting"] == 0


def test_poll_results_show_people_awaiting_response(
    client,
    leader_token,
    poll,
    person,
):
    response = client.get(
        f"/polls/{poll.id}/results",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert person.name in response.json()["awaiting_people"]


def test_poll_results_show_votes_for_options(
    client,
    leader_token,
    poll,
    person,
    db_session,
):
    from gather_api.models import PollOption

    option = (
        db_session.query(PollOption)
        .filter_by(poll_id=poll.id, label="Saturday")
        .first()
    )

    client.post(
        f"/polls/{poll.id}/responses",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "option_id": option.id,
        },
    )

    response = client.get(
        f"/polls/{poll.id}/results",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200

    saturday_result = next(
        item for item in response.json()["options"]
        if item["label"] == "Saturday"
    )

    assert saturday_result["votes"] == 1
    assert person.name in saturday_result["people"]


def test_leader_cannot_view_another_ministrys_poll_results(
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

    response = client.get(
        f"/polls/{other_poll.id}/results",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 403


def test_get_results_for_nonexistent_poll(
    client,
    leader_token,
):
    response = client.get(
        "/polls/9999/results",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 404


def test_poll_results_require_authentication(
    client,
    poll,
):
    response = client.get(f"/polls/{poll.id}/results")

    assert response.status_code == 401
