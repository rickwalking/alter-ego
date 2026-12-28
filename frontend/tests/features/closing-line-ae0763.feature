Feature: Change the closing line of a carousel

  Scenario: The closing line in the list of texts
    Given the last slide of a carousel in the editor
    When a person writes another closing line
    Then it is saved, and emptying it does not hide its field

  Scenario: An empty closing line
    Given a closing line without a text
    When the slide is checked
    Then the page says so in its own words
