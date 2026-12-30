Feature: Translate how the author addresses the reader

  A voice has its own words ("minha querida", "gente"). They belong in the Portuguese
  text; the English one says them in English.

  Background:
    Given a carousel whose voice uses "minha querida" and "gente"

  Scenario: A form of address left in the English text
    Given an English text that begins with "Gente," or "Minha querida,"
    When the languages of the slide are compared
    Then the phrase is named with its slide and its text

  Scenario: The correction translates it
    Given freshly written slides with a phrase left in an English text
    When the slides are corrected
    Then that text is asked for once, with the phrase in the question
    And the slide shows the English answer

  Scenario: The correction leaves it
    Given a correction that repeats the phrase
    When the slides are corrected
    Then the text is not asked for again and the slide is not held

  Scenario: Slides that were not rewritten
    Given a new draft of one slide only
    When another slide has a phrase left in its English text
    Then the other slide is not asked for

  Scenario: The phrases are those of the voice
    Given a voice without phrases, or with other ones
    When an English text says "Gente,"
    Then nothing is named

  Scenario: Words that belong in the English text
    Given a proper name, a dish, a handle, an address or a quote with the same words
    When the languages of the slide are compared
    Then nothing is named

  Scenario: A word both languages use
    Given a voice that says "real" and an English text with "for real" or "real numbers"
    When the languages of the slide are compared
    Then nothing is named

  Scenario: An English phrase of the voice
    Given a voice that says "hot take" in both languages
    When the languages of the slide are compared
    Then nothing is named

  Scenario: Named in the editor
    Given a finished carousel with a phrase left in an English text
    When the owner opens its slides
    Then a warning names the phrase and the slide can still be approved
