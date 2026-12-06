from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_api_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert "status" in data
    assert "llm" in data


def test_api_projects_crud():
    # 1. Create project
    create_payload = {
        "name": "E2E Test Project",
        "idea": "An offline inventory management system with barcodes",
        "budget": "$15,000",
        "timeline": "3 months",
    }
    res = client.post("/api/projects", json=create_payload)
    assert res.status_code == 201
    proj = res.json()
    proj_id = proj["id"]
    assert proj["name"] == "E2E Test Project"

    # 2. List projects
    res = client.get("/api/projects")
    assert res.status_code == 200
    projects = res.json()
    assert any(p["id"] == proj_id for p in projects)

    # 3. Get single project
    res = client.get(f"/api/projects/{proj_id}")
    assert res.status_code == 200
    assert res.json()["id"] == proj_id

    # 4. Delete project
    res = client.delete(f"/api/projects/{proj_id}")
    assert res.status_code == 200

    # 5. Verify deleted
    res = client.get(f"/api/projects/{proj_id}")
    assert res.status_code == 404
