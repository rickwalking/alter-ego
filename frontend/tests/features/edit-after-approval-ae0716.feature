Feature: Finishing in the editor says what happens next
  As the person who edits a finished carousel
  I want to know when it needs my approval again, or which slide stops it
  So that I never think it is ready when it is not

  Scenario: A finished carousel that needs an approval again
    Given an approved carousel whose texts were changed in the editor
    When it is finished
    Then the page says that it has to be approved again and leads to the review

  Scenario: A text that stops the files is named
    Given a slide with a text that does not fit
    When finishing is refused
    Then that slide is shown with the reason

  Scenario: A published carousel keeps its texts
    Given a carousel that is already published
    When finishing with another text is refused
    Then the page says why
