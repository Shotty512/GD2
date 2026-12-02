# GD2 — Triển khai Web/API/Database và kiểm soát release

Project thực hành đánh giá năng lực giai đoạn 2 (AI5), xây dựng hệ thống Web/API/Database bằng Docker Compose, kiểm soát quá trình phát hành với GitHub Actions và tìm hiểu Cloudflare Cache/WAF.

## 1. Thông tin project

| Thông tin | Giá trị |
|---|---|
| Sinh viên | Lê Huy Tuấn |
| Mã thực nghiệm | n = 10 |
| Docker Compose project | `ai5gd2n10` |
| Host port | `18090` |
| Thư mục trên server | `/srv/ai5_gd2/n10_huytuan` |
| Repository | [Shotty512/GD2](https://github.com/Shotty512/GD2) |
| Nhánh chính | `main` |
| Domain thực nghiệm Cloudflare | `lab.cule.io.vn` (chưa xác nhận hoạt động hoàn chỉnh) |

## 2. Kiến trúc hệ thống

```mermaid
flowchart LR
    C[Client / curl] -->|HTTP 18090| P[Nginx proxy :80]
    subgraph Compose[Docker Compose: ai5gd2n10]
        P -->|app:8000| A[Flask / Gunicorn]
        A -->|db:5432| D[(PostgreSQL 16)]
        D --- V[(db_data)]
    end
```

- **Nginx:** reverse proxy, service `proxy`, tiếp nhận request qua host port `18090`.
- **Flask / Gunicorn:** service `app`, cung cấp trang chủ và các API kiểm tra.
- **PostgreSQL:** service `db`, ứng dụng kết nối bằng service name `db` thay vì IP cố định.
- **Named volume:** `ai5gd2n10_db_data`, lưu dữ liệu PostgreSQL tại `/var/lib/postgresql/data`.

Chỉ Nginx publish cổng ra host; app và database không publish cổng riêng. Docker Compose quản lý network và tên container theo project, không cần khai báo `container_name`.

## 3. Cấu trúc thư mục

```text
GD2/
├── .github/
│   └── workflows/
│       └── ci-cd.yml
├── app/
│   ├── Dockerfile
│   ├── app.py
│   └── requirements.txt
├── nginx/
│   └── default.conf
├── compose.yaml
├── .env.example
├── .gitignore
└── README.md
```

File `.env` được tạo riêng trên server, không đưa lên GitHub. Nếu đã bổ sung tài nguyên CSS để làm Bài 2, thư mục `app/static/` có thể xuất hiện thêm. Nhật ký `AI_USAGE.md` và báo cáo PDF có thể được nộp kèm nếu cần.

## 4. Hướng dẫn triển khai

### 4.1. Yêu cầu môi trường

- Linux (Ubuntu Server hoặc môi trường tương đương).
- Docker Engine và Docker Compose v2.
- Git, curl, OpenSSL; cần thêm jq và flock nếu triển khai qua workflow SSH.
- Quyền sử dụng Docker và thư mục riêng được quản trị viên cấp.

Kiểm tra trước khi triển khai:

```bash
docker --version
docker compose version
ss -ltn 'sport = :18090'
docker ps --format 'table {{.Names}}\t{{.Ports}}'
```

Nếu cổng đã được nhóm khác sử dụng, liên hệ quản trị viên. Không tự ý dừng container hoặc thay đổi firewall của server chung.

### 4.2. Lấy mã nguồn

Trên môi trường mới, chuẩn bị thư mục đúng quy định rồi clone (chỉ khi thư mục đích chưa có dữ liệu):

```bash
mkdir -p /srv/ai5_gd2/n10_huytuan
git clone https://github.com/Shotty512/GD2.git /srv/ai5_gd2/n10_huytuan
cd /srv/ai5_gd2/n10_huytuan
```

Nếu project đã được triển khai, chỉ cần `cd` vào thư mục hiện có. Không clone đè lên project đang chạy. Kiểm tra `git status` và phiên bản trước khi cập nhật.

### 4.3. Thiết lập biến môi trường

Chỉ thực hiện khi chưa có `.env` và chưa khởi tạo database:

```bash
umask 077
cp -n .env.example .env
chmod 600 .env
```

Nội dung mẫu:

```dotenv
COMPOSE_PROJECT_NAME=ai5gd2n10
HOST_PORT=18090
DB_NAME=appdb
DB_USER=appuser
DB_PASSWORD=CHANGE_ME
```

Tạo mật khẩu ngẫu nhiên trong terminal riêng (`openssl rand -hex 24`) và sửa `DB_PASSWORD` bằng trình soạn thảo. Không chụp ảnh hoặc đưa mật khẩu vào repository. Với database đã được khởi tạo, giữ cấu hình `.env` hiện hành; việc đổi biến môi trường không tự đổi mật khẩu PostgreSQL trong volume cũ.

```bash
git check-ignore .env
docker compose -p ai5gd2n10 config --quiet
```

### 4.4. Build và khởi chạy

```bash
docker compose -p ai5gd2n10 up -d --build
docker compose -p ai5gd2n10 ps
```

Trạng thái mong đợi: `proxy`, `app`, `db` đang chạy; `db` healthy; chỉ `proxy` có ánh xạ host port `18090`.

## 5. Kiểm thử chức năng

Thực hiện trực tiếp trên server:

```bash
curl -i http://127.0.0.1:18090/
curl -i http://127.0.0.1:18090/api/health
curl -i http://127.0.0.1:18090/api/db-check
```

| Endpoint | Kết quả mong đợi |
|---|---|
| `GET /` | HTTP 200 — `Web App - AI5 GD2 N10 - Huy Tuan` |
| `GET /api/health` | HTTP 200 — `{"project":"ai5gd2n10","status":"ok"}` |
| `GET /api/db-check` | HTTP 200 — `{"database":"connected","result":1}` |

`/api/db-check` thực hiện truy vấn `SELECT 1` đến PostgreSQL để kiểm chứng kết nối thực tế; trạng thái container Up không thay thế được kiểm thử endpoint.

### Truy cập từ máy cá nhân qua SSH

Nếu host port chỉ truy cập được trên server, sử dụng SSH local forwarding (khi được phép). Chạy trên máy cá nhân, thay `SSH_USER` và `IP_SERVER` bằng thông tin được cấp:

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:18090:127.0.0.1:18090 SSH_USER@IP_SERVER
```

Giữ cửa sổ SSH mở rồi truy cập [http://localhost:18090/](http://localhost:18090/). Không cần mở firewall hay dùng IP origin Cloudflare để truy cập Bài 1.

## 6. Kiểm thử duy trì dữ liệu

Kiểm tra named volume:

```bash
docker volume ls --filter label=com.docker.compose.project=ai5gd2n10
```

Thực hiện ghi và đọc một bảng minh chứng (chỉ trên database thực nghiệm):

```bash
docker compose -p ai5gd2n10 exec -T db psql -v ON_ERROR_STOP=1 -U appuser -d appdb <<'SQL'
CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    project VARCHAR(50)
);
INSERT INTO students (name, project)
SELECT 'Huy Tuan', 'ai5gd2n10'
WHERE NOT EXISTS (
    SELECT 1 FROM students WHERE name = 'Huy Tuan' AND project = 'ai5gd2n10'
);
SELECT * FROM students ORDER BY id;
SQL
```

Ghi nhận ID container và dữ liệu trước khi tạo lại app:

```bash
docker compose -p ai5gd2n10 ps -q app
docker compose -p ai5gd2n10 ps -q db
```

Chỉ recreate ứng dụng, không recreate database:

```bash
docker compose -p ai5gd2n10 up -d --no-deps --force-recreate app
docker compose -p ai5gd2n10 ps
docker compose -p ai5gd2n10 ps -q app
docker compose -p ai5gd2n10 ps -q db
docker compose -p ai5gd2n10 exec -T db psql -U appuser -d appdb -c 'SELECT * FROM students ORDER BY id;'
docker compose -p ai5gd2n10 exec -T proxy nginx -s reload
curl -fsS http://127.0.0.1:18090/api/health
curl -fsS http://127.0.0.1:18090/api/db-check
```

Tiêu chí đạt: ID app thay đổi, DB vẫn chạy, bản ghi còn nguyên và API hoạt động trở lại. Thực nghiệm này không chứng minh khả năng phục hồi sau khi xóa volume hoặc lỗi ổ đĩa; named volume không thay thế bản sao lưu.

## 7. CI/CD với GitHub Actions

Workflow: [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml).

```mermaid
flowchart LR
    T[Push / Pull request / Manual] --> B[Build và Test]
    B -->|Manual trên main và test đạt| D[Deploy qua SSH]
    D --> V[Verify Health và DB]
    V -->|Đạt| S[Release thành công]
    V -->|Lỗi| R[Rollback app và verify lại]
```

| Thành phần | Cấu hình |
|---|---|
| Trigger | `push`, `pull_request`, `workflow_dispatch` |
| Job dependency | `deploy` cần `build-test` thành công |
| Concurrency | `deploy-ai5gd2n10`, `cancel-in-progress: false` |
| Khóa trên server | `flock` với `.deploy.lock` |
| Verify | Kiểm tra HTTP và nội dung JSON của 2 API bằng curl/jq |
| Rollback | Khôi phục Git commit và image app trước đó, reload proxy, verify lại |

Push và pull request chỉ chạy Build/Test. Deploy chạy khi chọn **Run workflow** thủ công trên nhánh `main` và Build/Test đạt. Trạng thái Deploy **Skipped** trong lần chạy do push là bình thường.

### 7.1. GitHub Secrets

Trong repository, vào **Settings → Secrets and variables → Actions**:

| Secret | Nội dung |
|---|---|
| `SSH_HOST` | Địa chỉ server triển khai |
| `SSH_USER` | Tài khoản deploy được cấp quyền |
| `SSH_PRIVATE_KEY` | Private key dành riêng cho CI/CD |
| `SSH_KNOWN_HOSTS` | Host key SSH của server đã được xác minh |

Không đưa giá trị secrets, PAT, private key hoặc Tunnel Token vào source code. Không cấp quyền root SSH cho workflow nếu chưa được quản trị viên cho phép.

### 7.2. Kiểm chứng và vận hành release

Xem kết quả tại [GitHub Actions](https://github.com/Shotty512/GD2/actions). Kiểm tra tĩnh trên máy được phép chạy Docker:

```bash
docker run --rm -v "$PWD:/repo:ro" -w /repo \
  rhysd/actionlint:latest .github/workflows/ci-cd.yml
```

Mã thoát `0` cho biết actionlint không phát hiện lỗi. Không đồng nghĩa với deploy thực tế thành công.

Trước khi deploy thật, cần xác nhận runner kết nối được SSH, tài khoản có quyền truy cập repository và Docker, server có curl/jq/flock, `.env` đã sẵn sàng và phiên bản hiện tại hoạt động. Workflow chỉ hỗ trợ cập nhật app; thay đổi `compose.yaml` hoặc `nginx/` cần xem xét và triển khai thủ công. Cơ chế rollback không xóa database/volume và không thay thế phương án backup hoặc rollback migration.

## 8. Log và xử lý sự cố

```bash
cd /srv/ai5_gd2/n10_huytuan
docker compose -p ai5gd2n10 ps
docker compose -p ai5gd2n10 logs --tail=30 proxy app db
```

| Hiện tượng | Hướng kiểm tra |
|---|---|
| Không truy cập được IP:18090 từ Internet | Kiểm tra đúng IP server, curl cục bộ, chính sách mạng; dùng SSH forwarding nếu được phép |
| HTTP 502 sau recreate app | Kiểm tra app đã sẵn sàng, log Nginx và reload cấu hình proxy nếu cần |
| DB check trả HTTP 503 | Kiểm tra trạng thái DB, biến môi trường và log app; không xóa volume để xử lý lỗi |
| Deploy bị Skipped | Kiểm tra loại trigger, nhánh và kết quả Build/Test |
| Deploy lỗi SSH | Kiểm tra quyền, host key, secrets và khả năng kết nối từ runner |

Khi cần dừng hệ thống của riêng project:

```bash
docker compose -p ai5gd2n10 stop
```

Khởi động lại bằng `docker compose -p ai5gd2n10 start`. Không thực hiện khi đang có release hoặc người khác đang kiểm thử project.

## 9. Bài 2 — Cloudflare Cache và WAF

Bài 2 được tách khỏi website CheckScam đang hoạt động tại `cule.io.vn` nhằm tránh làm gián đoạn dịch vụ cũ. Đã tạo subdomain `lab.cule.io.vn` ở chế độ Proxied và bắt đầu cấu hình Tunnel; chưa có đủ minh chứng Tunnel hoạt động hoặc kết quả Cache/WAF.

Kế hoạch kiểm thử sau khi hostname thực nghiệm hoạt động (chỉ thực hiện trên môi trường được phép công bố):

| Nội dung | Phạm vi dự kiến |
|---|---|
| Cache Rule | Hostname `lab.cule.io.vn`, chính xác URL tĩnh thực tế, ví dụ `/static/style.css`, tôn trọng Cache-Control của origin |
| Private content | Bypass `/api`, `/api/*`, `/admin`, `/admin/*` và đường dẫn đăng nhập; không ép cache nội dung session/cookie |
| WAF Custom Rule | Block chính xác hostname `lab.cule.io.vn` và URI path `/ai5-gd2-n10-probe` |
| Kiểm chứng | GET nhiều lần cùng URL tĩnh, kiểm tra HTTP 200 và `CF-Cache-Status: HIT`; probe trả 403 và URL bình thường không bị chặn |

Các kết quả trên là mục tiêu kiểm thử, không phải kết quả đã đạt. Không sử dụng `IP_SERVER:18090` để chứng minh Cloudflare Cache HIT. Không thay đổi DNS hoặc rule của website thật nếu chưa đánh giá tác động.

## 10. Kết quả thực nghiệm đã ghi nhận

Theo ảnh minh chứng của bài thực hành:

- Ba service Docker Compose hoạt động, Nginx publish đúng cổng `18090` và DB healthy.
- `/api/health` và `/api/db-check` trả HTTP 200; kết nối PostgreSQL thành công.
- Named volume `ai5gd2n10_db_data` tồn tại; app được recreate hai lần và bản ghi `Huy Tuan — ai5gd2n10` vẫn truy vấn được. Ảnh chưa ghi lại đầy đủ thao tác INSERT ban đầu.
- GitHub Actions Build/Test thành công, Deploy Skipped theo điều kiện trigger; actionlint trả exit code 0. Chưa có minh chứng deploy/rollback thật từ GitHub.
- Cloudflare mới có minh chứng tạo subdomain; Cache HIT, Bypass và WAF chưa được xác nhận.

## 11. Nguyên tắc an toàn trên server chung

- Chỉ thao tác trong thư mục và tài nguyên của project `ai5gd2n10`.
- Không dùng `container_name`, không publish cổng DB, không chiếm cổng của nhóm khác.
- Không chạy `docker compose down -v`, `docker system prune` hoặc lệnh xóa hàng loạt container/network/volume trên server chung.
- Không commit `.env`, token, private key; kiểm tra Git status và nội dung staged trước khi push. Nếu secret từng bị commit, cần thu hồi/đổi secret, không chỉ thêm `.gitignore`.
- Không chụp ảnh `docker inspect` toàn bộ container hoặc `docker compose config` có thể làm lộ biến môi trường. Sử dụng `docker compose config --quiet`.
- Lưu lại lệnh triển khai, kết quả curl, log cần thiết, cấu trúc thư mục, kết quả kiểm thử dữ liệu và Actions để người tiếp quản có thể đối chiếu.

## 12. Tài liệu tham khảo

- [Docker Compose](https://docs.docker.com/compose/)
- [GitHub Actions](https://docs.github.com/en/actions)
- [actionlint](https://github.com/rhysd/actionlint)
- [Cloudflare Cache Rules](https://developers.cloudflare.com/cache/how-to/cache-rules/)
- [Cloudflare WAF Custom Rules](https://developers.cloudflare.com/waf/custom-rules/)
