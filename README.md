# News Hub

News Hub là dashboard tin tức cá nhân bằng tiếng Việt. Giao diện tối có trang tổng quan, danh sách bài mới nhất, tìm kiếm, lọc theo thời gian, chủ đề và tag. Mỗi số dẫn nguồn mở bài báo gốc. Phần **Xem bài dẫn nguồn** hiển thị các bài liên quan và tóm tắt tương ứng.

## Cách bản tin được tạo

1. Collector đọc RSS của từng báo và tìm bài theo các truy vấn cấu hình qua Bing News RSS. Bạn có thể chọn Google News RSS theo chủ đề. Thời gian đăng được dùng để lọc tin, kể cả khi bộ tìm kiếm trả bài cũ.
2. Tin trùng URL hoặc tiêu đề chuẩn hóa được gộp. Collector trích câu đầu từ nội dung RSS hoặc trang nguồn khi đọc được. Khi có khóa OpenAI, collector tạo bản tóm tắt tiếng Việt từ nội dung đã lấy. Bài chỉ có tiêu đề được ghi rõ trên trang.
3. Quy tắc từ khóa gắn tag như `Kinh tế/Thị trường/Chứng khoán`. Lọc theo tag cha sẽ bao gồm các tag con. Tin trong cùng chủ đề có tiêu đề đủ tương đồng được xếp thành một diễn biến. Các diễn biến được xếp hạng theo số nguồn, số bài và độ mới. Khi thiếu bài để đối chiếu, dashboard chọn bài gần nhất cho từng chủ đề.

Cụm tin được tạo bằng độ trùng từ trong tiêu đề nên có thể tách các bài dùng cách diễn đạt khác nhau. Với nguồn trả lỗi, bản tin tiếp tục dùng dữ liệu đã lưu trong khung thời gian của chủ đề. SQLite lưu dữ liệu tối thiểu 30 ngày để lần lấy tin sau tái sử dụng phần đã xử lý. Collector chỉ cần một tiến trình.

## Chạy trên VPS

Yêu cầu Docker Engine và Docker Compose v2. Cấu hình mặc định chạy mỗi 30 phút, chia sẻ SQLite qua volume và mở HTTP trên loopback.

```sh
git clone https://github.com/blue8284/news_hub.git
cd news_hub
cp .env.example .env
docker compose up -d --build
docker compose logs -f collector
```

Đặt Caddy hoặc reverse proxy tương đương trên VPS để truy cập từ bên ngoài. Ví dụ Caddy sau khi DNS trỏ về VPS và cổng 80/443 được mở:

```caddyfile
news.example.com {
    basic_auth {
        reader HASH_MAT_KHAU
    }
    reverse_proxy 127.0.0.1:3000
}
```

Chạy `caddy hash-password` để tạo hash và thay `HASH_MAT_KHAU`. Nếu đổi `NEWS_PORT`, cập nhật cổng đích trong Caddy. Khi cập nhật mã, chạy lại `docker compose up -d --build`. Volume `news-data` giữ dữ liệu qua các lần cập nhật container. Sao lưu bằng cơ chế backup SQLite để lấy bản nhất quán khi collector đang chạy.

## Thêm chủ đề

Tạo một tệp mới trong [`config/topics`](config/topics). Các tệp được đọc lại ở lượt thu thập tiếp theo. Có thể bỏ `queries` nếu chỉ dùng RSS hoặc bỏ `rss` nếu chỉ dùng tìm kiếm.

```toml
id = "mobility"
name = "Giao thông"
tag = "Giao thông"
icon = "chart"
color = "blue"
queries = ["metro đường sắt đô thị Việt Nam"]
search_provider = "bing"
lookback_hours = 168
max_articles = 18
rss = [
  { url = "https://vnexpress.net/rss/thoi-su.rss", match = ["metro", "đường sắt đô thị"] },
]

[tags]
"Giao thông/Đô thị/Metro" = ["metro", "tàu điện"]
"Giao thông/Hạ tầng" = ["hạ tầng", "nhà ga"]
```

- `id` phải duy nhất. Các lựa chọn `icon` là `cpu`, `chart`, `globe`, `leaf` và `news`. Các màu là `mint`, `blue`, `violet` và `amber`.
- `search_provider` nhận `bing` hoặc `google`. Với chủ đề quốc tế, có thể thêm `locale = { language = "en", country = "US" }` trước bảng `[tags]`.
- `match` lọc RSS theo cụm từ trong tiêu đề hoặc mô tả. `max_articles` giới hạn số bài chọn cho mỗi chủ đề ở một lượt thu thập. `enabled = false` ẩn chủ đề và bỏ qua lần thu thập tiếp theo.
- Chỉ thêm RSS từ nguồn bạn tin cậy. Đặt `NEWS_FETCH_ARTICLES=0` để chỉ đọc nội dung từ feed. Đặt `OPENAI_API_KEY` nếu muốn gửi văn bản bài báo đến OpenAI để tóm tắt. Biến này chỉ đi vào container collector.

## Chạy local

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m news_hub.collect
gunicorn --no-control-socket --preload --bind 127.0.0.1:3000 --threads 4 news_hub.web:app
```

Mở `http://127.0.0.1:3000`. Để thu thập định kỳ, chạy `python -m news_hub.collect --watch` trong tiến trình riêng. Route `/healthz` kiểm tra tiến trình web. Số nguồn trả lời ở lượt tải gần nhất được báo trong log collector.
