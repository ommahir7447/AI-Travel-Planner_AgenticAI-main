"""
Quick Gemini connectivity check.

Run from the backend folder:
    venv\\Scripts\\python.exe check_gemini.py

It reports whether a key is configured, then sends one tiny request to each
configured model and prints which ones work. The key itself is never printed.
"""
from config import Config


def main() -> None:
    key = Config.GEMINI_API_KEY
    if not key or "your_gemini" in key.lower() or len(key) <= 10:
        print("[X] No Gemini API key in backend/.env (still empty or the placeholder).")
        print("    Get a free key at https://aistudio.google.com/apikey and set GEMINI_API_KEY=... in backend/.env")
        return
    print(f"[OK] Key found ({len(key)} characters).")

    from google import genai
    import time
    client = genai.Client(api_key=key, http_options={"timeout": Config.GEMINI_TIMEOUT_SECONDS * 1000})
    models = [Config.DEFAULT_MODEL] + [m for m in Config.FALLBACK_MODELS if m != Config.DEFAULT_MODEL]
    working = []
    for m in models:
        start = time.time()
        try:
            res = client.models.generate_content(
                model=m,
                contents='Reply with JSON only: {"ok": true}',
                config={"response_mime_type": "application/json"},
            )
            print(f"[OK] {m} ({time.time() - start:.1f}s): {(res.text or '').strip()[:60]}")
            working.append(m)
        except Exception as e:
            print(f"[X] {m} ({time.time() - start:.1f}s): {str(e)[:200].replace(key, '<KEY>')}")

    if working:
        print(f"\nGemini is working. The planner will use: {working[0]}")
    else:
        print("\nNo model worked. Check the key is valid and has quota, and that you are online.")


if __name__ == "__main__":
    main()
