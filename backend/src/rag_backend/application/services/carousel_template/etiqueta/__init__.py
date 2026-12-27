"""The ``etiqueta`` slide template: cut-paper objects with handwritten labels."""

from rag_backend.application.services.carousel_template.etiqueta.deck import (
    DrawnText,
    drawn_labels,
    drawn_words,
    render_etiqueta_deck,
)

__all__ = ["DrawnText", "drawn_labels", "drawn_words", "render_etiqueta_deck"]
