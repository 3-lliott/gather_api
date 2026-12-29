
def test_admin_can_create_ministry(client, admin_token, leader_user):
    response = client.post(
        "/ministries",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Media",
            "description": "Media ministry",
            "leader_user_id": leader_user.id,
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Media"
    assert response.json()["leader_user_id"] == leader_user.id


def test_ministry_leader_cannot_create_ministry(
    client,
    leader_token,
    leader_user,
):
    response = client.post(
        "/ministries",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "name": "Media",
            "description": "Media ministry",
            "leader_user_id": leader_user.id,
        },
    )

    assert response.status_code == 403


def test_create_ministry_with_nonexistent_leader(client, admin_token):
    response = client.post(
        "/ministries",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Media",
            "description": "Media ministry",
            "leader_user_id": 9999,
        },
    )

    assert response.status_code == 400


def test_create_ministry_with_admin_as_leader(
    client,
    admin_token,
    admin_user,
):
    response = client.post(
        "/ministries",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Media",
            "description": "Media ministry",
            "leader_user_id": admin_user.id,
        },
    )

    assert response.status_code == 400


def test_create_duplicate_ministry(client, admin_token, ministry, leader_user):
    response = client.post(
        "/ministries",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Choir",
            "description": "Another choir",
            "leader_user_id": leader_user.id,
        },
    )

    assert response.status_code == 409


def test_admin_can_list_all_ministries(
    client,
    admin_token,
    ministry,
    other_ministry,
):
    response = client.get(
        "/ministries",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_leader_can_only_list_own_ministry(
    client,
    leader_token,
    ministry,
    other_ministry,
):
    response = client.get(
        "/ministries",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Choir"


def test_admin_can_view_ministry(client, admin_token, ministry):
    response = client.get(
        f"/ministries/{ministry.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Choir"


def test_leader_can_view_own_ministry(client, leader_token, ministry):
    response = client.get(
        f"/ministries/{ministry.id}",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Choir"


def test_leader_cannot_view_another_ministry(
    client,
    leader_token,
    other_ministry,
):
    response = client.get(
        f"/ministries/{other_ministry.id}",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 403


def test_view_nonexistent_ministry(client, admin_token):
    response = client.get(
        "/ministries/9999",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 404


def test_admin_can_update_ministry(client, admin_token, ministry):
    response = client.patch(
        f"/ministries/{ministry.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "Updated Choir"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Choir"


def test_leader_cannot_update_own_ministry(client, leader_token, ministry):
    response = client.patch(
        f"/ministries/{ministry.id}",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={"description": "Updated description"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["message"] == "Only administrators can update ministries"
def test_leader_cannot_update_another_ministry(
    client,
    leader_token,
    other_ministry,
):
    response = client.patch(
        f"/ministries/{other_ministry.id}",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={"name": "Updated Name"},
    )

    assert response.status_code == 403


def test_leader_cannot_change_ministry_leader(
    client,
    leader_token,
    ministry,
    other_leader_user,
):
    response = client.patch(
        f"/ministries/{ministry.id}",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={"leader_user_id": other_leader_user.id},
    )

    assert response.status_code == 403


def test_admin_can_change_ministry_leader(
    client,
    admin_token,
    ministry,
    other_leader_user,
):
    response = client.patch(
        f"/ministries/{ministry.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"leader_user_id": other_leader_user.id},
    )

    assert response.status_code == 200
    assert response.json()["leader_user_id"] == other_leader_user.id


def test_update_ministry_with_empty_body(client, admin_token, ministry):
    response = client.patch(
        f"/ministries/{ministry.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={},
    )

    assert response.status_code == 400


def test_admin_can_add_member(client, admin_token, ministry, person):
    response = client.post(
        f"/ministries/{ministry.id}/members",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "person_id": person.id,
            "ministry_role": "Tenor",
        },
    )

    assert response.status_code == 201
    assert response.json()["person_id"] == person.id
    assert response.json()["ministry_role"] == "Tenor"


def test_leader_can_add_member_to_own_ministry(
    client,
    leader_token,
    ministry,
    person,
):
    response = client.post(
        f"/ministries/{ministry.id}/members",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "ministry_role": "Tenor",
        },
    )

    assert response.status_code == 201


def test_leader_cannot_add_member_to_another_ministry(
    client,
    leader_token,
    other_ministry,
    person,
):
    response = client.post(
        f"/ministries/{other_ministry.id}/members",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "person_id": person.id,
            "ministry_role": "Usher",
        },
    )

    assert response.status_code == 403


def test_cannot_add_nonexistent_person(
    client,
    admin_token,
    ministry,
):
    response = client.post(
        f"/ministries/{ministry.id}/members",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "person_id": 9999,
            "ministry_role": "Tenor",
        },
    )

    assert response.status_code == 404


def test_cannot_add_inactive_person(
    client,
    admin_token,
    ministry,
    db_session,
):
    from gather_api.models import Person

    inactive_person = Person(
        name="Inactive Person",
        phone_e164="+2348098765432",
        status="inactive",
    )
    db_session.add(inactive_person)
    db_session.commit()
    db_session.refresh(inactive_person)

    response = client.post(
        f"/ministries/{ministry.id}/members",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "person_id": inactive_person.id,
            "ministry_role": "Tenor",
        },
    )

    assert response.status_code == 404


def test_cannot_add_duplicate_member(
    client,
    admin_token,
    ministry,
    membership,
    person,
):
    response = client.post(
        f"/ministries/{ministry.id}/members",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "person_id": person.id,
            "ministry_role": "Tenor",
        },
    )

    assert response.status_code == 409


def test_admin_can_list_ministry_members(
    client,
    admin_token,
    ministry,
    membership,
):
    response = client.get(
        f"/ministries/{ministry.id}/members",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["person_id"] == membership.person_id


def test_leader_can_update_member(
    client,
    leader_token,
    ministry,
    membership,
):
    response = client.patch(
        f"/ministries/{ministry.id}/members/{membership.person_id}",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={"ministry_role": "Lead Singer"},
    )

    assert response.status_code == 200
    assert response.json()["ministry_role"] == "Lead Singer"


def test_leader_can_deactivate_member(
    client,
    leader_token,
    ministry,
    membership,
):
    response = client.patch(
        f"/ministries/{ministry.id}/members/{membership.person_id}",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_leader_cannot_update_member_in_another_ministry(
    client,
    leader_token,
    other_ministry,
    person,
):
    response = client.patch(
        f"/ministries/{other_ministry.id}/members/{person.id}",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={"ministry_role": "Updated Role"},
    )

    assert response.status_code == 403
