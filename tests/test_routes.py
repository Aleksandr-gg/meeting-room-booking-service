from app.main import app


def get_registered_routes() -> set[tuple[str, str]]:
    openapi_schema = app.openapi()
    registered_routes: set[tuple[str, str]] = set()

    for path, path_operations in openapi_schema["paths"].items():
        for method in path_operations:
            normalized_method = method.upper()

            if normalized_method in {
                "GET",
                "POST",
                "PUT",
                "PATCH",
                "DELETE",
                "OPTIONS",
                "HEAD",
            }:
                registered_routes.add((normalized_method, path))

    return registered_routes


def test_required_api_routes_are_registered() -> None:
    required_routes = {
        ("GET", "/api/v1/health"),
        ("POST", "/api/v1/users"),
        ("GET", "/api/v1/users/me"),
        ("GET", "/api/v1/users"),
        ("POST", "/api/v1/auth/token"),
        ("GET", "/api/v1/rooms"),
        ("POST", "/api/v1/rooms"),
        ("GET", "/api/v1/rooms/{room_id}"),
        ("PATCH", "/api/v1/rooms/{room_id}"),
        ("DELETE", "/api/v1/rooms/{room_id}"),
        ("GET", "/api/v1/rooms/{room_id}/slots"),
        ("POST", "/api/v1/rooms/{room_id}/slots"),
        ("GET", "/api/v1/rooms/{room_id}/slots/{slot_id}"),
        ("PATCH", "/api/v1/rooms/{room_id}/slots/{slot_id}"),
        ("DELETE", "/api/v1/rooms/{room_id}/slots/{slot_id}"),
        ("POST", "/api/v1/bookings"),
        ("GET", "/api/v1/bookings/me"),
        ("GET", "/api/v1/bookings"),
        ("DELETE", "/api/v1/bookings/{booking_id}"),
        ("GET", "/api/v1/availability"),
    }

    registered_routes = get_registered_routes()

    missing_routes = required_routes - registered_routes

    assert not missing_routes, (
        f"Не зарегистрированы обязательные маршруты: {sorted(missing_routes)}"
    )
