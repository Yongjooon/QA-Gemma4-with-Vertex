from __future__ import annotations

from dataclasses import dataclass
from string import Formatter
from typing import Any


@dataclass(frozen=True)
class PromptExample:
    instruction: str
    response: str


class PromptBuilder:
    def __init__(self, template: str) -> None:
        self.template = template
        self._validate_template()

    def build_prompt(self, instruction: str) -> str:
        return self.template.format(instruction=instruction.strip())

    def build_training_text(self, example: PromptExample, eos_token: str = "") -> str:
        return f"{self.build_prompt(example.instruction)}{example.response.strip()}{eos_token}"

    def normalize_record(self, record: dict[str, Any]) -> PromptExample:
        if "input_text" in record and "output_text" in record:
            instruction = record["input_text"]
            response = record["output_text"]
        elif "instruction" in record and "output" in record:
            instruction = record["instruction"]
            response = record["output"]
        else:
            raise ValueError(
                "Each JSONL row must contain either "
                "input_text/output_text or instruction/output."
            )

        if not isinstance(instruction, str) or not instruction.strip():
            raise ValueError("Instruction/input_text must be a non-empty string.")
        if not isinstance(response, str) or not response.strip():
            raise ValueError("Output/output_text must be a non-empty string.")

        return PromptExample(instruction=instruction, response=response)

    def _validate_template(self) -> None:
        fields = {
            field_name
            for _, field_name, _, _ in Formatter().parse(self.template)
            if field_name
        }
        if "instruction" not in fields:
            raise ValueError("Prompt template must include an {instruction} placeholder.")
