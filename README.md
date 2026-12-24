# Siêu Trí Tuệ MCP 5.1

MCP server: đọc/sửa code, git và Project Memory trong một thư mục. Tối ưu token cực đại cho Claude Sonnet / Grok.

## Cài đặt

```bash
pip install -e .
# hoặc
pip install -r requirements.txt
```

## Chạy

```bash
python -m sieu_tri_tue.server
```

Hoặc dùng MCP CLI.

## Cấu trúc

- `src/sieu_tri_tue/server.py` — MCP server chính
- `src/sieu_tri_tue/token_core.py` — engine nén token
- `tests/` — test bugs & regression

## Version

5.1.0 (fixed from sieu-tri-tue-mcp-v5-fixed.zip)
