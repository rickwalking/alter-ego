Feature: The small text of a cover is whole, or it is not there (AE-0828)

  A live carousel showed "O Copilot escreve uma função em 10…" on its cover. The model
  that shortens texts had given an answer nobody could read, and the last step cut the
  text after 40 characters.

  Scenario: A text that is too long keeps its whole sentences
    Given a text of two sentences of which the first fits
    When it is made to fit
    Then the first sentence is left, with its end
    And a point in "art. 5", "nº 15.040" or "3.5" ends no sentence

  Scenario: A cover text of which no sentence fits is left out
    Given a cover text of one sentence that is longer than its room
    When the review of the texts is built
    Then the cover has no small text in Portuguese and in English
    And nothing blocks the carousel
    And no model is asked

  Scenario: One language has no whole sentence that fits
    Given a cover whose Portuguese text fits and whose English text does not
    When the review of the texts is built
    Then the cover has no small text in both languages

  Scenario: A cover text that stops halfway is left out
    Given a cover text that fits and ends with "…"
    When the review of the texts is built
    Then the cover has no small text in both languages

  Scenario: The text of another slide is never cut inside a sentence
    Given the text of a content slide of which no whole sentence fits
    When the review of the texts is built
    Then the text is as it was written and is reported as too long

  Scenario: A contract that wants a text on the cover keeps it
    Given an older contract that refuses a cover without a small text
    When no sentence of the cover text fits
    Then the text is as it was written and is reported as too long

  Scenario Outline: An answer in another shape is read
    Given the model answers with its shorter texts <shape>
    When the answer is read
    Then every complete text of it is used

    Examples:
      | shape                        |
      | as a list                    |
      | after a few words            |
      | as one object for one text   |
      | as an object of ids          |
      | in an answer that breaks off |

  Scenario: An answer nobody can read is asked for once more
    Given the first answer of the model has no texts
    When the texts are made to fit
    Then the model is asked a second time and never a third
    And the log says what was wrong with the answer

  Scenario: Drafts reach the step that shortens them whole
    Given drafts with a text over its limit
    When the drafts are cleaned
    Then no word of the text is gone

  Scenario: The repair of a carousel cuts no text
    Given a carousel with a text over its limit that a person may have written
    When the carousel is repaired
    Then the text is as it was and is reported as too long

  Scenario: A draft that leaked into a slide keeps whole sentences
    Given a text that still has the labels of a draft and is over its limit
    When the carousel is repaired
    Then the labels are gone and the whole sentences that fit are kept

  Scenario: The text a person wrote is not shortened when the step runs again
    Given a person rewrote a slide and its text is over the limit
    When the content step runs again without new drafts
    Then that slide is not among those the step may change

  Scenario: The cover has room for a sentence
    Given the contracts new carousels get
    Then a cover with a person under its text takes 52 characters in one line
    And every other cover takes 90 characters
    And each fits every design, with the longest title
