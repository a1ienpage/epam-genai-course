"""Real dense text embeddings using FastEmbed's local ONNX runtime."""

from pathlib import Path


class Embeddings:
    def __init__(self, model_name: str, cache_dir: Path):
        self.model_name, self.cache_dir = model_name, cache_dir
        self._model = None

    def _load(self):
        if self._model is None:
            import onnxruntime
            from fastembed import TextEmbedding

            onnxruntime.disable_telemetry_events()
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            self._model = TextEmbedding(
                model_name=self.model_name,
                cache_dir=str(self.cache_dir),
                threads=4,
                providers=["CPUExecutionProvider"],
            )
        return self._model

    def passages(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return [vector.tolist() for vector in self._load().passage_embed(texts, batch_size=16)]

    def query(self, text: str) -> list[float]:
        return next(iter(self._load().query_embed(text))).tolist()
