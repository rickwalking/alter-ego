"""The frozen output of the personal profile (Radar IA, POV and POV news).

``capture`` renders it from fixed inputs with no model call, ``store`` compares it
with the committed files in ``tests/snapshots/personal`` and ``python -m
tests.support.personal_baseline`` rewrites them after an intended change.
"""
