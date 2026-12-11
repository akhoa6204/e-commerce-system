class RememberSessionKeyMiddleware:
    """Ghi lại session_key trước khi đăng nhập (Django đổi key khi login) để gộp giỏ hàng."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request._cart_session_key = request.session.session_key
        return self.get_response(request)
