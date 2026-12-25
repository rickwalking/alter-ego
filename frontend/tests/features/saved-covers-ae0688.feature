Feature: Use a saved cover again (AE-0688)
  Every cover generated for a carousel is kept. The owner can put one on slide 1
  of another carousel, when creating it or on its publish step, and can hide the
  covers that should not be offered again.

  Scenario: The library photo is still the default
    Given the create form in Ponto de Vista
    Then slide 1 starts with the library photo
    And the request names no saved cover

  Scenario: Create a carousel with a saved cover
    Given the create form in Ponto de Vista and saved covers
    When the owner chooses "Saved cover" and one of them
    Then the carousel is created with that cover
    And the carousel cannot be created before a cover is chosen

  Scenario: Create a carousel with a new cover
    Given the create form in Ponto de Vista
    When the owner describes a new cover and agrees to send it
    Then the carousel is created, and then its cover is requested
    And nothing is sent without the owner's yes

  Scenario: The new cover is refused after the carousel was created
    Given the limit of the month is reached
    When the owner creates a carousel with a new cover
    Then the page says the carousel exists and why it has no new cover
    And it offers to open the carousel instead of creating it again

  Scenario: The chosen cover is gone
    Given a saved cover hidden in another tab
    When the owner creates a carousel with it
    Then the page says the cover is no longer available

  Scenario: No saved covers yet
    Given a studio without generated covers
    When the owner chooses "Saved cover"
    Then the page says that the covers will be kept there

  Scenario: The least used covers come first, a page at a time
    Given more than twelve saved covers
    Then twelve are shown with how many carousels use each
    And "Show more" shows the next ones

  Scenario: Hide a cover and take it back
    Given a list of saved covers
    When the owner hides one
    Then it leaves the list and can be brought back with "Undo"

  Scenario: Use a saved cover on the publish step
    Given a finished carousel and covers saved from other carousels
    When the owner chooses one
    Then slide 1 changes to it at the workflow version read
    And a cover the carousel may not use is not shown

  Scenario: The publish step without saved covers
    Given a finished carousel and no saved covers
    Then the cover picker looks as before
