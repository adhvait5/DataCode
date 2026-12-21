def test_index(client):
    assert client.get("/").json() == {"service": "DataCode"}
