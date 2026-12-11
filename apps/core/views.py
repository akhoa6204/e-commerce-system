from django.contrib.admin.views.decorators import staff_member_required
from django.core.files.storage import default_storage
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView


class StyleguideView(TemplateView):
    """Trang xem nhanh các component dùng chung."""

    template_name = "core/styleguide.html"


def page_not_found(request, exception=None):
    return render(request, "core/404.html", status=404)


@staff_member_required(login_url="accounts:login")
@require_POST
def upload_image(request):
    """Tải ảnh chèn vào nội dung soạn thảo (mô tả sản phẩm, bài viết). Trả JSON {url} cho trình soạn thảo."""
    f = request.FILES.get("image")
    if not f or not (f.content_type or "").startswith("image/"):
        return JsonResponse({"error": "Vui lòng chọn file ảnh."}, status=400)
    if f.size > 5 * 1024 * 1024:
        return JsonResponse({"error": "Ảnh tối đa 5MB."}, status=400)
    name = default_storage.save(f"editor/{timezone.now():%Y/%m}/{f.name}", f)
    return JsonResponse({"url": default_storage.url(name)})
