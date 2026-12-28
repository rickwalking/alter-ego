Feature: Go on editing a finished carousel, and only save again

  Scenario: A change typed back
    Given a finished carousel with a changed slide
    When the slide is typed back to what the files show
    Then it is approved again without a word
    And there is nothing to finish

  Scenario: The editor says that a post stays as it is
    Given a finished carousel
    When it was posted on Instagram
    Then the editor's answer says so
    And it does not for one whose post failed or that was never posted
