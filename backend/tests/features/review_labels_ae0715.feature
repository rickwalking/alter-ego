Feature: The review shows the words written inside a slide's drawing
  As the person who approves a company's carousels
  I want to read the handwritten labels before I approve
  So that no word is published that I never saw

  Scenario: The review has the labels the drawings show
    Given a company's carousel whose drawings carry handwritten labels
    When the review is opened
    Then it has the labels of each slide in Portuguese and in English
    And every one of them is on the drawn page

  Scenario: Labels that the drawing leaves out are not in the review
    Given slides with more labels than their drawing has places for
    And a checklist, and points whose object was not chosen for them
    When the review is opened
    Then it has only the labels that are drawn

  Scenario: The last slide says who to send it to
    Given a carousel that asks to be sent on and names nobody
    When the review is opened
    Then it has the words the last slide draws by itself

  Scenario: A personal review has no labels
    Given a personal carousel
    When the review is opened
    Then no labels are added to it
