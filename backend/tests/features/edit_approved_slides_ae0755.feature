Feature: The editor knows whether a carousel is on Instagram

  Scenario: The editor says that a post stays as it is
    Given a finished carousel
    When it was posted on Instagram
    Then the editor's answer says so
    And it does not for one whose post failed or that was never posted
