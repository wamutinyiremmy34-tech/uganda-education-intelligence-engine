"""Tests for SectionPromptRenderer."""

from __future__ import annotations

from app.ai.prompt_engine.models.models import PromptSection
from app.ai.prompt_engine.renderers.renderer import SectionPromptRenderer


class TestSectionPromptRenderer:
    def test_joins_sections_under_headings(self) -> None:
        rendered = SectionPromptRenderer().render(
            {PromptSection.SYSTEM_INSTRUCTIONS: "Be helpful.", PromptSection.USER_INPUT: "What is 2+2?"}
        )

        assert "## System Instructions" in rendered
        assert "Be helpful." in rendered
        assert "## User Input" in rendered
        assert "What is 2+2?" in rendered

    def test_skips_blank_sections(self) -> None:
        rendered = SectionPromptRenderer().render(
            {PromptSection.SYSTEM_INSTRUCTIONS: "Be helpful.", PromptSection.RETRIEVED_KNOWLEDGE: "   "}
        )

        assert "## Retrieved Knowledge" not in rendered

    def test_empty_sections_render_as_empty_string(self) -> None:
        assert SectionPromptRenderer().render({}) == ""

    def test_sections_render_in_the_declared_enum_order_regardless_of_input_order(self) -> None:
        rendered = SectionPromptRenderer().render(
            {
                PromptSection.USER_INPUT: "question",
                PromptSection.SYSTEM_INSTRUCTIONS: "instructions",
            }
        )

        assert rendered.index("System Instructions") < rendered.index("User Input")
