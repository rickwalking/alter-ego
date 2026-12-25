# language: en
@AE-0674 @frontend @public
Feature: Commercial homepage
  The homepage says what I offer, shows my own projects and leads to a booking.
  It works without JavaScript and without the backend.

  Scenario Outline: The sections follow one order
    Given a visitor reading in <language>
    When the homepage opens
    Then it shows the services, what I can build, the technologies, my projects, the latest carousels, the latest posts, about me and the closing call, in this order
    Examples:
      | language   |
      | English    |
      | Portuguese |

  Scenario: The offers are in the server HTML
    When the homepage is requested
    Then the HTML has the headline, the three offers and their booking links

  Scenario Outline: From an offer to booking
    Given a visitor on the homepage
    When they choose <offer>
    Then the booking page has <offer> selected
    Examples:
      | offer      |
      | assessment |
      | sprint     |
      | fractional |

  Scenario Outline: One currency for each language
    Given a visitor reading in <language>
    When the homepage opens
    Then every price is in <currency>, as in the service catalog
    Examples:
      | language   | currency   |
      | English    | US dollars |
      | Portuguese | reais      |

  Scenario: The workflow is one description
    When a screen reader reaches the illustrative workflow
    Then it reads one description of the three scenarios and none of the frames

  Scenario: The workflow can be paused
    Given a visitor who allows motion
    When they use the pause control
    Then the workflow stops, with and without JavaScript

  Scenario: Reduced motion
    Given a visitor who prefers reduced motion
    When the homepage opens
    Then the workflow shows one still scenario and no pause control
    And nothing on the page moves

  Scenario Outline: Headline first on small screens
    Given a <width> px wide screen
    When the homepage opens
    Then the headline and buttons come before the workflow
    Examples:
      | width |
      | 375   |
      | 768   |

  Scenario: My own projects
    When the projects section is shown
    Then Alter-Ego is labelled as my own product and opens the chat
    And the other projects open their public repository
    And the benchmark says one run for each model and names no winner

  Scenario: The menu
    When the public header is shown
    Then it lists services, work, partners, carousels, blog and about, and a button to book a call

  Scenario: The small-screen menu
    Given a small screen
    When the visitor opens and closes the menu
    Then the booking button stays visible
    And the menu closes on Escape, on a choice and when the focus leaves it

  Scenario: The small-screen menu without JavaScript
    Given a small screen and a browser without JavaScript
    When the visitor opens the menu
    Then its links work

  Scenario: Section links work from every public page
    Given a visitor on another public page
    When they choose services, work or about in the menu
    Then the homepage opens at that section, below the header

  Scenario: Every link has a target
    When any internal link of the homepage is followed
    Then its page exists and its section is on the page

  Scenario: The footer
    When a page with the marketing footer is shown
    Then the footer links the services, partners, blog, carousels and privacy pages and the social profiles

  Scenario: Keyboard only
    When a visitor uses only the keyboard
    Then every link, button and control of the homepage shows where the focus is

  Scenario Outline: Small and large screens
    When the homepage is <width> px wide
    Then nothing overflows sideways
    Examples:
      | width |
      | 320   |
      | 375   |
      | 768   |
      | 1024  |
      | 1440  |
