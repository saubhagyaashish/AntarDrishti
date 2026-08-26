import pytest
from httpx import AsyncClient

from app.services.profile import service as profile_service_module
from app.services.profile.geocoding import GeocodeResult

SIGNUP_BODY = {"email": "test.user@example.com", "password": "correct-horse-battery-staple"}


@pytest.fixture(autouse=True)
def stub_geocoding(monkeypatch: pytest.MonkeyPatch) -> None:
    """Profile creation calls a real external API (Google Geocoding) —
    stub it so tests are hermetic and don't require a real API key."""

    async def _fake_geocode_place(place_text: str, settings) -> GeocodeResult:
        return GeocodeResult(latitude=28.6139, longitude=77.2090, formatted_address="New Delhi, Delhi, India")

    monkeypatch.setattr(profile_service_module, "geocode_place", _fake_geocode_place)


async def test_signup_returns_tokens(client: AsyncClient):
    response = await client.post("/auth/signup", json=SIGNUP_BODY)
    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]


async def test_signup_duplicate_email_rejected(client: AsyncClient):
    await client.post("/auth/signup", json=SIGNUP_BODY)
    response = await client.post("/auth/signup", json=SIGNUP_BODY)
    assert response.status_code == 409


async def test_login_wrong_password_rejected(client: AsyncClient):
    await client.post("/auth/signup", json=SIGNUP_BODY)
    response = await client.post("/auth/login", json={**SIGNUP_BODY, "password": "wrong"})
    assert response.status_code == 401


async def test_profiles_require_auth(client: AsyncClient):
    response = await client.get("/profiles")
    assert response.status_code == 401


async def test_create_profile_computes_and_returns_chart_summary(client: AsyncClient):
    signup = await client.post("/auth/signup", json=SIGNUP_BODY)
    access_token = signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    response = await client.post(
        "/profiles",
        json={
            "label": "Self",
            "birth_date": "1990-05-15",
            "birth_time": "10:30:00",
            "birth_place_text": "New Delhi",
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["timezone"] == "Asia/Kolkata"
    assert body["latitude"] == pytest.approx(28.6139)
    # birth_time is local (IST, UTC+5:30) here, converted to the UTC
    # instant 1990-05-15T05:00:00Z before reaching the chart engine —
    # independently computed via compute_chart() for that exact instant
    # to get this expected value, not copied from the Phase 1 fixture
    # (which used 10:30 UTC directly, a different moment).
    assert body["chart_summary"]["ascendant_sign"] == 3


async def test_list_profiles_returns_created_profile(client: AsyncClient):
    signup = await client.post("/auth/signup", json=SIGNUP_BODY)
    access_token = signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    await client.post(
        "/profiles",
        json={"label": "Self", "birth_date": "1990-05-15", "birth_time": "10:30:00", "birth_place_text": "New Delhi"},
        headers=headers,
    )

    response = await client.get("/profiles", headers=headers)
    assert response.status_code == 200
    profiles = response.json()
    assert len(profiles) == 1
    assert profiles[0]["label"] == "Self"
    assert profiles[0]["chart_summary"] is None


async def test_get_profile_chart_returns_full_chart(client: AsyncClient):
    signup = await client.post("/auth/signup", json=SIGNUP_BODY)
    access_token = signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    create_response = await client.post(
        "/profiles",
        json={"label": "Self", "birth_date": "1990-05-15", "birth_time": "10:30:00", "birth_place_text": "New Delhi"},
        headers=headers,
    )
    profile_id = create_response.json()["id"]

    response = await client.get(f"/profiles/{profile_id}/chart", headers=headers)
    assert response.status_code == 200
    chart = response.json()
    assert chart["ascendant"]["sign"] == 3
    assert len(chart["planets"]) == 9
    assert len(chart["dasha"]) > 0


async def test_get_profile_chart_404_for_other_users_profile(client: AsyncClient):
    signup = await client.post("/auth/signup", json=SIGNUP_BODY)
    headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}
    create_response = await client.post(
        "/profiles",
        json={"label": "Self", "birth_date": "1990-05-15", "birth_time": "10:30:00", "birth_place_text": "New Delhi"},
        headers=headers,
    )
    profile_id = create_response.json()["id"]

    other_signup = await client.post("/auth/signup", json={"email": "other@example.com", "password": "correct-horse-battery-staple"})
    other_headers = {"Authorization": f"Bearer {other_signup.json()['access_token']}"}

    response = await client.get(f"/profiles/{profile_id}/chart", headers=other_headers)
    assert response.status_code == 404
