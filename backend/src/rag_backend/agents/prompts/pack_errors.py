"""Errors of the prompt packs."""

from __future__ import annotations


class PromptPackError(Exception):
    """A pack cannot give a prompt; raised before any model is called.

    Not a ``ValueError``, so no caller mistakes it for a bad model answer and
    carries on without the prompt.
    """


class PromptVariablesError(PromptPackError):
    """A strict prompt lacks a value; names the variables, never their content."""

    def __init__(self, prompt: str, variables: tuple[str, ...]) -> None:
        super().__init__(f"{prompt}: {', '.join(variables)}")
        self.prompt = prompt
        self.variables = variables


__all__ = ["PromptPackError", "PromptVariablesError"]
