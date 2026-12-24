# language: en
@AE-0683 @frontend @public
Feature: Homepage that opens with what I do
  The homepage says what I offer and leads to a call, to the services and to
  the page for agencies.

  Scenario Outline: The homepage opens with what I do
    Given a visitor reading in <language>
    When the homepage opens
    Then its headline reads "<headline>"
    And the main button books a call and the second one shows the services
    And no button leads to the blog
    Examples:
      | language   | headline                     |
      | English    | I build AI into your product |
      | Portuguese | Eu coloco IA no seu produto  |

  Scenario: An agency finds its page
    When a visitor follows the card for agencies
    Then the partner page opens

  Scenario Outline: The cards line up
    When the homepage is <width> pixels wide
    Then the three offers share <columns> of equal width
    And the card for agencies fills the row below them and nothing overflows sideways
    Examples:
      | width | columns       |
      | 375   | one column    |
      | 768   | one column    |
      | 899   | one column    |
      | 900   | three columns |
      | 901   | three columns |
      | 1440  | three columns |

  @AE-0684
  Scenario Outline: The buttons share one width
    When <page> is <width> pixels wide
    Then its two buttons have the same width and height
    And no label wraps and nothing overflows sideways
    Examples:
      | page         | width |
      | the homepage | 375   |
      | the homepage | 1024  |
      | the homepage | 1440  |
      | /book        | 375   |
      | /book        | 1024  |
      | /book        | 1440  |

  @AE-0684
  Scenario: The buttons sit side by side on a desktop
    When the homepage is 1440 pixels wide
    Then its two buttons are on the same row

  Scenario: Company deployment
    Given a deployment that serves a company profile
    Then neither the homepage nor its links are served
