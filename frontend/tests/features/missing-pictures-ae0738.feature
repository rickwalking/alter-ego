Feature: A missing picture is never hidden
  A slide without its picture says so, and a person can ask for it again.

  Scenario: A slide says that its picture is missing
    Given a finished carousel whose second slide has no picture
    When a person opens that slide in the editor
    Then the list says "No picture" for it
    And the page offers to make the picture again

  Scenario: Before the pictures are made, nothing is wrong
    Given a carousel whose texts are still being reviewed
    When a person opens a slide
    Then the page says that its picture comes after the texts are approved
    And the list does not say that it is missing

  Scenario: The failure names the pictures that failed
    Given two pictures of a carousel were not made
    When a person opens the carousel
    Then the notice names the two slides and says that the others stay
