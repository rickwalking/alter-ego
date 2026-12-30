Feature: Whole checklist items and specific POV headings (AE-0644)
  As the owner publishing "Ponto de Vista" carousels
  I want every checklist item to be a whole action and every heading to say something
  So that no slide shows a cut phrase or the same canned label as last week's carousel

  # Prod carousel 8a380e59 slide 8 (2026-12): the save checklist rendered
  # "Registre tempo gasto em" and "Use a lentidão" in PT, "Log time spent on"
  # in EN. The model wrote the checklist as bold-lead paragraphs in the body,
  # the structure fill split each outline key point in half by word count,
  # and the checklist renders only item titles.

  Background:
    Given a "pov_hook_v1" carousel whose save slide is a summary slide
    And the contract allows 60 characters per summary point title and 90 per body

  # --- Happy paths ---------------------------------------------------------

  Scenario: Bold-lead body paragraphs become the checklist items
    Given the save slide has no summary points
    And its body has three paragraphs that open on a bold lead sentence
    When the structure fill runs
    Then the slide gets three summary points
    And each title is a whole bold lead without its closing period
    And each body is the first sentence after that lead

  Scenario: The fill uses the contract's summary budgets
    Given the "pov_hook_v1" contract
    When the fill budget is read from its copy budgets
    Then the summary point budget is 60 characters for titles and 90 for bodies

  Scenario: POV prompts forbid canned label headings
    When the v5 content prompt and the v2 outline prompt are rendered for "carousel_pov" and "carousel_pov_news"
    Then they forbid "Por que eu digo isso", "Minha leitura" and "O fato em uma frase" as headings
    And the pov role no longer tells the model to write "Por que eu digo isso"
    And the save role requires standalone checklist titles in summary_points

  # --- Edge cases ----------------------------------------------------------

  Scenario: A body with fewer than three bold leads falls back to the key points
    Given the save slide body has only two bold-lead paragraphs
    And the outline has three key points written as "Action: why"
    When the structure fill runs
    Then the summary points come from the key points split at the colon

  Scenario: A bold lead longer than the title budget is skipped, never cut
    Given a bold lead of 70 characters
    When the bold-lead pairs are read with a 60 character title budget
    Then that lead yields no item

  Scenario: A key point without a title of its own is never cut into one
    Given the key point "Registre tempo gasto em atividade inesperada como alerta"
    When it is split into a title and a body
    Then it gives no title and stays whole

  Scenario: A capital single letter is a label, not a cut
    When the item title "Plano A" is checked for a mid-phrase split
    Then no split is reported

  # --- Failure paths -------------------------------------------------------

  Scenario Outline: A title cut on a connector is reported as a split
    When the item title "<title>" is checked for a mid-phrase split
    Then the split detail is 'title ends on "<word>"'

    Examples:
      | title                    | word |
      | Registre tempo gasto em  | em   |
      | Log time spent on        | on   |
      | Use a lentidão para      | para |

  Scenario: A paragraph with a bold lead but nothing after it yields no item
    Given a body paragraph that is only a bold lead
    When the bold-lead pairs are read
    Then that paragraph yields no item
