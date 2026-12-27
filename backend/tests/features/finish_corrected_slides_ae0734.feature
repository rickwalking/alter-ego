Feature: Finishing in the editor approves the corrected words
  As the owner of a studio without legal rules
  I want the slides I corrected to count when I finish
  So that a slide a check held does not hold it for ever

  Scenario: A corrected slide goes on
    Given a carousel whose content review is held by a slide without its English text
    When a person approves it together with the corrected slide
    Then the review goes on with the corrected words

  Scenario: A slide that is still wrong is held
    Given a carousel whose content review is held by a slide without its English text
    When a person approves it with the English text still missing
    Then the approval is refused
