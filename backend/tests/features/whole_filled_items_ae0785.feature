Feature: Items filled from the outline are whole texts (AE-0785)
  A summary, closing or content slide without its items gets them from the outline.
  They used to be cut to the limit in the middle of a phrase.

  Scenario: The model shortens a filled item that is too long
    Given a summary slide without points and an outline with long titles
    When the gate repair runs
    Then the model is asked to shorten the whole texts within the limit
    And the slide keeps the model's texts, in Portuguese and in English

  Scenario: Nobody shortens a filled item
    Given the model fails in every round
    When the gate repair ends
    Then the filled items are cut to the limit and the author's own texts are not

  Scenario: The English copy of a shortened item was never translated
    Given the model answers only the Portuguese items
    When the gate repair ends
    Then the English slide has no Portuguese items

  Scenario: A long text is cut at the end of a sentence
    Given a text of two sentences where only the first fits
    When it is cut
    Then the first sentence is kept whole

  Scenario: No sentence fits
    Given a text without a sentence end inside the limit
    When it is cut
    Then it ends at a whole word, never on a connector
    And a number or a short title before a point is not taken for a sentence
