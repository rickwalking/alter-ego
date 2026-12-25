Feature: Saved covers, follow-ups
  A saved cover is used or the log says why not, it never changes company, and Telegram
  never shows the numbered buttons without their pictures.

  # The autopilot

  Scenario: A real limit refusal puts a saved cover on slide 1
    Given an owner who used every generation of the month and has a saved cover
    When the autopilot starts a carousel
    Then no generation starts and slide 1 uses the saved cover

  Scenario: A carousel that is busy for a moment still gets the saved cover
    Given another change holds the carousel for less than a second
    When the autopilot puts a saved cover on slide 1
    Then it waits, tries again and slide 1 uses the saved cover

  Scenario: The autopilot gives up and says why
    Given a carousel that cannot take a saved cover
    When the autopilot has tried
    Then slide 1 keeps the photo and one log line names the reason
    And the tries together wait no more than three seconds

  # Companies

  Scenario: The carousel is deleted while its cover is generated
    Given a running generation for a carousel of a company
    When the carousel is deleted before the image arrives
    Then the cover belongs to that company and never to the personal profile

  Scenario: A cover without a known company is not stored
    Given a finished image whose company is not known
    When the image is about to be stored
    Then nothing is stored and the generation fails

  # Telegram

  Scenario: The pictures of the saved covers cannot be sent
    Given a review with saved covers to offer
    When Telegram refuses the pictures or a stored picture cannot be read
    Then the owner is told that the cover cannot change now
    And no numbered button is sent

  Scenario: The old review cannot approve a cover changed on Telegram
    Given the owner tapped a saved cover and the worker put it on slide 1
    When the owner approves the review sent before the change
    Then nothing is approved
    And the new review can still be approved
