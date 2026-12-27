# `carousel_outline_revision/` prompt domain

A person read the slide plan and asked for something. The planner answers with the slides that change and with
what it says to the person. The code keeps every other slide as it was, so a round can never rewrite the plan.
It names no sector, so every prompt pack shares it.

## v1

- `revise.yaml`: the plan, the wish, the wishes of earlier rounds and the sources, each as delimited data.
- `repair.yaml`: sent back when a changed slide states a rule without a usable source.
