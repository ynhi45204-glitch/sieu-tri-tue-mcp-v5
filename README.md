# Siêu Trí Tuệ MCP 5.1

MCP server: đọc/sửa code, git và Project Memory trong một thư mục làm việc.

| Tool | Mục đích |
|------|----------|
| `project_resume` | Mở phiên mới: memory + git status + checkpoint mới nhất |
| `outline_file` → `load_symbol` | Xem mục lục file rồi chỉ lấy đúng 1 hàm/class |
| `edit_file` | Sửa đúng đoạn cần sửa |
| `memory_add` / `memory_search` | Project Memory |
| `create_checkpoint` | Lưu trạng thái |

## Cài đặt

```bash
pip install -r requirements.txt
python src/sieu_tri_tue/server.py
```

- `MCP_WORKSPACE`: thư mục làm việc (mặc định: thư mục hiện tại).
- `MCP_ALLOW_WRITE=1`: cho phép `edit_file` và `write_file_safe`.

## Đổi ở 5.1

Bỏ `check_context`, `report_tokens`, `aggressive_compress` và luật bắt buộc báo token.

## Test

```bash
pip install pytest
pytest tests -q
```
