def test_http_errors_use_standard_error_shape(client, leader_token):
    response = client.get(
        "/people/9999",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 403
    assert response.json() == {
        "error": {
            "code": "forbidden",
            "message": "Only administrators can view people",
        }
    }


def test_validation_errors_use_standard_error_shape(client):
    response = client.post(
        "/auth/login",
        json={"email": "not-an-email"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert response.json()["error"]["message"] == "Request validation failed"


def test_delete_ministry_member_deactivates_membership(
    client,
    leader_token,
    ministry,
    membership,
    db_session,
):
    response = client.delete(
        f"/ministries/{ministry.id}/members/{membership.person_id}",
        headers={"Authorization": f"Bearer {leader_token}"},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False

    db_session.refresh(membership)
    assert membership.is_active is False


def test_delete_ministry_member_requires_authentication(
    client,
    ministry,
    membership,
):
    response = client.delete(
        f"/ministries/{ministry.id}/members/{membership.person_id}",
    )

    assert response.status_code == 401
