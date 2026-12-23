"""Infrastructure: Google Gemini client (Free Tier) — chỉ dùng thư viện chuẩn."""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import List, Optional

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-3.5-flash"      # flash mới nhất còn ổn định Free Tier (3.8/3.7 đang quá tải)
FALLBACK_MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-flash-lite-latest"]   # dây chuyền dự phòng khi 503/quá tải (2.5-flash đã ngừng với key mới — 404)
REQUEST_TIMEOUT = 60.0                  # giây cho mỗi lần thử
RETRY_PAUSE = 2.0                       # giây nghỉ giữa các lần thử

# Env file đặt cùng thư mục dự án (back-end-python/.env) — nạp bằng ĐƯỜNG DẪN TUYỆT ĐỐI
# để uvicorn chạy từ thư mục nào cũng vẫn đọc được key (không phụ thuộc CWD).
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def _load_dotenv_quietly() -> None:
    try:
        from dotenv import load_dotenv
        # override=False: biến môi trường hệ thống (nếu có) vẫn ưu tiên
        load_dotenv(ENV_FILE, override=False)
    except ImportError:
        pass


def _log(msg: str) -> None:
    """Ghi ra console uvicorn để chẩn đoán (hiện trong màn hình chạy server)."""
    print("[Gemini] " + msg, file=sys.stderr, flush=True)


def extract_json_array(text: Optional[str]) -> Optional[list]:
    """Bóc mảng JSON từ text của Gemini (bỏ code fence / câu dẫn dắt nếu có)."""
    if not text:
        return None
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        data = json.loads(cleaned[start:end + 1])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, list) else None


class GeminiClient:
    """Gọi Gemini API sinh JSON. Trả None khi lỗi/không cấu hình — caller tự fallback."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        _load_dotenv_quietly()
        # Dùng chung một khóa Google AI Studio cho cả lộ trình và AI chấm bài:
        # ưu tiên GEMINI_API_KEY, không có thì lấy AI_API_KEY.
        self._api_key = (api_key or os.getenv("GEMINI_API_KEY") or os.getenv("AI_API_KEY") or "").strip()
        self._model = model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        # Nếu .env trỏ AI_API_URL tới một dịch vụ chuẩn "chat completions" khác Gemini
        # (ví dụ Ollama chạy ngay trên máy: http://localhost:11434/v1/chat/completions)
        # thì lộ trình cũng gọi chính dịch vụ đó, dùng mô hình AI_MODEL.
        url = (os.getenv("AI_API_URL") or "").strip()
        self._chat_url = url if url and "generativelanguage.googleapis.com" not in url else ""
        self._chat_model = (os.getenv("AI_MODEL") or "").strip()

    @property
    def is_configured(self) -> bool:
        if self._chat_url:
            return bool(self._chat_model)
        return bool(self._api_key.strip())

    @property
    def uses_chat(self) -> bool:
        """True khi dùng dịch vụ chuẩn chat completions (ví dụ Ollama trên máy) thay cho Gemini."""
        return bool(self._chat_url)

    @property
    def model_name(self) -> str:
        return self._model

    def _models_to_try(self) -> List[str]:
        """Dây chuyền: model chính (từ .env) → các model dự phòng cùng Free Tier."""
        models = [self._model] + [m for m in FALLBACK_MODELS if m != self._model]
        return models

    def generate_json(self, prompt: str, schema: Optional[dict] = None) -> Optional[List[dict]]:
        """POST generateContent qua dây chuyền model (retry có chờ) → mảng JSON hoặc None."""
        if not self.is_configured:
            return None
        if self._chat_url:
            text = self._request_chat(prompt, schema)
            return extract_json_array(text) if text else None

        candidates_list = self._models_to_try()
        for index, model in enumerate(candidates_list):
            text = self._request_text(model, prompt)
            parsed = extract_json_array(text) if text else None
            if parsed:
                return parsed

            # Model cuối cùng mới dừng; còn lại nghỉ nhịp rồi thử model sau
            if index < len(candidates_list) - 1:
                pause = RETRY_PAUSE * (index + 1)
                next_model = candidates_list[index + 1]
                _log(model + " thất bại — nghỉ %.0fs rồi thử %s" % (pause, next_model))
                time.sleep(pause)
        return None

    def generate_object(self, prompt: str, schema: dict) -> Optional[dict]:
        """Chỉ cho dịch vụ chat completions (Ollama...): trả đối tượng JSON đúng khuôn schema, lỗi thì None."""
        if not (self.is_configured and self._chat_url):
            return None
        text = self._request_chat(prompt, schema)
        try:
            data = json.loads(text) if text else None
        except json.JSONDecodeError:
            _log("dữ liệu AI trả về không phải JSON")
            return None
        return data if isinstance(data, dict) else None

    def _request_chat(self, prompt: str, schema: Optional[dict] = None) -> Optional[str]:
        """Gọi dịch vụ chuẩn chat completions (Ollama trên máy, OpenAI, ...): trả text hoặc None."""
        local = self._chat_url.startswith(("http://localhost", "http://127.0.0.1"))
        if not (self._chat_url.startswith("https://") or local):
            _log("AI_API_URL phải là https:// (hoặc http://localhost cho AI chạy trên máy)")
            return None
        payload = {
            "model": self._chat_model,
            "messages": [
                {"role": "system", "content": "Bạn là giáo viên lập lộ trình ôn thi. Chỉ trả lời bằng JSON hợp lệ, viết tiếng Việt."},
                {"role": "user", "content": prompt if schema else prompt + "\nTrả về đối tượng JSON có dạng {\"phases\": [ ... ]}."},
            ],
            "temperature": 0.4,
            "frequency_penalty": 0.4,  # mô hình nhỏ hay lặp lại cùng một câu
            # có khuôn JSON thì ép mô hình viết đúng khuôn (đủ số tuần, đủ số nhiệm vụ)
            "response_format": ({"type": "json_schema", "json_schema": {"name": "lo_trinh", "schema": schema}}
                                if schema else {"type": "json_object"}),
        }
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = "Bearer " + self._api_key
        request = urllib.request.Request(self._chat_url, data=json.dumps(payload).encode("utf-8"),
                                         headers=headers, method="POST")
        try:
            _log("gọi " + self._chat_model + " tại " + self._chat_url + " ...")
            # AI chạy bằng CPU trên máy cá nhân có thể mất vài phút cho lộ trình dài (AI_TIMEOUT_SECONDS)
            try:
                timeout = float(os.getenv("AI_TIMEOUT_SECONDS") or REQUEST_TIMEOUT)
            except ValueError:
                timeout = REQUEST_TIMEOUT
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            text = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            _log(self._chat_model + " → nhận phản hồi")
            return text
        except urllib.error.HTTPError as e:
            _log(self._chat_model + " HTTP " + str(e.code))
            return None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            _log("không gọi được AI: " + type(e).__name__ + " " + str(e)[:120])
            return None
        except (json.JSONDecodeError, KeyError, IndexError, TypeError, AttributeError) as e:
            _log("dữ liệu AI trả về lạ: " + type(e).__name__)
            return None

    def _request_text(self, model: str, prompt: str) -> Optional[str]:
        """1 lần gọi model: trả text RAW của Gemini (hoặc None khi lỗi — đã log)."""
        url = GEMINI_API_URL.format(model=model)
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                # Gemini 3.x dùng token cho phần "suy nghĩ" (thoughts) trước khi trả lời;
                # 4096 dễ bị cắt giữa JSON lộ trình dài → phải để dư (16384) mới đủ.
                "maxOutputTokens": 16384,
                # Ép Gemini trả JSON thuần, hạn chế markdown/filler
                "responseMimeType": "application/json",
            },
        }
        body = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self._api_key,
            },
            method="POST",
        )

        try:
            _log("gọi " + model + " ...")
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                data = json.loads(response.read().decode("utf-8"))
            candidates = data.get("candidates") or []
            if not candidates:
                _log(model + " OK HTTP nhưng không có candidates (có thể bị block/fill)")
                return None
            content = (candidates[0].get("content") or {})
            parts = content.get("parts") or []
            _log(model + " → nhận phản hồi")
            return "".join((p.get("text") or "") for p in parts)
        except urllib.error.HTTPError as e:
            try:
                detail = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", "")
            except Exception:
                detail = ""
            _log(model + " HTTP " + str(e.code) + " " + detail[:160])
            return None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            _log(model + " lỗi mạng/timeout: " + type(e).__name__ + " " + str(e)[:120])
            return None
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as e:
            _log(model + " dữ liệu trả về lạ: " + type(e).__name__ + " " + str(e)[:120])
            return None
