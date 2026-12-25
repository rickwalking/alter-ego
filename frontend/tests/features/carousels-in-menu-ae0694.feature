@AE-0694 @frontend @public
Feature: Carousels in the main menu
  Visitors find the published carousels from every public page.

  Scenario Outline: The menu links the carousels
    Given a visitor reading in <language>
    When the menu is shown
    Then "<label>" comes right before "Blog" and opens the carousels page
    Examples:
      | language   | label      |
      | English    | Carousels  |
      | Portuguese | Carrosséis |

  Scenario Outline: The menu bar fits
    When a public page is <width> px wide, in English or Portuguese
    Then the six links, the languages and the booking button share one line
    And nothing wraps, touches or overflows
    Examples:
      | width |
      | 1024  |
      | 1280  |
      | 1440  |

  Scenario: The phone menu fits
    When the menu is opened on a 375 px wide screen, in English or Portuguese
    Then all six links are visible, each on one line, and nothing overflows
