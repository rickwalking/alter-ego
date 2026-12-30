Feature: Free photos of several libraries in the editor
  A person looks for a subject once and sees where each photo is from.

  Scenario: Photos of several libraries
    When a person looks for a subject
    Then each photo names its library, its author and its licence
    And the libraries of the photos are linked below them

  Scenario: Only one library
    When a person chooses one library
    Then only its photos are shown
    And all come back when all are chosen again

  Scenario: A library did not answer
    Given one library that failed
    Then the page names it and shows the photos of the others
    And the person can ask that one again

  Scenario: A library takes no more searches
    Given one library that had enough searches
    Then the page says so and does not offer to ask it again

  Scenario: The same photo again
    When a later answer has a photo that is already there
    Then it is shown once
