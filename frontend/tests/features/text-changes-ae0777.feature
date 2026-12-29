Feature: A wish about the texts changes only what it is about
  As the person who reviews the slides
  I want to see what the writer changed and what stayed
  So that I do not have to read every slide again

  Scenario: A change to the texts is asked for below the editor
    Given texts that wait for a person
    Then the page says that only what they ask for changes and that their own texts stay
    And a wish without words is not sent

  Scenario: The writer changes texts while a person waits
    Given a person asked for a change on slide 2
    Then the writer says that only slide 2 is being changed

  Scenario: The writer says what changed in the texts
    Given the writer changed slide 2
    Then the page shows what the writer says and that slide 2 changed
