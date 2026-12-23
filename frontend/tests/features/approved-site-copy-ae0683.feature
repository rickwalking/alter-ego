# language: en
@AE-0683 @frontend @public
Feature: Homepage that opens with what I do
  The homepage says what I offer and leads to a call, to the chat and to the
  page for agencies.

  Scenario Outline: The homepage opens with what I do
    Given a visitor reading in <language>
    When the homepage opens
    Then its headline reads "<headline>"
    And the main button books a call and the second one opens the chat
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
    Then the chat card fills the first row
    And the other three cards share <columns> of equal width and nothing overflows sideways
    Examples:
      | width | columns       |
      | 375   | one column    |
      | 768   | one column    |
      | 899   | one column    |
      | 900   | three columns |
      | 901   | three columns |
      | 1440  | three columns |

  Scenario: Company deployment
    Given a deployment that serves a company profile
    Then neither the homepage nor its links are served
