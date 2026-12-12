import os
from pathlib import Path

import dotenv

dotenv.load_dotenv(Path(__file__).resolve().parents[2] / ".env")

_embed_model = None
_groq_client = None


def embed_texts(texts: list[str]) -> list[list[float]]:
    global _embed_model
    if _embed_model is None:
        from sentence_transformers import SentenceTransformer

        _embed_model = SentenceTransformer("BAAI/bge-small-en-v1.5")
    vectors = _embed_model.encode(texts, normalize_embeddings=True)
    return vectors.tolist()


def ask_groq(prompt: str, model: str = "openai/gpt-oss-20b") -> str:
    global _groq_client
    if _groq_client is None:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("Set GROQ_API_KEY in participant-repo/.env before calling ask_groq().")

        from groq import Groq

        _groq_client = Groq(api_key=api_key)
    response = _groq_client.chat.completions.create(
        model=model,
        temperature=0.0,
        messages=[{"role": "user", "content": prompt}],
    )
    return (response.choices[0].message.content or "").strip()