Feature: Change the closing line of a carousel

  Scenario: Offered with the studio's sentence
    Given a carousel whose last slide says the studio's sentence
    When a person opens it in the editor
    Then the sentence is a text like the others, in every language
    And work kept before this was possible is still there

  Scenario: Another line in the files
    Given a person wrote another closing line
    When the slide is drawn
    Then it shows that line, and only in the language it was written in

  Scenario: Nobody changed it
    Given a carousel with the studio's sentence
    When its changes are saved as files
    Then nothing of the line is stored and the pages are the ones they always were

  Scenario: Back to the studio's sentence
    Given a slide with a line of its own
    When the person writes the studio's sentence again
    Then the slide has no line of its own any more

  Scenario: Left empty
    Given a closing line without a text in one language
    When the slide is approved
    Then it is held and the line is named

  Scenario: Checked like the others
    Given a closing line with a phrase the studio does not allow
    When the slide is checked
    Then the phrase is named at that line and the voice check reads it

  Scenario: An emoji in the closing line
    Given a closing line with an emoji
    When the slide is checked
    Then it is named at that line, as in any other text
