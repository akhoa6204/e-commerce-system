import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import sepay


@csrf_exempt
@require_POST
def sepay_webhook(request):
    """Endpoint JSON duy nhất của hệ thống: SePay gọi khi có giao dịch. Phải trả {"success": true}."""
    if not sepay.verify_request(request):
        return JsonResponse({"success": False, "message": "Unauthorized"}, status=401)
    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "message": "Invalid JSON"}, status=400)
    sepay.handle_webhook(payload)
    return JsonResponse({"success": True})
