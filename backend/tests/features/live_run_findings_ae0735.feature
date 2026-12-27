Feature: The slides and the review show what is really there
  As the person who edits a carousel
  I want every text drawn and every notice to be current
  So that I correct real problems only

  Scenario: A slide that has only points shows them
    Given a slide with points and no main text
    When it is drawn with the heading and text layout
    Then its points are drawn

  Scenario: A slide with a main text keeps its layout
    Given a slide with points and a main text
    When it is drawn with the heading and text layout
    Then the heading and the main text are drawn as before

  Scenario: A picture that is not made yet leaves its place empty
    Given a carousel whose pictures are not made yet
    When its slides are opened in the editor
    Then no broken picture is shown
    And the answer that a picture is missing is not kept

  Scenario: A picture that exists is drawn
    Given a carousel with a finished picture
    When its slides are opened in the editor
    Then that picture is drawn

  Scenario: An old failure goes away when the carousel moves on
    Given a page that shows a failed run
    When the carousel moves on
    Then the page asks again and shows the newest run

  Scenario: A carousel that is never scored has no quality tab
    Given a personal carousel without scores in its final review
    When the review is open
    Then there is no quality tab
