def test_root_and_favicon_routes(client):
    root_response = client.get("/")
    favicon_response = client.get("/favicon.ico")

    assert root_response.status_code == 200
    assert "Create an account" in root_response.text
    assert 'id="owner-name"' in root_response.text
    assert 'id="transfer-form"' in root_response.text
    assert 'href="/docs"' in root_response.text
    assert favicon_response.status_code == 204
