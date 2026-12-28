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

  Scenario: Published texts are closed
    Given a published carousel of a company whose texts were scored
    When a person opens it in the editor
    Then the Portuguese texts take no change
    And the English texts and the look still do

  Scenario: A published text was changed before
    Given a published carousel with a draft that changes a Portuguese text
    When a person opens it in the editor
    Then the page names the slide and offers the published text
    When they put it back
    Then the text is as it was published

  Scenario: The files were refused
    Given a finished carousel with a saved change
    When its new files were refused
    Then the changed slide goes on being named as changed
