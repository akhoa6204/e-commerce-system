from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Product

from .content import clean_html, read_minutes


class NewsSettings(models.Model):
    """Bật/tắt các vị trí hiển thị tin tức trên cửa hàng (một bản ghi duy nhất)."""

    show_in_menu = models.BooleanField("Mục Tin tức trên thanh menu", default=True)
    show_on_home = models.BooleanField("Khối Tin mới ở trang chủ", default=True)
    show_on_product = models.BooleanField("Bài liên quan ở trang sản phẩm", default=True)

    class Meta:
        verbose_name = verbose_name_plural = "Cài đặt tin tức"

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class PostCategory(models.Model):
    name = models.CharField("Tên chuyên mục", max_length=80)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.CharField("Mô tả ngắn", max_length=255, blank=True, help_text="Hiện dưới tiêu đề trang chuyên mục và trên Google")
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField("Hiện nút lọc ở trang Tin tức", default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Chuyên mục"
        verbose_name_plural = "Chuyên mục"

    def __str__(self):
        return self.name


class PostQuerySet(models.QuerySet):
    def published(self):
        """Bài đã đăng, gồm bài lên lịch đã tới giờ."""
        return self.filter(status__in=[Post.Status.PUBLISHED, Post.Status.SCHEDULED], published_at__lte=timezone.now())

    def for_cards(self):
        return self.select_related("category", "author")


class Post(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Nháp"
        SCHEDULED = "scheduled", "Lên lịch"
        PUBLISHED = "published", "Đã đăng"
        HIDDEN = "hidden", "Đã ẩn"

    title = models.CharField("Tiêu đề", max_length=200)
    slug = models.SlugField("Đường dẫn", max_length=220, unique=True)
    category = models.ForeignKey(PostCategory, on_delete=models.PROTECT, related_name="posts", verbose_name="Chuyên mục")
    excerpt = models.CharField("Tóm tắt", max_length=300, blank=True)
    cover = models.ImageField("Ảnh bìa", upload_to="news/%Y/%m/", blank=True)
    cover_caption = models.CharField("Chú thích ảnh bìa", max_length=200, blank=True)
    cover_bg = models.CharField("Màu nền ảnh bìa", max_length=7, default="#EDE7DD")
    content = models.TextField("Nội dung", blank=True)
    tags = models.CharField("Thẻ", max_length=255, blank=True, help_text="Cách nhau bởi dấu phẩy")
    products = models.ManyToManyField(Product, blank=True, related_name="posts", verbose_name="Sản phẩm gắn với bài")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="posts")
    author_name = models.CharField("Tên tác giả hiển thị", max_length=80, blank=True)
    status = models.CharField("Trạng thái", max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField("Đăng lúc", null=True, blank=True, db_index=True)
    is_featured = models.BooleanField("Nổi bật", default=False)
    view_count = models.PositiveIntegerField(default=0)
    reading_minutes = models.PositiveSmallIntegerField(default=1)
    meta_title = models.CharField(max_length=70, blank=True)
    meta_description = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-created_at"]
        verbose_name = "Bài viết"
        verbose_name_plural = "Bài viết"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("news:detail", args=[self.slug])

    def save(self, *args, **kwargs):
        self.content = clean_html(self.content)
        self.reading_minutes = read_minutes(self.content)
        if self.status in (self.Status.PUBLISHED, self.Status.SCHEDULED) and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    @property
    def byline(self):
        return self.author_name or (self.author.full_name if self.author_id else "Pixel House")

    @property
    def is_live(self):
        return self.status in (self.Status.PUBLISHED, self.Status.SCHEDULED) and self.published_at and self.published_at <= timezone.now()


class PostImage(models.Model):
    """Ảnh tải lên từ trình soạn bài; chú thích và alt lưu cùng ảnh trong nội dung."""

    post = models.ForeignKey(Post, null=True, blank=True, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="news/%Y/%m/")
    caption = models.CharField(max_length=200, blank=True)
    alt = models.CharField(max_length=200, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
