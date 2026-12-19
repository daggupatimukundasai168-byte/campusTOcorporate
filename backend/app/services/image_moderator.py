import asyncio
import io
from PIL import Image
from transformers import pipeline


class ImageModerator:
    def __init__(self):
        self.classifier = None

    def load_model(self):
        if self.classifier is None:
            self.classifier = pipeline(
                "image-classification",
                model="Falconsai/nsfw_image_detection",
            )

    def _run_inference(self, image_bytes: bytes) -> tuple[bool, str]:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        results = self.classifier(image)

        # results looks like: [{'label': 'nsfw', 'score': 0.92}, {'label': 'normal', 'score': 0.08}]
        for item in results:
            if item["label"].lower() == "nsfw" and item["score"] > 0.70:
                return False, f"Image flagged as NSFW ({item['score']:.2f})"

        return True, "Approved"

    async def check_image(self, image_bytes: bytes) -> tuple[bool, str]:
        self.load_model()
        return await asyncio.to_thread(self._run_inference, image_bytes)


image_moderator = ImageModerator()
