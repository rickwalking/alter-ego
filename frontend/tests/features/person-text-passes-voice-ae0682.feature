Feature: The page lets a person's own text pass the voice check of a company

  Scenario: Rewriting the held slide opens the approval
    Given a company's content step with one slide under the voice minimum
    When the person changes a word of its Portuguese text
    Then the approval opens
    And the page names the slide that goes ahead with the person's text

  Scenario: The saved text keeps the approval open
    Given a slide the server marked as written by a person
    When the content step is shown
    Then the approval is open

  Scenario: Another slide is still held
    Given two slides under the voice minimum
    When the person rewrites one of them
    Then the approval stays closed and names the other one

  Scenario: Only the bold or the English text changed
    Given a company's content step with one slide under the voice minimum
    When no word of its Portuguese text changes
    Then the approval stays closed

  Scenario: The page says a person can rewrite the slide
    Given a company's content step with one slide under the voice minimum
    When it is shown
    Then the notice says the person can rewrite it by hand

  Scenario: The personal studio is as before
    Given a personal carousel with one slide under the voice minimum
    When the owner rewrites it
    Then the approval stays closed with the same notice as before
