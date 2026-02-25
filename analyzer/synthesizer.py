"""Synthesizer — calls Claude API to analyze collected sources."""

import anthropic
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from analyzer.prompts import SYSTEM_PROMPT, build_analysis_prompt, PERSONA_OVERLAYS, build_tracking_prompt


class Synthesizer:
    def __init__(self):
        if not ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY is required. Set it in your .env file.")
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def analyze(self, product_name: str, sources: list, persona: str = None, diff_data: dict = None) -> str:
        """Synthesize all sources into a structured product analysis."""
        persona_label = f" [{persona} persona]" if persona else ""
        print(f"\n  [ANALYSIS] Synthesizing {len(sources)} sources with Claude ({CLAUDE_MODEL}){persona_label}...")

        # Build the prompt
        user_prompt = build_analysis_prompt(product_name, sources)
        if persona and persona in PERSONA_OVERLAYS:
            user_prompt += "\n\n" + PERSONA_OVERLAYS[persona]
        if diff_data:
            user_prompt += "\n\n" + build_tracking_prompt(diff_data)

        # Estimate token usage
        approx_input_chars = len(SYSTEM_PROMPT) + len(user_prompt)
        print(f"  [ANALYSIS] Approximate input: ~{approx_input_chars // 4:,} tokens")

        try:
            message = self.client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=8192,
                system=SYSTEM_PROMPT,
                messages=[
                    {"role": "user", "content": user_prompt}
                ],
            )

            # Extract text from response
            analysis = ""
            for block in message.content:
                if block.type == "text":
                    analysis += block.text

            # Log usage
            usage = message.usage
            print(f"  [ANALYSIS] Tokens used — input: {usage.input_tokens:,}, output: {usage.output_tokens:,}")

            return analysis

        except anthropic.APIError as e:
            print(f"  [ANALYSIS] Claude API error: {e}")
            raise
        except Exception as e:
            print(f"  [ANALYSIS] Unexpected error: {e}")
            raise
