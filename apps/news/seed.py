"""Bài viết mẫu cho trang Tin tức (gọi từ lệnh seed_demo)."""
from datetime import timedelta

from django.utils import timezone

from apps.catalog.models import Product

from .models import Post, PostCategory

CATEGORIES = [("Tin công nghệ", "tin-cong-nghe"), ("Đánh giá", "danh-gia"), ("So sánh", "so-sanh"),
              ("Mẹo hay", "meo-hay"), ("Khuyến mãi", "khuyen-mai")]

IPHONE_REVIEW = """
<p>Ba tháng là đủ để cảm giác “máy mới” qua đi. Lúc này những gì còn lại mới là lý do thật để bạn trả hơn 30 triệu đồng cho một chiếc điện thoại. Chúng tôi dùng iPhone 16 Pro Max làm máy chính từ tháng 9, song song với một chiếc 15 Pro Max để so sánh.</p>
<h2>Thiết kế và cảm giác cầm</h2>
<p>Viền titan mảnh hơn đời trước một chút, nhưng máy vẫn nặng <strong style="color: #B42318">227 gram</strong>. Sau vài tuần, bạn sẽ quen; nếu tay nhỏ, hãy cầm thử bản 16 Pro trước khi quyết định.</p>
<p>Nút Camera Control mới hữu ích hơn chúng tôi nghĩ khi chụp nhanh, nhưng thao tác vuốt để chỉnh thông số cần thời gian làm quen.</p>
<h2>Pin: điểm đáng tiền nhất</h2>
<p>Đây là phần chúng tôi bất ngờ nhất. Một ngày dùng nặng, gồm quay 4K, chơi game và định vị, máy vẫn còn <mark>khoảng 30% lúc đi ngủ</mark>.</p>
<div data-block="stats"><div>Pin sau 90 ngày<b>98%</b>sức khoẻ pin</div><div>Dùng liên tục<b>13 giờ</b>màn hình bật, hỗn hợp</div><div>Sạc 0 → 50%<b>28 phút</b>củ 30W</div></div>
<blockquote>“Lần đầu tiên tôi không mang theo sạc dự phòng khi đi công tác hai ngày.”</blockquote>
<div data-product="iphone-16-pro-max"></div>
<h2>Camera sau 3 tháng</h2>
<p>Ống tele 5x giờ có trên cả hai bản Pro. Ảnh chân dung ngoài trời đẹp và ổn định; ảnh thiếu sáng vẫn hơi nhoè ở vùng tối khi phóng to, nhưng tốt hơn rõ so với 15 Pro Max.</p>
<p>Quay video 4K 120fps là điểm cộng lớn cho ai làm nội dung, đổi lại máy ấm lên khá nhanh khi quay lâu.</p>
<h2>Có nên lên đời?</h2>
<p>Nếu bạn đang dùng iPhone 13 Pro Max trở về trước, đây là bản nâng cấp đáng tiền, chủ yếu nhờ pin và camera. Từ 15 Pro Max lên thì khác biệt chưa đủ lớn, trừ khi bạn quay video nhiều.</p>
"""

LAPTOP_BATTERY = """
<p>Pin laptop là linh kiện hao mòn nhanh nhất, nhưng cũng là thứ dễ kéo dài tuổi thọ nhất nếu bạn đổi vài thói quen nhỏ.</p>
<h2>1. Giới hạn sạc ở 80%</h2>
<p>Phần lớn laptop hiện nay (ASUS, Lenovo, Dell, MacBook) đều có tuỳ chọn giới hạn sạc. Pin lithium bền nhất khi ở khoảng 20–80%, nên nếu bạn cắm sạc cả ngày, đây là cài đặt nên bật đầu tiên.</p>
<h2>2. Chỉnh chế độ hiệu năng theo nhu cầu</h2>
<p>Chế độ hiệu năng cao làm máy nóng hơn, và nhiệt độ là kẻ thù của pin. Khi chỉ soạn văn bản hay lướt web, hãy chuyển sang chế độ cân bằng hoặc tiết kiệm.</p>
<h2>3. Đừng để máy sập nguồn thường xuyên</h2>
<p>Xả cạn về 0% thường xuyên làm pin chai nhanh. Cắm sạc khi còn khoảng 20% là đủ.</p>
<h2>4. Giữ máy thoáng khí</h2>
<p>Đặt laptop trên chăn, gối khiến quạt không hút được gió. Một chiếc đế tản nhiệt giá vài trăm nghìn giúp ích nhiều hơn bạn nghĩ.</p>
<h2>5. Cập nhật BIOS và driver</h2>
<p>Nhà sản xuất thường tối ưu quản lý điện năng qua các bản cập nhật. Kiểm tra mỗi vài tháng một lần.</p>
<div data-product="asus-zenbook-14-oled"></div>
"""

AIRPODS_VS = """
<p>Chọn tai nghe không dây cao cấp năm nay chủ yếu xoay quanh một câu hỏi: bạn dùng iPhone hay Android?</p>
<h2>Chống ồn</h2>
<p>Cả hai đều chống ồn tốt trên tàu xe và văn phòng. AirPods Pro 2 xử lý tiếng gió tốt hơn một chút, còn Galaxy Buds3 Pro cắt tiếng ồn tần số thấp như tiếng động cơ sâu hơn.</p>
<h2>Âm thanh</h2>
<p>AirPods Pro 2 cân bằng, dễ nghe. Buds3 Pro có âm trầm dày hơn và hỗ trợ codec chất lượng cao khi dùng với điện thoại Samsung.</p>
<table><thead><tr><th></th><th>AirPods Pro 2</th><th>Galaxy Buds3 Pro</th></tr></thead><tbody><tr><td>Pin (có ANC)</td><td>6 giờ</td><td>6 giờ</td></tr><tr><td>Sạc không dây</td><td>Có, MagSafe</td><td>Có</td></tr><tr><td>Chống nước</td><td>IP54</td><td>IP57</td></tr></tbody></table>
<h2>Nên chọn tai nghe nào?</h2>
<p>Dùng iPhone, Mac: chọn AirPods Pro 2 vì chuyển thiết bị tự động và âm thanh không gian. Dùng Samsung: Buds3 Pro cho trải nghiệm trọn vẹn hơn.</p>
<div data-product="airpods-pro-2-usbc"></div>
"""

WATCH = """
<p>Apple Watch Series 10 là bản nâng cấp về thiết kế lớn nhất trong vài năm gần đây.</p>
<h2>Màn hình lớn hơn, thân mỏng hơn</h2>
<p>Màn hình góc rộng giúp đọc thông báo dễ hơn khi nhìn nghiêng, trong khi thân máy mỏng chỉ 9,7 mm.</p>
<h2>Phát hiện ngưng thở khi ngủ</h2>
<p>Tính năng mới theo dõi nhịp thở trong lúc ngủ và cảnh báo khi phát hiện dấu hiệu bất thường kéo dài.</p>
<h2>Có nên nâng cấp từ Series 9?</h2>
<p>Nếu Series 9 vẫn chạy tốt, bạn có thể chờ thêm. Người đang dùng Series 6 trở về trước sẽ thấy khác biệt rõ.</p>
<div data-product="apple-watch-se-44mm"></div>
"""

ANDROID_IOS = """
<p>Chuyển từ Android sang iPhone giờ đơn giản hơn nhiều nhờ ứng dụng Chuyển sang iOS, nhưng vẫn có vài chỗ dễ sai.</p>
<h2>Chuẩn bị trước khi chuyển</h2>
<ul><li>Sạc đầy cả hai máy và kết nối cùng một mạng Wi-Fi.</li><li>Cài ứng dụng Chuyển sang iOS trên máy Android.</li><li>Đảm bảo iPhone còn đủ dung lượng cho dữ liệu cũ.</li></ul>
<h2>Các bước thực hiện</h2>
<ol><li>Trên iPhone mới, chọn Chuyển dữ liệu từ Android trong lúc cài đặt.</li><li>Nhập mã 6 số hiện trên iPhone vào máy Android.</li><li>Chọn danh bạ, tin nhắn, ảnh, lịch rồi chờ hoàn tất.</li></ol>
<h2>Lỗi hay gặp</h2>
<p>Nếu quá trình bị ngắt giữa chừng, hãy tắt dữ liệu di động trên máy Android và tắt chế độ tối ưu hoá Wi-Fi rồi thử lại.</p>
<div data-product="iphone-16"></div>
"""

SALE = """
<p>Sale 12.12 năm nay áp dụng duy nhất trong ngày 12/12 với mức giảm đến 12% cho điện thoại, tai nghe, đồng hồ.</p>
<h2>Điện thoại</h2>
<p>iPhone 16, Samsung Galaxy S25 và Xiaomi Redmi Note 14 nằm trong danh sách giảm sâu nhất.</p>
<div data-product="samsung-galaxy-s25"></div>
<h2>Tai nghe và loa</h2>
<p>Sony WH-1000XM5 và JBL Flip 6 giảm đến hơn 1 triệu đồng. Kết hợp mã PK10 cho phụ kiện để giảm thêm.</p>
<h2>Lưu ý khi mua</h2>
<p>Giá sốc áp dụng tự động trong giỏ hàng, số lượng có hạn. Mỗi đơn vẫn dùng được thêm một mã giảm giá.</p>
"""

MACBOOK = """
<p>MacBook Air M3 đang có giá tốt, nhưng tin đồn về M4 khiến nhiều người phân vân.</p>
<h2>M4 hơn bao nhiêu?</h2>
<p>Theo các bài thử trên MacBook Pro và iPad, M4 nhanh hơn M3 khoảng 20–25% ở tác vụ đơn nhân và đa nhân. Với văn phòng, học tập, khác biệt này khó nhận ra.</p>
<h2>Giá M3 hiện tại có đáng mua?</h2>
<p>Ở mức giá hiện tại, M3 là lựa chọn hợp lý cho sinh viên và dân văn phòng. Nếu bạn dựng video 4K thường xuyên, hãy cân nhắc chờ.</p>
<div data-product="macbook-air-13-m3"></div>
"""

POSTS = [
    ("iPhone 16 Pro Max sau 3 tháng: pin là điểm đáng tiền nhất", "iphone-16-pro-max-sau-3-thang", "danh-gia",
     "Màn hình, camera và thời lượng pin sau 90 ngày dùng thật, so với 15 Pro Max.", IPHONE_REVIEW, "#E9E1D6",
     "iPhone 16, pin, đánh giá", ["iphone-16-pro-max"], "Minh Anh", True, 1, 1240),
    ("5 cách kéo dài tuổi thọ pin laptop mà ít người làm", "5-cach-keo-dai-tuoi-tho-pin-laptop", "meo-hay",
     "Giới hạn sạc 80%, chỉnh hiệu năng và vài thói quen nhỏ giúp pin bền thêm 1 năm.", LAPTOP_BATTERY, "#E3E8EE",
     "laptop, pin, mẹo", ["asus-zenbook-14-oled", "macbook-air-13-m3"], "Quốc Huy", False, 2, 860),
    ("AirPods Pro 2 hay Galaxy Buds3 Pro: chọn tai nghe nào?", "airpods-pro-2-hay-galaxy-buds3-pro", "so-sanh",
     "Chống ồn, âm thanh và độ tương thích khi bạn dùng iPhone hoặc Android.", AIRPODS_VS, "#ECE8F1",
     "tai nghe, AirPods, so sánh", ["airpods-pro-2-usbc"], "Thu Trang", False, 3, 1520),
    ("Apple Watch Series 10 có gì mới so với Series 9", "apple-watch-series-10-co-gi-moi", "tin-cong-nghe",
     "Màn hình lớn hơn, mỏng hơn và tính năng phát hiện ngưng thở khi ngủ.", WATCH, "#E6EEE9",
     "Apple Watch, đồng hồ", ["apple-watch-se-44mm"], "Minh Anh", False, 4, 640),
    ("Chuyển dữ liệu từ Android sang iPhone không mất tin nhắn", "chuyen-du-lieu-android-sang-iphone", "meo-hay",
     "Hướng dẫn từng bước với ứng dụng Chuyển sang iOS, kèm lỗi hay gặp.", ANDROID_IOS, "#EDE7DD",
     "iPhone, hướng dẫn", ["iphone-16", "iphone-16-pro-max"], "Quốc Huy", False, 5, 990),
    ("Sale 12.12: danh sách sản phẩm giảm sâu nhất năm", "sale-12-12-san-pham-giam-sau-nhat", "khuyen-mai",
     "Tổng hợp sản phẩm giảm giá, áp dụng duy nhất ngày 12/12.", SALE, "#F3E3DF",
     "khuyến mãi, Sale 12.12", ["samsung-galaxy-s25", "sony-wh1000xm5"], "Pixel House", False, 6, 2100),
    ("Nên mua MacBook Air M3 hay chờ M4?", "nen-mua-macbook-air-m3-hay-cho-m4", "so-sanh",
     "Chip M4 hơn bao nhiêu, và mức giá M3 hiện tại có đáng để mua ngay.", MACBOOK, "#EEEAE3",
     "MacBook, laptop, so sánh", ["macbook-air-13-m3"], "Thu Trang", False, 7, 730),
]


def seed_news():
    if Post.objects.exists():
        return 0
    cats = {slug: PostCategory.objects.get_or_create(slug=slug, defaults={"name": name, "order": i})[0]
            for i, (name, slug) in enumerate(CATEGORIES)}
    now = timezone.now()
    for title, slug, cat, excerpt, content, bg, tags, products, author, featured, days, views in POSTS:
        post = Post.objects.create(title=title, slug=slug, category=cats[cat], excerpt=excerpt, content=content.strip(),
                                   cover_bg=bg, tags=tags, author_name=author, is_featured=featured, view_count=views,
                                   status=Post.Status.PUBLISHED, published_at=now - timedelta(days=days))
        post.products.set(Product.objects.filter(slug__in=products))
    return len(POSTS)


def seed_news_images(media_dir):
    """Gắn ảnh bìa mẫu (seed/media/news/<slug>.png) cho bài chưa có ảnh. Chạy lại không tải trùng."""
    from django.core.files import File

    n = 0
    for post in Post.objects.filter(cover=""):
        path = media_dir / "news" / f"{post.slug}.png"
        if path.exists():
            with path.open("rb") as fh:
                post.cover.save(path.name, File(fh), save=True)
            n += 1
    return n
