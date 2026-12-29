# Gather API Design

Base URL: `https://gather-api-e9lc.onrender.com` (deployed instance). Local development uses `http://localhost:8000`.

All endpoints except `GET /health` and `POST /auth/login` require a bearer access token:

```http
Authorization: Bearer <access_token>
```

Roles are `admin` and `ministry_leader`. A ministry leader can access only ministries they lead. People are volunteer records, not login accounts.

## Standard responses

Successful responses use the status code documented below. Errors use one consistent structure:

```json
{
  "error": {
    "code": "not_found",
    "message": "Person not found"
  }
}
```

Validation failures return HTTP 422 with code `validation_error`. Other error codes are lowercase HTTP status phrases, such as `unauthorized`, `forbidden`, `not_found`, and `conflict`.

## Authentication and users

| Method and path | Who can call it | Example request | Success response | Status codes |
|---|---|---|---|---|
| POST `/auth/login` | Public | `{"email":"admin@example.com","password":"Password123"}` | `{"access_token":"<jwt>","token_type":"bearer"}` | 200, 401, 422 |
| GET `/auth/me` | Authenticated users | No body | `{"id":1,"email":"admin@example.com","role":"admin","is_active":true}` | 200, 401 |
| POST `/users` | Admin | `{"email":"leader@example.com","password":"Password123","role":"ministry_leader"}` | `{"id":2,"email":"leader@example.com","role":"ministry_leader","is_active":true}` | 201, 401, 403, 409, 422 |

Passwords are hashed before storage and are never returned.

## People

| Method and path | Who can call it | Example request | Success response | Status codes |
|---|---|---|---|---|
| POST `/people` | Admin | `{"name":"Jane Doe","phone":"08012345678"}` | `{"id":1,"name":"Jane Doe","phone_e164":"+2348012345678","status":"active"}` | 201, 401, 403, 409, 422 |
| GET `/people` | Admin | Query: `?limit=20&offset=0&person_status=active&name=Jane` | Array of person objects | 200, 401, 403, 422 |
| GET `/people/{person_id}` | Admin | Example: `/people/1` | Person object | 200, 401, 403, 404 |
| PATCH `/people/{person_id}` | Admin | `{"name":"Jane A.","phone":"08099999999","status":"inactive"}` (fields optional) | Updated person object | 200, 400, 401, 403, 404, 409, 422 |

Phone numbers are normalized to E.164 Nigerian format. People are never hard-deleted; set `status` to `inactive`.

## Ministries

| Method and path | Who can call it | Example request | Success response | Status codes |
|---|---|---|---|---|
| POST `/ministries` | Admin | `{"name":"Choir","description":"Music ministry","leader_user_id":2}` | Ministry object | 201, 401, 403, 400, 409, 422 |
| GET `/ministries` | Admin (all); leader (own only) | No body | Array of ministry objects | 200, 401, 403 |
| GET `/ministries/{ministry_id}` | Admin; assigned leader | Example: `/ministries/1` | Ministry object | 200, 401, 403, 404 |
| PATCH `/ministries/{ministry_id}` | Admin | `{"name":"Choir","description":"Updated description","leader_user_id":2}` (fields optional) | Updated ministry object | 200, 400, 401, 403, 404, 409, 422 |

## Ministry membership

| Method and path | Who can call it | Example request | Success response | Status codes |
|---|---|---|---|---|
| POST `/ministries/{ministry_id}/members` | Admin; assigned leader | `{"person_id":1,"ministry_role":"Tenor"}` | Membership object | 201, 401, 403, 404, 409, 422 |
| GET `/ministries/{ministry_id}/members` | Admin; assigned leader | No body | Array of membership objects | 200, 401, 403, 404 |
| PATCH `/ministries/{ministry_id}/members/{person_id}` | Admin; assigned leader | `{"ministry_role":"Lead Singer"}` | Updated membership object | 200, 400, 401, 403, 404, 422 |
| DELETE `/ministries/{ministry_id}/members/{person_id}` | Admin; assigned leader | No body | Membership object with `"is_active":false` | 200, 401, 403, 404, 409 |

Deleting a membership is a soft removal: its row remains and `is_active` becomes false.

## Polls

| Method and path | Who can call it | Example request | Success response | Status codes |
|---|---|---|---|---|
| POST `/ministries/{ministry_id}/polls` | Admin; assigned leader | `{"question":"Which day should we meet?","options":["Saturday","Sunday"]}` | Poll detail with its options | 201, 401, 403, 404, 422 |
| GET `/ministries/{ministry_id}/polls` | Admin; assigned leader | No body | Array of polls | 200, 401, 403, 404 |
| GET `/polls/{poll_id}` | Admin; assigned leader | Example: `/polls/1` | Poll detail with options | 200, 401, 403, 404 |
| POST `/polls/{poll_id}/close` | Admin; assigned leader | No body | Poll object with `"status":"closed"` | 200, 400, 401, 403, 404 |
| POST `/polls/{poll_id}/responses` | Admin; assigned leader | `{"person_id":1,"option_id":1}` | `{"message":"Response recorded successfully"}` (or updated message) | 201, 401, 403, 404, 409, 422 |
| GET `/polls/{poll_id}/results` | Admin; assigned leader | No body | Results including recipients, responded, awaiting, option vote counts and names | 200, 401, 403, 404 |

A poll snapshots the ministry's active members when created. A later-added member is not a recipient. A recipient can change their answer; the existing response is updated, so a person counts once. Closed polls reject answers.

## Health

| Method and path | Who can call it | Example request | Success response | Status codes |
|---|---|---|---|---|
| GET `/health` | Public | No body | `{"status":"healthy"}` | 200 |

Interactive OpenAPI documentation is available at `/docs`.
