
def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_login_success(client, admin_user):
    response = client.post(
        "/auth/login",
        json={
            "email": "admin@test.com",
            "password": "AdminPassword123",
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client, admin_user):
    response = client.post(
        "/auth/login",
        json={
            "email": "admin@test.com",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401


def test_login_unknown_email(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@test.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 401


def test_inactive_user_cannot_login(client, db_session):
    from gather_api.auth import hash_password
    from gather_api.models import User

    user = User(
        email="inactive@test.com",
        hashed_password=hash_password("Password123"),
        role="admin",
        is_active=False,
    )

    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/auth/login",
        json={
            "email": "inactive@test.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 401


def test_get_current_user(client, admin_token, admin_user):
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == admin_user.email
    assert response.json()["role"] == "admin"


def test_get_current_user_without_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_get_current_user_with_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    assert response.status_code == 401


def test_admin_can_create_user(client, admin_token):
    response = client.post(
        "/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "newleader@test.com",
            "password": "NewPassword123",
            "role": "ministry_leader",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "newleader@test.com"
    assert response.json()["role"] == "ministry_leader"


def test_ministry_leader_cannot_create_user(client, leader_token):
    response = client.post(
        "/users",
        headers={"Authorization": f"Bearer {leader_token}"},
        json={
            "email": "newuser@test.com",
            "password": "NewPassword123",
            "role": "admin",
        },
    )

    assert response.status_code == 403


def test_cannot_create_user_with_existing_email(
    client,
    admin_token,
    admin_user,
):
    response = client.post(
        "/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "admin@test.com",
            "password": "AnotherPassword123",
            "role": "admin",
        },
    )

    assert response.status_code == 409


def test_create_user_requires_authentication(client):
    response = client.post(
        "/users",
        json={
            "email": "newuser@test.com",
            "password": "NewPassword123",
            "role": "admin",
        },
    )

    assert response.status_code == 401


def test_create_user_rejects_short_password(client, admin_token):
    response = client.post(
        "/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "newuser@test.com",
            "password": "short",
            "role": "admin",
        },
    )

    assert response.status_code == 422
