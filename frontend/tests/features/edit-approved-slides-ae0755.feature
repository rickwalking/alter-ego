Feature: Go on editing after the approval, and only save again

  Scenario: A finished carousel is saved again
    Given a finished carousel
    When a person changes a slide and saves
    Then the change is approved with it and the files are made again
    And no slide has to be reopened or approved

  Scenario: A check holds the changed slide
    Given a finished carousel with a change a check does not let pass
    When it is saved
    Then that slide is shown with what to fix
    And no files are made

  Scenario: A change taken back
    Given a finished carousel with a change
    When the change is undone
    Then there is nothing to save

  Scenario: An approved slide before the final approval
    Given a carousel in review with an approved slide
    When a person changes a text, a size or the look of it
    Then the slide is a draft and waits for its approval again

  Scenario: The carousel is already on Instagram
    Given a finished carousel that was posted
    When it is opened in the editor
    Then the page says that saving does not change the post
