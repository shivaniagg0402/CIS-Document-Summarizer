
import asyncio
import random

from google import genai

from app.errors import SummarizationError


CHUNK_PROMPT = """Summarize the following section of a document.
Keep the important facts, decisions, dates, figures, names, and conclusions.
Do not add information that is not present in the source.
Use clear headings and concise bullet points where useful.

DOCUMENT SECTION:
{content}
"""

FINAL_PROMPT = """Create a coherent summary of the document using the section
summaries below. Remove repetition, retain important facts and figures, and
organize the result under useful headings. Do not invent details or resolve
contradictions that the source itself does not resolve.

SECTION SUMMARIES:
{content}
"""


class GeminiSummarizer:
    def __init__(
        self,
        api_key: str,
        model: str,
        max_parallel_requests: int = 3,
        max_retries: int = 3,
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")

        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.semaphore = asyncio.Semaphore(max_parallel_requests)
        self.max_retries = max_retries

    async def close(self) -> None:
        await self.client.aio.aclose()

    async def _generate(self, prompt: str) -> str:
        last_error: Exception | None = None

        for attempt in range(self.max_retries):
            try:
                async with self.semaphore:
                    response = await self.client.aio.models.generate_content(
                        model=self.model,
                        contents=prompt,
                    )

                result = (response.text or "").strip()
                if not result:
                    raise SummarizationError("Gemini returned an empty response.")
                return result
            except SummarizationError:
                raise
            except Exception as exc:
                last_error = exc
                if attempt == self.max_retries - 1:
                    break
                delay = min(2 ** attempt, 8) + random.uniform(0, 0.25)
                await asyncio.sleep(delay)

        raise SummarizationError(
            "Gemini could not summarize the document after several attempts."
        ) from last_error

    async def summarize(self, chunks: list[str]) -> str:
        if not chunks:
            raise SummarizationError("There is no text to summarize.")

        section_summaries = await asyncio.gather(
            *(
                self._generate(CHUNK_PROMPT.format(content=chunk))
                for chunk in chunks
            )
        )

        if len(section_summaries) == 1:
            return section_summaries[0]

        combined = "\n\n".join(
            f"SECTION {index}:\n{summary}"
            for index, summary in enumerate(section_summaries, start=1)
        )
        return await self._generate(FINAL_PROMPT.format(content=combined))
