"""Optional local Ollama hook for chat (Phase 2).

If OLLAMA_URL and OLLAMA_MODEL are set in the environment AND the local
Ollama server answers quickly, the grounded rule-based answer may be
rephrased by the local model. The model is instructed to keep every
fact and official link unchanged. If Ollama is not configured, not
installed, slow, or errors in any way, we silently return the original
rule-based answer - chat must never break because of Ollama.

No new pip packages: standard-library urllib only.
"""
import json
import urllib.error
import urllib.request

from django.conf import settings


def maybe_rephrase(question, grounded_answer):
    url = (getattr(settings, "OLLAMA_URL", "") or "").strip().rstrip("/")
    model = (getattr(settings, "OLLAMA_MODEL", "") or "").strip()
    if not url or not model:
        return grounded_answer
    prompt = (
        "Rewrite the assistant answer below in clear, friendly, professional "
        "English. Keep every fact, number, deadline and official link exactly "
        "as written. Do not add any new opportunity, fact or link. "
        "If you cannot keep the links exact, return the answer unchanged.\n\n"
        f"User question: {question}\n\nAssistant answer:\n{grounded_answer}"
    )
    payload = json.dumps({"model": model, "prompt": prompt,
                          "stream": False}).encode("utf-8")
    request = urllib.request.Request(
        url + "/api/generate", data=payload,
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return grounded_answer
    text = (data.get("response") or "").strip()
    # Safety: only accept the rewrite if every official link survived.
    import re
    links = re.findall(r"https?://\S+", grounded_answer)
    if not text or any(link not in text for link in links):
        return grounded_answer
    return text
