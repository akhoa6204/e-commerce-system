def staff_badges(request):
    """Số đếm hiển thị cạnh menu quản trị (chỉ tính khi vào khu quản trị)."""
    if not request.path.startswith("/quan-tri/") or not getattr(request, "user", None) or not request.user.is_staff:
        return {}
    from .services import badge_counts

    return {"staff_badges": badge_counts()}
