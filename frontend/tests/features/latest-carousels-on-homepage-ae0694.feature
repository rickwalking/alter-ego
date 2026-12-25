@AE-0694 @frontend @public
Feature: Latest carousels on the homepage
  The homepage shows the newest published carousels, and does not depend on
  them.

  Scenario Outline: The three latest carousels
    Given more than three published carousels
    When the homepage opens in <language>
    Then "<heading>" comes right after my own projects
    And it shows the first three carousels of the carousels page, in the same order
    And each card has a cover, a title in <language> and a date, and opens its carousel
    And "<link>" opens the carousels page
    Examples:
      | language   | heading            | link                     |
      | English    | Latest carousels   | See all carousels        |
      | Portuguese | Últimos carrosséis | Ver todos os carrosséis  |

  Scenario: The feed is empty, slow or down
    Given a carousel feed that is empty, never replies or refuses connections
    When the homepage opens
    Then it renders within 3 seconds without the carousels section
    And the rest of the page is there

  Scenario: Only the carousel feed fails
    Given published posts and a carousel feed that never replies
    When the homepage opens
    Then the latest posts are shown without the carousels section

  Scenario: The covers do not slow the page
    When the homepage opens
    Then a cover is loaded only when it comes near the screen
    And its place is kept, so nothing jumps

  Scenario Outline: The section fits
    When the homepage is <width> px wide
    Then the cards take <columns> and nothing overflows sideways
    Examples:
      | width | columns       |
      | 375   | one column    |
      | 768   | three columns |
      | 1440  | three columns |

  Scenario: Company deployment
    Given a deployment that serves a company profile
    When the homepage is requested
    Then no carousel is shown
