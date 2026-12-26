"""Integration tests for carousel API endpoints."""

import pytest


@pytest.mark.integration
class TestCarouselEndpoints:
    """Integration tests for carousel API endpoints."""

    @pytest.mark.asyncio
    async def test_create_carousel(self, client):
        """Given valid carousel data, when POST /api/carousels, then returns 201."""
        payload = {
            "topic": "Machine Learning Basics",
            "audience": "Beginners",
            "niche": "AI Education",
        }
        response = await client.post("/api/carousels", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["topic"] == "Machine Learning Basics"
        assert data["status"] == "pending"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_carousel_with_options(self, client):
        """Given carousel with options, when POST, then returns configured project."""
        payload = {
            "topic": "Deep Learning",
            "audience": "Advanced",
            "niche": "AI",
            "theme": "cybersecurity",
        }
        response = await client.post("/api/carousels", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["theme"] == "cybersecurity"

    @pytest.mark.asyncio
    async def test_create_carousel_validation_error(self, client):
        """Given missing required fields, when POST, then returns 422."""
        payload = {"topic": "Test"}
        response = await client.post("/api/carousels", json=payload)
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_list_carousels_empty(self, client):
        """Given no carousels, when GET /api/carousels, then returns empty list."""
        response = await client.get("/api/carousels")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_list_carousels_with_data(self, client):
        """Given carousels exist, when GET, then returns list with items."""
        payload = {
            "topic": "Test Carousel",
            "audience": "Everyone",
            "niche": "Tech",
        }
        await client.post("/api/carousels", json=payload)

        response = await client.get("/api/carousels")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert len(data["items"]) >= 1
        assert data["items"][0]["topic"] == "Test Carousel"

    @pytest.mark.asyncio
    async def test_get_carousel_by_id(self, client):
        """Given carousel exists, when GET /api/carousels/{id}, then returns it."""
        payload = {
            "topic": "Get By ID Test",
            "audience": "Everyone",
            "niche": "Tech",
        }
        create_response = await client.post("/api/carousels", json=payload)
        carousel_id = create_response.json()["id"]

        response = await client.get(f"/api/carousels/{carousel_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == carousel_id
        assert data["topic"] == "Get By ID Test"

    @pytest.mark.asyncio
    async def test_get_carousel_not_found(self, client):
        """Given non-existent ID, when GET, then returns 404."""
        response = await client.get(
            "/api/carousels/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_carousel_blog_not_generated(self, client):
        """Given carousel without blog, when GET blog, then returns 404."""
        payload = {
            "topic": "Blog Test",
            "audience": "Everyone",
            "niche": "Tech",
        }
        create_response = await client.post("/api/carousels", json=payload)
        carousel_id = create_response.json()["id"]

        response = await client.get(f"/api/carousels/{carousel_id}/blog")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_carousel(self, client):
        """Given carousel exists, when DELETE, then returns 204 and removes it."""
        payload = {
            "topic": "Delete Test",
            "audience": "Everyone",
            "niche": "Tech",
        }
        create_response = await client.post("/api/carousels", json=payload)
        carousel_id = create_response.json()["id"]

        response = await client.delete(f"/api/carousels/{carousel_id}")
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_carousel_not_found(self, client):
        """Given non-existent ID, when DELETE, then returns 404."""
        response = await client.delete(
            "/api/carousels/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_carousels_with_status_filter(self, client):
        """Given carousels with different statuses, when filtered, then returns matching."""
        payload = {
            "topic": "Filter Test",
            "audience": "Everyone",
            "niche": "Tech",
        }
        await client.post("/api/carousels", json=payload)

        response = await client.get("/api/carousels?status=pending")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert all(item["status"] == "pending" for item in data["items"])

    @pytest.mark.asyncio
    async def test_list_carousels_pagination(self, client):
        """Given multiple carousels, when paginated, then returns correct page."""
        for i in range(3):
            await client.post(
                "/api/carousels",
                json={
                    "topic": f"Pagination Test {i}",
                    "audience": "Everyone",
                    "niche": "Tech",
                },
            )

        response = await client.get("/api/carousels?limit=2&offset=0")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 2
        assert data["total"] >= 3

    @pytest.mark.asyncio
    async def test_get_carousel_download_not_generated(self, client):
        """Given carousel without output, when GET download, then returns 404."""
        payload = {
            "topic": "Download Test",
            "audience": "Everyone",
            "niche": "Tech",
        }
        create_response = await client.post("/api/carousels", json=payload)
        carousel_id = create_response.json()["id"]

        response = await client.get(f"/api/carousels/{carousel_id}/download")
        assert response.status_code == 404
