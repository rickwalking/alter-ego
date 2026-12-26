Feature: The automatic fix leaves no part scores of an earlier text
  As a person who reads why a slide got its voice score
  I want every stored score to be about the text on the slide
  So that the overall and its parts never disagree

  Scenario: A rewritten slide loses the part scores of its old text
    Given a slide with a low voice score and its part scores
    When the automatic fix rewrites it and the new text is scored
    Then the slide has the new overall
    And none of the old part scores

  Scenario: A slide whose Portuguese text did not change keeps its part scores
    Given a slide that fails only for its English text
    When the automatic fix corrects the English text
    Then the slide keeps its overall and its part scores

  Scenario: A rewrite nobody could score keeps the old score as a whole
    Given a slide with a low voice score and its part scores
    When the automatic fix rewrites it and no score comes back
    Then the old overall and part scores stay, marked for a new score
