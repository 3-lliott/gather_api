
def test_admin_can_create_person(client, admin_token):
    response = client.post(
        "/people",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Jane Doe",
            "phone": "08012345678",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Jane Doe"
    assert response.json()["phone_e164"] == "+2348012345678"


def test_create_person_requires_authentication(client):
    response = client.post(
        "/people",
        json={"name": "Jane Doe", "phone": "08012345678"},
    )

    assert response.status_code == 401


def test_ministry_leader_cannot_create_person(client, leader_token):
    response = client.post(
        "/people",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={"name": "Jane Doe", "phone": "08012345678"},
    )

    assert response.status_code == 403


def test_create_person_rejects_invalid_phone(client, admin_token):
    response = client.post(
        "/people",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "Jane Doe", "phone": "12345"},
    )

    assert response.status_code == 422


def test_create_person_rejects_duplicate_phone(
    client,
    admin_token,
    person,
):
    response = client.post(
        "/people",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Another Person",
            "phone": "08012345678",
        },
    )

    assert response.status_code == 409


def test_create_person_rejects_short_name(client, admin_token):
    response = client.post(
        "/people",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "A", "phone": "08012345678"},
    )

    assert response.status_code == 422


def test_admin_can_list_people(client, admin_token, person):
    response = client.get(
        "/people",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "John Ade"


def test_ministry_leader_cannot_list_people(client, leader_token):
    response = client.get(
        "/people",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 403


def test_list_people_with_name_filter(client, admin_token, person):
    response = client.get(
        "/people?name=John",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "John Ade"


def test_list_people_with_status_filter(client, admin_token, person):
    response = client.get(
        "/people?person_status=active",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_list_people_with_pagination(client, admin_token, db_session):
    from gather_api.models import Person

    db_session.add_all([
        Person(name="Person One", phone_e164="+2348011111111"),
        Person(name="Person Two", phone_e164="+2348022222222"),
        Person(name="Person Three", phone_e164="+2348033333333"),
    ])
    db_session.commit()

    response = client.get(
        "/people?limit=2&offset=1",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_person_by_id(client, admin_token, person):
    response = client.get(
        f"/people/{person.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == person.id
    assert response.json()["name"] == "John Ade"


def test_get_nonexistent_person(client, admin_token):
    response = client.get(
        "/people/9999",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 404


def test_admin_can_update_person_name(client, admin_token, person):
    response = client.patch(
        f"/people/{person.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "John Updated"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "John Updated"


def test_admin_can_update_person_phone(client, admin_token, person):
    response = client.patch(
        f"/people/{person.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"phone": "08099999999"},
    )

    assert response.status_code == 200
    assert response.json()["phone_e164"] == "+2348099999999"


def test_admin_can_update_person_status(client, admin_token, person):
    response = client.patch(
        f"/people/{person.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "inactive"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "inactive"


def test_update_person_with_empty_body(client, admin_token, person):
    response = client.patch(
        f"/people/{person.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={},
    )

    assert response.status_code == 400


def test_update_person_with_invalid_phone(client, admin_token, person):
    response = client.patch(
        f"/people/{person.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"phone": "12345"},
    )

    assert response.status_code == 422


def test_update_person_with_duplicate_phone(
    client,
    admin_token,
    person,
    db_session,
):
    from gather_api.models import Person

    another_person = Person(
        name="Jane Doe",
        phone_e164="+2348098765432",
        status="active",
    )
    db_session.add(another_person)
    db_session.commit()
    db_session.refresh(another_person)

    response = client.patch(
        f"/people/{person.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"phone": "08098765432"},
    )

    assert response.status_code == 409


def test_update_nonexistent_person(client, admin_token):
    response = client.patch(
        "/people/9999",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "Updated Name"},
    )

    assert response.status_code == 404
