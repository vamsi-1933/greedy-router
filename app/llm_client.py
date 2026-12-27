import asyncio
import litellm
from app.config import settings


litellm.suppress_debug_info = True
litellm.drop_params = True


async def _call_model(model: str, prompt: str) -> tuple[str, float]:
    api_key = None
    if model.startswith("gemini/"):
        api_key = settings.GEMINI_API_KEY
    elif model.startswith("openai/") or model.startswith("gpt-"):
        api_key = getattr(settings, "OPENAI_API_KEY", None)

    response = await litellm.acompletion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        timeout=15,
        api_key=api_key,
    )
    text = response.choices[0].message.content or ""
    cost = 0.0
    try:
        cost = litellm.completion_cost(completion_response=response)
    except Exception:
        cost = 0.0001 if "mini" in model or "8b" in model.lower() else 0.002
    return text, cost


async def call_with_retry_and_fallback(primary_model: str, prompt: str) -> dict:
    """
    Follows your diagram:
      Primary Model -> Success?
        -> Retry w/ Exponential Backoff (MAX_RETRIES)
        -> Fallback Model if max retries exceeded
    """
    max_retries = settings.MAX_RETRIES
    last_error = None

    for attempt in range(1, max_retries + 1):
        try:
            text, cost = await _call_model(primary_model, prompt)
            return {
                "response": text,
                "model_used": primary_model,
                "cost_usd": cost,
                "attempts": attempt,
                "fallback_used": False,
            }
        except Exception as e:
            last_error = str(e)
            backoff = 0.5 * (2 ** (attempt - 1))  # 0.5s, 1s, 2s...
            print(f"[Retry {attempt}/{max_retries}] {primary_model} failed: {last_error}. Backoff {backoff}s")
            await asyncio.sleep(backoff)

    # Max Retries Exceeded -> Fallback Model
    print(f"[Fallback] {primary_model} failed after {max_retries} retries. Trying {settings.FALLBACK_MODEL}")
    try:
        text, cost = await _call_model(settings.FALLBACK_MODEL, prompt)
        return {
            "response": text,
            "model_used": settings.FALLBACK_MODEL,
            "cost_usd": cost,
            "attempts": max_retries,
            "fallback_used": True,
        }
    except Exception as e:
        # Total failure
        return {
            "response": f"All models failed: {e}",
            "model_used": None,
            "cost_usd": 0.0,
            "attempts": max_retries,
            "fallback_used": True,
        }