Feature: No text tells an experience the author never told
  As the person who signs a carousel
  I want every memory in it to be one of mine
  So that I never publish a life that is not my own

  Scenario: An invented memory is taken out before anybody reads it
    Given fresh texts of which one tells a memory the author never told
    When the texts are read once more
    Then only that text changes
    And the scores and the translation see the corrected text

  Scenario: The notes for the article are read too
    Given an invented memory in the notes for the article
    When the texts are read once more
    Then the notes are corrected

  Scenario: The opening the person picked stays
    Given a slide with the opening the person picked
    When the texts are read once more
    Then the opening is not among them

  Scenario: Only the slides that were written again are read
    Given a round that wrote slide 2 again
    When the texts are read once more
    Then the other slides are not among them

  Scenario: What a person asked to say counts as told
    Given a wish that tells something about the author
    When a text says it
    Then the reader knows it was told

  Scenario: A changed text is read before it is kept
    Given a person asked for a change
    When the writer answers with a made-up memory
    Then the memory is taken out and the change stays

  Scenario: A check that fails holds nothing up
    Given nobody answers the check
    When the texts are read once more
    Then they stay as they were written
    And the failure is logged

  Scenario: The reader sees everything that was told
    Given what the author told, the facts and how the author writes
    When the texts are read once more
    Then the reader is given all of them
