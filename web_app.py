from __future__ import annotations

"""
六杆刨床机构一条龙程序的本地 Web 界面。

运行方式：
    python web_app.py --open

浏览器打开后可以直接修改机构参数、运行运动分析/力分析，并查看 TXT、CSV 和曲线图。
本文件只使用 Python 标准库作为 Web 服务，不额外依赖 Flask、Django 等框架。
"""

import argparse
import json
import mimetypes
import traceback
import webbrowser
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import mechanism_analysis as analysis


SCRIPT_DIR = Path(__file__).resolve().parent
WEB_DIR = SCRIPT_DIR / "web"
CONFIG_PATH = SCRIPT_DIR / "mechanism_config.json"


def remove_comment_keys(value: Any) -> Any:
    """删除 JSON 配置中以 _ 开头的说明字段，只保留真正参与计算的参数。"""
    if isinstance(value, dict):
        return {key: remove_comment_keys(val) for key, val in value.items() if not key.startswith("_")}
    if isinstance(value, list):
        return [remove_comment_keys(item) for item in value]
    return value


def build_config(payload_config: dict[str, Any] | None = None) -> analysis.AnalysisConfig:
    """从本地配置文件读取默认参数，再叠加网页表单传来的参数。"""
    cfg = analysis.load_config(CONFIG_PATH)
    if payload_config:
        analysis.update_dataclass(cfg, remove_comment_keys(payload_config))
    return cfg


def merge_config_preserve_comments(target: dict[str, Any], update: dict[str, Any]) -> None:
    """保存配置时只更新有效参数，保留 mechanism_config.json 里的中文说明字段。"""
    for key, value in update.items():
        if key.startswith("_"):
            continue
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            merge_config_preserve_comments(target[key], value)
        else:
            target[key] = value


def save_config(payload_config: dict[str, Any]) -> None:
    """把网页中的当前参数保存回 mechanism_config.json。"""
    clean_config = remove_comment_keys(payload_config)
    if CONFIG_PATH.exists():
        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            raw_config = json.load(file)
    else:
        raw_config = asdict(analysis.AnalysisConfig())
    merge_config_preserve_comments(raw_config, clean_config)
    with CONFIG_PATH.open("w", encoding="utf-8") as file:
        json.dump(raw_config, file, ensure_ascii=False, indent=2)
        file.write("\n")


def rows_to_dicts(rows: list[Any]) -> list[dict[str, Any]]:
    """把 dataclass 结果行转换成可被 JSON 返回给前端的字典。"""
    return [asdict(row) for row in rows]


def file_url(path: Path) -> str:
    """把本地输出文件路径转换成 Web 可访问的 /outputs/... 地址。"""
    rel_path = path.resolve().relative_to(SCRIPT_DIR.resolve()).as_posix()
    return f"/outputs/{rel_path}"


def run_analysis(cfg: analysis.AnalysisConfig, mode: str, make_plots: bool) -> dict[str, Any]:
    """执行运动分析/力分析，并整理前端需要展示的文件链接和数据预览。"""
    paths = analysis.output_paths(cfg)
    result: dict[str, Any] = {"mode": mode, "plots": make_plots, "motion": None, "force": None}

    if mode in {"all", "motion"}:
        motion_rows = analysis.compute_motion_rows(cfg)
        analysis.write_motion(motion_rows, paths["motion_txt"], paths["motion_csv"])
        motion_plots: list[dict[str, str]] = []
        if make_plots:
            analysis.plot_motion(motion_rows, paths["motion_plots"])
            motion_plots = [
                {"title": "点5位移曲线", "url": file_url(paths["motion_plots"] / "point5_x_theta.png")},
                {"title": "点5速度曲线", "url": file_url(paths["motion_plots"] / "point5_v_theta.png")},
                {"title": "点5加速度曲线", "url": file_url(paths["motion_plots"] / "point5_a_theta.png")},
            ]
        result["motion"] = {
            "txt": file_url(paths["motion_txt"]),
            "csv": file_url(paths["motion_csv"]),
            "plots": motion_plots,
            "rows": rows_to_dicts(motion_rows),
        }

    if mode in {"all", "force"}:
        force_rows = analysis.compute_force_rows(cfg)
        analysis.write_force(force_rows, paths["force_txt"], paths["force_csv"])
        force_plots: list[dict[str, str]] = []
        if make_plots:
            analysis.plot_force(force_rows, paths["force_plots"])
            force_plots = [
                {"title": "固定铰链反力 FR1", "url": file_url(paths["force_plots"] / "FR1_vs_theta.png")},
                {"title": "固定铰链反力 FR3", "url": file_url(paths["force_plots"] / "FR3_vs_theta.png")},
                {"title": "平衡力矩 TB", "url": file_url(paths["force_plots"] / "TB_vs_theta.png")},
                {"title": "功率法平衡力矩 TB1", "url": file_url(paths["force_plots"] / "TB1_vs_theta.png")},
            ]
        result["force"] = {
            "txt": file_url(paths["force_txt"]),
            "csv": file_url(paths["force_csv"]),
            "plots": force_plots,
            "rows": rows_to_dicts(force_rows),
        }

    return result


def read_request_json(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    """读取 POST 请求体中的 JSON 数据。"""
    length = int(handler.headers.get("Content-Length", "0"))
    body = handler.rfile.read(length).decode("utf-8") if length else "{}"
    return json.loads(body or "{}")


def send_json(handler: BaseHTTPRequestHandler, status: int, payload: dict[str, Any]) -> None:
    """向浏览器返回 JSON 响应。"""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def send_file(handler: BaseHTTPRequestHandler, path: Path) -> None:
    """发送静态文件或计算结果文件，并限制访问范围在 python_onestop 目录内。"""
    root = SCRIPT_DIR.resolve()
    target = path.resolve()
    try:
        target.relative_to(root)
    except ValueError:
        handler.send_error(403, "Forbidden")
        return
    if not target.exists() or not target.is_file():
        handler.send_error(404, "File not found")
        return

    content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    data = target.read_bytes()
    handler.send_response(200)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


class MechanismWebHandler(BaseHTTPRequestHandler):
    """本地 Web 服务请求处理器。"""

    server_version = "MechanismWeb/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        """保留简洁日志，避免终端刷出过多无用内容。"""
        print(f"[web] {self.address_string()} - {fmt % args}")

    def do_GET(self) -> None:
        """处理页面、配置接口和结果文件访问。"""
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        if path in {"/", "/index.html"}:
            send_file(self, WEB_DIR / "index.html")
            return

        if path == "/api/config":
            cfg = build_config()
            send_json(self, 200, {"ok": True, "config": asdict(cfg)})
            return

        if path.startswith("/outputs/"):
            rel_path = path[len("/outputs/") :]
            send_file(self, SCRIPT_DIR / rel_path)
            return

        if path.startswith("/web/"):
            rel_path = path[len("/web/") :]
            send_file(self, WEB_DIR / rel_path)
            return

        self.send_error(404, "Not found")

    def do_POST(self) -> None:
        """处理运行分析和保存配置请求。"""
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        try:
            payload = read_request_json(self)
            if path == "/api/run":
                cfg = build_config(payload.get("config", {}))
                mode = payload.get("mode", "all")
                if mode not in {"all", "motion", "force"}:
                    raise ValueError("mode 必须是 all、motion 或 force")
                make_plots = bool(payload.get("plots", True))
                result = run_analysis(cfg, mode, make_plots)
                send_json(self, 200, {"ok": True, "result": result})
                return

            if path == "/api/save-config":
                save_config(payload.get("config", {}))
                cfg = build_config()
                send_json(self, 200, {"ok": True, "config": asdict(cfg)})
                return

            self.send_error(404, "Not found")
        except Exception as exc:  # noqa: BLE001 - 本地页面需要把错误返回给前端展示。
            send_json(
                self,
                500,
                {
                    "ok": False,
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                },
            )


def parse_args() -> argparse.Namespace:
    """解析 Web 服务启动参数。"""
    parser = argparse.ArgumentParser(description="六杆刨床机构一条龙程序本地 Web 页面。")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认 127.0.0.1。")
    parser.add_argument("--port", type=int, default=8000, help="监听端口，默认 8000。")
    parser.add_argument("--open", action="store_true", help="启动后自动打开浏览器。")
    return parser.parse_args()


def main() -> int:
    """启动本地 Web 服务。"""
    args = parse_args()
    server = ThreadingHTTPServer((args.host, args.port), MechanismWebHandler)
    url = f"http://{args.host}:{args.port}/"
    print(f"六杆刨床机构 Web 页面已启动：{url}")
    print("按 Ctrl+C 停止服务。")
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
