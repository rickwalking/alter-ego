Feature: Warn about the owner's own banned phrases

  Background:
    Given a personal carousel whose voice bans "jornada" and "game changer"

  Scenario: Named wherever it is written
    Given the owner writes "jornada" in a title, a text, a point, an added text or the closing line
    When the slides are saved
    Then a warning names the phrase, the slide, the language and the text

  Scenario: Written another way
    Given the owner writes "JORNADA", or a phrase without its accents or with bold words
    When the slides are saved
    Then the warning names it

  Scenario: Part of a longer word
    Given the owner writes "jornadas"
    When the slides are saved
    Then nothing is named

  Scenario: Approved as it is
    Given a slide with a warning
    When the owner approves it and saves the files
    Then both are done

  Scenario: Taken out again
    Given a slide with a warning
    When the owner takes the phrase out
    Then the warning is gone

  Scenario: A text nobody changed
    Given a carousel that already says "jornada"
    When the owner opens it, or moves that point to another place
    Then nothing is named

  Scenario: A company studio
    Given a carousel of a company whose voice bans "jornada"
    When a person writes it
    Then no such warning is shown and the company's own rules hold as before

  Scenario: Without a voice
    Given a personal carousel without a voice
    When the owner writes "jornada"
    Then nothing is named
