Feature: Only words a slide draws are judged for their voice

  The last slide draws its closing sentence and the texts added to it. The title and the
  text written for it are never drawn.

  Scenario: The unseen words of the last slide are not judged
    Given a last slide with a title and a text, and no sentence of its own
    When the slides are judged for their voice
    Then the last slide gets no score and the others do

  Scenario: What the last slide draws is judged
    Given a last slide with a closing sentence written for it and an added text
    Then only these two are judged

  Scenario: A carousel held by unseen words goes on
    Given a carousel whose only low score is of the unseen words of its last slide
    When a person approves the texts
    Then the voice check lets it by
    And no fix is started for that slide and its score is not shown

  Scenario: Other slides are held as before
    Given a carousel with a low score on another slide too
    Then the voice check still holds it for that slide

  Scenario: Another fault of the last slide is still fixed
    Given a last slide without a voice of its own that breaks a wording rule
    When it is written again
    Then the voice judge is not asked about it
