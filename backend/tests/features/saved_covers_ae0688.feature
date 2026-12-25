Feature: Saved covers
  Every generated cover is a choice for the later carousels of the same company, on the
  website and on Telegram. The autopilot uses one when a monthly limit refuses a new cover.

  # The library

  Scenario: Every generated cover is in the library, least used first
    Given covers generated for several carousels and one of them used twice
    When the owner opens the saved covers
    Then every cover is listed once, and the most used one is last

  Scenario: Only generated images are offered
    Given a GrokBot cover sent with a topic, a screenshot and a library photo
    When the owner opens the saved covers
    Then none of them is listed

  Scenario: A cover that was only used by failed carousels counts as unused
    Given a cover on a failed carousel
    When the owner opens the saved covers
    Then the cover shows no use

  Scenario: A hidden cover is not offered again
    Given a saved cover that a carousel uses
    When the owner hides it
    Then no list, choice, Telegram message or automatic cover offers it
    And the carousel that uses it keeps it

  Scenario: A hidden cover can be shown again
    Given a hidden cover
    When the owner shows it again
    Then it is back in the saved covers

  Scenario: A cover whose file is gone is not offered
    Given a saved cover without its stored file
    When the owner opens the saved covers
    Then it is not listed

  # Creating by hand

  Scenario: Create a carousel with a saved cover
    Given a cover saved from another carousel
    When the owner creates a Ponto de Vista carousel with it
    Then slide 1 uses the saved cover and the library photo stays bound behind it
    And no generation is counted

  Scenario: A saved cover needs a slide 1 with a photo
    Given a Radar IA request that names a saved cover
    When the owner creates the carousel
    Then the request is refused

  Scenario: A cover that may not be used creates nothing
    Given an unknown, hidden or another person's cover
    When the owner creates a carousel with it
    Then the request is refused and no carousel is stored

  # The publish step

  Scenario: Choose a saved cover on the publish step
    Given a finished carousel and a cover saved from another one
    When the owner picks the saved cover
    Then slide 1 is rendered with it and no generation is counted

  Scenario: The carousel's own covers are not listed twice
    Given a finished carousel with its own generated cover
    When the owner opens the cover options
    Then its own cover is listed once, as generated

  # Companies

  Scenario: Another company
    Given a cover that belongs to the personal profile
    When a company's carousel asks for it by id
    Then it is refused

  Scenario: A company sees only its own covers
    Given covers of the personal profile and of a company
    When an administrator works as the company
    Then the library lists, shows and hides only the company's covers

  Scenario: The personal studio never reaches a company's cover
    Given a cover that belongs to a company
    When the owner asks for it by id in the personal studio
    Then the image, the photo choices and the saved covers refuse it

  Scenario: A company's own user has only that company's covers
    Given covers of the personal profile, of a company and of another company
    When a user of the company reads, shows, hides or chooses a cover by id
    Then only their company's covers work and any other answer is that of an unknown cover

  Scenario: A company without covers
    Given a company that has no covers
    When it opens the library or creates a carousel
    Then the library is empty and the carousel is created as before

  Scenario: A generated cover belongs to the company of its carousel
    Given a generation for a carousel of a company
    When the image is stored
    Then the cover belongs to that company

  Scenario: A cover made from a written scene joins its company's library
    Given an automatic cover whose scene the assistant wrote
    When its image is stored
    Then only the company of its carousel is offered the cover

  Scenario: Saved covers and the daily carousels of a company
    Given a company that used all its carousels of the day
    When its user chooses a saved cover for a finished carousel
    Then slide 1 uses it and the day's count stays the same
    And a request refused for its cover does not count either

  Scenario: The saved covers are closed to a company until they are allowed
    Given a company's own user and an installation that does not list the carousels for companies
    When the user reads, shows or hides a saved cover
    Then every request is refused

  # Telegram

  Scenario: Reuse a cover on Telegram
    Given a carousel waiting for review and covers saved from other carousels
    When the owner opens the saved covers and taps one
    Then the review comes back with that cover on slide 1

  Scenario: The review offers the saved covers only when there are some
    Given a review of a carousel without a cover to offer
    When the review is sent
    Then it has no saved covers button

  Scenario: A few covers at a time
    Given more saved covers than one message shows
    When the owner opens the saved covers
    Then the least used ones come as numbered photos, each with its button

  Scenario: Go back to the library photo
    Given a review whose slide 1 uses a saved cover
    When the owner chooses the library photo
    Then the review comes back with the photo on slide 1

  Scenario: An approval of the old review is refused
    Given the owner chose a saved cover on Telegram
    When the owner approves the review sent before the change
    Then nothing is approved

  Scenario: A forged Telegram choice changes nothing
    Given a tap that names a hidden cover, another company's cover or no cover
    When the worker applies it
    Then the carousel keeps its slide 1 and the review stays open

  # The autopilot

  Scenario: The monthly limit is reached
    Given saved covers and no generation left this month
    When the autopilot starts a carousel
    Then slide 1 uses the least used saved cover

  Scenario: The monthly limit is reached and there is no saved cover
    Given no saved cover and no generation left this month
    When the autopilot starts a carousel
    Then slide 1 keeps the default photo

  Scenario: The autopilot never replaces a cover the owner chose
    Given a carousel whose cover the owner chose
    When a monthly limit refuses the automatic cover
    Then slide 1 keeps the owner's cover

  Scenario: Two carousels started together take different covers
    Given two unused saved covers and no generation left this month
    When the autopilot starts two carousels at the same time
    Then each carousel has its own cover

  Scenario: Another refusal does not use a saved cover
    Given saved covers and an image service that is not configured
    When the autopilot starts a carousel
    Then slide 1 keeps the default photo

  # The deploy

  Scenario: The deploy adds the columns once
    Given a database whose cover table has neither column
    When the deploy step runs twice
    Then the columns are there, the stored covers keep the personal profile and nothing else changed
