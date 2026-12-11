"""Khu quản trị tin tức: danh sách bài, soạn bài, chuyên mục, vị trí hiển thị."""
import json

from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Max, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.catalog.models import Product
from apps.core.forms import StyledModelForm
from apps.core.utils import slugify_vi, unique_slug
from apps.orders.staff_views import staff_required

from .models import NewsSettings, Post, PostCategory

DT = forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")


class PostForm(StyledModelForm):
    class Meta:
        model = Post
        fields = ["title", "excerpt", "category", "tags", "author_name", "products", "cover", "cover_caption", "cover_bg", "content",
                  "slug", "is_featured", "published_at", "meta_title", "meta_description"]
        widgets = {"published_at": DT, "excerpt": forms.Textarea(attrs={"rows": 2}), "content": forms.Textarea}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False
        self.fields["products"].required = False
        self.fields["published_at"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["category"].empty_label = "Chọn chuyên mục"

    def clean_slug(self):
        slug = slugify_vi(self.cleaned_data.get("slug") or "")[:220]
        if slug and Post.objects.filter(slug=slug).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Đường dẫn đã được dùng cho bài khác.")
        return slug


class PostCategoryForm(StyledModelForm):
    class Meta:
        model = PostCategory
        fields = ["name", "slug", "description", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False

    def clean_slug(self):
        slug = slugify_vi(self.cleaned_data.get("slug") or self.cleaned_data.get("name") or "")[:100]
        if PostCategory.objects.filter(slug=slug).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Đường dẫn đã được dùng.")
        return slug


def post_state(post, now):
    """(nhãn, tone) theo trạng thái thực tế: bài lên lịch đã tới giờ coi như đã đăng."""
    if post.status == Post.Status.SCHEDULED and post.published_at and post.published_at > now:
        return "scheduled", "Lên lịch", "info"
    if post.status in (Post.Status.PUBLISHED, Post.Status.SCHEDULED):
        return "published", "Đã đăng", "ok"
    if post.status == Post.Status.HIDDEN:
        return "hidden", "Đã ẩn", "outline"
    return "draft", "Bản nháp", "neutral"


@staff_required
def post_list(request):
    now = timezone.now()
    p = request.GET
    qs = Post.objects.select_related("category", "author").order_by("-updated_at")
    if p.get("q"):
        qs = qs.filter(title__icontains=p["q"].strip())
    if p.get("chuyen-muc"):
        qs = qs.filter(category__slug=p["chuyen-muc"])
    if p.get("tac-gia"):
        qs = qs.filter(Q(author_name=p["tac-gia"]) | Q(author__full_name=p["tac-gia"]))
    posts = []
    for post in qs:
        post.state, post.state_label, post.state_tone = post_state(post, now)
        posts.append(post)
    counts = {}
    for post in posts:
        counts[post.state] = counts.get(post.state, 0) + 1
    tab = p.get("status", "")
    tabs = [("", "Tất cả", len(posts))] + [(k, label, counts.get(k, 0)) for k, label in
                                           [("published", "Đã đăng"), ("scheduled", "Lên lịch"), ("draft", "Bản nháp"), ("hidden", "Đã ẩn")]]
    if tab:
        posts = [x for x in posts if x.state == tab]
    authors = sorted({x.byline for x in Post.objects.select_related("author")})
    return render(request, "news/staff/list.html", {
        "page": Paginator(posts, 20).get_page(p.get("page")), "tabs": tabs, "tab": tab, "params": p, "authors": authors,
        "categories": PostCategory.objects.annotate(n=Count("posts")).order_by("order", "name"),
        "settings": NewsSettings.load(), "cat_form": PostCategoryForm(),
    })


@staff_required
@require_POST
def post_action(request, pk):
    post = get_object_or_404(Post, pk=pk)
    action = request.POST.get("action")
    if action == "publish":
        post.status, post.published_at = Post.Status.PUBLISHED, timezone.now()
        post.save()
        messages.success(request, f"Đã đăng “{post.title}”.")
    elif action == "hide":
        post.status = Post.Status.HIDDEN
        post.save()
        messages.success(request, f"Đã ẩn “{post.title}”. Link cũ sẽ chuyển về trang Tin tức.")
    elif action == "show":
        post.status = Post.Status.PUBLISHED
        post.save()
        messages.success(request, f"Đã hiện lại “{post.title}”.")
    elif action == "duplicate":
        products = list(post.products.all())
        post.pk, post.id = None, None
        post.title = f"{post.title} (bản sao)"
        post.slug = unique_slug(post, post.title, max_length=220)
        post.status, post.published_at, post.view_count, post.is_featured = Post.Status.DRAFT, None, 0, False
        post.save()
        post.products.set(products)
        messages.success(request, "Đã tạo bản nháp mới từ bài này.")
        return redirect("staff_news:edit", pk=post.pk)
    elif action == "delete":
        if post.status in (Post.Status.DRAFT, Post.Status.HIDDEN):
            post.delete()
            messages.success(request, "Đã xoá bài viết.")
        else:
            messages.error(request, "Chỉ xoá được bài đã ẩn hoặc bản nháp.")
    return redirect(request.POST.get("next") or "staff_news:list")


@staff_required
def post_edit(request, pk=None):
    post = get_object_or_404(Post, pk=pk) if pk else Post(author=request.user, author_name=request.user.full_name)
    saved_slug = post.slug
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == "POST":
        action = request.POST.get("action", "save")
        if form.is_valid():
            post = form.save(commit=False)
            now = timezone.now()
            if action == "draft":
                post.status = Post.Status.DRAFT
            elif action == "publish":
                post.status, post.published_at = Post.Status.PUBLISHED, now
            elif action == "schedule":
                if not post.published_at or post.published_at <= now:
                    form.add_error("published_at", "Chọn thời điểm đăng trong tương lai.")
            elif action == "hide":
                post.status = Post.Status.HIDDEN
            if not form.errors:
                if action == "schedule":
                    post.status = Post.Status.SCHEDULED
                if not post.slug:
                    post.slug = unique_slug(post, post.title, max_length=220)
                post.save()
                form.save_m2m()
                messages.success(request, {"draft": "Đã lưu nháp.", "publish": "Đã đăng bài.", "schedule": f"Đã lên lịch đăng lúc {timezone.localtime(post.published_at):%H:%M %d/%m}.",
                                           "hide": "Đã ẩn bài."}.get(action, "Đã cập nhật bài viết."))
                return redirect("staff_news:edit", pk=post.pk)
        messages.error(request, "Vui lòng kiểm tra lại các trường được đánh dấu.")
        post.slug = saved_slug  # giữ link xem trước đúng khi form lỗi
    picked = [int(getattr(v, "pk", v)) for v in form["products"].value() or []]
    products = list(Product.objects.order_by("name").values("id", "slug", "name"))
    return render(request, "news/staff/edit.html", {
        "form": form, "post": post, "state": post_state(post, timezone.now()) if post.pk else None,
        "products_json": json.dumps([{"slug": x["slug"], "name": x["name"]} for x in products]),
        "picker_json": json.dumps([{"t": "products", "id": x["id"], "label": x["name"]} for x in products]),
        "picked_json": json.dumps([{"t": "products", "id": i} for i in picked]),
    })


@staff_required
@require_POST
def category_save(request, pk=None):
    cat = get_object_or_404(PostCategory, pk=pk) if pk else PostCategory()
    form = PostCategoryForm(request.POST, instance=cat)
    if form.is_valid():
        if not cat.pk:
            form.instance.order = (PostCategory.objects.aggregate(m=Max("order"))["m"] or 0) + 1
        form.save()
        messages.success(request, f"Đã lưu chuyên mục {form.instance.name}.")
    else:
        messages.error(request, "; ".join(e for errs in form.errors.values() for e in errs))
    return redirect("staff_news:list")


@staff_required
@require_POST
def category_reorder(request):
    for i, pk in enumerate(int(x) for x in request.POST.get("ids", "").split(",") if x.isdigit()):
        PostCategory.objects.filter(pk=pk).update(order=i)
    return HttpResponse(status=204)


@staff_required
@require_POST
def settings_save(request):
    s = NewsSettings.load()
    for f in ("show_in_menu", "show_on_home", "show_on_product"):
        setattr(s, f, bool(request.POST.get(f)))
    s.save()
    return HttpResponse('<span class="text-xs text-ok">Đã lưu</span>')
