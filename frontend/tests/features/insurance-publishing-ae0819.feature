Feature: An insurance company publishes what was checked, and nobody publishes by accident

  Scenario: Ask before it becomes public
    Given an approved carousel that can be published, or one that failed
    When a person publishes it now
    Then the page first names the account, shows the cover and the start of the caption
    And says that it becomes public and that the studio cannot take it back
    And nothing is sent until the person confirms

  Scenario: Ask before it publishes by itself
    When a person turns automatic publishing on
    Then the page asks once, and turning it off asks nothing

  Scenario: The texts that are refused
    Given the rules refuse texts of a carousel
    Then the page lists each one with its slide and language, or the caption

  Scenario: Record the insurer's approval
    Given a carousel nobody at the insurer approved yet
    Then the page says who has to approve it and what the approval covers
    When the person enters the day, attaches the proof, confirms and records it
    Then the content the page showed is approved and can be published

  Scenario: The proof of the approval
    Given the form of the approval
    Then it says which files are taken, how to save an email as one, and to leave out data of customers
    And it does not say that the studio checked the file
    And a recorded approval leads to its file

  Scenario: A file that cannot be the proof
    When the file is missing, too large or of another kind
    Then the page says so, and nothing is recorded

  Scenario: The approval does not count any more
    Given an approval, and a content that changed after it
    Then the page says so and asks for another one
    And an approval that counts can be taken back

  Scenario: Facts are missing
    Given an insurance company without all of its facts
    Then the page names what is missing and leads to the studio settings

  Scenario: The question about insurance
    When somebody sets a studio up
    Then the page asks whether it sells insurance, with nothing chosen
    And a yes asks for the facts, which may stay open

  Scenario: The question is asked again
    Given a no that does not fit the other answers
    Then the page asks plainly once more, and keeps every other answer

  Scenario: Where the work of an insurance company ends
    Given a company with the insurance rules
    Then the page that creates a carousel says what publishing needs
