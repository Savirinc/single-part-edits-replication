"""L.04 Bedrock runner: writes candidate programs, one Converse call per candidate, fresh context each.

Settings are fixed by PREREG.md §11 (frozen at 43d2326):
  Ergo-1.0   us.amazon.ergo-1.0   temperature NOT sent (Ergo rejects it), topP not sent, maxTokens 16,000
  Qwen3-32B  qwen.qwen3-32b-v1:0  temperature 1.0, topP 0.95, maxTokens 4,000, reasoning_effort "none"
Region us-east-1. Credentials from AWS_PROFILE. A credential error ends the run (no new call starts).

HARD SPEND CAP (enforced in code, not estimated afterwards):
  spent    = sum over finished calls of (inputTokens x price_in + outputTokens x price_out), from each
             response's own usage numbers;
  reserved = for every call in flight, its worst case (prompt tokens x price_in + maxTokens x price_out).
  A call starts only if spent + reserved + its own worst case <= cap. So the metered spend can never pass
  the cap, even with calls in flight. Prices are per million tokens: Ergo $1.10 in / $3.30 out (Bedrock
  card, US CRIS Standard, as recorded in Exp 001); Qwen3-32B $0.1545 / $0.618 (the higher, Sydney row,
  as recorded in Exp 001, so cost is not understated).
Resumable: every finished call is appended to calls.jsonl with its key; a rerun skips keys already done.
"""
import json, os, re, threading, time, hashlib
from concurrent.futures import ThreadPoolExecutor

MODELS = {
    # Ergo: effort fixed by Amazon (card, read 2026-12-22); temperature not accepted. maxTokens 64,000 (L.04b PREREG §11: lowest cost per fitting program with the ≥70% gate holding).
    "ergo": {"model_id": "us.amazon.ergo-1.0", "max_tokens": 64000, "inference": {},
             "extra": None, "price_in": 1.10, "price_out": 3.30},
    # gpt-oss-120b: Apache-2.0; card max output 16K; effort low/medium/high (field checked by a one-call check).
    "gptoss": {"model_id": "openai.gpt-oss-120b-1:0", "max_tokens": 16000, "inference": {"temperature": 1.0, "topP": 0.95},
               "extra": {"reasoning_effort": "high"}, "price_in": 0.15, "price_out": 0.60},
    # DeepSeek V3.2: MIT; card max output 8K; no reasoning control documented, so none is sent.
    "deepseek": {"model_id": "deepseek.v3.2", "max_tokens": 8000, "inference": {"temperature": 1.0, "topP": 0.95},
                 "extra": None, "price_in": 0.62, "price_out": 1.85},
}
# Prices: AWS Price List API, us-east-1, Standard, read 2026-12-22.


SIGNATURE = {
    "seq": "f(n): n is a non-negative integer; f returns an integer.",
    "phys": "f(k): k is a non-negative integer (a number of time steps); f returns a float.",
    "ca": "f(row, t): row is a list of 0/1 integers, t is a positive integer; f returns a list of 0/1 integers.",
    "grid": "f(g): g is a list of lists of integers from 0 to 4 (a grid); f returns a list of lists of integers.",
    "str": "f(s): s is a string of lowercase letters; f returns a string.",
}

RULES = ("Write it in a small subset of Python: exactly one top-level function named f (helper functions and "
         "top-level constants are allowed); no imports, no while loops, no lambda, no try, no classes, no keyword "
         "arguments, no names starting with an underscore; the only method you may call is .append; the only "
         "built-in functions are range, len, abs, min, max, int, float, list, sum, round, bool, str, ord, chr, "
         "reversed, enumerate, zip, sorted, tuple, plus sqrt, exp, sin, cos, log and the constant pi.")

PROMPT = """A hidden rule maps inputs to outputs. Here are examples of it:

{evidence}

{signature}

Write a Python function f that implements the hidden rule. {rules}

Reply with the code in one ```python block and nothing else."""

CANARY = """A hidden rule maps inputs to outputs.

{signature}

Write a Python function f that implements the hidden rule. {rules}

Reply with the code in one ```python block and nothing else."""


BRIEF = "Keep your reasoning brief."  # L.04b item 3 test: the one added instruction (adopted only if it passes the rule)


def prompt_for(world, canary=False, brief=False):
    from .score import evidence_text
    if canary:
        t = CANARY.format(signature=SIGNATURE[world["type"]], rules=RULES)
    else:
        t = PROMPT.format(evidence=evidence_text(world["evidence"]), signature=SIGNATURE[world["type"]], rules=RULES)
    return t.replace("\n\nReply with the code", "\n\n" + BRIEF + " Reply with the code") if brief else t


def extract_code(text):
    m = re.findall(r"```(?:python)?\s*\n(.*?)```", text or "", flags=re.S)
    if m:
        return m[-1]
    return text or ""


class Cap:
    def __init__(self, cap_usd, spent=0.0):
        self.cap, self.spent, self.reserved, self.lock = cap_usd, spent, 0.0, threading.Lock()
        self.by_model = {}
        self.stopped = False

    def reserve(self, worst):
        with self.lock:
            if self.spent + self.reserved + worst > self.cap:
                self.stopped = True
                return False
            self.reserved += worst
            return True

    def settle(self, worst, actual, model):
        with self.lock:
            self.reserved -= worst
            self.spent += actual
            self.by_model[model] = self.by_model.get(model, 0.0) + actual


AUTH = {"ExpiredTokenException", "UnrecognizedClientException", "AccessDeniedException", "InvalidSignatureException",
        "ExpiredToken", "TokenRefreshRequired", "UnauthorizedSSOTokenError", "SSOTokenLoadError", "NoCredentialsError"}


class Runner:
    def __init__(self, out_path, cap, fake=None, region="us-east-1"):
        self.out_path, self.cap, self.fake = out_path, cap, fake
        self.lock, self.abort = threading.Lock(), threading.Event()
        self.done = {}
        if os.path.exists(out_path):
            for line in open(out_path):
                r = json.loads(line)
                if "key" in r and "error" not in r:
                    self.done[r["key"]] = r
                    self.cap.spent += r.get("usd", 0.0)
                    self.cap.by_model[r["model"]] = self.cap.by_model.get(r["model"], 0.0) + r.get("usd", 0.0)
        self.log = open(out_path, "a")
        if fake is None:
            import boto3
            from botocore.config import Config
            self.client = boto3.client("bedrock-runtime", region_name=region,
                                       config=Config(retries={"max_attempts": 6, "mode": "adaptive"}, read_timeout=900))

    @staticmethod
    def key(model, world_id, kind, j):
        return f"{model}|{world_id}|{kind}|{j}"

    def call(self, model, world_id, kind, j, prompt):
        k = self.key(model, world_id, kind, j)
        if k in self.done:
            return self.done[k]
        if self.abort.is_set():
            return None
        M = MODELS[model]
        worst = (len(prompt) / 2.0) * M["price_in"] / 1e6 + M["max_tokens"] * M["price_out"] / 1e6  # chars/2 > tokens
        if not self.cap.reserve(worst):
            return None
        t0 = time.time(); actual = 0.0
        try:
            if self.fake is not None:
                text, stop, tin, tout, extra = self.fake(model, world_id, kind, j, prompt)
                resp_model = M["model_id"]
            else:
                req = {"modelId": M["model_id"], "messages": [{"role": "user", "content": [{"text": prompt}]}],
                       "inferenceConfig": dict(M["inference"], maxTokens=M["max_tokens"])}
                if M["extra"]:
                    req["additionalModelRequestFields"] = M["extra"]
                r = self.client.converse(**req)
                u = r.get("usage", {})
                tin, tout, stop = u.get("inputTokens", 0), u.get("outputTokens", 0), r.get("stopReason")
                parts, reasoning = [], 0
                for b in r["output"]["message"]["content"]:
                    if "text" in b:
                        parts.append(b["text"])
                    elif "reasoningContent" in b:
                        reasoning += 1
                text = "\n".join(parts)
                extra = {"has_reasoning": reasoning > 0 or "<think>" in text}
                resp_model = M["model_id"]
            actual = (tin * M["price_in"] + tout * M["price_out"]) / 1e6
            rec = {"key": k, "model": model, "model_id": resp_model, "world_id": world_id, "kind": kind, "j": j,
                   "stop": stop, "in": tin, "out": tout, "usd": actual, "secs": round(time.time() - t0, 2),
                   "text": text, **extra}
        except Exception as e:
            code = (getattr(e, "response", {}) or {}).get("Error", {}).get("Code", "") or type(e).__name__
            if code in AUTH or type(e).__name__ in AUTH:
                self.abort.set()
            rec = {"key": k, "model": model, "world_id": world_id, "kind": kind, "j": j, "error": code,
                   "message": str(e)[:300], "usd": 0.0}
        finally:
            self.cap.settle(worst, actual, model)
        with self.lock:
            self.log.write(json.dumps(rec) + "\n"); self.log.flush()
            if "error" not in rec:
                self.done[k] = rec
        return rec if "error" not in rec else None

    def run_jobs(self, jobs, threads=8):
        """jobs: list of (model, world_id, kind, j, prompt). Returns when all are done or the cap/abort stops it."""
        with ThreadPoolExecutor(threads) as ex:
            list(ex.map(lambda a: self.call(*a), jobs))
        return {"spent": self.cap.spent, "by_model": dict(self.cap.by_model), "cap_reached": self.cap.stopped,
                "aborted": self.abort.is_set()}
