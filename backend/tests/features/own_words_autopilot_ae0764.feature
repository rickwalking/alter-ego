Feature: The autopilot respects the words a person wrote

  A slide a person rewrote does not need a voice score, in every studio. The autopilot
  and the retry of a stopped run follow the same rule as the approval.

  Scenario: A low score of a person's text does not stop the autopilot
    Given a carousel at its content step with one low score
    When a person wrote that slide
    Then the autopilot approves the step

  Scenario: A low score of the model's text still stops it
    Given a carousel at its content step with two low scores
    When a person wrote one of the slides
    Then the autopilot asks for a new text because of the other score

  Scenario: A person's text waits for no new score
    Given a slide whose voice score is out of date
    When a person wrote that slide
    Then the autopilot does not wait for a new score

  Scenario: A person wrote every slide of an opinion carousel
    Given an opinion carousel without any voice score
    When a person wrote every slide
    Then the autopilot approves the step

  Scenario: An opinion carousel with one slide nobody scored
    Given an opinion carousel without any voice score
    When a person wrote all slides but one
    Then the autopilot asks a person

  Scenario: A retry does not blame a person's text
    Given a stopped carousel where the lowest score is of a person's text
    When the owner retries it
    Then the reason names the lowest score of the model's texts
