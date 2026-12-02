# AI_USAGE.md — Nhật ký sử dụng AI

**Bài thực hành:** Triển khai Web/API/Database và Cloudflare Cache/WAF  
**Ngày trao đổi:** 02/12/2026  
**Công cụ AI:** ChatGPT  
**Mã thực nghiệm:** n = 10  
**Compose project:** `ai5gd2n10`  
**Host port:** `18090`  
**Thư mục:** `/srv/ai5_gd2/n10_huytuan`  
**Repository:** https://github.com/Shotty512/GD2  
**Domain thực nghiệm:** `lab.cule.io.vn`

> Phạm vi: từ yêu cầu Bài 1 câu A đến trao đổi kiểm tra Cloudflare Tunnel ở Bài 2. Đây là bản xuất nhật ký trao đổi có biên tập: giữ yêu cầu của người dùng, nội dung hướng dẫn, cấu hình, lệnh quan trọng và trạng thái kiểm chứng; không phải bản sao nguyên văn toàn bộ giao diện chat. Các ảnh được mô tả bằng chữ, không nhúng ảnh gốc. Mật khẩu, PAT, private key, tunnel token, thông tin tài khoản nhạy cảm không được đưa vào tài liệu. Kết quả minh họa do AI đưa ra không được xem là kết quả thực nghiệm.

## 1. Mục đích sử dụng AI

Người dùng sử dụng ChatGPT để phân tích đề bài, lựa chọn mô hình triển khai, sinh mã nguồn Flask và cấu hình Docker/Nginx/PostgreSQL, xây dựng workflow GitHub Actions, hướng dẫn thao tác Git và SSH, lập danh sách minh chứng và cấu hình Cloudflare Cache Rules/WAF. Người dùng thực hiện thao tác trên máy và server của mình; AI không trực tiếp đăng nhập, push Git, thay đổi Cloudflare hoặc vận hành server.

---

# Bài 1 (20 điểm) — Đưa Web/API/Database lên server chung có kiểm soát release

## Lượt 01 — Câu A: Chuẩn bị môi trường (4 điểm)

**Người dùng:**

> n=10, mã project = ai5gd2n10, hostport = 18090, thư mục: /srv/ai5_gd2/n10_huytuan
>
> Bài 1 (20 điểm)– Đưa Web/API/Database lên server chung có kiểm soát release. Bối cảnh: Công ty yêu cầu đưa web app (source có sẵn hoặc source tự tạo) lên server. Môi trường phải gồm reverse proxy, ứng dụng/API và database, có endpoint kiểm tra hoạt động; vận hành chung server với các nhóm khác và cần lưu vết cách deploy để người sau tiếp quản.
>
> Chuẩn bị thư mục đúng n, kiểm tra trước port, tạo Compose project đúng tên. Không dùng container_name gây trùng, không sửa tài nguyên nhóm khác. (4 điểm)

**ChatGPT hướng dẫn:** tạo thư mục riêng, kiểm tra Docker/Compose và cổng, thiết lập tên project, tránh thao tác lên tài nguyên nhóm khác.

```bash
sudo mkdir -p /srv/ai5_gd2/n10_huytuan
sudo chown "$(id -u):$(id -g)" /srv/ai5_gd2/n10_huytuan
cd /srv/ai5_gd2/n10_huytuan
pwd
docker --version
docker compose version
docker ps
sudo ss -ltnp 'sport = :18090'
docker ps --format "table {{.Names}}\t{{.Ports}}"
```

Khởi tạo `.env`:

```ini
COMPOSE_PROJECT_NAME=ai5gd2n10
HOST_PORT=18090
```

Sau khi có `compose.yaml`, kiểm tra cấu hình và chạy project. AI ban đầu gợi ý `docker compose -p ai5gd2n10 config`; về sau đổi sang `config --quiet` để không hiển thị secret.

```bash
docker compose -p ai5gd2n10 config --quiet
docker compose -p ai5gd2n10 up -d
docker compose -p ai5gd2n10 ps
```

Không sử dụng `container_name`, không chạy `docker system prune -a`, không dừng/xóa tài nguyên nhóm khác. Nếu cổng được cấp đã bị chiếm, liên hệ quản trị viên.

**Trạng thái:** hướng dẫn được cung cấp; chưa có ảnh kiểm tra cổng trước triển khai trong phần trao đổi này.

## Lượt 02 — Câu B: Triển khai Nginx + App/API + Database (6 điểm)

**Người dùng:**

> B.Xây dựng/chỉnh sửa Dockerfile và compose.yaml để chạy tối thiểu Nginx reverse proxy + app/API + database. Publish đúng duy nhất host port được giao, không public DB, app kết nối DB bằng service name. Trả được HTTP 200 ở /api/health và kết nối DB thành công ở /api/db-check hoặc endpoint tương đương. (6 điểm)

**ChatGPT hướng dẫn:** lựa chọn Nginx, Python Flask/Gunicorn và PostgreSQL 16; đây là công nghệ do AI đề xuất vì đề bài không yêu cầu stack cụ thể.

```text
Client -> host:18090 -> proxy:80 -> app:8000 -> db:5432
```

Chỉ `proxy` publish host port. `app` và `db` giao tiếp qua network riêng của Compose.

```bash
cd /srv/ai5_gd2/n10_huytuan
mkdir -p app nginx
```

### Mã nguồn `app/app.py` do AI đề xuất

```python
from flask import Flask, jsonify
import psycopg
import os

app = Flask(__name__)

@app.route("/")
def home():
    return "Web App - AI5 GD2 N10 - Huy Tuan"

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "project": "ai5gd2n10"}), 200

@app.route("/api/db-check")
def db_check():
    try:
        with psycopg.connect(
            host=os.environ["DB_HOST"],
            port=5432,
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            connect_timeout=5
        ) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                result = cur.fetchone()[0]
        return jsonify({"database": "connected", "result": result}), 200
    except Exception:
        app.logger.exception("Database connection failed")
        return jsonify({"database": "disconnected"}), 503
```

### `app/requirements.txt`

```text
Flask>=3.1,<4
psycopg[binary]>=3.2,<4
gunicorn>=23,<24
```

### `app/Dockerfile`

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "app:app"]
```

### `nginx/default.conf`

```nginx
server {
    listen 80;
    server_name _;
    location / {
        proxy_pass http://app:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Biến môi trường

```ini
COMPOSE_PROJECT_NAME=ai5gd2n10
HOST_PORT=18090
DB_NAME=appdb
DB_USER=appuser
DB_PASSWORD=CHANGE_ME
```

`CHANGE_ME` chỉ là placeholder; giá trị thật lưu trong `.env` trên server. AI hướng dẫn tạo mật khẩu bằng `openssl rand -hex 24` và đặt `chmod 600 .env`.

### `compose.yaml`

```yaml
name: ai5gd2n10
services:
  proxy:
    image: nginx:alpine
    ports:
      - "${HOST_PORT}:80"
    volumes:
      - ./nginx/default.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - app
    restart: unless-stopped
  app:
    build: ./app
    environment:
      DB_HOST: db
      DB_NAME: ${DB_NAME}
      DB_USER: ${DB_USER}
      DB_PASSWORD: ${DB_PASSWORD}
    depends_on:
      db:
        condition: service_healthy
    restart: unless-stopped
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - db_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 5s
      timeout: 5s
      retries: 10
    restart: unless-stopped
volumes:
  db_data:
```

### Triển khai và kiểm chứng

```bash
docker compose config --quiet
sudo ss -ltnp 'sport = :18090'
docker compose up -d --build
docker compose ps
curl -i http://localhost:18090/
curl -i http://localhost:18090/api/health
curl -i http://localhost:18090/api/db-check
docker compose logs --tail=50
```

Kết quả mong đợi: hai endpoint trả HTTP 200, health có `status=ok`, DB check có `database=connected` và `result=1`. Ảnh terminal người dùng gửi ở lượt 06 thể hiện hai nội dung JSON đúng và phản hồi HTTP 200 của DB check.

## Lượt 03 — Câu C: Named volume và dữ liệu bền vững (3 điểm)

**Người dùng:**

> C. Có named volume lưu dữ liệu DB, thực hiện một thao tác đọc/ghi minh chứng và chứng minh dữ liệu không mất khi chỉ recreate app (không xóa volume). Chú ý không đưa secret thật vào repo hoặc ảnh. (3 điểm)

**ChatGPT hướng dẫn:** kiểm tra volume đã khai báo ở câu B, thực hiện SQL ghi/đọc và recreate riêng app.

```bash
docker volume ls --filter label=com.docker.compose.project=ai5gd2n10
docker compose exec db psql -U appuser -d appdb
```

```sql
CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    project VARCHAR(50)
);
INSERT INTO students (name, project)
VALUES ('Huy Tuan', 'ai5gd2n10');
SELECT * FROM students;
\q
```

```bash
docker compose ps
docker compose ps -q app
docker compose up -d --no-deps --force-recreate app
docker compose ps
docker compose ps -q app
docker compose exec db psql -U appuser -d appdb -c "SELECT * FROM students;"
docker compose exec proxy nginx -s reload
curl -i http://localhost:18090/api/health
curl -i http://localhost:18090/api/db-check
```

Reload Nginx sau recreate vì IP của app có thể thay đổi. Đối chiếu ID container và kết quả SELECT trước/sau; DB và volume không bị xóa. Không chạy `docker compose down -v`.

### Bảo vệ thông tin nhạy cảm

`.gitignore`:

```gitignore
.env
.env.*
!.env.example
__pycache__/
*.pyc
```

`.env.example` chỉ chứa cấu hình mẫu với `DB_PASSWORD=CHANGE_ME`. Đặt quyền `600` cho `.env`. Không chụp `cat .env`, toàn bộ `docker inspect` hay `docker compose config` nếu có secret.

**Trạng thái:** ảnh Git ở lượt 06 xác nhận `.env` bị ignore và `.env.example` được commit. Chưa có ảnh INSERT/SELECT và ID app trước/sau trong phần chat đã xuất. Không kết luận kiểm thử duy trì dữ liệu đã hoàn tất.

## Lượt 04 — Câu D: GitHub Actions (4 điểm)

**Người dùng:**

> D.Nộpworkflow GitHub Actions hợp lệ cho luồng build/test → deploy hoặc build → phát hành; thể hiện trigger, job dependency, secrets, giới hạn deploy đồng thời, bước verify/rollback tối thiểu. Có thể cung cấp bằng chứng đã chạy hoặc kiểm chứng logic bằng công cụ phù hợp, không bắt buộc deploy thật từ GitHub. (4 điểm)

**ChatGPT hướng dẫn:** tạo `.github/workflows/ci-cd.yml`, thiết kế luồng Build/Test → Deploy → Verify → Rollback. Job build/test chạy trên push, pull request vào main và workflow_dispatch. Deploy chỉ chạy thủ công trên main, phụ thuộc build-test thành công. AI cung cấp file workflow và đề xuất sử dụng actionlint.

```bash
mkdir -p .github/workflows
nano .github/workflows/ci-cd.yml
```

Workflow sử dụng bốn GitHub Secrets: `SSH_HOST`, `SSH_USER`, `SSH_PRIVATE_KEY`, `SSH_KNOWN_HOSTS`. Secret thật không lưu trong repository.

Job test khởi tạo `.env` với mật khẩu ngẫu nhiên trên runner, build Compose, gọi hai endpoint và kiểm tra JSON bằng jq. Job deploy sử dụng SSH xác minh host key, khóa concurrency và `flock`, chỉ triển khai thay đổi app, kiểm tra trạng thái cũ trước khi cập nhật, khôi phục commit/image cũ nếu lỗi và không xóa DB volume.

```bash
echo '.deploy.lock' >> .gitignore
docker compose config --quiet
git check-ignore .env
```

Kiểm chứng tĩnh theo hướng dẫn:

```bash
docker run --rm \
  -v "$PWD:/repo:ro" \
  -w /repo \
  rhysd/actionlint:latest \
  .github/workflows/ci-cd.yml
echo $?
```

AI từng thông báo đã kiểm tra cấu trúc YAML/cú pháp Bash nhưng chưa chạy actionlint hoặc deploy thật. Nhật ký này không có log độc lập xác nhận các lần kiểm tra đó. Nội dung workflow được lưu ở phụ lục từ file AI đã cung cấp.

## Lượt 05 — Đưa project lên GitHub

**Người dùng:**

> đẩy lên github này đi https://github.com/Shotty512/GD2.git

**ChatGPT trả lời:** chưa có quyền ghi GitHub; hướng dẫn người dùng push trên server. Không yêu cầu người dùng gửi mật khẩu/token cho AI.

```bash
cd /srv/ai5_gd2/n10_huytuan
git init
git branch -M main
git check-ignore .env
git add app/ nginx/ compose.yaml .github/ .gitignore .env.example
git status
git commit -m "Deploy AI5 GD2 N10 with Docker and CI/CD"
git remote add origin https://github.com/Shotty512/GD2.git
git push -u origin main
```

Nếu remote đã có dữ liệu, cần đồng bộ trước, không force-push.

## Lượt 06 — Git yêu cầu mật khẩu HTTPS

**Người dùng:** gửi ảnh terminal ở prompt `Password for 'https://Shotty512@github.com':` và hỏi “lấy password”.

**ChatGPT trả lời:** GitHub dùng Personal Access Token thay cho mật khẩu tài khoản khi push HTTPS. Hướng dẫn vào https://github.com/settings/tokens/new, tạo token classic ngắn hạn, scope `repo` và `workflow`, dán token ở prompt password. Không chụp token, không lưu vào credential store trên server dùng chung và thu hồi khi không cần nữa.

**Minh chứng trong ảnh:**

```text
{"project":"ai5gd2n10","status":"ok"}
HTTP/1.1 200 OK
Server: nginx/1.31.8
Content-Type: application/json
{"database":"connected","result":1}
```

Ảnh cũng cho thấy `git check-ignore .env` trả `.env`, `git status` liệt kê tám file chuẩn bị commit, commit `2fb6197` thành công. Không đưa giá trị PAT vào nhật ký.

## Lượt 07 — Push thành công, kiểm tra Actions

**Người dùng:** gửi ảnh repository GitHub và nói “okay đã push h làm tiếp”.

**ChatGPT trả lời:** xác nhận repository công khai trên nhánh main, có commit `2fb6197`, thư mục `.github/workflows`, `app`, `nginx`, các file `.env.example`, `.gitignore`, `compose.yaml`; không thấy `.env`. Hướng dẫn mở https://github.com/Shotty512/GD2/actions, xem job build-test, log Build and test và dùng actionlint.

Kết quả mong đợi của workflow chạy do push: `build-test: Success`, `deploy: Skipped`. Deploy bị bỏ qua là chủ đích, vì chỉ cho phép deploy thủ công. Chưa có ảnh kết quả Actions thành công trong đoạn chat này; chấm vàng cạnh commit không phải bằng chứng test đã pass.

## Lượt 08 — Tạo SSH private key và known_hosts

**Người dùng:**

> SSH_PRIVATE_KEY: ${{ secrets.SSH_PRIVATE_KEY }}
> SSH_KNOWN_HOSTS: ${{ secrets.SSH_KNOWN_HOSTS }}
>
> tạo ssh private key và ssh known host đi

**ChatGPT hướng dẫn:** tạo cặp Ed25519 dành riêng cho deploy trên máy cá nhân, không cấp SSH root trên server chung nếu không được quản trị viên cho phép. Public key thêm vào `~/.ssh/authorized_keys` của tài khoản deploy được cấp quyền, không ghi đè key có sẵn. Private key đưa vào GitHub Actions Secrets qua clipboard, không in lên màn hình.

Lệnh PowerShell ban đầu:

```powershell
ssh-keygen -t ed25519 -C "github-actions-ai5gd2n10" -f "$env:USERPROFILE\.ssh\ai5gd2n10_deploy"
Get-Content "$env:USERPROFILE\.ssh\ai5gd2n10_deploy.pub"
Get-Content -Raw "$env:USERPROFILE\.ssh\ai5gd2n10_deploy" | Set-Clipboard
```

Trên server (tài khoản deploy được phép):

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
nano ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

Lấy host key thực tế từ server thay vì tắt xác minh SSH:

```bash
read -p "Nhap IP hoac hostname SSH cua server: " SSH_HOST
sudo awk -v host="$SSH_HOST" '{print host, $1, $2}' /etc/ssh/ssh_host_ed25519_key.pub
```

Định dạng trên giả định SSH cổng 22. Dán dòng kết quả vào `SSH_KNOWN_HOSTS`, tạo đủ bốn Secrets tại https://github.com/Shotty512/GD2/settings/secrets/actions. Giá trị thực tế không xuất trong tài liệu.

## Lượt 09 — Sửa lỗi tạo SSH key trên Git Bash

**Người dùng:** gửi ảnh lỗi `Saving key ... failed: No such file or directory`.

**ChatGPT phân tích:** người dùng sử dụng Git Bash MINGW64, không phải PowerShell. Cú pháp `$env:USERPROFILE` không hợp lệ trong shell này. Thay bằng `~/.ssh`.

```bash
mkdir -p ~/.ssh
ssh-keygen -t ed25519 -C "github-actions-ai5gd2n10" -f ~/.ssh/ai5gd2n10_deploy
ls -l ~/.ssh/ai5gd2n10_deploy*
clip.exe < ~/.ssh/ai5gd2n10_deploy
cat ~/.ssh/ai5gd2n10_deploy.pub
```

Private key dùng clipboard, public key dùng để cài lên server. AI chưa trực tiếp tạo key và chưa có ảnh xác nhận key được tạo thành công sau khi sửa.

## Lượt 10 — Câu E: Minh chứng và báo cáo (3 điểm)

**Người dùng:**

> E. Chụp kết quả docker compose ps, lệnh curl trực tiếp trên server, log cần thiết, cấu trúc thư mục, và báo cáo ngắn "đã sửa gì– vì sao– đã kiểm chứng thế nào". (3 điểm)
>
> Hội đồng đánh giá bằng đầu ra và minh chứng kiểm thử, không chỉ bằng tình trạng container Up, giao diện đẹp hay file cấu hình sinh tự động. Những thay đổi có thể ảnh hưởng server chung phải được cân nhắc trước khi thực hiện.

**ChatGPT hướng dẫn:** thu thập ảnh và log, không khởi động lại toàn bộ hệ thống chỉ để chụp minh chứng.

```bash
cd /srv/ai5_gd2/n10_huytuan
pwd
tree -a -I '.git|__pycache__'
# Nếu không có tree:
find . -maxdepth 4 -not -path './.git*' -print
docker compose -p ai5gd2n10 ps
ss -ltnp 'sport = :18090'
docker volume ls --filter label=com.docker.compose.project=ai5gd2n10
curl -i http://localhost:18090/
curl -i http://localhost:18090/api/health
curl -i http://localhost:18090/api/db-check
docker compose logs --tail=20 proxy
docker compose logs --tail=20 app
docker compose logs --tail=20 db
docker compose exec db psql -U appuser -d appdb -c "SELECT * FROM students;"
```

Chụp cấu trúc thư mục, Compose ps, curl, log Nginx/Gunicorn/PostgreSQL, dữ liệu trước/sau recreate và kết quả Actions/actionlint. Kiểm tra log trước khi chụp để tránh lộ secret.

### Tóm tắt nội dung báo cáo do AI đề xuất

- **Đã sửa gì:** xây dựng Flask API, Nginx reverse proxy, PostgreSQL, Dockerfile, Compose, named volume, GitHub Actions và cấu hình quản lý secret.
- **Vì sao:** chỉ công bố cổng được cấp, cô lập tài nguyên, duy trì dữ liệu và kiểm soát release.
- **Đã kiểm chứng thế nào:** sử dụng Compose ps, GET đến hai endpoint, kiểm thử ghi/đọc trước/sau recreate và kiểm tra workflow. Cần gắn ảnh thật tương ứng; không khẳng định các phép thử chưa có bằng chứng đã thành công.

---

# Bài 2 (20 điểm) — Cloudflare Cache HIT & Security Rule có phạm vi

## Lượt 11 — Yêu cầu toàn bộ Bài 2

**Người dùng:**

> Bài 2 (20 điểm)– Cloudflare Cache HIT & Security Rule có phạm vi. Bối cảnh: Trên domain Cloudflare gói Free do học viên quản lý, đội vận hành cần cache nội dung tĩnh nhưng tuyệt đối không cache trang có dữ liệu riêng tư; đồng thời cần một rule bảo vệ đúng URL thử nghiệm mà không chặn website bình thường. Phần này được thao tác trên website/domain riêng; không bắt buộc sử dụng app ở Bài 1 do host port bài 1 chỉ truy cập cục bộ.
>
> A. Chọn một URL CSS/JS/ảnh công khai THỰC có phản hồi 200 trên hostname đang proxied (mây cam); chỉ rõ URL, content-type, Cache-Control và phạm vi Cache Rule phù hợp. (4 điểm)
>
> B. Áp dụng Cache Rule hợp lệ cho tài nguyên tĩnh, gọi nhiều lần cùng URL bằng GET (không thêm query ngẫu nhiên); nộp minh chứng response header CF-Cache-Status: HIT. Nếu chưa HIT, phải trình bày nguyên nhân dựa trên response headers, rule/edge và minh chứng các bước đã kiểm tra. (5 điểm)
>
> C. Chứng minh /api/me, /admin hoặc đường dẫn động/đăng nhập không bị cache công khai. Nếu website chưa có endpoint tương ứng, nộp phạm vi Cache Rule thể hiện rõ loại trừ /api/* và /admin/*; không ép cache nội dung chứa session/cookie. (3 điểm)
>
> D. Tạo hoặc điều chỉnh một Security Rule (WAF Custom Rule) CHỈ khớp URL thử nghiệm /ai5-gd2-nXX-probe trên hostname của mình; chọn hành động phù hợp (ví dụ Block), thử một request khớp rule và một request không khớp để chứng minh rule không chặn nhầm. Không thay đổi rule đang bảo vệ hệ thống thật theo cách gây gián đoạn. (5 điểm)
>
> E. Gửi ảnh rule scope, ảnh 2 kết quả kiểm thử, headers cache và mô tả ngắn lý do chọn Cache/Security Rule; che thông tin tài khoản nhạy cảm. (3 điểm)
>
> Ghi nhớ: Host port 18081–18086 trên server dùng chung KHÔNG phải cổng HTTP/HTTPS proxy thông thường của Cloudflare. Không chứng minh cache HIT bằng cách chỉ truy cập http://IP_SERVER:1808n. Hãy dùng website Cloudflare riêng của mình và URL đi qua proxy của Cloudflare.

**ChatGPT hướng dẫn:** sử dụng hostname proxied, URL HTTPS và đường dẫn probe `/ai5-gd2-n10-probe`. Ban đầu dùng `example.com/assets/style.css` làm ví dụ, không phải URL đã được kiểm tra thực tế. Sau khi biết domain, AI đề xuất `lab.cule.io.vn/static/style.css`; phần dưới chuẩn hóa lệnh và rule theo hostname/đường dẫn dự kiến này để dễ tiếp tục.

### A — Kiểm tra tài nguyên tĩnh

Mở DNS Records, xác nhận mây cam. Nếu website đã có CSS/JS/ảnh, dùng Chrome DevTools → Network → CSS, chọn request HTTP 200 và sao chép URL thực tế. Với app mới, AI đề xuất tạo file `/static/style.css` ở lượt 12.

```bash
curl -sS -D - -o /dev/null https://lab.cule.io.vn/static/style.css
```

Cần ghi nhận HTTP status, `content-type`, `cache-control`, `cf-cache-status` và `cf-ray`. Không dùng kết quả mẫu làm minh chứng.

### B — Cache Rule tài nguyên tĩnh

Tên đề xuất: `AI5-GD2-N10-Static-Cache`. Vào Caching → Cache Rules, chọn Custom filter expression, Eligible for cache. Ưu tiên tôn trọng Cache-Control của origin; không ép cache nếu có thông tin cá nhân/session.

Expression áp dụng cho URL dự kiến:

```text
(http.host eq "lab.cule.io.vn" and
 http.request.uri.path eq "/static/style.css" and
 http.request.method eq "GET")
```

```bash
URL="https://lab.cule.io.vn/static/style.css"
for i in 1 2 3; do
    echo "===== REQUEST $i ====="
    curl -sS -D - -o /dev/null "$URL"
    sleep 2
done
```

Kết quả minh họa: `MISS` ở lần đầu, `HIT` ở các lần sau, có thể kèm `Age`. Nếu đã có cache, lần đầu có thể HIT. Nếu không HIT, kiểm tra Cache-Control, Set-Cookie, điều kiện rule, thứ tự rule, CF-Ray/edge và TTL. `DYNAMIC` có thể do chưa đủ điều kiện cache; `BYPASS` do header/cookie hoặc rule; `MISS` do chưa có bản cache thích hợp. Không ép cache dữ liệu riêng tư để lấy HIT.

### C — Bypass nội dung động

Tên đề xuất: `AI5-GD2-N10-Bypass-Private`, hành động Bypass cache. Đặt sau các rule cache rộng có thể xung đột, kiểm tra rule hiện hữu.

```text
(http.host eq "lab.cule.io.vn" and (
    http.request.uri.path eq "/api" or
    starts_with(http.request.uri.path, "/api/") or
    http.request.uri.path eq "/admin" or
    starts_with(http.request.uri.path, "/admin/") or
    http.request.uri.path eq "/login" or
    starts_with(http.request.uri.path, "/login/")
))
```

Kiểm thử endpoint động thực tế nếu tồn tại. Origin nên có `Cache-Control: private, no-store` cho dữ liệu riêng tư. Nếu chưa có `/api/me` hoặc `/admin`, nộp ảnh phạm vi rule loại trừ như đề bài cho phép. Không xem phản hồi 404 ở URL không tồn tại là bằng chứng nội dung cá nhân được bảo vệ.

### D — WAF Custom Rule

Tên: `AI5-GD2-N10-Probe-Block`. Chọn Action: Block. Phạm vi chính xác theo hostname và URI path:

```text
(http.host eq "lab.cule.io.vn" and
 http.request.uri.path eq "/ai5-gd2-n10-probe")
```

```bash
curl -sS -D - -o /dev/null https://lab.cule.io.vn/ai5-gd2-n10-probe
curl -sS -D - -o /dev/null https://lab.cule.io.vn/
curl -sS -D - -o /dev/null https://lab.cule.io.vn/static/style.css
```

Ghi nhận trước và sau khi áp dụng rule. Mong đợi probe bị Block (403), URL bình thường vẫn hoạt động như trước (ví dụ 200). Đối chiếu Security Events nếu có. Không thay đổi rule đang bảo vệ website thật.

### E — Báo cáo

AI đề xuất chụp DNS proxied, Cache Rule, headers GET, bypass scope, WAF scope và hai kết quả đối chứng. Giải thích lựa chọn rule hẹp để tối ưu tài nguyên tĩnh mà không cache dữ liệu riêng tư hoặc chặn nhầm người dùng.

**Trạng thái:** đây là hướng dẫn cấu hình và kiểm thử; tại thời điểm xuất nhật ký chưa có kết quả HIT hay WAF 403/200 trên hostname mới.

## Lượt 12 — Có domain riêng, chuyển sang web app mới

**Người dùng:** gửi ảnh DNS Cloudflare của `cule.io.vn` và nói “tôi có domain này thôi hướng dẫn nhanh để chuyển từ web app cũ sang cái mới”.

**ChatGPT hướng dẫn:** giữ nguyên domain chính và các subdomain hiện hữu; tạo `lab.cule.io.vn` bằng Cloudflare Tunnel, kết nối qua Docker network riêng tới service `proxy:80`. Không mở thêm cổng host. Đưa app trên server chung ra Internet chỉ khi quản trị viên cho phép; nếu không, sử dụng bản sao app trên máy/VPS riêng.

Mô hình dự kiến:

```text
Client HTTPS -> lab.cule.io.vn -> Cloudflare Cache/WAF
             -> Cloudflare Tunnel -> proxy:80 -> app:8000 -> db:5432
```

Hướng dẫn tạo Tunnel, chạy Cloudflared container và thêm Published application route. Các lệnh chạy tunnel được ghi ở lượt 15.

Bổ sung tài nguyên CSS cho app Flask:

```bash
cd /srv/ai5_gd2/n10_huytuan
mkdir -p app/static
cat > app/static/style.css <<'CSS'
body {
    background: #f4f6f8;
    color: #222;
    font-family: Arial, sans-serif;
}
CSS
sed -i '/^COPY app.py/a COPY static/ ./static/' app/Dockerfile
docker compose up -d --build --no-deps app
docker compose exec proxy nginx -s reload
curl -i https://lab.cule.io.vn/static/style.css
```

Lệnh `sed` là thay đổi một lần được AI đề xuất, không chạy lặp nếu Dockerfile đã có dòng COPY. Chưa có minh chứng người dùng đã thực hiện bước CSS. Không tự ý sửa domain chính hay DNS quản trị/API của website cũ.

## Lượt 13 — Tìm mục Tunnels

**Người dùng:** gửi ảnh DNS có thêm record A `lab.cule.io.vn` bật proxied và hỏi “Networking → Tunnels → Create a tunnel ở đâu”.

**ChatGPT hướng dẫn:** trở về trang cấp tài khoản qua Back to Domains; tìm Networking → Tunnels hoặc Cloudflare One/Zero Trust qua https://one.dash.cloudflare.com/. Có thể dùng Quick search tìm Tunnels. Nếu record A lab vừa tạo chưa phục vụ dịch vụ nào, xóa riêng record đó khi cần để tránh xung đột với CNAME của Tunnel; không sửa các record khác.

**Minh chứng:** ảnh cho thấy DNS lab đang proxied; chưa chứng minh HTTP hoạt động.

## Lượt 14 — Chọn môi trường Cloudflared

**Người dùng:** gửi ảnh Create a Tunnel với tên `lab.cule.io.vn`, Windows được chọn và trạng thái chưa kết nối.

**ChatGPT hướng dẫn:** chọn Docker, lấy tunnel token từ Dashboard, dùng token để chạy Cloudflared trên Ubuntu (chỉ nếu được cho phép). Khi kết nối thành công, nhấn Continue và tạo route với các giá trị:

| Trường | Giá trị |
|---|---|
| Subdomain | lab |
| Domain | cule.io.vn |
| Path | để trống |
| Type | HTTP |
| URL | proxy:80 |

Kiểm tra `curl -i https://lab.cule.io.vn/api/health`. HTTP 200, JSON health đúng và header Cloudflare là kết quả mong đợi, chưa được ghi nhận thực tế.

## Lượt 15 — Kiểm tra Tunnel chưa kết nối

**Người dùng:** gửi hai ảnh: Dashboard Tunnel đang Inactive, Active replicas = 0, Routes = 0; terminal Ubuntu hiển thị network `ai5gd2n10_default` và lệnh tạo container Cloudflared trả Container ID.

Lệnh đã được AI hướng dẫn và xuất hiện trong terminal (không ghi token thật):

```bash
cd /srv/ai5_gd2/n10_huytuan
docker network ls --filter label=com.docker.compose.project=ai5gd2n10
read -rsp "Tunnel Token: " TUNNEL_TOKEN
echo
export TUNNEL_TOKEN
docker run -d \
  --restart unless-stopped \
  --label project=ai5gd2n10 \
  --network ai5gd2n10_default \
  -e TUNNEL_TOKEN \
  cloudflare/cloudflared:latest \
  tunnel --no-autoupdate run
unset TUNNEL_TOKEN
```

**ChatGPT phân tích:** chuỗi dài Docker trả về là container ID, không phải lỗi; nhưng chưa chứng minh connector đã kết nối. Hướng dẫn kiểm tra riêng container và log:

```bash
docker ps -a --filter label=project=ai5gd2n10
docker logs --tail 30 $(docker ps -aq --filter label=project=ai5gd2n10 --filter ancestor=cloudflare/cloudflared:latest | head -n 1)
```

Nếu có `Registered tunnel connection`, cập nhật Dashboard để xác nhận Healthy. Nếu timeout, xem xét hạn chế outbound cổng 7844 và liên hệ quản trị viên, không tự ý sửa firewall. Sau đó thêm Published application route, xử lý record A lab nếu còn xung đột và kiểm tra HTTPS.

**Trạng thái cuối đoạn chat:** container đã được tạo; Dashboard trong ảnh vẫn Inactive. Chưa có log tiếp theo, chưa có bằng chứng Tunnel Healthy hay route hoạt động. Không khẳng định website mới đã public thành công.

## Lượt 16 — Xuất nhật ký AI

**Người dùng:** “xuất đoạn chat này thành AI_USAGE.md”.

**ChatGPT:** tạo tài liệu Markdown này, tóm lược và lưu lại nội dung trao đổi, phân biệt minh chứng thực tế với kết quả dự kiến, không lưu thông tin xác thực.

---

# Tổng hợp trạng thái kiểm chứng tại thời điểm xuất

| Hạng mục | Trạng thái dựa trên nội dung/ảnh đã gửi |
|---|---|
| Thư mục project và cấu hình Git | Đã thấy trong ảnh terminal |
| API health và DB check | Đã thấy JSON `status=ok`, `database=connected`, `result=1` và HTTP 200 của DB check |
| Named volume và INSERT/SELECT trước/sau recreate | Cấu hình/hướng dẫn có; chưa thấy ảnh kiểm thử trước/sau |
| Repository GitHub | Push thành công; commit `2fb6197`, nhánh main |
| Bảo vệ `.env` | `git check-ignore .env` trả `.env`; ảnh repo chỉ thấy `.env.example` |
| Workflow | File đã được đưa lên repo; chưa có log Actions pass/actionlint trong chat |
| SSH Secrets | Có hướng dẫn; tạo key lần đầu lỗi do dùng sai shell, chưa xác nhận hoàn tất |
| DNS Cloudflare | Ảnh thể hiện domain và record lab bật proxied |
| Cloudflared | Lệnh tạo container đã trả ID; network project tồn tại |
| Tunnel Healthy và Published route | Chưa xác nhận; ảnh cuối cho thấy Inactive, 0 routes |
| CSS HTTP 200 / Cache HIT | Chưa có minh chứng thực tế |
| Bypass rule và WAF probe | Có expression đề xuất; chưa xác nhận đã áp dụng hoặc kiểm thử |

## Các giới hạn và lưu ý khi nộp bài

- AI hỗ trợ sinh cấu hình và hướng dẫn kiểm thử; người dùng chịu trách nhiệm kiểm tra trước khi thực hiện trên server chung.
- Cấu hình có thể cần chỉnh theo phiên bản công cụ và quyền truy cập. Workflow trong phụ lục là bản AI cung cấp, không phải chứng nhận đã deploy thành công.
- Image tag và dependency sử dụng khoảng phiên bản/tag có thể thay đổi, nên không bảo đảm build hoàn toàn tái lập. Rollback của workflow chỉ dành cho app, không phải rollback migration dữ liệu hay toàn bộ hạ tầng.
- Khi đưa ứng dụng qua Tunnel, cần sự cho phép của quản trị viên; nếu không được phép, sử dụng website/domain riêng trên hạ tầng riêng. Không dùng cổng 18090 trực tiếp làm bằng chứng Cloudflare cache.
- Không đưa mật khẩu thật, PAT, private key, tunnel token vào repo, ảnh, log hoặc báo cáo. Không công bố IP origin hay ID tài khoản không cần thiết trong ảnh minh chứng.
- Các URL, response header và trạng thái mẫu trong hướng dẫn chỉ là dự kiến. Báo cáo cuối cùng cần thay bằng kết quả thực tế của người dùng.

## Tài liệu tham khảo kỹ thuật để đối chiếu

Các địa chỉ dưới đây là trang tài liệu chính thức hoặc repository công cụ được đề cập; không phải khẳng định toàn bộ đã được truy cập/kiểm chứng tại thời điểm tạo nhật ký.

- Docker Compose: https://docs.docker.com/compose/
- Docker volumes: https://docs.docker.com/engine/storage/volumes/
- GitHub Actions: https://docs.github.com/en/actions
- GitHub Personal Access Tokens: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens
- actionlint: https://github.com/rhysd/actionlint
- Cloudflare Tunnel: https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/
- Cloudflare Cache Rules: https://developers.cloudflare.com/cache/how-to/cache-rules/
- Cloudflare cache responses: https://developers.cloudflare.com/cache/concepts/cache-responses/
- Cloudflare WAF custom rules: https://developers.cloudflare.com/waf/custom-rules/

---

# Phụ lục — Workflow CI/CD do AI cung cấp ở lượt 04

Nội dung bên dưới lấy từ file `ci-cd.yml` được tạo trong cuộc trao đổi, chỉ chứa tham chiếu Secrets, không có giá trị bí mật thực tế.

```yaml
name: CI-CD ai5gd2n10

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  build-test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false

      - name: Prepare test environment
        run: |
          umask 077
          printf 'COMPOSE_PROJECT_NAME=ai5gd2n10\nHOST_PORT=18090\nDB_NAME=appdb\nDB_USER=appuser\nDB_PASSWORD=%s\n' \
            "$(openssl rand -hex 24)" > .env
          docker compose -p ai5gd2n10 config --quiet

      - name: Build and test
        run: |
          set -euo pipefail
          docker compose -p ai5gd2n10 up -d --build --wait
          curl -fsS --retry 10 --retry-all-errors --retry-delay 2 --max-time 5 \
            http://127.0.0.1:18090/api/health | jq -e '.status == "ok"'
          curl -fsS --retry 10 --retry-all-errors --retry-delay 2 --max-time 5 \
            http://127.0.0.1:18090/api/db-check | jq -e '.database == "connected" and .result == 1'

      - name: Cleanup test environment
        if: always()
        run: docker compose -p ai5gd2n10 down

  deploy:
    needs: build-test
    if: github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    timeout-minutes: 20
    concurrency:
      group: deploy-ai5gd2n10
      cancel-in-progress: false

    steps:
      - name: Deploy via SSH, verify and rollback
        env:
          SSH_HOST: ${{ secrets.SSH_HOST }}
          SSH_USER: ${{ secrets.SSH_USER }}
          SSH_PRIVATE_KEY: ${{ secrets.SSH_PRIVATE_KEY }}
          SSH_KNOWN_HOSTS: ${{ secrets.SSH_KNOWN_HOSTS }}
        run: |
          set -euo pipefail
          umask 077
          mkdir -p ~/.ssh
          printf '%s\n' "$SSH_PRIVATE_KEY" > ~/.ssh/deploy_key
          printf '%s\n' "$SSH_KNOWN_HOSTS" > ~/.ssh/known_hosts
          trap 'rm -f ~/.ssh/deploy_key' EXIT

          ssh -i ~/.ssh/deploy_key -o BatchMode=yes -o IdentitiesOnly=yes \
            -o StrictHostKeyChecking=yes -o ConnectTimeout=15 \
            "$SSH_USER@$SSH_HOST" bash -s -- "$GITHUB_SHA" <<'REMOTE'
          set -euo pipefail
          cd /srv/ai5_gd2/n10_huytuan
          exec 9>.deploy.lock
          flock -n 9 || { echo 'Another deployment is running'; exit 1; }

          dc() { docker compose -p ai5gd2n10 "$@"; }
          verify() {
            curl -fsS --retry 10 --retry-all-errors --retry-delay 2 --max-time 5 \
              http://127.0.0.1:18090/api/health | jq -e '.status == "ok"' &&
            curl -fsS --retry 10 --retry-all-errors --retry-delay 2 --max-time 5 \
              http://127.0.0.1:18090/api/db-check | jq -e '.database == "connected" and .result == 1'
          }

          new="$1"
          old="$(git rev-parse HEAD)"
          git diff --quiet HEAD -- || { echo 'Tracked files have local changes'; exit 1; }
          git fetch origin main
          git merge-base --is-ancestor "$new" origin/main
          git diff --quiet "$old" "$new" -- compose.yaml nginx/ || {
            echo 'This workflow only deploys app changes; infrastructure changes require manual review.'
            exit 1
          }
          dc config --quiet
          verify
          old_container="$(dc ps -q app)"
          old_image="$(docker inspect --format '{{.Image}}' "$old_container")"
          old_tag="$(docker inspect --format '{{.Config.Image}}' "$old_container")"
          echo "Previous release: $old; target: $new"

          if git checkout --detach "$new" &&
             dc up -d --no-deps --build app &&
             dc exec -T proxy nginx -s reload && verify; then
            echo "Release successful: $new"
          else
            echo "Release failed; rolling back to $old"
            git checkout --detach "$old"
            docker image tag "$old_image" "$old_tag"
            dc up -d --no-deps --no-build --pull never --force-recreate app
            dc exec -T proxy nginx -s reload
            verify
            echo "Rollback verified: $old"
            exit 1
          fi
          REMOTE

```
