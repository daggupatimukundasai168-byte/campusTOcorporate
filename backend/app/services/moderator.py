import asyncio
from fastapi import HTTPException, status
from transformers import pipeline


class ContentModerator:
    def __init__(self):
        self._classifier = None
        self.candidate_labels = [
            "constructive career discussion",
            "company or college review",
            "hate speech or harassment",
            "personal attack or doxxing",
            "spam or scam",
        ]
        self.blocked_labels = {
            "hate speech or harassment",
            "personal attack or doxxing",
            "spam or scam",
        }

    def load_model(self):
        if self._classifier is None:
            # DistilBART MNLI (~1.2 GB download on first run, cached locally afterward)
            self._classifier = pipeline(
                "zero-shot-classification",
                model="valhalla/distilbart-mnli-12-3",
                device=-1,  # CPU inference
            )

    def _predict_sync(self, text: str) -> dict:
        if self._classifier is None:
            self.load_model()
        return self._classifier(
            text,
            candidate_labels=self.candidate_labels,
            hypothesis_template="This post is {} .",
        )

    async def verify_safe_content(self, text: str, threshold: float = 0.70) -> None:
        result = await asyncio.to_thread(self._predict_sync, text)
        top_label = result["labels"][0]
        top_score = result["scores"][0]

        if top_label in self.blocked_labels and top_score >= threshold:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Content blocked by AI Intent Moderation "
                    f"(detected '{top_label}' with {top_score:.0%} confidence)."
                ),
            )


moderator = ContentModerator()