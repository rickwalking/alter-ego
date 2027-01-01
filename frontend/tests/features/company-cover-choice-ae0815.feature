Feature: Choose the cover of a company's carousel
  The cover the design makes stays the first choice and the default. A photo can take its
  place: one of a person, sent from the computer or the phone, or one of a free library.

  Scenario: The design makes the cover until a photo is chosen
    Given a person of a company opens the create form
    Then the cover of the design is the first choice and is chosen
    And the create request says nothing about the cover

  Scenario: A photo of a person
    Given the person wants a photo of a person on the cover
    When they have not said that they answer for its use
    Then nothing can be sent
    When they say so and send the photo
    Then the form shows it
    And the create request names it

  Scenario: A photo of a free library
    Given the person wants a photo of a free library on the cover
    When they type whom to look for
    Then the search starts only when they ask for it, and creates no carousel
    When they say that they answer for the use and take a photo
    Then the form shows it with its author
    And the create request names it

  Scenario: No photo chosen yet
    Given the person wants a photo on the cover and chose none
    Then the form says so and cannot be sent
    When they go back to the cover of the design
    Then the form can be sent

  Scenario: Each source keeps its photo
    Given the person chose a photo of a person
    When they look at the free libraries and come back
    Then the photo is still chosen

  Scenario: The photo cannot be used
    When the server refuses a photo
    Then the dialog says why and stays open

  Scenario: The photo is no longer kept
    Given the chosen photo waited for more than a day
    When the carousel is created
    Then the form says what to do in the person's language
