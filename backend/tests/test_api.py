from pathlib import Path


def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_preflight_does_not_allow_credentials(client):
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.headers.get("access-control-allow-credentials") != "true"


def test_health_does_not_create_runtime_database_file(client):
    database_path = Path(__file__).parents[1] / "data" / "app.db"

    response = client.get("/api/health")

    assert response.status_code == 200
    assert not database_path.exists()
