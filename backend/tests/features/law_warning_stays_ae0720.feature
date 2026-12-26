Feature: The warning about a law without a source stays
  As a person who approves an insurer's carousel
  I want to be told each time a slide says what the law says without naming a source
  So that I decide on it with open eyes, also after I changed the text

  Scenario: The editor warns about a law without a source
    Given a carousel whose company has claim rules
    When a slide is changed to say what the law asks and names no source
    Then the editor shows a warning on that slide
    And the slide can still be approved

  Scenario: A studio without claim rules is not warned
    Given a carousel whose studio has no claim rules
    When a slide says what the law asks
    Then the editor shows no warning about it

  Scenario: The warning is still there after finishing
    Given a finished carousel whose company has claim rules
    When a slide says what the law asks and the editing is finished
    Then the final review shows the warning

  Scenario: The warning is still there after an automatic repair
    Given a carousel with a slide that says what the law asks
    When its texts are repaired
    Then the new report has the warning and does not hold the carousel

  Scenario: Every attempt of the automatic fix can be read afterwards
    Given a slide that is held for its voice
    When the automatic fix tries to rewrite it
    Then the log has the score, the checks and the time of each attempt
