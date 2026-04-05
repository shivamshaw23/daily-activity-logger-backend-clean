import os
from collections import defaultdict
from dataclasses import dataclass
from threading import Lock
from typing import Dict, List

from django.conf import settings


EMOTIONS = [
    "gratitude",
    "joy",
    "contentment",
    "hope",
    "optimism",
    "love",
    "pride",
    "relief",
    "calm",
    "excitement",
    "nostalgia",
    "reflection",
    "curiosity",
    "realization",
    "contemplation",
    "sadness",
    "loneliness",
    "grief",
    "regret",
    "guilt",
    "fear",
    "anxiety",
    "stress",
    "frustration",
    "anger",
    "burnout",
    "exhaustion",
]

_ENGINE = None
_ENGINE_LOCK = Lock()


@dataclass
class EmotionAnalysisResult:
    top_emotions: List[Dict[str, float]]
    model: str
    error: str = ""


def _normalize(scores: Dict[str, float]) -> Dict[str, float]:
    total = sum(scores.values())
    if total == 0:
        return scores
    return {emotion: value / total for emotion, value in scores.items()}


def _chunk_text(text: str, chunk_size: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    return [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size)]


class EmotionEngine:
    def __init__(self):
        self.zero_shot_model_name = settings.JOURNAL_EMOTION_ZEROSHOT_MODEL
        self.embedding_model_name = settings.JOURNAL_EMOTION_EMBEDDING_MODEL
        self.hf_cache_dir = settings.JOURNAL_EMOTION_HF_CACHE
        self.chunk_size = settings.JOURNAL_EMOTION_CHUNK_SIZE
        self.bart_weight = settings.JOURNAL_EMOTION_BART_WEIGHT
        self.embedding_weight = settings.JOURNAL_EMOTION_EMBED_WEIGHT

        self._pipeline = None
        self._embed_model = None
        self._emotion_embeddings = None
        self._cosine_similarity = None

    @property
    def model_identifier(self) -> str:
        return f"hybrid({self.zero_shot_model_name}+{self.embedding_model_name})"

    def _load_models(self) -> None:
        if self._pipeline is not None:
            return

        if self.hf_cache_dir:
            os.environ.setdefault("HF_HOME", self.hf_cache_dir)
            os.environ.setdefault("TRANSFORMERS_CACHE", self.hf_cache_dir)
            os.environ.setdefault("SENTENCE_TRANSFORMERS_HOME", self.hf_cache_dir)

        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
        from transformers import pipeline

        self._cosine_similarity = cosine_similarity
        self._pipeline = pipeline(
            "zero-shot-classification",
            model=self.zero_shot_model_name,
        )
        self._embed_model = SentenceTransformer(self.embedding_model_name)
        self._emotion_embeddings = self._embed_model.encode(EMOTIONS)

    def _embedding_scores(self, text: str) -> Dict[str, float]:
        entry_embedding = self._embed_model.encode([text])
        similarities = self._cosine_similarity(entry_embedding, self._emotion_embeddings)[0]
        scaled = (similarities + 1) / 2
        return dict(zip(EMOTIONS, scaled))

    def _bart_scores(self, text: str) -> Dict[str, float]:
        result = self._pipeline(
            text,
            candidate_labels=EMOTIONS,
            multi_label=True,
        )
        return dict(zip(result["labels"], result["scores"]))

    def _hybrid_scores(self, text: str) -> Dict[str, float]:
        chunks = _chunk_text(text, self.chunk_size)
        if not chunks:
            return {}

        hybrid_acc = defaultdict(float)

        for chunk in chunks:
            embedding = _normalize(self._embedding_scores(chunk))
            bart = _normalize(self._bart_scores(chunk))

            for emotion in EMOTIONS:
                score = (self.bart_weight * bart.get(emotion, 0.0)) + (
                    self.embedding_weight * embedding.get(emotion, 0.0)
                )
                hybrid_acc[emotion] += score

        for emotion in list(hybrid_acc.keys()):
            hybrid_acc[emotion] /= len(chunks)

        return _normalize(dict(hybrid_acc))

    def analyze(self, text: str, top_k: int, threshold: float) -> List[Dict[str, float]]:
        content = (text or "").strip()
        if not content:
            return []

        self._load_models()
        hybrid = self._hybrid_scores(content)

        filtered = {
            emotion: score for emotion, score in hybrid.items() if score >= threshold
        }
        ranked_hybrid = sorted(
            hybrid.items(),
            key=lambda item: item[1],
            reverse=True,
        )
        ranked = sorted(
            filtered.items(),
            key=lambda item: item[1],
            reverse=True,
        )

        desired = max(1, top_k)
        if len(ranked) < desired:
            selected = {emotion for emotion, _ in ranked}
            for emotion, score in ranked_hybrid:
                if emotion in selected:
                    continue
                ranked.append((emotion, score))
                selected.add(emotion)
                if len(ranked) >= desired:
                    break

        ranked = ranked[:desired]

        return [
            {
                "emotion": emotion,
                "score": round(float(score), 4),
            }
            for emotion, score in ranked
        ]


def _get_engine() -> EmotionEngine:
    global _ENGINE

    if _ENGINE is None:
        with _ENGINE_LOCK:
            if _ENGINE is None:
                _ENGINE = EmotionEngine()
    return _ENGINE


def analyze_journal_text(text: str) -> EmotionAnalysisResult:
    if not settings.JOURNAL_EMOTION_ENABLED:
        return EmotionAnalysisResult(top_emotions=[], model="", error="")

    try:
        engine = _get_engine()
        top_emotions = engine.analyze(
            text=text,
            top_k=settings.JOURNAL_EMOTION_TOP_K,
            threshold=settings.JOURNAL_EMOTION_THRESHOLD,
        )
        return EmotionAnalysisResult(
            top_emotions=top_emotions,
            model=engine.model_identifier,
            error="",
        )
    except Exception as exc:
        return EmotionAnalysisResult(
            top_emotions=[],
            model="",
            error=str(exc),
        )
